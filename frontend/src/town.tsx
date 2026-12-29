// Porto da Lua as a printed view. Every head on it stands where the simulation says the person is,
// the station clock shows simulated time and the crack grows with the simulated crack.
import { memo, type KeyboardEvent, type ReactNode } from "react";
import type { HouseLine, Person, State } from "./api";
import { Portrait, mix } from "./portrait";

const INK = "#1b2a28", PAPER = "#f6efdf";
type Window = [x: number, y: number, w: number, h: number];
interface Building { x: number; y: number; name: string; wide: number; tall: number; windows: Window[]; draw: (s: State) => ReactNode }

const ink = { stroke: INK, strokeWidth: 1.3, strokeLinejoin: "round" as const, strokeLinecap: "round" as const };
const f = (d: string, fill: string, key?: string) => <path key={key} d={d} fill={fill} {...ink} />;
const l = (d: string, w = 1.1, o = 1) => <path d={d} fill="none" {...ink} strokeWidth={w} opacity={o} />;
/** Carved shading on the right side of a wall. */
const cut = (x: number, top: number, n: number) => l(Array.from({ length: n }, (_, i) => `M${x - 1} ${top + 4 + i * 4}h-${3 + (i % 3) * 2}`).join(""), 0.8, 0.5);
const row = (xs: number[], y: number, w: number, h: number): Window[] => xs.map((x) => [x - w / 2, y, w, h]);

const HOUSE: Record<string, { main: string; soft: string; ink: string; accent: string }> = {
  valenca: { main: "#7a2836", soft: "#ead9cf", ink: "#3f141c", accent: "#b88a3e" }, varela: { main: "#0f5f66", soft: "#d3e6e3", ink: "#08363b", accent: "#e0a13a" },
  monteiro: { main: "#c0661f", soft: "#f6e2c4", ink: "#5a2c0a", accent: "#7c3f2c" }, salles: { main: "#2c4468", soft: "#dbe2ea", ink: "#16243a", accent: "#d0524a" }, prado: { main: "#2f6b46", soft: "#dcead9", ink: "#143421", accent: "#c98b4a" },
};

export const BUILDINGS: Record<string, Building> = {
  "casa.valenca": { x: 48, y: 160, name: "Valença", wide: 70, tall: 60, windows: [...row([-22, -13, 13, 22], -30, 5, 9), ...row([-22, -13, 13, 22], -14, 5, 9)], draw: () => { const c = HOUSE.valenca; return <>
    {f("M-30 0V-34H30V0Z", c.soft)}{f("M-33 -34L-27 -51H27L33 -34Z", c.main)}{f("M-9 -34V-49L0 -58L9 -49V-34Z", c.soft)}{cut(29, -32, 7)}
    {l("M-24 -45L-22 -37M-15 -45L-14 -37M15 -45L14 -37M24 -45L22 -37", 0.9, 0.5)}{l("M0 -39V-47M-2.2 -52V-47.5Q0 -45.5 2.2 -47.5V-52M0 -52V-47")}
    {f("M-5 0V-15A5 5 0 0 1 5 -15V0Z", c.ink)}{[-26, -17, 9, 17].map((x) => <path key={x} d={`M${x} -30v9M${x} -14v9`} stroke={c.main} strokeWidth="2" />)}{l("M25 -20l-3 4 3 3-2 5M-28 -7l3 3-1 4", 0.9)}</>; } },
  "casa.varela": { x: 124, y: 144, name: "Varela", wide: 56, tall: 78, windows: [...[-48, -38, -28, -18].flatMap((y) => row([-9, 0, 9], y, 6, 6)), ...row([-6, 6], -66, 8, 8)], draw: () => { const c = HOUSE.varela; return <>
    {f("M-16 0V-52H16V0Z", c.main)}{cut(15, -50, 10)}{f("M-13 -55V-69H13V-55Z", c.soft)}{f("M-22 -52V-55.5H22V-52Z", c.accent)}{f("M-16 -69H16V-72H-16Z", c.main)}
    {l("M-20 -56V-61H20V-56M-15 -56v-5M-10 -56v-5M10 -56v-5M15 -56v-5")}<g fill="#4d8a58" {...ink}><circle cx="-18" cy="-63" r="3.6" /><circle cx="19" cy="-63.5" r="4.2" /></g>{l("M8 -72V-81M5 -78H11")}{f("M-4 0V-9H4V0Z", c.ink)}</>; } },
  "casa.salles": { x: 201, y: 163, name: "Salles", wide: 58, tall: 66, windows: [...row([-12, 0, 12], -39, 6, 9), ...row([-12, 12], -17, 7, 10)], draw: () => { const c = HOUSE.salles; return <>
    {f("M-20 0V-45H20V0Z", c.soft)}{f("M-24 -45L0 -62L24 -45Z", c.main)}{cut(19, -43, 9)}{f("M9 -52V-62H15V-48Z", c.accent)}
    {l("M-25 -28Q0 -22 25 -28", 1)}{[-18, -9, 0, 9, 17].map((x, i) => <path key={x} d={`M${x - 3} ${-26.6 + (Math.abs(x) < 10 ? 1.6 : 0)}h6v${6 + (i % 2) * 2}h-6Z`} fill="#fffaf0" {...ink} strokeWidth={0.9} />)}
    {f("M-4.5 0V-13H4.5V0Z", c.accent)}{l("M-3 -52h6M-2 -54.5h4", 0.9)}</>; } },
  "casa.monteiro": { x: 276, y: 160, name: "Monteiro", wide: 74, tall: 50, windows: [[8, -18, 7, 9], [20, -18, 7, 9]], draw: () => { const c = HOUSE.monteiro; return <>
    <g fill="#fbf6ea" stroke={INK} strokeWidth="1" className="smoke"><circle cx="21" cy="-59" r="3" /><circle cx="25" cy="-65" r="4" /></g>{f("M15 -38V-55H26V-38Z", c.accent)}{f("M-32 0V-25H32V0Z", c.soft)}{f("M-37 -25L-29 -42H29L37 -25Z", c.main)}{cut(31, -23, 5)}
    {l("M-27 -38h12M-6 -36h14M-20 -31h16M4 -30h18", 0.9, 0.5)}{f("M-28 -11V-1H-4V-11Z", "#e8b36c")}{f("M-30 -11L-27 -20H-5L-2 -11Z", "#fffaf0")}<path d="M-27 -20L-30 -11H-24.4L-22.5 -20ZM-18 -20L-18.8 -11H-13.2L-13.5 -20ZM-9 -20L-7.6 -11H-2L-5 -20Z" fill={c.main} />
    <g fill="#b06a2c" {...ink} strokeWidth={0.9}><ellipse cx="-22" cy="-7" rx="3.6" ry="2" /><ellipse cx="-14" cy="-7" rx="3.6" ry="2" /></g></>; } },
  "casa.prado": { x: 350, y: 152, name: "Prado", wide: 64, tall: 58, windows: [[-18, -21, 8, 9], [9, -21, 8, 9]], draw: () => { const c = HOUSE.prado; return <>
    {f("M-24 0V-28H24V0Z", c.soft)}{f("M-29 -28L0 -53L29 -28Z", c.main)}{f("M-20 -28L0 -45.5L20 -28Z", c.soft)}<circle cx="0" cy="-34" r="4.6" fill={c.accent} {...ink} />{l("M-2.5 -34h5M0 -36.5v5", 0.9)}{cut(23, -26, 6)}
    {f("M-5 0V-14H5V0Z", c.ink)}{l("M-24 -9H-6M6 -9H24", 0.9, 0.6)}{l("M34 0V-42M34 -38L24 -43", 1.6)}<circle cx="34" cy="-42" r="3" fill="#a5422a" {...ink} /></>; } },
  "lugar.salao": { x: 38, y: 274, name: "Salão", wide: 58, tall: 56, windows: [[2, -16, 6, 9], [12, -16, 6, 9]], draw: () => <>
    {f("M-20 0V-23H22V0Z", "#ecd9a8")}{f("M-3 -23L2 -33H20L25 -23Z", "#8a5a34")}{f("M-20 0V-43H-3V0Z", "#e0c284")}{f("M-23 -43L-11.5 -56L0 -43Z", "#8a5a34")}{cut(21, -21, 5)}<path d="M-16 -27V-35A4.5 4.5 0 0 1 -7 -35V-27Z" fill={INK} /><path d="M-14.6 -28.4Q-13.4 -30 -13.4 -32.4Q-11.5 -35 -9.6 -32.4Q-9.6 -30 -8.4 -28.4Z" fill="#d9a13b" />{f("M-15 0V-12H-8V0Z", "#5a3a22")}</> },
  "lugar.varela": { x: 104, y: 262, name: "Varela S.A.", wide: 56, tall: 56, windows: [[-17, -36, 34, 5], [-17, -26, 34, 5], [-17, -16, 34, 5]], draw: () => <>
    {f("M-21 0V-42H21V0Z", "#a9cbc8")}{f("M-24 -42V-46H24V-42Z", "#0f5f66")}{cut(20, -40, 8)}{l("M-8 -46V-57M8 -46V-57", 1)}<rect x="-13" y="-58" width="26" height="9" fill="#e0a13a" {...ink} /><path d="M-9 -56L-6.4 -51.4L-3.8 -56M0 -51.4V-56M4 -56H9M4 -51.5H9" fill="none" stroke={INK} strokeWidth="1.3" />{f("M-4 0V-8H4V0Z", "#08363b")}</> },
  "lugar.grafica": { x: 166, y: 276, name: "Gráfica", wide: 58, tall: 44, windows: [[-20, -17, 9, 8], [-7, -17, 9, 8]], draw: () => <>
    {f("M-24 0V-24H24V0Z", "#cc8468")}{f("M-24 -24V-36L-8 -24V-36L8 -24V-36L24 -24Z", "#8d4a36")}{cut(23, -22, 5)}{l("M-22 -4h4M-14 -6h4M-4 -3h4", 0.9, 0.5)}{f("M9 0V-15H18V0Z", "#4c2a20")}<circle cx="13.5" cy="-24" r="7" fill={PAPER} {...ink} /><text x="13.5" y="-21" textAnchor="middle" fontSize="8.4" fontFamily="'Abril Fatface',serif" fill={INK}>Aa</text></> },
  "lugar.banco": { x: 229, y: 268, name: "Banco", wide: 54, tall: 48, windows: [[-15, -21, 5, 13], [10, -21, 5, 13]], draw: () => <>
    {f("M-20 0V-27H20V0Z", "#ddd0b2")}{f("M-23 -27V-31H23V-27Z", "#8d7f5e")}{f("M-13 -31A13 13 0 0 1 13 -31Z", "#8d7f5e")}<path d="M3.6 -35.4A4.6 4.6 0 1 1 1 -41.4A3.8 3.8 0 1 0 3.6 -35.4Z" fill={PAPER} />{cut(19, -25, 6)}<circle cx="0" cy="-10" r="7.6" fill="#b9ad8b" {...ink} />{l("M0 -15V-5M-5 -10H5")}<circle cx="0" cy="-10" r="2.2" fill="#d9a13b" {...ink} strokeWidth={0.9} /></> },
  "lugar.estacao": { x: 300, y: 270, name: "Estação da Lua", wide: 88, tall: 62, windows: [...row([-35, -26, 26, 35], -21, 6, 10), [-12, -28, 7, 14], [-3.5, -31, 7, 17], [5, -28, 7, 14]], draw: (s) => { const m = s.clock.minute, a = ((m % 720) / 720) * 360, b = ((m % 60) / 60) * 360; return <>
    {f("M-42 0V-28H42V0Z", "#e3b27f")}{f("M-45 -28L-40 -35H40L45 -28Z", "#7d3a2a")}{f("M-20 0V-37A20 20 0 0 1 20 -37V0Z", "#f0d7a6")}{cut(41, -26, 6)}<path d="M-15 0V-32A15 15 0 0 1 15 -32V0Z" fill="#8a5a3c" {...ink} />
    {f("M-5 0V-10H5V0Z", "#4c2a20")}<circle cx="0" cy="-45" r="9" fill="#fffaf0" {...ink} strokeWidth={1.8} /><g stroke={INK} strokeLinecap="round"><path d="M0 -45V-49.6" strokeWidth="1.7" transform={`rotate(${a} 0 -45)`} /><path d="M0 -45V-51.6" strokeWidth="1.1" transform={`rotate(${b} 0 -45)`} /></g>{l("M0 -57V-64", 1)}<path d="M0 -64H9L6.6 -61.6L9 -59.2H0Z" fill="#a5422a" {...ink} strokeWidth={1} /></>; } },
  "lugar.laboratorio": { x: 370, y: 262, name: "Ala norte", wide: 58, tall: 46, windows: [[-19, -20, 8, 9], [-6, -20, 8, 9]], draw: (s) => { const c = Math.min(1, s.city.crack / 24), fixed = s.city.repair >= 1, works = s.city.repair > 0 && !fixed; return <>
    {f("M-24 0V-28H26V0Z", "#d79a6c")}{f("M-27 -28L-22 -35H24L29 -28Z", "#7d3a2a")}{l("M14 -35V-43", 1.2)}<path d="M8 -47A7 7 0 0 0 20 -43Z" fill="#dfe6e2" {...ink} />
    {fixed ? l("M11 -26l5 8-4 6 5 8", 2.2, 0.3) : <path d="M11 -28l5 9-5 6 6 7-3 6" fill="none" stroke={INK} strokeWidth={1 + 2.6 * c} strokeLinejoin="round" />}
    {works && <g stroke="#e0a13a" strokeWidth="1.6" fill="none">{<path d="M4 0V-33M27 0V-33M4 -11H27M4 -22H27M4 0L27 -11M27 -11L4 -22" />}</g>}{s.city.closed && <path d="M-20 -14L0 -6M-20 -6L0 -14" stroke="#a5422a" strokeWidth="2.6" />}</>; } },
  "lugar.camara": { x: 128, y: 386, name: "Câmara", wide: 60, tall: 54, windows: [[-14, -18, 5, 13], [9, -18, 5, 13]], draw: () => <>
    {f("M-23 -3V-23H23V-3Z", "#efe4c8")}{f("M-28 -23L0 -39L28 -23Z", "#cdb98c")}{[-19, -7, 7, 19].map((x) => f(`M${x - 2} -3V-23H${x + 2}V-3Z`, "#fffaf0", `c${x}`))}{f("M-27 0V-3H27V0Z", "#b9a577")}{f("M-3.5 -3V-15H3.5V-3Z", "#5a4326")}<circle cx="0" cy="-29" r="3" fill="#d9a13b" {...ink} strokeWidth={0.9} />{l("M0 -39V-52", 1.1)}<path d="M0 -52H11V-45.5H0Z" fill="#164841" {...ink} strokeWidth={1} /></> },
  "lugar.escola": { x: 200, y: 392, name: "Escola", wide: 60, tall: 46, windows: [[-20, -17, 7, 9], [13, -17, 7, 9]], draw: () => <>
    {f("M-25 0V-22H25V0Z", "#f1cd86")}{f("M-28 -22L-23 -31H23L28 -22Z", "#a5422a")}{f("M-8 0V-31L0 -39L8 -31V0Z", "#f7e0b0")}{cut(24, -20, 5)}<circle cx="0" cy="-27" r="3.4" fill="#fffaf0" {...ink} strokeWidth={1} />{l("M0 -29v2.2h1.6", 0.8)}<path d="M-4.5 0V-10A4.5 4.5 0 0 1 4.5 -10V0Z" fill="#5a3a22" {...ink} />{l("M-22 -3h3M-15 -5h3M13 -4h4", 0.9, 0.5)}</> },
  "lugar.ambulatorio": { x: 271, y: 384, name: "Ambulatório", wide: 56, tall: 44, windows: [[-15, -15, 9, 8]], draw: () => <>
    {f("M-19 0V-24H19V0Z", "#f4ecdc")}{f("M-22 -24L-17 -32H17L22 -24Z", "#5a8060")}{cut(18, -22, 5)}{f("M-18 -16.5L-20 -20H-1L-3 -16.5Z", "#e3b27f")}<path d="M6 0V-13H14V0Z" fill="#5a8060" {...ink} /><circle cx="0" cy="-34" r="6.4" fill="#fffaf0" {...ink} /><path d="M0 -38V-30M-4 -34H4" stroke="#2f7a5b" strokeWidth="2.6" /></> },
  "lugar.feira": { x: 346, y: 388, name: "Feira", wide: 74, tall: 34, windows: [], draw: () => <>
    {[[-33, "#a5422a", 0], [-11, "#0f5f66", -3], [11, "#c98b2b", 0]].map(([x, c, y]) => <g key={x as number} transform={`translate(${x} ${y})`}>{l("M2 0V-17M20 0V-17", 1.4)}{f("M1 -2V-9H21V-2Z", "#c79a63")}{f("M-1 -16L3 -27H19L23 -16Z", "#fffaf0")}<path d="M3 -27L-1 -16H4.2L6.6 -27ZM10 -27L9.2 -16H13.6L13 -27ZM16.6 -27L18.4 -16H23L19 -27Z" fill={c as string} /><g {...ink} strokeWidth={0.8}><circle cx="6" cy="-10" r="2.2" fill="#d0524a" /><circle cx="10.6" cy="-10" r="2.2" fill="#e0a13a" /><circle cx="15.4" cy="-10" r="2.2" fill="#5a8060" /></g></g>)}</> },
  "lugar.orla": { x: 58, y: 452, name: "Orla", wide: 56, tall: 44, windows: [], draw: () => <>
    {f("M-24 6V0H24V6Z", "#b98a55")}{l("M-20 6V14M-7 6V15M7 6V15M20 6V14", 1.8)}{l("M-15 0V-20M-5 0V-20M5 0V-20M15 0V-20", 1.5)}{l("M-15 -6H15", 1)}{f("M-20 -20L0 -34L20 -20Z", "#a5422a")}{l("M0 -34V-20M-10 -20L0 -34L10 -20", 0.9, 0.6)}<circle cx="0" cy="-36" r="2" fill="#d9a13b" {...ink} strokeWidth={1} /></> },
  "lugar.cozinha": { x: 268, y: 486, name: "Cozinha", wide: 64, tall: 44, windows: [[10, -16, 7, 9], [19, -16, 7, 9]], draw: () => <>
    <g fill="#fbf6ea" stroke={INK} strokeWidth="1" className="smoke"><circle cx="-16" cy="-45" r="2.8" /><circle cx="-12" cy="-51" r="3.8" /></g>{f("M-21 -26V-41H-12V-26Z", "#7c3f2c")}{f("M-29 0V-23H29V0Z", "#eec06a")}{f("M-33 -23L-26 -33H26L33 -23Z", "#a5422a")}{cut(28, -21, 5)}{f("M-10 0V-14H0V0Z", "#5a3a22")}<path d="M-25 -13H-14V-8Q-14 -4 -19.5 -4T-25 -8Z" fill="#3a4a48" {...ink} />{l("M-26 -13H-13M-21 -15.5Q-19.5 -18 -18 -15.5")}</> },
};

/** Where to put the head of someone who is walking: next to the destination, on the street. */
const spotOf = (p: Person) => (p.place || p.doing.to || p.home);

/** Night, first violet, warm horizon, day. Dawn runs a little pinker than dusk. */
export function skyColor(light: number, minute: number): string {
  const stops: [number, string][] = [[0, "#1d3a4c"], [0.22, "#5a5b79"], [0.5, minute < 720 ? "#e6a48f" : "#e08d5c"], [0.78, "#f0c78f"], [1, "#f2dfae"]];
  const i = Math.max(1, stops.findIndex(([at]) => light <= at)), [a, from] = stops[i - 1], [b, to] = stops[i];
  return mix(from, to, (light - a) / (b - a));
}
function inks(light: number, minute: number) {
  const day = 1 - (1 - light) ** 1.9; // colours of the ground recover faster than the sky
  return { sky: skyColor(light, minute), hill: mix("#16313a", "#9db892", day), land: mix("#23443f", "#e4d3a4", day), street: mix("#2c4f49", "#f0e2bd", day), sea: mix("#173a4b", "#7fb3ad", day), label: day > 0.42 ? INK : PAPER, bright: day > 0.42 };
}

interface Props { state: State; selected?: string; onPlace: (id: string) => void; people: Map<string, Person>; houses: Map<string, HouseLine> }

export const Town = memo(function Town({ state, selected, onPlace, houses }: Props) {
  const { light, minute } = state.clock, c = inks(light, minute), dark = (1 - light) ** 1.4;
  const groups = new Map<string, Person[]>();
  for (const p of state.vits) {
    const at = spotOf(p);
    groups.set(at, [...(groups.get(at) ?? []), p]);
  }
  const sun = ((minute - 300) / 840) * 440 - 20, moon = (((minute + 1440 - 1050) % 1440) / 780) * 440 - 20;
  const height = (x: number) => 78 - 56 * Math.sin((Math.PI * (x + 20)) / 440);
  const key = (id: string) => (e: KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onPlace(id); } };
  return (
    <svg viewBox="0 0 400 528" className="town" role="group" aria-label="Vista de Porto da Lua. Escolha um lugar para ver quem está lá.">
      <rect width="400" height="528" fill={c.sky} />
      {sun > -20 && sun < 420 && light > 0 && <g><circle cx={sun} cy={height(sun)} r="15" fill="#f6c65b" /><g stroke="#f6c65b" strokeWidth="2.4" strokeLinecap="round">{Array.from({ length: 12 }, (_, i) => <path key={i} d={`M${sun} ${height(sun) - 20}v-6`} transform={`rotate(${i * 30} ${sun} ${height(sun)})`} />)}</g></g>}
      {moon > -20 && moon < 420 && dark > 0.35 && <><circle cx={moon} cy={height(moon)} r="17" fill="#f7efd2" /><circle cx={moon + 5} cy={height(moon) - 3} r="3" fill="#e3d8b4" /><circle cx={moon - 5} cy={height(moon) + 5} r="2.2" fill="#e3d8b4" /></>}
      {dark > 0.6 && <g fill="#f7efd2">{[[30, 26], [88, 14], [150, 40], [226, 18], [262, 52], [318, 24], [372, 44], [190, 62], [58, 60]].map(([x, y], i) => <circle key={i} cx={x} cy={y} r={i % 3 ? 1 : 1.5} />)}</g>}
      <path d="M0 112C40 84 76 96 112 90S176 70 214 88S292 70 330 84S380 78 400 92V200H0Z" fill={c.hill} stroke={INK} strokeWidth="1.2" />
      <g stroke={INK} strokeWidth=".9" opacity=".35" strokeLinecap="round"><path d="M20 112l10-6M46 104l9-3M92 100l12-3M158 92l9-5M196 90l10 1M242 92l9-4M300 88l12-2M352 92l10 1" /></g>
      <path d="M0 132C60 120 130 116 200 126S340 116 400 124V528H0Z" fill={c.land} stroke={INK} strokeWidth="1.3" />
      <path d="M0 160C70 156 130 146 210 163S340 152 400 154V190C330 188 270 196 200 197S70 192 0 196Z" fill={c.street} />
      <path d="M0 274C60 276 110 262 170 276S290 268 400 264V306C300 310 200 312 130 306S40 310 0 308Z" fill={c.street} />
      <path d="M88 388C150 384 200 394 270 386S350 390 400 388V426C320 430 220 432 150 426S104 420 88 412Z" fill={c.street} />
      <path d="M196 488C240 484 300 488 400 484V528H196Z" fill={c.street} />
      <path d="M0 404C44 402 78 418 104 436S160 462 186 476S214 510 216 528H0Z" fill={c.sea} stroke={INK} strokeWidth="1.3" />
      <g fill="none" stroke={c.bright ? "#f6efdf" : "#6f9aa0"} strokeWidth="1.4" strokeLinecap="round" opacity=".8"><path d="M10 424q5-4 10 0t10 0M12 486q5-4 10 0t10 0M96 478q5-4 10 0t10 0M52 512q5-4 10 0t10 0M132 502q5-4 10 0t10 0M150 520q5-4 10 0t10 0" /></g>
      <g transform="translate(122 492)" className="boat"><path d="M-14 0H14L9 7H-9Z" fill="#a5422a" {...ink} /><path d="M0 -1V-22L11 -4H0Z" fill="#fffaf0" {...ink} /></g>
      <g strokeLinecap="round"><path d="M400 300H262" stroke={INK} strokeWidth="1.6" /><path d="M400 307H258" stroke={INK} strokeWidth="1.6" />{Array.from({ length: 15 }, (_, i) => <path key={i} d={`M${397 - i * 9.4} 297.5l-2 12`} stroke="#7d5a3a" strokeWidth="2.4" />)}<path d="M257 296v14M253 298v10" stroke="#a5422a" strokeWidth="3" /></g>
      <g {...ink} strokeWidth={1.1}>{[[8, 150, 9], [88, 148, 7], [162, 156, 8], [238, 152, 7], [316, 148, 8], [394, 150, 9], [72, 262, 7], [136, 268, 6], [198, 266, 6], [258, 262, 5], [98, 376, 8], [164, 382, 8], [236, 382, 7], [308, 382, 5], [394, 380, 8], [222, 478, 8], [312, 478, 9], [346, 482, 7], [384, 476, 10]].map(([x, y, r], i) => <g key={i}><path d={`M${x} ${y + 9}V${y - 2}`} strokeWidth="2" /><path d={i % 3 === 1 ? `M${x} ${y - 2.6 * r}L${x + r * 0.8} ${y + 1}H${x - r * 0.8}Z` : `M${x - r} ${y - 3}a${r} ${r} 0 1 1 ${2 * r} 0a${r} ${r * 0.6} 0 0 1 ${-2 * r} 0Z`} fill={i % 2 ? "#6f9a6b" : "#5a8060"} /></g>)}</g>
      {Object.entries(BUILDINGS).map(([id, b]) => <g key={id} transform={`translate(${b.x} ${b.y})`}>{b.draw(state)}</g>)}
      <rect width="400" height="528" fill="#0d2431" opacity={(dark * 0.52).toFixed(3)} pointerEvents="none" />
      {Object.entries(BUILDINGS).map(([id, b]) => {
        const here = groups.get(id) ?? [], inside = here.filter((p) => p.place === id), awake = inside.some((p) => !p.asleep), n = here.length;
        const lit = dark > 0.45 ? (awake ? "#ffd673" : inside.length ? "#4a6470" : "#22404a") : mix("#5d7f7e", "#dcebe4", 0.25);
        const home = houses.get(id), cols = n > 8 ? 5 : 4, shown = here.slice(0, n > 10 ? 9 : 10), rows = Math.ceil(shown.length / cols), step = 14.5;
        return (
          <g key={id} transform={`translate(${b.x} ${b.y})`} role="button" tabIndex={0} className={"place" + (selected === id ? " on" : "")} onClick={() => onPlace(id)} onKeyDown={key(id)}
            aria-label={`${home ? `Casa ${b.name}` : b.name}: ${n === 0 ? "ninguém" : n === 1 ? here[0].name : `${n} pessoas`}${home?.crisis ? ", em crise de dinheiro" : ""}`}>
            <rect x={-b.wide / 2} y={-b.tall} width={b.wide} height={b.tall + 46} fill="transparent" className="hit" />
            <g fill={lit} stroke={INK} strokeWidth="1">{b.windows.map(([x, y, w, h], i) => <rect key={i} x={x} y={y} width={w} height={h} />)}</g>
            <text y="11" textAnchor="middle" className="label" fill={c.label} stroke={c.street}>{b.name}</text>
            {home && home.debt > 0 && <g transform={`translate(${b.wide / 2 - 8} ${-b.tall + 10})`}><title>Há conta em aberto</title><path d="M-5 -6H5V6L2.5 4.2L0 6L-2.5 4.2L-5 6Z" fill="#fffaf0" stroke="#a5422a" strokeWidth="1.3" /><path d="M0 -3.6V.6M0 2.6V2.8" stroke="#a5422a" strokeWidth="1.6" strokeLinecap="round" /></g>}
            {shown.map((p, i) => {
              const r = Math.floor(i / cols), k = i % cols, inRow = r === rows - 1 ? shown.length - r * cols : cols, x = (k - (inRow - 1) / 2) * step, colors = houses.get(p.house)?.colors, focus = p.id === state.focus;
              return <g key={p.id} transform={`translate(${x} ${25.5 + r * 17.5})`} className={p.place ? undefined : "walks"} opacity={p.asleep ? 0.82 : 1}>
                <title>{`${p.name}, ${p.doing.text}`}</title>
                <circle r="9.6" fill={focus ? "#ffd673" : colors?.soft ?? PAPER} stroke={focus ? "#a5422a" : INK} strokeWidth={focus ? 2.2 : 1.2} />
                <g transform="translate(-10.6 -11.6)"><Portrait look={p.look} age={p.age} colors={colors} face={p.face} size={21.2} bare /></g>
                {p.asleep && <text x="6" y="-7" className="zz" fill={PAPER} stroke={INK}>z</text>}
              </g>;
            })}
            {n > shown.length && <g transform={`translate(${((shown.length - 1) % cols + 1 - (cols - 1) / 2) * step} ${25.5 + (rows - 1) * 17.5})`}><circle r="9.2" fill={INK} /><text y="3.4" textAnchor="middle" className="more" fill={PAPER}>+{n - shown.length}</text></g>}
          </g>
        );
      })}
    </svg>
  );
});

/** House crests, cut like small stamps. */
export function Crest({ name, colors, size = 40 }: { name: string; colors: { main: string; soft: string; accent: string }; size?: number }) {
  const s = { fill: "none", stroke: colors.soft, strokeWidth: 2.4, strokeLinecap: "round" as const, strokeLinejoin: "round" as const };
  const art: Record<string, ReactNode> = {
    garfo: <path {...s} d="M14 9V17Q14 21 20 21T26 17V9M20 9V32M17 32H23" />, varanda: <path {...s} d="M8 30H32M10 30V20H30V30M15 30V20M20 30V20M25 30V20M13 20Q13 10 20 10T27 20" />,
    pao: <path {...s} d="M9 24Q9 14 20 14T31 24Q31 29 27 29H13Q9 29 9 24ZM15 16L18 21M20 14.6L23 20M25 15.6L27.6 20" />, tipo: <path {...s} d="M12 31H28M20 31V12M11 12H29V16M11 12V16" />,
    bilhete: <path {...s} d="M8 14H32V18A2.4 2.4 0 0 0 32 23V27H8V23A2.4 2.4 0 0 0 8 18ZM24 14V27M12 18.5H20M12 22.5H18" />,
  };
  return <svg viewBox="0 0 40 40" width={size} height={size} aria-hidden="true" style={{ flex: "none" }}><rect width="40" height="40" rx="3" fill={colors.main} /><rect x="3" y="3" width="34" height="34" rx="1.5" fill="none" stroke={colors.accent} strokeWidth="1.2" />{art[name]}</svg>;
}
