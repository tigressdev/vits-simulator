// Procedural portraits, drawn like a two-ink linocut. The features come from the character file
// (data/characters) and the expression from the simulated state: no image is stored anywhere.
import { memo, useId, type ReactNode } from "react";
import type { Face, Look } from "./api";

const INK = "#1b1d1a";

/** Mix a hex colour with another one. */
export function mix(a: string, b: string, k: number): string {
  const x = parseInt(a.slice(1), 16), y = parseInt(b.slice(1), 16);
  const ch = (s: number) => Math.round(((x >> s) & 255) * (1 - k) + ((y >> s) & 255) * k);
  return "#" + ((1 << 24) | (ch(16) << 16) | (ch(8) << 8) | ch(0)).toString(16).slice(1);
}

const SHAPES: Record<string, { d: string; sx: number; sy: number }> = {
  oval: { d: "M32 44C32 31 39 25 50 25S68 31 68 44C68 56 60 67 50 67S32 56 32 44Z", sx: 1, sy: 1 },
  redondo: { d: "M30.5 45C30.5 32 38 25 50 25S69.5 32 69.5 45C69.5 57 61 65.5 50 65.5S30.5 57 30.5 45Z", sx: 1.08, sy: 1 },
  longo: { d: "M33 43C33 30 40 24 50 24S67 30 67 43C67 58 60 70 50 70S33 58 33 43Z", sx: 0.95, sy: 1.04 },
  quadrado: { d: "M31.5 42C31.5 30 39 25 50 25S68.5 30 68.5 42V54C68.5 58 60 67 55 67H45C40 67 31.5 58 31.5 54Z", sx: 1.03, sy: 1 },
};

const blob = (points: [number, number, number][]) => points.map(([x, y, r], i) => <circle key={i} cx={x} cy={y} r={r} />);
/** Circles along the outline of the head, from the left ear over the top to the right ear. */
function curls(from: number, to: number, n: number, rx: number, ry: number, r: number, cy = 44): [number, number, number][] {
  return Array.from({ length: n }, (_, i) => {
    const a = ((from + ((to - from) * i) / (n - 1)) * Math.PI) / 180;
    return [50 + rx * Math.cos(a), cy + ry * Math.sin(a), r] as [number, number, number];
  });
}
const rope = (d: string, w: number, hair: string) => (
  <>
    <path d={d} fill="none" stroke={INK} strokeWidth={w + 2.4} strokeLinecap="round" />
    <path d={d} fill="none" stroke={hair} strokeWidth={w} strokeLinecap="round" />
    <path d={d} fill="none" stroke={INK} strokeWidth={w * 0.75} strokeDasharray="1.2 4.2" opacity=".55" />
  </>
);
const SLEEK = "M31 47C28 30 36 21.5 50 21.5S72 30 69 47C68 38 64 33 57 30.5C47 35 36 35.5 31 47Z";
const BOB = "M28.5 40C27 25 36 19 50 19S73 25 71.5 40L74 63C68 68.5 62 67 60 60H40C38 67 32 68.5 26 63Z";

type Hair = { back?: ReactNode; front?: ReactNode };
function hairOf(style: string, hair: string, accent: string): Hair {
  const s = { fill: hair, stroke: INK, strokeWidth: 1.8, strokeLinejoin: "round" as const };
  const lines = { fill: "none", stroke: INK, strokeWidth: 1.1, opacity: 0.5, strokeLinecap: "round" as const };
  switch (style) {
    case "lenco": return {
      front: <>
        <path {...s} d="M30 50C28 46 30 42 33 40L35 47ZM70 50C72 46 70 42 67 40L65 47Z" />
        <path {...s} fill={accent} d="M29.5 43C27 28 36 19.5 50 19.5S73 28 70.5 43C64 34.5 58 32.5 50 32.5S36 34.5 29.5 43Z" />
        <path {...s} fill={accent} d="M69 40C75 38 80 41 82 47C77 47 73 46 69 43C73 48 74 53 72 58C68 54 66 48 66.5 42Z" />
        <path {...lines} d="M38 28C44 25 56 25 63 28M34 35C42 29.5 58 29.5 66 35" />
      </>,
    };
    case "coque_alto": return { back: <circle {...s} cx="50" cy="15.5" r="9.5" />, front: <><path {...s} d="M31 46C28 30 37 22 50 22S72 30 69 46C67.5 37 64 33.5 57 32C47 34.5 42 34.5 37 33.5C33.5 36.5 32 40 31 46Z" /><path {...lines} d="M44 14C48 11 53 11 57 14M42 27C47 24.5 53 24.5 58 27" /></> };
    case "crespo_curto": return { front: <g {...s} strokeWidth={0}><g stroke={INK} strokeWidth="3.4">{blob(curls(186, 354, 11, 17.5, 20, 5))}</g>{blob(curls(186, 354, 11, 17.5, 20, 5))}<path d="M32 43C32 30 40 24 50 24S68 30 68 43C62 34 58 33 50 33S38 34 32 43Z" /></g> };
    case "trancas_presas": return {
      back: <>{rope("M60 26C78 26 82 44 78 66", 5, hair)}{rope("M58 24C72 24 74 46 71 70", 5, hair)}</>,
      front: <><path {...s} d="M31 46C28 30 37 21.5 50 21.5S72 30 69 46C65 35.5 59 32 50 32S35 35.5 31 46Z" /><path {...lines} strokeWidth="1.3" d="M36 37C38 30 43 25 50 22.5M42 33.5C44 28.5 48 25 54 23M50 32C51 28 55 25 60 25M58 33.5C59 30 62 28 65 29" /></>,
    };
    case "coque": return { back: <circle {...s} cx="64" cy="20" r="8.5" />, front: <><path {...s} d={SLEEK} /><path {...lines} d="M36 34C42 28 50 26 58 26M60 17.5C63 15 67 15.5 69 18" /></> };
    case "careca": return { front: <><path {...s} d="M32 52C28 48 28 41 32.5 37.5L35 47ZM68 52C72 48 72 41 67.5 37.5L65 47Z" /><path d="M42 29C46 26.5 51 26.5 55 28" fill="none" stroke="#fff" strokeWidth="1.8" strokeLinecap="round" opacity=".6" /></> };
    case "ondulado_longo": return {
      back: <path {...s} d="M28 42C22 24 36 17 50 17S78 24 72 42C80 50 71 57 76 65C82 74 74 82 70 85H30C26 82 18 74 24 65C29 57 20 50 28 42Z" />,
      front: <><path {...s} d="M30 50C26 32 36 21 50 21S74 32 70 50C69 40 62 37 60 31C55 34 51 31 49.5 27C47 33 40 34 37 38C33 41 32 45 30 50Z" /><path {...lines} d="M26 66C30 60 27 55 28 50M73 66C70 60 73 55 72 50" /></>,
    };
    case "topete": return { front: <><path {...s} d="M31.5 46C29 39 29.5 33 33 29C30 18 41 11 54 12C67 12.5 73 20 69 30C70.5 35 70 40 68.5 46C67.5 39 65 35 61 32.5C52 35 44 34.5 38 32C34 35 32.5 40 31.5 46Z" /><path {...lines} d="M36 25C42 17 54 15 64 20M41 28C47 22 56 20 65 24" /></> };
    case "curto": case "curto_grisalho": return {
      front: <><path {...s} d="M30 50C26 32 34 20 50 20S74 32 70 50C69 44 68 40 66 36.5C57 38 49 35.5 44 30C41 35 37 37 34 38.5C32 42 31 46 30 50Z" />
        {style === "curto_grisalho" ? <path d="M38 27C44 23 54 23 60 27M35 32C40 27 46 25.5 52 26M58 32C62 32 65 33 67 35" fill="none" stroke="#d9d4cb" strokeWidth="1.6" strokeLinecap="round" /> : <path {...lines} d="M38 28C44 23.5 54 23.5 61 28" />}</>,
    };
    case "cacheado_medio": return {
      back: <g {...s} strokeWidth={0}><g stroke={INK} strokeWidth="3.6">{blob(curls(140, 400, 15, 22, 24, 6.5, 46))}</g>{blob(curls(140, 400, 15, 22, 24, 6.5, 46))}</g>,
      front: <g {...s} strokeWidth={0}><g stroke={INK} strokeWidth="3.4">{blob(curls(196, 344, 8, 17, 17, 5.6))}</g>{blob(curls(196, 344, 8, 17, 17, 5.6))}</g>,
    };
    case "chanel_franja": return { back: <path {...s} d={BOB} />, front: <><path {...s} d="M31 42C29 28 37 21 50 21S71 28 69 42C57 38.5 43 38.5 31 42Z" /><path {...lines} d="M40 39C40 32 43 27 46 24M50 38V25M60 39C60 32 57 27 54 24" /></> };
    case "curto_espetado": return { front: <path {...s} d="M31.5 45L27 33L33 33L31 21L40 26L43 13L50 23L57 13L60 26L69 21L67 33L73 33L68.5 45C64 36 58 33.5 50 33.5S36 36 31.5 45Z" /> };
    case "repartido": return { front: <><path {...s} d="M31.5 47C27 32 35 20.5 51 20.5S73 31 68.5 47C68 40 66.5 36 63.5 33C54 35 46 32.5 41.5 27.5C39 33 33 37 31.5 47Z" /><path {...lines} d="M42 27C48 23 57 23 64 28M43 24C50 21.5 58 22 63 25" /></> };
    case "chanel": return { back: <path {...s} d={BOB} />, front: <><path {...s} d="M30.5 48C27.5 31 36 20.5 52 20.5S72.5 31 69.5 48C68 38 63 33 56 28.5C50 34 38 37 30.5 48Z" /><path {...lines} d="M36 36C42 32 50 29 54 25" /></> };
    case "ondulado": return { front: <><path {...s} d="M31 47C25 41 26 33 31.5 30C29 20 40 18 44 20C49 12 60 14 61.5 20C71 18 74 27 69 31C75 36 73 43 69 47C68.5 41 66 37 62 34C57 38 52 36 49 32C45 37 40 37 37 35C33.5 38 32 42 31 47Z" /><path {...lines} d="M39 27C43 22 48 24 49 28M55 21C60 21 63 25 62 29" /></> };
    case "cacheado_longo": return {
      back: <g {...s} strokeWidth={0}><g stroke={INK} strokeWidth="3.6">{blob([...curls(120, 420, 15, 24, 27, 7.5, 48), [27, 78, 7], [73, 78, 7], [33, 84, 6], [67, 84, 6]])}</g>{blob([...curls(120, 420, 15, 24, 27, 7.5, 48), [27, 78, 7], [73, 78, 7], [33, 84, 6], [67, 84, 6]])}</g>,
      front: <g {...s} strokeWidth={0}><g stroke={INK} strokeWidth="3.4">{blob(curls(192, 348, 8, 18, 18, 5.8))}</g>{blob(curls(192, 348, 8, 18, 18, 5.8))}</g>,
    };
    case "rabo_baixo": return { back: rope("M66 56C75 60 78 72 73 88", 8, hair), front: <><path {...s} d="M31 48C27.5 31 36 21 50 21S72.5 31 69 48C67 37 61 32.5 50 31C39 32.5 33 37 31 48Z" /><path {...lines} d="M50 31V22M42 33C43 28 45 25 47 23M58 33C57 28 55 25 53 23" /></> };
    case "rabo": return { back: <path {...s} d="M58 22C76 12 88 28 82 46C80 54 76 60 72 62C76 50 74 38 64 30Z" />, front: <><path {...s} d="M31 47C28 30 36 21 50 21S72 30 69 47C67 37 62 33 55 31C50 36 44 35 41 31C36 35 33 39 31 47Z" /><path {...lines} d="M42 28C48 24 55 24 60 26M70 26C76 28 78 36 77 44" /></> };
    case "trancas": return {
      back: <>{rope("M31 50C26 58 26 68 28 82", 7, hair)}{rope("M69 50C74 58 74 68 72 82", 7, hair)}<circle cx="28" cy="83" r="3.4" fill={accent} stroke={INK} strokeWidth="1.4" /><circle cx="72" cy="83" r="3.4" fill={accent} stroke={INK} strokeWidth="1.4" /></>,
      front: <><path {...s} d="M30.5 50C27 31 36 21 50 21S73 31 69.5 50C68 40 62 33 50 28C38 33 32 40 30.5 50Z" /><path {...lines} d="M50 28V21.5" /></>,
    };
    case "calvo_lateral": return { front: <><path {...s} d="M31.5 54C27.5 46 28 35 34 30C36 36 35 46 34 54ZM68.5 54C72.5 46 72 35 66 30C64 36 65 46 66 54Z" /><path d="M43 28C47 26 52 26 56 27.5" fill="none" stroke="#fff" strokeWidth="1.8" strokeLinecap="round" opacity=".5" /></> };
    case "liso_longo": return { back: <path {...s} d="M28.5 42C27 24 36 17.5 50 17.5S73 24 71.5 42L75 86H25Z" />, front: <><path {...s} d="M30.5 54C27 31 36 20.5 50 20.5S73 31 69.5 54C69 42 62 33 50.5 26C38 33 31 42 30.5 54Z" /><path {...lines} d="M50.5 26V21M27.5 78L29 58M72.5 78L71 58" /></> };
    case "cacheado": return { front: <g {...s} strokeWidth={0}><g stroke={INK} strokeWidth="3.6">{blob([...curls(184, 356, 10, 18.5, 21, 6.6), [42, 27, 6], [50, 24, 6.4], [58, 27, 6]])}</g>{blob([...curls(184, 356, 10, 18.5, 21, 6.6), [42, 27, 6], [50, 24, 6.4], [58, 27, 6]])}</g> };
    case "raspado_lateral": return {
      front: <><path d="M31.5 47C30 39 31 33 34 29L40 31C36 35 34 40 34 47Z" fill={hair} opacity=".45" />
        <path {...s} d="M35 33C33 21 43 16.5 54 17.5C71 19 77 33 73 48C78 58 74 66 68 69C71 58 71 47 66 39C56 40.5 44 38 35 33Z" /><path {...lines} d="M43 25C52 22 63 25 68 35M44 31C52 30 60 32 66 37" /></>,
    };
    case "crespo_volumoso": return { back: <g {...s} strokeWidth={0}><g stroke={INK} strokeWidth="3.8">{blob(curls(150, 390, 16, 26, 26, 8, 40))}</g>{blob(curls(150, 390, 16, 26, 26, 8, 40))}<circle cx="50" cy="36" r="25" /></g>, front: <g {...s} strokeWidth={0}>{blob(curls(200, 340, 8, 17, 17, 5.4))}</g> };
    default: return { front: <path {...s} d={SLEEK} /> };
  }
}

function beardOf(beard: string | undefined, hair: string): ReactNode {
  const s = { fill: hair, stroke: INK, strokeWidth: 1.5, strokeLinejoin: "round" as const };
  switch (beard) {
    case "barba_rala": return <path d="M33.5 53C36 63 43 67.5 50 67.5S64 63 66.5 53C64 58 60 60 57 57.5C53 55.5 47 55.5 43 57.5C40 60 36 58 33.5 53Z" fill={hair} opacity=".38" />;
    case "barba": return <path {...s} d="M32 47C32 62 41 72 50 72S68 62 68 47C66 54 62 57 58 55.5C53 53.5 47 53.5 42 55.5C38 57 34 54 32 47Z" />;
    case "bigode": return <path {...s} d="M50 55.5C46 53 41 54 38.5 58.5C43 59.5 47 59 50 57.5C53 59 57 59.5 61.5 58.5C59 54 54 53 50 55.5Z" />;
    case "bigode_branco": return <path {...s} fill="#efeae0" d="M50 55C45 51.5 39 53 35.5 60C41 62 47 60.5 50 58C53 60.5 59 62 64.5 60C61 53 55 51.5 50 55Z" />;
    case "cavanhaque": return <path {...s} d="M44.5 64C46 69.5 48 72 50 72S54 69.5 55.5 64C53 65.5 47 65.5 44.5 64Z" />;
    default: return null;
  }
}

function extraOf(extra: string | undefined, cloth: string, accent: string): { back?: ReactNode; body?: ReactNode; top?: ReactNode } {
  const s = { stroke: INK, strokeWidth: 1.5, strokeLinejoin: "round" as const, strokeLinecap: "round" as const };
  const line = { fill: "none", ...s };
  switch (extra) {
    case "fita_metrica": return { body: <><path d="M37 76C35 86 36 94 38 102M63 76C65 86 64 94 62 102" fill="none" stroke={INK} strokeWidth="5.6" /><path d="M37 76C35 86 36 94 38 102M63 76C65 86 64 94 62 102" fill="none" stroke="#efc64f" strokeWidth="3.6" /><path d="M37 76C35 86 36 94 38 102M63 76C65 86 64 94 62 102" fill="none" stroke={INK} strokeWidth="3.6" strokeDasharray=".8 3.2" /></> };
    case "avental": return { body: <path {...s} fill="#f6efdf" d="M39 75L41 88H59L61 75L65 76L64 102H36L35 76Z" /> };
    case "bottom": return { body: <><circle {...s} cx="68" cy="86" r="5" fill="#f6efdf" /><path d="M65.5 86.5L67.5 88.5L71 84" {...line} strokeWidth="1.6" /></> };
    case "farinha": return { body: <path {...s} fill="#f6efdf" d="M37 77L41 90H59L63 77L66 78L65 102H35L34 78Z" />, top: <path d="M59 52L64 49.5M60 55.5L64 54" stroke="#fffaf0" strokeWidth="2.4" strokeLinecap="round" /> };
    case "fone": return { top: <><path d="M31 46C27 14 73 14 69 46" fill="none" stroke={INK} strokeWidth="5" /><path d="M31 46C27 14 73 14 69 46" fill="none" stroke={accent} strokeWidth="2.4" /><rect {...s} x="26" y="42" width="8" height="13" rx="3.5" fill={accent} /><rect {...s} x="66" y="42" width="8" height="13" rx="3.5" fill={accent} /></> };
    case "caneta": return { body: <><path {...line} d="M62 86H74V96H62Z" /><path d="M66 89V79M70 89V81" stroke={INK} strokeWidth="2.6" strokeLinecap="round" /><path d="M66 81V79" stroke={accent} strokeWidth="2.6" /></> };
    case "relogio": return { body: <><path {...line} d="M42 84C48 92 56 92 62 87" stroke="#d9a13b" strokeWidth="2" /><circle {...s} cx="65" cy="89" r="5.4" fill="#f3dfa8" /><path {...line} d="M65 86.4V89H67.4" strokeWidth="1.2" /></> };
    case "sino": return { body: <><path {...line} d="M40 75L50 88L60 75" strokeWidth="1.3" /><path {...s} fill="#d9a13b" d="M45.5 95C47 92 47 87.5 50 87.5S53 92 54.5 95Z" /><circle cx="50" cy="96.6" r="1.5" fill={INK} /></> };
    case "gravata": return { body: <><path {...s} fill="#f6efdf" d="M41 74L50 84L59 74L56 72H44Z" /><path {...s} fill={accent} d="M47 80L50 83.5L53 80L54.5 84L52.5 87L55 102H45L47.5 87L45.5 84Z" /></> };
    case "estetoscopio": return { body: <><path {...s} fill="#fbf6ea" d="M36 76L44 102H18L22 88ZM64 76L56 102H82L78 88Z" /><path {...line} d="M40 75C38 90 46 92 47 84M60 75C62 90 58 96 52 96" strokeWidth="2.2" /><circle {...s} cx="50" cy="96" r="3.4" fill="#c7ced0" /></> };
    case "violao": return { back: <><path d="M80 100L93 46" stroke={INK} strokeWidth="7" /><path d="M80 100L93 46" stroke="#a5683a" strokeWidth="4" /><path {...s} fill="#6d4022" d="M90 48L92 36L99 38L96 50Z" /></>, body: <path d="M30 78L78 102" stroke={INK} strokeWidth="4" /> };
    case "giz": return { body: <><path {...s} fill={mix(cloth, "#ffffff", 0.25)} d="M60 88H76V101H60Z" /><path d="M64 88V80" stroke="#e7774f" strokeWidth="3.4" strokeLinecap="round" /><path d="M68.5 88V78" stroke="#f0c64c" strokeWidth="3.4" strokeLinecap="round" /><path d="M73 88V81" stroke="#5a86c4" strokeWidth="3.4" strokeLinecap="round" /></> };
    case "cigarrilha_apagada": return { top: <><path d="M56 61.5L67 64" stroke={INK} strokeWidth="4" strokeLinecap="round" /><path d="M57 61.7L66.5 63.9" stroke="#8b5a36" strokeWidth="2" strokeLinecap="round" /></> };
    case "jaleco": return { body: <><path {...s} fill="#fbf6ea" d="M37 74L47 102H14C16 88 24 80 37 74ZM63 74L53 102H86C84 88 76 80 63 74Z" /><path {...line} d="M36 76L40 86L36 90L44 101M64 76L60 86L64 90L56 101" strokeWidth="1.2" /></> };
    case "broche": return { body: <><path {...s} d="M64 80L66.4 84.4L71.2 85L67.8 88.4L68.6 93.2L64 91L59.4 93.2L60.2 88.4L56.8 85L61.6 84.4Z" fill="#d9a13b" /></> };
    case "camera": return { body: <><path {...line} d="M34 78L43 90M66 78L57 90" strokeWidth="2.4" /><rect {...s} x="38" y="87" width="24" height="14" rx="2" fill="#3a3f42" /><circle {...s} cx="50" cy="94" r="4.6" fill="#9fb6bd" /><path d="M55 89H59" stroke="#f6efdf" strokeWidth="1.8" /></> };
    case "microfone": return { body: <><path d="M66 102L62 88" stroke={INK} strokeWidth="5" strokeLinecap="round" /><path d="M66 102L62.5 89" stroke="#8d969b" strokeWidth="2.6" /><circle {...s} cx="61" cy="83.5" r="5.4" fill="#596166" /><path d="M58 82L64 85M58.5 85.5L63.5 81.5" stroke="#cfd6d8" strokeWidth=".9" /></> };
    case "quepe": return { top: <><path {...s} fill={cloth} d="M30 32C28 20 38 14.5 50 14.5S72 20 70 32C62 28.5 38 28.5 30 32Z" /><path {...s} fill="#1d2b36" d="M29.5 33C38 28.5 62 28.5 70.5 33C70 37 66 38 64 37C56 33.5 44 33.5 36 37C34 38 30 37 29.5 33Z" /><circle cx="50" cy="23" r="3.2" fill="#d9a13b" stroke={INK} strokeWidth="1.2" /></> };
    case "camafeu": return { body: <><path {...line} d="M38 74C42 80 58 80 62 74" strokeWidth="2" /><ellipse {...s} cx="50" cy="83" rx="4.6" ry="5.6" fill="#f0d7c8" /><path d="M49 80.5C51.5 81 51.5 84.5 49.5 86" {...line} strokeWidth="1" /></> };
    case "brinco": return { top: <><circle cx="31" cy="55" r="2.6" fill="#d9a13b" stroke={INK} strokeWidth="1.2" /><circle cx="69" cy="55" r="2.6" fill="#d9a13b" stroke={INK} strokeWidth="1.2" /></> };
    case "lapis": return { top: <><path d="M60 33L78 19" stroke={INK} strokeWidth="5" strokeLinecap="round" /><path d="M61 32.3L76.5 20.2" stroke="#e8b23f" strokeWidth="2.8" /><path d="M76.5 20.2L78.5 18.6" stroke="#e08a7d" strokeWidth="3" /></> };
    case "lenco_bolso": return { body: <><path {...line} d="M36 77L46 102M64 77L54 102" /><path {...s} fill="#f6efdf" d="M62 90L65 84L68 88L72 83L75 90Z" /><path {...line} d="M61 90H76" /></> };
    case "botao": return { body: <><circle {...s} cx="63" cy="86" r="5.6" fill="#e8c15a" /><circle cx="61.4" cy="84.6" r="1" fill={INK} /><circle cx="64.6" cy="84.6" r="1" fill={INK} /><circle cx="61.4" cy="87.6" r="1" fill={INK} /><circle cx="64.6" cy="87.6" r="1" fill={INK} /></> };
    case "corrente": return { body: <><path {...s} fill="#f6efdf" d="M40 75L50 92L60 75L55 72H45Z" /><path d="M42 77C44 86 56 86 58 77" fill="none" stroke="#d9a13b" strokeWidth="2.4" strokeDasharray="2.6 1.4" /></> };
    case "bandana": return { top: <><path {...s} fill={accent} d="M30 37C36 30 64 30 70 37L69.5 42C62 35.5 38 35.5 30.5 42Z" /><path {...s} fill={accent} d="M69 38L79 35L76 40L80 45L69 42Z" /></> };
    case "piercing": return { top: <><circle cx="47.4" cy="54.6" r="1.4" fill="none" stroke="#e9e4da" strokeWidth="1.2" /><circle cx="68.6" cy="52" r="1.3" fill="#e9e4da" stroke={INK} strokeWidth=".8" /><circle cx="68.9" cy="48.6" r="1.3" fill="#e9e4da" stroke={INK} strokeWidth=".8" /></> };
    case "chave_fenda": return { body: <><path {...line} d="M60 87H74V101H60Z" /><path d="M67 90V76" stroke={INK} strokeWidth="3" /><path d="M67 88V81" stroke="#d0524a" strokeWidth="5" strokeLinecap="round" /></> };
    default: return {};
  }
}

interface Props { look: Look; age: number; colors?: { main: string; soft: string; accent: string }; face?: Face; size?: number; label?: string; bare?: boolean; className?: string }

/** ``bare`` leaves out the card behind the bust, for the street and for small rows. */
export const Portrait = memo(function Portrait({ look, age, colors, face, size = 64, label, bare, className }: Props) {
  const id = useId().replace(/[^a-zA-Z0-9]/g, "");
  const shape = SHAPES[look.face] ?? SHAPES.oval;
  const accent = colors?.accent ?? "#d9a13b", soft = colors?.soft ?? "#eadfc6", main = colors?.main ?? "#183c39";
  const { mouth = 0.2, brow = 0, eyes = 0.9 } = face ?? {};
  const hair = hairOf(look.style, look.hair, accent), extra = extraOf(look.extra, look.cloth, accent);
  const child = age < 15, shade = mix(look.skin, "#3a1d1a", 0.2), closed = eyes < 0.08, open = 1.3 + 1.7 * eyes;
  const lift = brow > 0 ? brow * 3.2 : 0, sad = mouth < -0.15 ? -mouth * 2.4 : 0;
  const wide = 6.6 + Math.max(0, mouth) * 1.8, bend = mouth * 5.2, eyeSize = child ? 1.2 : 1;
  const fit = `translate(50 46) scale(${shape.sx} ${shape.sy}) translate(-50 -46)`;
  const detail = size >= 40;
  return (
    <svg viewBox="0 0 100 100" width={size} height={size} className={className} role={label ? "img" : undefined} aria-label={label} aria-hidden={label ? undefined : true} style={{ display: "block", flex: "none" }}>
      <defs><clipPath id={id}><path d={shape.d} /></clipPath>{!bare && <clipPath id={id + "c"}><rect width="100" height="100" /></clipPath>}</defs>
      <g clipPath={bare ? undefined : `url(#${id}c)`}>
        {!bare && <>
          <rect width="100" height="100" fill={soft} />
          {detail && <g stroke={main} strokeWidth="1.6" opacity=".22" strokeLinecap="round">{Array.from({ length: 22 }, (_, i) => {
            const a = Math.PI + (Math.PI * i) / 21, r0 = 40 + (i % 3) * 3, r1 = 58 + ((i * 7) % 5) * 5;
            return <path key={i} d={`M${(50 + r0 * Math.cos(a)).toFixed(1)} ${(46 + r0 * Math.sin(a)).toFixed(1)}L${(50 + r1 * Math.cos(a)).toFixed(1)} ${(46 + r1 * Math.sin(a)).toFixed(1)}`} />;
          })}</g>}
        </>}
        {extra.back}
        <g transform={fit}>{hair.back}</g>
        <g transform={child ? "translate(9 7.5) scale(.82 .93)" : undefined}>
          <path d="M42.5 60V76H57.5V60Z" fill={shade} stroke={INK} strokeWidth="1.8" />
          <path d="M10 104C11 86 22 79.5 41 74.5C46 79.5 54 79.5 59 74.5C78 79.5 89 86 90 104Z" fill={look.cloth} stroke={INK} strokeWidth="2" strokeLinejoin="round" />
          {detail && <path d="M72 82C82 85.5 87 92 88 103M76 88C80 91 82.5 96 83.5 102" fill="none" stroke={INK} strokeWidth="1.2" opacity=".45" strokeLinecap="round" />}
          {extra.body}
        </g>
        <ellipse cx="31.6" cy="48" rx="3.2" ry="4.6" fill={look.skin} stroke={INK} strokeWidth="1.6" /><ellipse cx="68.4" cy="48" rx="3.2" ry="4.6" fill={shade} stroke={INK} strokeWidth="1.6" />
        <path d={shape.d} fill={look.skin} stroke={INK} strokeWidth="2" />
        <g clipPath={`url(#${id})`}>
          <path d="M60 22C63 38 63 54 55 72H76V22Z" fill={shade} opacity=".55" />
          {look.style === "lenco" || look.style === "careca" || look.style === "calvo_lateral" ? null : <path d="M30 24H70V37C60 33 40 33 30 41Z" fill={shade} opacity=".5" />}
        </g>
        <g fill="none" stroke={INK} strokeLinecap="round" strokeLinejoin="round">
          <path d={`M37.8 ${40.8 - sad * 0.2 - lift * 0.3}Q41.5 ${38.2 - sad * 0.5} 45.8 ${40.2 + lift - sad}`} strokeWidth="2" />
          <path d={`M62.2 ${40.8 - sad * 0.2 - lift * 0.3}Q58.5 ${38.2 - sad * 0.5} 54.2 ${40.2 + lift - sad}`} strokeWidth="2" />
          <path d="M50.4 47.5C49.2 50 47.6 52.2 48.2 53.4C48.8 54.4 50.4 54.2 51.6 53.8" strokeWidth="1.5" />
          {closed ? <path d="M39.4 46.6Q42 49 44.8 46.6M55.2 46.6Q58 49 60.6 46.6" strokeWidth="1.8" />
            : <><ellipse cx="42.2" cy="46.4" rx={1.75 * eyeSize} ry={(open * eyeSize) / 1.15} fill={INK} stroke="none" /><ellipse cx="57.8" cy="46.4" rx={1.75 * eyeSize} ry={(open * eyeSize) / 1.15} fill={INK} stroke="none" />
              {detail && <><circle cx="42.9" cy="45.5" r=".65" fill="#fff" stroke="none" /><circle cx="58.5" cy="45.5" r=".65" fill="#fff" stroke="none" /></>}</>}
          {detail && age >= 60 && <path d="M35.4 49.4L37.4 50.2M64.6 49.4L62.6 50.2M38.6 52.6Q42 54 45 52.8M61.4 52.6Q58 54 55 52.8M40.6 57.4Q39 60 39.8 62.4M59.4 57.4Q61 60 60.2 62.4" strokeWidth="1" opacity=".6" />}
          {detail && age >= 40 && age < 60 && <path d="M39 52.4Q42 53.6 44.8 52.4M61 52.4Q58 53.6 55.2 52.4" strokeWidth="1" opacity=".5" />}
        </g>
        {beardOf(look.beard, look.hair)}
        {look.beard === "barba" && <ellipse cx="50" cy="60.4" rx={wide + 1.6} ry={3.4 + Math.max(0, mouth) * 1.6} fill={mix(look.skin, "#8d3a34", 0.3)} />}
        {mouth > 0.62 && !closed
          ? <path d={`M${50 - wide} 58.6Q50 60 ${50 + wide} 58.6Q${50 + wide * 0.55} ${62.6 + bend * 0.45} 50 ${62.8 + bend * 0.45}T${50 - wide} 58.6Z`} fill="#fffaf0" stroke={INK} strokeWidth="1.7" strokeLinejoin="round" />
          : <path d={`M${50 - wide} ${60 - bend * 0.35}Q50 ${60 + bend} ${50 + wide} ${60 - bend * 0.35}`} fill="none" stroke={INK} strokeWidth="1.9" strokeLinecap="round" />}
        <g transform={fit}>{hair.front}</g>
        {look.glasses && <g fill="#ffffff" fillOpacity=".22" stroke={INK} strokeWidth="1.6"><circle cx="42" cy="46.6" r="6" /><circle cx="58" cy="46.6" r="6" /><path d="M48 46Q50 44.6 52 46M36 45.6L32.4 44.6M64 45.6L67.6 44.6" fill="none" /></g>}
        {extra.top && <g transform={look.extra === "quepe" || look.extra === "fone" || look.extra === "bandana" ? fit : undefined}>{extra.top}</g>}
      </g>
    </svg>
  );
});
