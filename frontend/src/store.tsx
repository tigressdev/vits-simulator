// One copy of the simulated state on screen, plus the clock that asks Python to move on.
// Nothing here computes behaviour: pressing 4x only asks for longer steps of the same simulation.
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { get, post, type Catalogue, type Entry, type HouseLine, type Job, type Person, type Place, type State } from "./api";

export type Speed = 0 | 1 | 2 | 4;
/** Simulated minutes per real second at 1x. */
const PACE = 2;

interface Store {
  state: State; cat: Catalogue;
  people: Map<string, Person>; houses: Map<string, HouseLine>; places: Map<string, Place>;
  speed: Speed; setSpeed: (s: Speed) => void; busy: boolean; news: Entry[];
  error: string; fail: (e: unknown) => void; dismiss: () => void;
  /** POST something that answers with the whole state. Null when it was refused (the reason is on screen). */
  send: (path: string, body?: unknown) => Promise<State | null>;
  command: (op: string, args?: Record<string, unknown>) => Promise<State | null>;
}

const Context = createContext<Store | null>(null);
export function useStore(): Store {
  const s = useContext(Context);
  if (!s) throw new Error("useStore precisa do Provider");
  return s;
}

export function Provider({ children, loading }: { children: ReactNode; loading: (error: string, retry: () => void) => ReactNode }) {
  const [state, setState] = useState<State | null>(null);
  const [cat, setCat] = useState<Catalogue | null>(null);
  const [speed, setSpeed] = useState<Speed>(0);
  const [waiting, setWaiting] = useState(0);
  const [news, setNews] = useState<Entry[]>([]);
  const [error, setError] = useState("");
  const world = useRef("");

  const fail = useCallback((e: unknown) => {
    if (e instanceof DOMException && e.name === "AbortError") return;
    setError(e instanceof Error ? e.message : String(e));
  }, []);

  const adopt = useCallback((s: State) => {
    setState((old) => (old && old.rev > s.rev ? old : s)); // answers may arrive out of order
    if (s.news?.length) setNews((old) => [...s.news!.slice().reverse(), ...old].slice(0, 12));
    const recipe = `${s.scenario}|${s.seed}`;
    if (world.current !== recipe) { // another city: places and labels may differ
      world.current = recipe;
      get<Catalogue>("catalogue").then(setCat, fail);
      setNews([]);
    }
  }, [fail]);

  const boot = useCallback(() => { setError(""); get<State>("state").then(adopt, fail); }, [adopt, fail]);
  useEffect(boot, [boot]);

  const send = useCallback(async (path: string, body: unknown = {}) => {
    setWaiting((n) => n + 1);
    try {
      const s = await post<State>(path, body);
      adopt(s);
      return s;
    } catch (e) {
      setSpeed(0);
      fail(e);
      return null;
    } finally {
      setWaiting((n) => n - 1);
    }
  }, [adopt, fail]);
  const command = useCallback((op: string, args: Record<string, unknown> = {}) => send("command", { op, args }), [send]);

  const stopped = !state || Boolean(state.pending);
  useEffect(() => {
    if (!speed || stopped) return;
    let alive = true, timer = 0;
    const tick = async () => {
      const from = performance.now();
      if (!document.hidden) await send("advance", { minutes: PACE * speed });
      if (alive) timer = window.setTimeout(tick, Math.max(100, 1000 - (performance.now() - from)));
    };
    timer = window.setTimeout(tick, 250);
    return () => { alive = false; window.clearTimeout(timer); };
  }, [speed, stopped, send]);

  const value = useMemo<Store | null>(() => state && cat && {
    state, cat, people: new Map(state.vits.map((v) => [v.id, v])), houses: new Map(state.houses.map((h) => [h.id, h])), places: new Map(cat.places.map((p) => [p.id, p])),
    speed, setSpeed, busy: waiting > 0, news, error, fail, dismiss: () => setError(""), send, command,
  }, [state, cat, speed, waiting, news, error, fail, send, command]);

  return value ? <Context.Provider value={value}>{children}</Context.Provider> : <>{loading(error, boot)}</>;
}

/** A read-only view of the world, asked again whenever the world changes. Keeps the last answer while the next one comes. */
export function useView<T>(path: string): T | null {
  const { state, fail } = useStore();
  const [got, setGot] = useState<{ path: string; data: T } | null>(null);
  useEffect(() => {
    if (!path) return;
    const stop = new AbortController();
    get<{ data: T }>(path, stop.signal).then((r) => setGot({ path, data: r.data }), fail);
    return () => stop.abort();
  }, [path, state.rev, fail]);
  return got && got.path === path ? got.data : null;
}

/** Follow a background job until it ends. */
export function useJob<T>() {
  const { fail } = useStore();
  const [job, setJob] = useState<Job<T> | null>(null);
  const running = job?.status === "rodando";
  useEffect(() => {
    if (!running || !job) return;
    const id = window.setTimeout(() => get<Job<T>>(`jobs/${job.id}`).then(setJob, (e) => { fail(e); setJob({ ...job, status: "erro", error: "Perdi o contato com o cálculo." }); }), 500);
    return () => window.clearTimeout(id);
  }, [job, running, fail]);
  const start = useCallback((path: string, body: unknown) => post<Job<T>>(path, body).then(setJob, fail), [fail]);
  const cancel = useCallback(() => { if (job) post<Job<T>>("cancel", { id: job.id }).then(setJob, fail); }, [job, fail]);
  return { job, running, start, cancel };
}

/** Address after the #, as segments. "#/vit/ines/lacos" becomes ["vit", "ines", "lacos"]. */
export function useRoute(): string[] {
  const read = () => window.location.hash.replace(/^#\/?/, "").split("/").filter(Boolean).map(decodeURIComponent);
  const [route, setRoute] = useState(read);
  useEffect(() => {
    const on = () => setRoute(read());
    window.addEventListener("hashchange", on);
    return () => window.removeEventListener("hashchange", on);
  }, []);
  return route;
}

export function useMedia(query: string): boolean {
  const [yes, setYes] = useState(() => window.matchMedia(query).matches);
  useEffect(() => {
    const m = window.matchMedia(query), on = () => setYes(m.matches);
    m.addEventListener("change", on);
    return () => m.removeEventListener("change", on);
  }, [query]);
  return yes;
}
