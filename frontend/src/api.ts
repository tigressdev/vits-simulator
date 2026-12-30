// Everything on screen comes from the Python simulation. This file only describes and fetches it.

export interface When { t: number; day: number; time: string; weekday: string }
export interface Clock extends When { minute: number; light: number }
export interface Look { face: string; skin: string; hair: string; style: string; cloth: string; beard?: string; glasses?: boolean; extra?: string }
export interface Face { mouth: number; brow: number; eyes: number }
export interface Doing { key: string; text: string; since?: number; until: number | null; with: string[]; phase: string; to: string; group?: string; ordered?: boolean }
export interface Person {
  id: string; name: string; house: string; home: string; age: number; role: string; look: Look; gender: string;
  place: string; doing: Doing; asleep: boolean; face: Face; mood: string;
}
export interface Colors { main: string; soft: string; ink: string; accent: string }
export interface HouseLine {
  id: string; name: string; title: string; colors: Colors; crest: string; cash: number; debt: number; state: string; crisis: boolean;
  home: string[]; residents: string[]; members: string[]; conflict: string; days_of_cash: number;
}
export interface Entry {
  id: number; when: When; kind: string; section: string; text: string; vits: string[]; place: string; place_name: string; weight: number; scope: string; tags: string[]; detail: unknown;
}
export interface Thread { kind: string; title: string; text: string; when: When | null; place: string; vits: string[]; house?: string; rank: number }
export interface Reason { k?: string; label: string; v: number }
export interface PendingOption { id: string; label: string; cost: string; score: number | null; blocked: string; why: Reason[] }
export interface Pending { kind: "maior" | "cena" | "voto"; vit: string; when: When; title: string; text: string; options: PendingOption[]; cast?: string[]; seed?: string }
export type Autonomy = "directed" | "hybrid" | "autonomous";
export interface State {
  rev: number; warnings: string[]; clock: Clock; seed: number; mode: "lite" | "deep"; scenario: string; autonomy: Autonomy; focus: string; strategy: string;
  pending: Pending | null; alerts: { t: number; vit: string; text: string; kind: string; when: When }[];
  vits: Person[]; houses: HouseLine[]; headline: Entry | null; threads: Thread[];
  city: { crack: number; repair: number; closed: boolean; regime: string; vote: string; vote_day: number; result: string; vitcoin: number };
  events: number; commands: number; advanced?: number; news?: Entry[];
}
export interface Place { id: string; name: string; short: string; loc: string; kind: string; x: number; y: number; open: [number, number] | null; noise: number | null }
export interface Catalogue {
  version: string; content: string; places: Place[]; names: Record<string, string>; options: Record<string, string>;
  actions: { id: string; label: string; group: string; social: boolean; major: boolean }[]; autonomy: string[]; modes: string[]; crown: string;
}

export interface Need { id: string; name: string; value: number; trend: number; left: number | null; word: string }
export interface Level { id: string; name: string; value: number }
export interface Money { when: When; from: string; to: string; amount: number; internal: boolean; category: string; memo: string }
export interface Debt { id: number; debtor: string; creditor: string; owes: boolean; amount: number; original: number; reason: string; due: When; late: boolean }
export interface PoliticsView {
  axes: { id: string; name: string; value: number; poles: [string, string] }[]; openness: number; engagement: number; leaning: string; margin: number; voted: string; turnout: Reason[];
  options: { id: string; name: string; u: number; parts: Reason[]; money: Reason[]; facts: { title: string; v: number }[] }[];
}
export interface VitView extends Person {
  voice: string; bio: string; public: string; contradiction: string; hook: string; humor: string; aspiration: string; education: string; v01: unknown;
  needs: Need[]; feelings: (Level & { rest: number })[]; agenda: { label: string; place: string; start: When; end: When; kind: string; pull: number; declined: boolean }[]; queue: string[];
  traits: (Level & { start: number })[]; facets: Level[]; drives: (Level & { start: number; satiation: number; push: number })[];
  image: { id: string; name: string; believes: number; acts: number; seems: number | null }[]; observers: number;
  body: Level[]; allergies: string[]; diet: string;
  faith: { community: string; name: string; conviction: number; practice: number; authority: number; tolerance: number };
  politics: PoliticsView | null; fears: { text: string; weight: number }[]; wants: { text: string; weight: number; source: string }[];
  milestones: { text: string; done: boolean | number | null }[]; project: { name: string; progress: number; sessions: number };
  family: { parents: string[]; children: string[]; siblings: string[]; partner: string; note: string };
  purse: {
    wallet: number; vitcoin: number; vitcoin_value: number; pension: number; share: number; debts: Debt[]; flows: Record<string, number>; moves: Money[]; phone: boolean;
    job: { title: string; employer: string; place: string; days: number[]; start: number; end: number; wage: number; active: boolean; stall: boolean } | null;
  };
  stats: {
    needs: number[]; low: number[]; days: number; decisions: number; entropy: number; best: number; sleep_h: number | null; woken: number; accidents: number; actions: Record<string, number>; lessons: [number, string][]; projects: [number, string][];
    nights: { day: number; hours: number; energy: number; quality: number }[]; minutes: Record<string, number>; met: number; asked: number; accepted: number; earned: number;
  };
  choice: { strategy: string; temperature: number; exploration: number; band: number };
  controlled: boolean; followed: boolean; behind: { secret: string };
}
export interface Bond { id: string; kin: string; to: Record<string, number>; back: Record<string, number>; words: string[]; back_words: string[]; agreement: string; last: When | null; times: number; note: string; strength: number }
export interface MemoryView { id: string | number; t: number; when: When | null; ago_days: number; text: string; about: string[]; witnesses: string[]; valence: number; importance: number; confidence: number; salience: number; recalled: number; tags: string[]; source: string; event: number | null }
export interface Secret { id: string; title: string; text: string; how: string; from: string; confidence: number; when: When; public: boolean; secrecy: number; told: string[] }
export interface Impulse {
  id: string; name: string; shape: number; scale_h: number; age_h: number; intensity_per_h: number; accumulated: number; threshold: number; p_next: number; horizon_h: number; p_cumulative: number;
  multiplier: number; paused: boolean; fired: number; terms: Reason[]; urge: number;
}
export interface Decision {
  t: number; when: When; kind: "decisao" | "cena" | "resposta"; who?: string; yes?: boolean; target?: string; place?: string; act?: string; label?: string; by?: string; score?: number; p?: number; n?: number; critical?: number | null; needs?: number[]; why?: Reason[];
  others?: { act: string; target: string; label: string; score: number; p: number; why: Reason[] }[]; blocked?: [string, string][];
  title?: string; text?: string; pick?: string; options?: { id?: string; label: string; score: number | null; p?: number; why?: Reason[]; blocked?: string; cost?: string }[];
}
export interface MenuView { options: { act: string; target: string; place: string; label: string; group: string; score: number; p: number; why: Reason[] }[]; blocked: [string, string][]; busy?: string }
export interface Thing { id: number; type: string; name: string; icon: string; quality: number; price: number; broken: boolean; users: string[]; note: string; wear: number | null; used_by: string[]; repair: number | null }
export interface HouseView extends HouseLine {
  quote: string; quote_by: string; biography: string; public_history: string; everyday: string; wealth_origin: string; assets_note: string; behind: { secret: string };
  net: Record<string, number>; expected_cost: number; fee: number; pantry: number; pantry_goal: number; portions: number; dish: string; tidy: number; noise: number;
  things: Thing[]; no_bed: string[]; debts: Debt[]; flows: Record<string, number>; moves: Money[];
  history: { day: number; cash: number; pantry: number; debt: number; purses: number }[]; tree: { id: string; generation: number; parents: string[] }[];
}
export interface Ballots { cooperativa: number; concessao: number; adiamento: number }
export interface StationView {
  state: string; round: number; vote_day: number; vote_hours: [number, number]; result: string; votes: Partial<Ballots>; turnout: number; eligible: number; regime: string; fee: number; stall_rent: number;
  options: { id: keyof Ballots; name: string; text: string }[]; polls: ({ day: number } & Ballots)[]; leaning: { id: string; option: keyof Ballots; margin: number; voted: string; engagement: number }[];
  assemblies: { when: When; present: number; speakers: string[]; split: Ballots; revealed: string[] }[];
  history: { t: number; round: number; when: When; result: string; votes: Ballots; turnout: number }[];
  crack: number; crack_start: number; closing: number; growth: number; repair: number; closed: boolean; hours: number; fund: number; station_cash: number; repair_cost: number; spent: number;
  facts: { id: string; title: string; text: string; when: When }[];
  communities: { id: string; name: string; creed: string; rite: { label: string; weekday: number; start: number; end: number }; place: string; secular: boolean; cash: number; members: string[] }[];
  institutions: { id: string; name: string; kind: string; cash: number; start: number; decides: string[] }[];
  market: { price: number; history: number[]; food: number };
}
export interface SeedView {
  id: string; title: string; logline: string; status: string; houses: string[]; place: string; state: string; runs: number; misses: number; ready?: boolean;
  log: { when: When; vit: string; by: string; label: string; outcome: string }[]; stages: { id: string; actor: string; prompt: string; choices: { id: string; label: string; cost: string }[] }[];
}
export interface Param { id: string; name: string; group: string; value: number; default: number; range: [number, number]; unit: string; meaning: string; evidence: string }
export interface Dist { id: string; meaning: string; family: string; params: Record<string, unknown>; units: string; bounds: unknown; correlations: string; update: string; evidence: string; effect: string; quantiles: number[] | null }
export interface LabView {
  features: { id: string; text: string; on: boolean; forced: boolean }[]; strategy: string; seed: number; mode: string; scenario: string; params: Param[]; distributions: Dist[];
  commands: { when: When; op: string; args: Record<string, unknown> }[]; content: string; events: number; ledger: { entries: number; external: Record<string, number>; problems: string[] }; days: Record<string, unknown>[];
}
export interface Chart { title: string; svg: string; head: string[]; rows: string[][]; note?: string }
export interface Experiment {
  id: string; title: string; question: string; method: string; unit: string; full: number; quick: number; live_limit: number;
  result: { n: number; unit: string; runs: number; seconds: number; answer: string; findings: string[]; integrity: number; charts: Chart[] } | null;
}
export interface Job<T> { id: number; kind: string; title: string; status: "rodando" | "pronto" | "erro" | "cancelado"; done: number; total: number; seconds: number; result: T | null; error: string }
export interface Comparison {
  days: number; seeds: number; from_now: boolean; seed: number; rows: { id: string; label: string; unit: string; note: string; digits: number; lite: number; deep: number; lite_range: [number, number]; deep_range: [number, number] }[];
  people: { id: string; distance: number }[]; results: { lite: string[]; deep: string[] }; wealth: { lite: Record<string, number>; deep: Record<string, number> }; events: { lite: Entry[]; deep: Entry[] }; problems: string[];
  vit?: { id: string; lite: Record<string, number>; deep: Record<string, number>; needs: { lite: number[]; deep: number[] } };
}
export interface LivesForm {
  lines: { id: string; title: string; people: string[]; pairs: [string, string][] }[]; limit: number; facts: { id: string; title: string }[];
  branches: { id: string; line: string; title: string; question: string; changes: string; kind: string; excludes: string[]; requires: string[] }[];
  people: { id: string; name: string; age: number; house: string; traits: Record<string, number>; drives: Record<string, number> }[];
}
export interface Lives {
  question: { line: string; seed: number; days: number }; titles: [string, string]; first_here: { day: number; a: { text: string } | null; b: { text: string } | null } | null;
  pairs: { pair: [string, string]; ends: [string, string]; rows: { who: string; to: string; what: string; a: number; b: number }[] }[];
  worlds: { events: { id: number; day: number; text: string }[]; open: string[]; problems: string[] }[];
}
export interface Save { file: string; name: string; label: string; seed: number; mode: string; scenario: string; engine: string; bytes: number; saved: number; auto: boolean }

/** The page moved on before the answer came. It is not a failure, so it keeps its own name. */
const gaveUp = (e: unknown) => e instanceof DOMException && e.name === "AbortError";

async function answer<T>(r: Response): Promise<T> {
  let data: unknown = null;
  try { data = await r.json(); } catch (e) { if (gaveUp(e)) throw e; /* otherwise not JSON: handled below */ }
  if (!r.ok || data === null) throw new Error((data as { error?: string } | null)?.error ?? "A simulação respondeu algo inesperado.");
  return data as T;
}

async function reach(path: string, init?: RequestInit): Promise<Response> {
  try { return await fetch("/api/" + path, init); }
  catch (e) { throw gaveUp(e) ? e : new Error("A simulação não respondeu. Confira se o programa em Python continua aberto."); }
}

export async function get<T>(path: string, signal?: AbortSignal): Promise<T> {
  return answer<T>(await reach(path, { signal }));
}

export async function post<T>(path: string, body: unknown = {}): Promise<T> {
  return answer<T>(await reach(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: typeof body === "string" ? body : JSON.stringify(body) }));
}
