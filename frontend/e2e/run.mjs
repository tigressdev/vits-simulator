// Walks through the interface as a person would, at three screen sizes, against the real server.
//
//   node frontend/e2e/run.mjs [--only 375] [--shots PASTA] [--out ARQUIVO.json]
//
// Needs Node 22+ and an installed Edge, Chrome or Chromium. Each size gets its own server, its own city
// and a temporary folder of saves, so nothing the player keeps is touched. It also gets its own browser,
// because the game pauses on purpose when its tab is hidden. Exit code 1 if anything fails.
import { spawn, spawnSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { launch, sleep } from "./browser.mjs";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const arg = (name, fallback = "") => { const i = process.argv.indexOf("--" + name); return i < 0 ? fallback : process.argv[i + 1] ?? ""; };
const PYTHON = [process.env.VITS_PYTHON, join(ROOT, ".venv/Scripts/python.exe"), join(ROOT, ".venv/bin/python")].find((p) => p && existsSync(p)) ?? (process.platform === "win32" ? "python" : "python3");
const ENV = { ...process.env, PYTHONUTF8: "1", PYTHONDONTWRITEBYTECODE: "1" };
const VIEWS = [{ name: "375", width: 375, height: 812, seed: 0 }, { name: "390", width: 390, height: 844, seed: 3 }, { name: "computador", width: 1440, height: 900, seed: 0 }];
const SHOTS = arg("shots") && resolve(arg("shots"));
if (SHOTS) mkdirSync(SHOTS, { recursive: true });

const NEEDS = ["Fome", "Energia", "Higiene", "Bexiga", "Social", "Diversão"];
const HOUSES = ["valenca", "varela", "monteiro", "salles", "prado"];
const ROUTES = ["", "elenco", ...HOUSES.map((h) => `casa/${h}`), "vit/ines", "vit/ines/quem", "vit/ines/lacos", "vit/ines/lembrancas", "vit/ines/bolso", "vit/ines/porque", "vit/lia", "vit/lia/quem", "vit/lia/lacos",
  "gazeta", "gazeta/historias", "gazeta/estacao", "gazeta/lacos", "gazeta/dinheiro", "gazeta/cotidiano", "estacao", "lab", "lab/pessoa", "lab/decisoes", "lab/comparar", "lab/experimentos", "lab/modelo", "lab/historias"];
/** What must never reach the reader: failed interpolation, internal ids, English keys. */
const LEAK = /\bundefined\b|\bNaN\b|\[object|\bnull\b|\b(?:vit|casa|lugar|inst|fato|ext)\.[a-z]+|\b(?:hunger|hygiene|bladder|conscientiousness|agreeableness|affection|resentment|familiarity|belonging)\b/;

/** A share above 100% on an ordinary page is a unit mistake. */
const OVER = /(?:\d\.\d{3}|[2-9]\d\d|1[1-9]\d)(?:,\d+)?%/;

const assert = (ok, message) => { if (!ok) throw new Error(message); };

async function serve(seed) {
  const saves = mkdtempSync(join(tmpdir(), "vits-saves-"));
  const child = spawn(PYTHON, ["-m", "vits", "serve", "--no-browser", "--port", "0", "--seed", String(seed), "--saves", saves], { cwd: ROOT, env: ENV, stdio: ["ignore", "pipe", "pipe"] });
  const url = await new Promise((done, fail) => {
    let text = "";
    const read = (d) => { text += d; const m = text.match(/http:\/\/[\w.]+:\d+/); if (m) done(m[0].replace("localhost", "127.0.0.1")); };
    child.stdout.on("data", read); child.stderr.on("data", (d) => { text += d; });
    child.on("exit", () => fail(new Error("O servidor não abriu.\n" + text)));
    setTimeout(() => fail(new Error("O servidor não respondeu em 30 s.\n" + text)), 30000).unref();
  });
  return { url, stop: () => { child.kill(); rmSync(saves, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 }); } };
}

/** One screen size: a browser page, a server of its own, and the checks as they happen. */
async function visit(view, results) {
  const [server, browser] = await Promise.all([serve(view.seed), launch()]), p = await browser.page(view.width, view.height), small = view.width < 1024;
  const api = async (path) => { const r = await fetch(`${server.url}/api/${path}`); assert(r.ok, `${path}: ${r.status}`); return r.json(); };
  const state = () => api("state");
  const find = (sel, text = "") => `q(${JSON.stringify(sel)}, ${JSON.stringify(text)})`;
  const click = (sel, text = "") => p.click(find(sel, text), text || sel);
  const has = (sel, text = "") => p.run(`return Boolean(${find(sel, text)})`);
  const text = (sel) => p.run(`return document.querySelector(${JSON.stringify(sel)})?.innerText ?? ""`);
  const seen = (sel, words = "", ms) => p.until(find(sel, words), words || sel, ms);
  const settled = () => p.until(`!/Buscando na simulação|Pesando as opções/.test(document.body.innerText) && ![...document.querySelectorAll(".time button")].some((b) => b.disabled)`, "a página terminar de carregar");
  const go = async (route) => { await p.run(`location.hash = "#/${route}"; await new Promise((r) => setTimeout(r, 40))`); await p.until("document.querySelector('main h1')", `título de ${route || "rua"}`); await settled(); };
  const type = async (sel, value) => { await p.run(`const e = ${find(sel)}; e.focus(); e.select()`); await p.call("Input.insertText", { text: value }); };
  const choose = (sel, value) => p.run(`const e = ${find(sel)}; e.value = ${JSON.stringify(value)}; e.dispatchEvent(new Event("change", { bubbles: true }))`);
  const shot = async (name, full = false) => { if (SHOTS) { await sleep(120); writeFileSync(join(SHOTS, `${name}-${view.name}.png`), await p.shot(full)); } };
  const check = async (name, fn) => {
    const t0 = performance.now();
    try { const detail = await fn(); results.push({ view: view.name, name, ok: true, detail: detail ?? "", ms: Math.round(performance.now() - t0) }); }
    catch (e) { results.push({ view: view.name, name, ok: false, detail: e.message.slice(0, 400), ms: Math.round(performance.now() - t0) }); await shot(`falha-${name.replace(/\W+/g, "-").slice(0, 40)}`).catch(() => {}); }
  };
  const waitClock = async (t) => p.until(`document.querySelector(".masthead b")?.innerText === "${String(Math.floor((t % 1440) / 60)).padStart(2, "0")}:${String(t % 60).padStart(2, "0")}"`, "o relógio da tela acompanhar o da simulação");

  try {
    version = browser.version;
    await p.open(server.url + "/");
    await p.run(`window.q = (sel, text) => [...document.querySelectorAll(sel)].find((e) => (e.checkVisibility?.() ?? true) && (!text || (e.innerText || e.textContent || "").replace(/\\s+/g, " ").trim().includes(text)))`);

    await check("a cidade abre com as cinco casas", async () => {
      await p.until("document.querySelector('.town .place')", "a cidade desenhada"); await settled(); await p.run("await document.fonts.ready");
      const s = await state(), names = await p.run(`return [...document.querySelectorAll(".place")].map((e) => e.getAttribute("aria-label"))`);
      for (const h of s.houses) assert(names.some((n) => n.startsWith(`Casa ${h.name}`)), `Falta a casa ${h.name} no desenho`);
      assert(s.vits.length === 30, `${s.vits.length} pessoas`);
      assert(await has("h1", "A estação está rachando"), "Falta o prólogo");
      await shot("1-abertura");
      return `${names.length} lugares desenhados`;
    });

    await check("teclado: atalho para o conteúdo, foco visível, painel abre com Enter e fecha com Esc", async () => {
      await p.key("Tab");
      assert((await p.run("return document.activeElement.innerText")) === "Ir para o conteúdo", "O primeiro Tab não chega ao atalho");
      const outline = await p.run(`const s = getComputedStyle(document.activeElement); return s.outlineStyle + " " + s.outlineWidth`);
      assert(!/^none| 0px$/.test(outline), `Foco sem contorno: ${outline}`);
      await p.run(`document.querySelector('.place[aria-label^="Estação da Lua"]').focus()`); await p.key("Enter");
      await seen("dialog[open] h2", "Estação da Lua");
      await shot("2-lugar");
      await p.key("Escape"); await p.until("!document.querySelector('dialog[open]')", "o painel fechar");
    });

    await check("+1 hora e +1 dia avançam exatamente isso", async () => {
      const a = (await state()).clock.t;
      await click(".time button", "+1 hora"); await waitClock(a + 60); await settled();
      const b = (await state()).clock.t; assert(b === a + 60, `Avançou ${b - a} minutos`);
      await click(".time button", "+1 dia"); await p.until(`document.querySelector(".masthead p").innerText.includes("dia 2")`, "o dia 2"); await settled();
      const c = (await state()).clock.t; assert(c === b + 1440, `Avançou ${c - b} minutos`);
    });

    await check("o tempo corre em 4×, e pausar para mesmo", async () => {
      const a = (await state()).clock.t;
      await click(".time .play"); await click(".time button", "4×"); await sleep(2600);
      await click(".time .play"); await settled(); await sleep(300);
      const b = (await state()).clock.t; assert(b > a, "O relógio não andou");
      await sleep(1300); const c = (await state()).clock.t; assert(c === b, "O relógio andou depois da pausa");
      return `${b - a} minutos simulados em 2,6 s`;
    });

    await check("as necessidades mudam com o tempo, na tela e na simulação", async () => {
      const read = () => p.run(`return [...document.querySelectorAll(".needs .need")].map((e) => [e.querySelector(".need-name").innerText, Number(e.querySelector("[role=meter]").getAttribute("aria-valuenow"))])`);
      await go("vit/davi"); const before = await read();
      assert(before.map((x) => x[0]).join() === NEEDS.join(), `Necessidades na tela: ${before.map((x) => x[0])}`);
      const rev = await text(".masthead p"); await click(".time button", "+1 hora"); await p.until(`document.querySelector(".masthead p").innerText !== ${JSON.stringify(rev)}`, "o relógio andar"); await settled(); await sleep(150);
      const after = await read(), real = (await api("vit/vit.davi")).data.needs;
      assert(before.some((x, i) => x[1] !== after[i][1]), "Nenhuma necessidade mudou em uma hora");
      after.forEach((x, i) => assert(Math.abs(x[1] - real[i].value) <= 1, `${x[0]}: ${x[1]} na tela, ${real[i].value} na simulação`));
      return after.map((x, i) => `${x[0]} ${before[i][1]}→${x[1]}`).join(", ");
    });

    await check("dirigir uma pessoa: a ordem dada na tela vira ação", async () => {
      await go("vit/davi"); await click(".control button", "Dirigido"); await seen(".control p", "só faz o que você mandar"); await settled();
      if (await has("button.stop")) { await click("button.stop"); await settled(); }
      await p.until(`${find(".menu .orders button", "Agora")}`, "opções para mandar fazer", 20000);
      const alone = (await api("vit/vit.davi/menu")).data.options.find((o) => !o.target), at = `[...document.querySelectorAll(".menu li")].find((e) => e.querySelector("b").innerText === ${JSON.stringify(alone.label)})`;
      if (!(await p.run(`return Boolean(${at})`))) await click(".section button.text", "Ver as");
      await p.click(`${at}.querySelector(".orders button")`, `mandar: ${alone.label}`); await seen(".queue", alone.label); await settled();
      await click(".time .play"); await p.until(`!document.querySelector(".queue")`, "a ordem sair da fila", 20000); await click(".time .play"); await settled();
      const v = (await api("vit/vit.davi")).data, last = (await api("vit/vit.davi/decisoes")).data.find((d) => d.by === "jogador"); assert(v.followed && last?.label === alone.label, `Pedi ${alone.label}, registrou ${last?.label}`);
      return `${alone.label}: ${v.doing.text}`;
    });

    await check("híbrido: a cidade para numa decisão grande e obedece à escolha", async () => {
      await go("vit/ines"); await click(".control button", "Híbrido"); await seen(".control p", "cuida da rotina"); await settled();
      for (let i = 0; i < 60 && !(await state()).pending; i++) { const t = (await state()).clock.t; await click(".time button[aria-label^='Avançar']"); await p.until(`document.querySelector(".time.waiting") || !document.querySelector(".time .icon")?.disabled`, "o avanço terminar", 30000); if ((await state()).clock.t === t) await sleep(100); }
      const s = await state(); assert(s.pending, "Nenhuma decisão grande apareceu");
      await seen("dialog.decision[open] h2"); assert(await has(".time.waiting", "precisa decidir"), "A barra de tempo não avisa que espera");
      await shot("3-decisao"); await click("dialog.decision summary"); assert(await has("dialog.decision .reasons li"), "Sem os motivos da pessoa");
      const label = await p.run(`return document.querySelector("dialog.decision .options button:not(:disabled) b").innerText`);
      await click("dialog.decision .options button:not(:disabled)", label); await p.until("!document.querySelector('dialog.decision[open]')", "a decisão ser aceita"); await settled();
      const mine = (await api("vit/vit.ines/decisoes")).data.find((d) => d.by === "jogador"); assert(mine, "A escolha não ficou registrada como sua");
      return `${s.pending.title}: ${label}`;
    });

    await check("cada decisão mostra de onde veio a nota, e as linhas somam o total", async () => {
      await go("vit/ines"); await click(".control button", "Autônomo"); await settled(); await go("vit/ines/porque");
      await seen(".decisions .receipt .gist"); await shot("4-porque");
      const d = (await api("vit/vit.ines/decisoes")).data.find((x) => x.kind === "acao" && x.why?.length) ?? (await api("vit/vit.ines/decisoes")).data.find((x) => x.score !== undefined && x.why?.length);
      const sum = d.why.reduce((a, r) => a + r.v, 0); assert(Math.abs(sum - d.score) < 0.06, `Soma ${sum}, nota ${d.score}`);
      return `${d.label}: ${d.why.length} motivos somam ${sum.toFixed(2)}`;
    });

    await check("segredo só aparece depois de um toque", async () => {
      await go("vit/ines/quem"); const secret = (await api("vit/vit.ines")).data.behind.secret, there = () => p.run(`return document.querySelector("main").innerText.includes(${JSON.stringify(secret.slice(0, 40))})`);
      assert(!(await there()), "O segredo estava à vista"); await click("button.secret"); await sleep(80); assert(await there(), "O segredo não abriu");
    });

    await check("a Gazeta registra o que aconteceu entre as pessoas", async () => {
      await go("gazeta"); const n = await p.run(`return document.querySelectorAll(".edition .story, .edition .lead").length`); assert(n > 5, `${n} notícias`); await shot("5-gazeta");
      const bonds = (await api("timeline?section=lacos&limit=50")).data; assert(bonds.entries.length > 0, "Nenhuma interação registrada"); return `${n} notícias na tela`;
    });

    await check("salvar, seguir vivendo e voltar ao mesmo ponto", async () => {
      await go("lab"); await type(".save input", "Prova"); await click(".save button", "Salvar"); await seen(".saves b", "Prova");
      const a = await api("export/sessao.json"); await click(".time button", "+1 dia"); await sleep(200); await p.until(`!document.querySelector(".time button:disabled") || document.querySelector(".time.waiting")`, "o dia passar", 30000);
      const b = await api("export/sessao.json"); assert(a.digest !== b.digest, "O mundo não mudou em um dia");
      await p.click(`[...document.querySelectorAll(".saves li")].find((e) => e.innerText.includes("Prova")).querySelector("button")`, "Abrir"); await click(".sure button", "Sim"); await seen("[role=status]", "aberta");
      const c = await api("export/sessao.json"); assert(a.digest === c.digest, `Assinaturas diferentes: ${a.digest} e ${c.digest}`); return `assinatura ${c.digest}`;
    });

    await check("exportar: os oito arquivos chegam com conteúdo", async () => {
      const links = await p.run(`return [...document.querySelectorAll("a[download]")].map((a) => a.href)`); assert(links.length === 8, `${links.length} arquivos`);
      const sizes = await Promise.all(links.map(async (u) => { const r = await fetch(u), t = await r.text(); assert(r.ok && t.length > 100, `${u}: ${r.status}, ${t.length} caracteres`); return `${u.split("/").pop()} ${Math.ceil(t.length / 1024)} KB`; })); return sizes.join(", ");
    });

    await check("laboratório: mudar uma motivação muda a pessoa simulada", async () => {
      await go("lab/pessoa"); await choose(".pick select", "vit.gael"); await seen(".bench b", "Gael"); await settled();
      const before = (await api("vit/vit.gael")).data.drives[0]; await p.run(`document.querySelector(".sliders input").focus()`); await p.key(before.value > 0.5 ? "Home" : "End");
      await seen(".apply button", "Aplicar 1 mudança"); await click(".apply button", "Aplicar 1 mudança"); await seen("[role=status]", "Mudanças aplicadas");
      const after = (await api("vit/vit.gael")).data.drives.find((d) => d.id === before.id); assert(Math.abs(after.value - before.value) > 0.3, `${before.value} → ${after.value}`); return `${before.name} de Gael: ${before.value} → ${after.value}`;
    });

    await check("laboratório: trocar para Lite e voltar preserva quem as pessoas são", async () => {
      await go("lab"); const a = (await api("vit/vit.eva")).data; await click("[aria-label='Modo atual'] button", "Lite"); await p.until(`document.body.innerText.includes("a cidade usa regras mais simples")`, "o modo Lite"); await settled();
      assert((await state()).mode === "lite", "A simulação não mudou de modo"); await click(".time button", "+1 hora"); await settled(); await click("[aria-label='Modo atual'] button", "Deep"); await p.until(`document.body.innerText.includes("todos os efeitos abaixo estão ligados")`, "o modo Deep"); await settled();
      const b = (await api("vit/vit.eva")).data; assert(JSON.stringify(a.traits) === JSON.stringify(b.traits), "Os traços mudaram"); assert((await state()).mode === "deep", "Não voltou ao Deep");
    });

    await check("laboratório: Lite × Deep a partir deste minuto", async () => {
      await go("lab/comparar"); await click(".recipe button", "Deste minuto"); await p.run(`document.querySelector(".recipe input[type=range]").focus()`); await p.key("Home"); await p.key("ArrowRight");
      await click(".recipe button", "Comparar"); await seen("h2", "Depois de 2 dias", 60000); await shot("6-comparar", small); const rows = await p.run(`return [...document.querySelectorAll(".versus tbody tr")].length`); assert(rows > 6, `${rows} medidas`); const odd = (await text("main")).match(OVER); assert(!odd, `Porcentagem impossível: ${odd}`); return `${rows} medidas lado a lado`;
    });

    await check("laboratório: um experimento roda de verdade daqui", async () => {
      await go("lab/experimentos"); await p.click(`document.querySelector("#EXP-06 > .button")`, "Rodar a versão rápida do EXP-06"); await p.until(`/Versão rápida, feita agora/.test(document.querySelector("#EXP-06").innerText)`, "o resultado do EXP-06", 60000);
      await p.run(`document.querySelector("#EXP-06").scrollIntoView()`); await shot("7-experimento"); return (await text("#EXP-06 .answer")).slice(0, 140);
    });

    await check("laboratório: outra semente começa outra história", async () => {
      await go("lab"); await type(".recipe input", "41"); await click(".recipe button", "Recomeçar do dia 1"); await click(".sure button", "Sim"); await p.until(`document.querySelector(".masthead p").innerText.includes("dia 1")`, "o dia 1"); await settled();
      const s = await state(); assert(s.seed === 41 && s.clock.day === 1 && !s.focus, `semente ${s.seed}, dia ${s.clock.day}`); await click(".time button", "+1 dia"); await sleep(200); await settled();
    });

    await check(`todas as ${ROUTES.length} páginas: sem rolagem lateral, um título, textos limpos, alvos acessíveis`, async () => {
      const bad = [], tight = new Set();
      for (const r of ROUTES) {
        await go(r);
        const x = await p.run(`
          const all = [...document.querySelectorAll("a, button, summary, input, select, [role=button]")].filter((e) => e.checkVisibility() && !e.closest(".skip") && e.type !== "file");
          const label = (e) => (e.getAttribute("aria-label") || e.innerText || e.textContent || e.title || [...(e.labels ?? [])].map((l) => l.innerText).join(" ") || "").trim();
          const inline = (e) => e.tagName === "A" && getComputedStyle(e).display === "inline";
          return { wide: document.documentElement.scrollWidth - innerWidth, h1: document.querySelectorAll("h1").length, text: document.body.innerText,
            mute: all.filter((e) => !label(e)).map((e) => e.outerHTML.slice(0, 90)), images: [...document.querySelectorAll("svg[role=img]")].filter((e) => !e.getAttribute("aria-label")).length,
            alarm: document.querySelector('.problem[role=alert]')?.innerText ?? "",
            tiny: all.filter((e) => !inline(e) && !e.matches(".skip, input[type=range], input[type=checkbox]")).map((e) => [e, e.getBoundingClientRect()]).filter(([, b]) => b.width < 24 || b.height < 24).map(([e, b]) => label(e).slice(0, 30) + " " + Math.round(b.width) + "×" + Math.round(b.height)),
            low: all.filter((e) => e.matches(".nav a, .time button, .tabs a, .segmented button, .button, .primary, .icon, .orders button")).map((e) => [e, e.getBoundingClientRect()]).filter(([, b]) => b.height < 43.5).map(([e, b]) => label(e).slice(0, 30) + " " + Math.round(b.height)) };`);
        const leak = x.text.match(LEAK) ?? (r === "lab/experimentos" ? null : x.text.match(OVER)), at = r || "rua";
        if (x.wide > 0) bad.push(`${at}: ${x.wide} px a mais de largura`); if (x.h1 !== 1) bad.push(`${at}: ${x.h1} títulos principais`); if (leak) bad.push(`${at}: vazou "${x.text.slice(Math.max(0, leak.index - 30), leak.index + 40).replace(/\s+/g, " ")}"`);
        if (x.alarm) bad.push(`${at}: aviso de erro "${x.alarm.slice(0, 80)}"`); if (x.mute.length) bad.push(`${at}: controle sem nome ${x.mute[0]}`); if (x.images) bad.push(`${at}: desenho sem descrição`); if (x.tiny.length) bad.push(`${at}: alvo pequeno ${x.tiny[0]}`);
        if (small) x.low.forEach((l) => tight.add(l));
      }
      assert(!bad.length, bad.slice(0, 6).join(" | ")); assert(!tight.size, "Alvos principais com menos de 44 px: " + [...tight].slice(0, 8).join(", "));
    });

    if (view.name === "390") await check("os 30 perfis: história, seis necessidades, temperamento, lembranças e vínculos", async () => {
      const s = await state(), missing = [];
      for (const { id, name } of s.vits) {
        const short = id.slice(4), real = (await api(`vit/${id}`)).data;
        await go(`vit/${short}`); if ((await text("main h1")) !== name || (await p.run(`return document.querySelectorAll(".needs .need").length`)) !== 6) missing.push(`${name}: hoje`);
        await go(`vit/${short}/quem`); const who = await text("main"); for (const t of [real.bio, real.contradiction, real.aspiration, real.hook]) if (!t || !who.includes(t.slice(0, 40))) missing.push(`${name}: história`);
        if ((real.age >= 18) !== /Regime/.test(who)) missing.push(`${name}: política e idade`);
        await go(`vit/${short}/lembrancas`); if ((await p.run(`return document.querySelectorAll(".memories li").length`)) < 3) missing.push(`${name}: lembranças`);
        await go(`vit/${short}/lacos`); if (!(await p.run(`return document.querySelectorAll(".bonds li").length`))) missing.push(`${name}: vínculos`);
      }
      assert(!missing.length, missing.slice(0, 6).join(" | ")); return `${s.vits.length} pessoas, 4 páginas cada`;
    });

    if (SHOTS) for (const [r, name, full] of [["", "8-rua"], ["vit/ines", "9-perfil"], ["vit/ines/quem", "10-quem"], ["casa/monteiro", "11-casa"], ["estacao", "12-estacao"], ["lab", "13-lab"]]) { await go(r); await shot(name, full); }
    await check("nenhum erro no console do navegador", async () => { assert(!p.problems.length, p.problems.slice(0, 4).join(" | ")); });
  } finally {
    await browser.close().catch(() => {}); server.stop();
  }
}

const started = performance.now(), results = [], only = arg("only"), views = VIEWS.filter((v) => !only || v.name === only);
let crashed = false, version = "";
const ends = await Promise.allSettled(views.map((v) => visit(v, results)));
ends.forEach((e, i) => { if (e.status === "rejected") { crashed = true; results.push({ view: views[i].name, name: "percurso interrompido", ok: false, detail: String(e.reason?.message ?? e.reason).slice(0, 400), ms: 0 }); } });
const failed = results.filter((r) => !r.ok), seconds = (performance.now() - started) / 1000;
for (const v of views) {
  console.log(`\n${v.name} (${v.width} × ${v.height})`);
  for (const r of results.filter((x) => x.view === v.name)) console.log(`  ${r.ok ? "ok    " : "FALHOU"} ${r.name}${r.detail ? `\n           ${r.detail}` : ""}`);
}
console.log(`\n${results.length - failed.length} de ${results.length} verificações passaram em ${seconds.toFixed(0)} s.`);
if (arg("out")) writeFileSync(resolve(arg("out")), JSON.stringify({ date: new Date().toISOString().slice(0, 10), browser: version, node: process.version, python: spawnSync(PYTHON, ["--version"], { env: ENV }).stdout?.toString().trim(), seconds: Math.round(seconds), passed: results.length - failed.length, total: results.length, views, results }, null, 1) + "\n");
process.exit(failed.length || crashed ? 1 : 0);
