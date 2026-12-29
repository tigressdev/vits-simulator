// A very small driver for an installed Chromium browser (Edge or Chrome), over its debugging protocol.
// It needs only Node 22+, so the interface can be tested without downloading another browser.
import { spawn } from "node:child_process";
import { existsSync, mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const PLACES = [
  process.env.VITS_BROWSER, "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe", "C:/Program Files/Microsoft/Edge/Application/msedge.exe", "C:/Program Files/Google/Chrome/Application/chrome.exe",
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge", "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser", "/usr/bin/microsoft-edge",
];
export const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

export async function launch() {
  const exe = PLACES.find((p) => p && existsSync(p));
  if (!exe) throw new Error("Nenhum navegador Chromium encontrado. Defina VITS_BROWSER com o caminho do Edge ou do Chrome.");
  const profile = mkdtempSync(join(tmpdir(), "vits-e2e-"));
  const child = spawn(exe, ["--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--disable-extensions", "--hide-scrollbars", "--remote-debugging-port=0", `--user-data-dir=${profile}`, "about:blank"], { stdio: ["ignore", "ignore", "pipe"] });
  const url = await new Promise((resolve, reject) => {
    let text = "";
    child.stderr.on("data", (d) => { text += d; const m = text.match(/ws:\/\/\S+/); if (m) resolve(m[0]); });
    child.on("exit", () => reject(new Error("O navegador fechou antes de responder.\n" + text)));
    setTimeout(() => reject(new Error("O navegador não respondeu em 20 s.\n" + text)), 20000).unref();
  });
  const socket = new WebSocket(url);
  await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = () => reject(new Error("Não consegui falar com o navegador.")); });
  let next = 1;
  const waiting = new Map(), listeners = new Map();
  socket.onmessage = ({ data }) => {
    const m = JSON.parse(data);
    if (m.id) { const w = waiting.get(m.id); waiting.delete(m.id); m.error ? w.reject(new Error(`${w.method}: ${m.error.message}`)) : w.resolve(m.result); }
    else listeners.get(m.sessionId)?.(m.method, m.params);
  };
  const send = (method, params = {}, sessionId) => new Promise((resolve, reject) => { const id = next++; waiting.set(id, { resolve, reject, method }); socket.send(JSON.stringify({ id, method, params, sessionId })); });

  async function page(width, height, mobile = width < 700) {
    const { targetId } = await send("Target.createTarget", { url: "about:blank" });
    const { sessionId } = await send("Target.attachToTarget", { targetId, flatten: true });
    const call = (m, p) => send(m, p, sessionId), problems = [];
    listeners.set(sessionId, (method, p) => {
      if (method === "Runtime.exceptionThrown") problems.push("exceção: " + (p.exceptionDetails.exception?.description ?? p.exceptionDetails.text));
      if (method === "Runtime.consoleAPICalled" && (p.type === "error" || p.type === "warning")) problems.push(`console.${p.type}: ` + p.args.map((a) => a.value ?? a.description).join(" "));
      if (method === "Log.entryAdded" && p.entry.level === "error") problems.push(`${p.entry.source}: ${p.entry.text} ${p.entry.url ?? ""}`);
    });
    await Promise.all([call("Page.enable"), call("Runtime.enable"), call("Log.enable")]);
    await call("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile });
    if (mobile) await call("Emulation.setTouchEmulationEnabled", { enabled: true });
    const run = async (code) => {
      const r = await call("Runtime.evaluate", { expression: `(async () => { ${code} })()`, awaitPromise: true, returnByValue: true });
      if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? r.exceptionDetails.text);
      return r.result.value;
    };
    const until = async (test, what, ms = 15000) => {
      const end = Date.now() + ms;
      while (Date.now() < end) { if (await run(`return Boolean(${test})`).catch(() => false)) return; await sleep(60); }
      throw new Error(`Não aconteceu em ${ms / 1000} s: ${what}`);
    };
    return {
      width, height, problems, run, until, call,
      open: async (address) => { await call("Page.navigate", { url: address }); await until("document.readyState === 'complete'", address); },
      /** A real mouse click in the middle of an element, so covered or disabled controls fail as they would for a person. */
      click: async (find, what) => {
        const at = await run(`const e = ${find}; if (!e) return null; e.scrollIntoView({ block: "center" }); await new Promise((r) => setTimeout(r, 80)); const b = e.getBoundingClientRect(), x = b.x + b.width / 2, y = b.y + b.height / 2, t = document.elementFromPoint(x, y); return { x, y, free: Boolean(t) && (e.contains(t) || t.contains(e)), over: t?.outerHTML.slice(0, 120) };`);
        if (!at) throw new Error(`Não achei: ${what ?? find}`);
        if (!at.free) throw new Error(`Coberto por outro elemento: ${what ?? find} → ${at.over}`);
        for (const type of ["mousePressed", "mouseReleased"]) await call("Input.dispatchMouseEvent", { type, x: at.x, y: at.y, button: "left", clickCount: 1 });
      },
      key: async (key, code = key) => { for (const type of ["keyDown", "keyUp"]) await call("Input.dispatchKeyEvent", { type, key, code, windowsVirtualKeyCode: { Enter: 13, Escape: 27, Tab: 9, " ": 32, End: 35, Home: 36, ArrowLeft: 37, ArrowUp: 38, ArrowRight: 39, ArrowDown: 40 }[key] ?? 0, text: key === "Enter" ? "\r" : undefined }); },
      shot: async (full = false) => {
        if (full) { const h = await run("return document.documentElement.scrollHeight"); await call("Emulation.setDeviceMetricsOverride", { width, height: Math.min(h, 12000), deviceScaleFactor: 1, mobile }); await sleep(150); }
        const { data } = await call("Page.captureScreenshot", { format: "png" });
        if (full) await call("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile });
        return Buffer.from(data, "base64");
      },
      close: () => send("Target.closeTarget", { targetId }),
    };
  }
  return {
    page, version: (await send("Browser.getVersion")).product,
    close: async () => { await send("Browser.close").catch(() => {}); await sleep(400); child.kill(); try { rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); } catch { /* the system cleans its temporary folder */ } },
  };
}
