// Small pieces shared by the pages: printed matter, not widgets.
import { useEffect, useId, useRef, useState, type CSSProperties, type ReactNode } from "react";
import {
  BedDouble, Bed, Brush, CookingPot, Drama, Guitar, Hammer, Heart, Library, type LucideIcon, Megaphone, MessagesSquare, Moon, Package, Piano, Refrigerator, Scale, ShoppingBasket, ShowerHead, Smartphone, Sofa, Sparkles,
  Sprout, Tv, Utensils, UtensilsCrossed, Briefcase, Toilet, X, Zap, HandHeart, Sun, BookOpen, Eye, TrendingUp,
} from "lucide-react";
import type { Money as Move, Need, Reason, When } from "./api";
import { Portrait } from "./portrait";
import { useStore } from "./store";

// -- words and numbers --------------------------------------------------------------------------------------
const two = new Intl.NumberFormat("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const whole = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 0 });
export const num = (x: number, digits = 0) => x.toLocaleString("pt-BR", { minimumFractionDigits: digits, maximumFractionDigits: digits });
export const signed = (x: number, digits = 2) => (x < 0 ? "−" : "+") + num(Math.abs(x), digits);
export const percent = (x: number, digits = 0) => (x > 0 && x < 0.005 && !digits ? "menos de 1%" : num(100 * x, digits) + "%");
/** Coroas, the fictional currency. Always written as a word or as "cr", never with the sign of a real one. */
export const cr = (x: number) => (Math.abs(x) >= 1000 ? whole.format(x) : two.format(x)).replace("-", "−") + " cr";
/** Minutes as "8h31". */
export const span = (m: number) => { const x = Math.round(m); return x < 60 ? `${x} min` : `${Math.floor(x / 60)}h${String(x % 60).padStart(2, "0")}`; };
/** First letter in lower case, so names inside the sentence keep theirs. */
export const lower = (s: string) => s.charAt(0).toLowerCase() + s.slice(1);
export const upper = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);
export const short = (id: string) => id.slice(id.indexOf(".") + 1);
export const vitPath = (id: string, tab = "") => `#/vit/${short(id)}${tab && "/" + tab}`;
export const housePath = (id: string) => `#/casa/${short(id)}`;
export const list = (xs: string[]) => (xs.length < 2 ? xs.join("") : xs.slice(0, -1).join(", ") + " e " + xs[xs.length - 1]);
const DAYS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"];
export const weekdayName = (i: number) => DAYS[i] ?? "";
export const hour = (x: number) => `${Math.floor(x)}h${x % 1 ? String(Math.round((x % 1) * 60)).padStart(2, "0") : ""}`;

/** "15:04" today, "quinta, 15:04" this week, "dia 4, 15:04" further away. */
export function useWhen(): (w: When) => string {
  const { state } = useStore();
  return (w) => {
    const far = Math.abs(w.day - state.clock.day);
    return far === 0 ? w.time : far === 1 && w.day < state.clock.day ? `ontem, ${w.time}` : far === 1 ? `amanhã, ${w.time}` : far < 7 ? `${w.weekday}, ${w.time}` : `dia ${w.day}, ${w.time}`;
  };
}

// -- icons that carry meaning -------------------------------------------------------------------------------
export const NEED_ICON: Record<string, LucideIcon> = { hunger: Utensils, energy: Zap, hygiene: ShowerHead, bladder: Toilet, social: MessagesSquare, fun: Drama };
export const THING_ICON: Record<string, LucideIcon> = {
  bed: Bed, "bed-double": BedDouble, refrigerator: Refrigerator, "cooking-pot": CookingPot, toilet: Toilet, "shower-head": ShowerHead, sofa: Sofa, tv: Tv, library: Library, utensils: UtensilsCrossed, smartphone: Smartphone, piano: Piano, hammer: Hammer, guitar: Guitar,
};
export const thingIcon = (name: string): LucideIcon => THING_ICON[name] ?? Package;
const GROUP_ICON: Record<string, LucideIcon> = {
  descanso: Moon, rotina: Sun, cuidado: HandHeart, lazer: BookOpen, "criação": Brush, "espírito": Sprout, trabalho: Briefcase, compra: ShoppingBasket, "cívico": Megaphone, "história": Sparkles, social: MessagesSquare, romance: Heart, conflito: Scale,
};
export const groupIcon = (name: string): LucideIcon => GROUP_ICON[name] ?? Sun;

// -- people ---------------------------------------------------------------------------------------------------
export function Face({ id, size = 44, link = true, tab = "" }: { id: string; size?: number; link?: boolean; tab?: string }) {
  const { people, houses } = useStore(), p = people.get(id);
  if (!p) return null;
  const colors = houses.get(p.house)?.colors;
  const picture = <Portrait look={p.look} age={p.age} colors={colors} face={p.face} size={size} label={link ? undefined : p.name} />;
  return link ? <a className="face" href={vitPath(id, tab)} aria-label={p.name} title={p.name} style={{ "--h": colors?.main } as CSSProperties}>{picture}</a> : <span className="face" style={{ "--h": colors?.main } as CSSProperties}>{picture}</span>;
}
export function Faces({ ids, size = 36, max = 6 }: { ids: string[]; size?: number; max?: number }) {
  const { people } = useStore(), known = ids.filter((i) => people.has(i));
  return <span className="faces">{known.slice(0, max).map((i) => <Face key={i} id={i} size={size} />)}{known.length > max && <span className="more-faces">+{known.length - max}</span>}</span>;
}
export function Name({ id, tab }: { id: string; tab?: string }) {
  const { people } = useStore(), p = people.get(id);
  return p ? <a href={vitPath(id, tab)}>{p.name}</a> : <>{short(id)}</>;
}
export function Names({ ids }: { ids: string[] }) {
  return <>{ids.map((id, i) => <span key={id}>{i > 0 && (i === ids.length - 1 ? " e " : ", ")}<Name id={id} /></span>)}</>;
}

// -- page furniture ----------------------------------------------------------------------------------------------
export function Section({ title, aside, children, id }: { title: ReactNode; aside?: ReactNode; children: ReactNode; id?: string }) {
  return <section className="section" id={id}><header><h2>{title}</h2>{aside && <div className="aside">{aside}</div>}</header>{children}</section>;
}
export function Tabs({ items, current, base, label }: { items: [id: string, name: string][]; current: string; base: string; label: string }) {
  const nav = useRef<HTMLElement>(null);
  useEffect(() => {
    const on = nav.current?.querySelector<HTMLElement>("[aria-current]");
    if (on && nav.current) nav.current.scrollTo({ left: on.offsetLeft - 60 });
  }, [current]);
  return <nav className="tabs" aria-label={label} ref={nav}>{items.map(([id, name]) => <a key={id} href={`#/${base}${id && "/" + id}`} aria-current={id === current ? "page" : undefined}>{name}</a>)}</nav>;
}
export function Loading({ what = "Buscando na simulação" }: { what?: string }) { return <p className="quiet" role="status">{what}…</p>; }
export function Empty({ children }: { children: ReactNode }) { return <p className="empty">{children}</p>; }
export function More({ label, children, open = false }: { label: ReactNode; children: ReactNode; open?: boolean }) {
  return <details className="more" open={open}><summary>{label}</summary><div>{children}</div></details>;
}
/** The player's view and the author's view stay apart: a secret is only printed after an explicit tap. */
export function Reveal({ label, children }: { label: string; children: ReactNode }) {
  const [open, setOpen] = useState(false);
  return open ? <div className="secret open"><b>{label}</b>{children}</div>
    : <button className="secret" onClick={() => setOpen(true)}><Eye size={18} aria-hidden /> <span><b>{label}</b><small>Tocar para revelar. Os outros Vits não sabem.</small></span></button>;
}
export function Segmented<T extends string>({ label, value, options, onChange, disabled }: { label: string; value: T | ""; options: [T, string][]; onChange: (v: T) => void; disabled?: boolean }) {
  return <div className="segmented" role="group" aria-label={label}>{options.map(([id, name]) => <button key={id} type="button" aria-pressed={id === value} disabled={disabled} onClick={() => onChange(id)}>{name}</button>)}</div>;
}
export function Sheet({ open, onClose, title, children, className = "" }: { open: boolean; onClose: () => void; title: ReactNode; children: ReactNode; className?: string }) {
  const box = useRef<HTMLDialogElement>(null), id = useId();
  useEffect(() => {
    const d = box.current;
    if (!d) return;
    if (open && !d.open) d.showModal();
    if (!open && d.open) d.close();
  }, [open]);
  return (
    <dialog ref={box} className={"sheet " + className} aria-labelledby={id} onClose={onClose} onClick={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      {open && <div className="sheet-body"><header><h2 id={id}>{title}</h2><button className="icon" onClick={onClose} aria-label="Fechar"><X aria-hidden /></button></header>{children}</div>}
    </dialog>
  );
}

/** One colour per option everywhere, charts of the laboratory included. None of them means good or bad. */
export const OPTION_COLOR = { cooperativa: "#008a72", concessao: "#c24a2c", adiamento: "#b9b09c" } as const;

// -- measures --------------------------------------------------------------------------------------------------------
export function Meter({ value, start, tone = "ink", label }: { value: number; start?: number; tone?: string; label: string }) {
  return <span className={"meter " + tone} role="meter" aria-label={label} aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(value * 100)}><i style={{ width: `${Math.max(0, Math.min(1, value)) * 100}%` }} />{start !== undefined && Math.abs(start - value) > 0.004 && <u style={{ left: `${start * 100}%` }} title={`no início: ${num(start * 100)}`} />}</span>;
}
export const needTone = (x: number) => (x < 25 ? "low" : x < 50 ? "mid" : "good");
export function NeedRow({ need, compact = false }: { need: Need; compact?: boolean }) {
  const Icon = NEED_ICON[need.id], tone = needTone(need.value);
  return (
    <li className={"need " + tone}>
      <Icon size={compact ? 16 : 20} aria-hidden />
      <span className="need-name">{need.name}</span>
      <Meter value={need.value / 100} tone={tone} label={need.name} />
      {!compact && <small>{need.word}{need.trend > 0 && <TrendingUp size={14} aria-label="subindo" />}</small>}
    </li>
  );
}

/** Every line of a score, printed like a receipt. The lines add up to the total. */
export function Reasons({ items, total, max = 7, unit = "" }: { items: Reason[]; total?: number | null; max?: number; unit?: string }) {
  const [all, setAll] = useState(false);
  const top = Math.max(0.01, ...items.map((r) => Math.abs(r.v)));
  const shown = all || items.length <= max + 1 ? items : items.slice(0, max), rest = items.slice(shown.length);
  return (
    <div className="reasons">
      <ul>
        {shown.map((r, i) => <li key={i} className={r.v < 0 ? "neg" : "pos"}><span>{upper(r.label)}</span><i aria-hidden style={{ width: `${(Math.abs(r.v) / top) * 100}%` }} /><b>{signed(r.v)}</b></li>)}
        {rest.length > 0 && <li className="rest"><button onClick={() => setAll(true)}>mais {rest.length} motivos</button><b>{signed(rest.reduce((s, r) => s + r.v, 0))}</b></li>}
      </ul>
      {total !== undefined && total !== null && <p className="total"><span>Total{unit && ` (${unit})`}</span><b>{signed(total)}</b></p>}
    </div>
  );
}

export function Moves({ items, max = 12 }: { items: Move[]; max?: number }) {
  const when = useWhen(), [n, setN] = useState(max);
  if (!items.length) return <Empty>Nenhum movimento ainda.</Empty>;
  return (
    <div className="receipt">
      <ul>{items.slice(0, n).map((m, i) => <li key={i} className={m.internal ? "internal" : m.amount < 0 ? "out" : "in"}><span><b>{m.memo || m.category}</b><small>{when(m.when)} · {m.amount < 0 ? `para ${m.to}` : `de ${m.from}`}</small></span><em>{cr(m.amount)}</em></li>)}</ul>
      {items.length > n && <button className="text" onClick={() => setN(n + 20)}>Ver mais {Math.min(20, items.length - n)}</button>}
    </div>
  );
}

export interface Series { id: string; name: string; color: string; values: (number | null)[]; dash?: boolean }
/** Lines over days with a readout that follows the finger, plus the same numbers as a table. */
export function Lines({ title, x, series, format = (v) => num(v), height = 150, zero = true, xName = "dia" }: { title: string; x: number[]; series: Series[]; format?: (v: number) => string; height?: number; zero?: boolean; xName?: string }) {
  const [at, setAt] = useState<number | null>(null);
  const box = useRef<SVGSVGElement>(null);
  const values = series.flatMap((s) => s.values).filter((v): v is number => v !== null);
  if (x.length < 2 || !values.length) return <Empty>O gráfico aparece a partir do segundo dia.</Empty>;
  const W = 340, H = height, L = 6, R = 6, T = 14, B = 20;
  const lo = zero ? Math.min(0, ...values) : Math.min(...values), hi = Math.max(...values, lo + 1e-6), pad = zero ? 0 : (hi - lo) * 0.1;
  const px = (i: number) => L + (i / (x.length - 1)) * (W - L - R), py = (v: number) => H - B - ((v - lo + pad) / (hi - lo + 2 * pad)) * (H - T - B);
  const point = at ?? x.length - 1;
  const move = (clientX: number) => {
    const r = box.current!.getBoundingClientRect();
    setAt(Math.max(0, Math.min(x.length - 1, Math.round((((clientX - r.left) / r.width) * W - L) / ((W - L - R) / (x.length - 1))))));
  };
  return (
    <figure className="plot">
      <figcaption><b>{title}</b><span className="readout" aria-live="off">{xName} {x[point]}: {series.map((s) => <span key={s.id}><i style={{ background: s.color }} />{s.name} <b>{s.values[point] === null ? "sem dado" : format(s.values[point]!)}</b></span>)}</span></figcaption>
      <svg ref={box} viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${title}. A tabela abaixo traz os mesmos números.`} onPointerMove={(e) => move(e.clientX)} onPointerDown={(e) => move(e.clientX)} onPointerLeave={() => setAt(null)}>
        {[lo, (lo + hi) / 2, hi].map((v, i) => <g key={i}><path d={`M${L} ${py(v)}H${W - R}`} className="grid" /><text x={L} y={py(v) - 3} className="tick">{format(v)}</text></g>)}
        <text x={L} y={H - 5} className="tick">{xName} {x[0]}</text><text x={W - R} y={H - 5} textAnchor="end" className="tick">{xName} {x[x.length - 1]}</text>
        <path d={`M${px(point)} ${T}V${H - B}`} className="cross" />
        {series.map((s) => <g key={s.id}>
          <path d={s.values.map((v, i) => (v === null ? "" : `${i && s.values[i - 1] !== null ? "L" : "M"}${px(i).toFixed(1)} ${py(v).toFixed(1)}`)).join("")} fill="none" stroke={s.color} strokeWidth="2.2" strokeLinejoin="round" strokeDasharray={s.dash ? "5 4" : undefined} />
          {s.values[point] !== null && <circle cx={px(point)} cy={py(s.values[point]!)} r="4" fill={s.color} stroke="#fbf6ea" strokeWidth="2" />}
        </g>)}
      </svg>
      <More label="Ver os números"><table><thead><tr><th>{xName}</th>{series.map((s) => <th key={s.id}>{s.name}</th>)}</tr></thead><tbody>{x.map((d, i) => <tr key={i}><td>{d}</td>{series.map((s) => <td key={s.id}>{s.values[i] === null ? "" : format(s.values[i]!)}</td>)}</tr>)}</tbody></table></More>
    </figure>
  );
}
