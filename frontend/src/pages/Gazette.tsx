import { useEffect, useState } from "react";
import { get, type Entry } from "../api";
import { useStore } from "../store";
import { Empty, Faces, Loading, More, Tabs } from "../ui";

const SECTIONS: [string, string][] = [["", "Tudo"], ["historias", "Histórias"], ["estacao", "Estação"], ["lacos", "Laços"], ["dinheiro", "Dinheiro"], ["cotidiano", "Cotidiano"]];
const NAME = Object.fromEntries(SECTIONS);
/** Below this weight a story is a note: visits, phone calls, small talk. */
const NOTE = 0.35;
interface Page { entries: Entry[]; more: boolean }

/** Everything that happened, newest day first. The size of a story is the weight the simulation gave it. */
export function Gazette({ section }: { section: string }) {
  const { state, fail } = useStore(), [data, setData] = useState<Page | null>(null), [who, setWho] = useState(""), [open, setOpen] = useState(false), [size, setSize] = useState(60);
  useEffect(() => {
    const stop = new AbortController(), q = new URLSearchParams({ limit: String(size) });
    if (section) q.set("section", section);
    if (who) q.set("vit", who);
    if (!open) q.set("public", "1");
    get<{ data: Page }>(`timeline?${q}`, stop.signal).then((r) => setData(r.data), fail);
    return () => stop.abort();
  }, [section, who, open, size, state.rev, fail]);
  const days = new Map<number, Entry[]>();
  for (const e of data?.entries ?? []) days.set(e.when.day, [...(days.get(e.when.day) ?? []), e]);
  return (
    <div className="page gazette">
      <header className="flag"><p><span>Dia {state.clock.day}</span><span>Edição de {state.clock.weekday}</span><span>Porto da Lua</span></p><h1>Gazeta da Lua</h1></header>
      <Tabs items={SECTIONS} current={section} base="gazeta" label="Cadernos" />
      <div className="filters">
        <label>Sobre <select value={who} onChange={(e) => setWho(e.target.value)}><option value="">todo mundo</option>{state.vits.map((v) => <option key={v.id} value={v.id}>{v.name}</option>)}</select></label>
        <label className="check"><input type="checkbox" checked={open} onChange={(e) => setOpen(e.target.checked)} /> Incluir o que ficou entre quatro paredes</label>
      </div>
      {!data ? <Loading what="Imprimindo" /> : days.size === 0 ? <Empty>Nada publicado neste caderno ainda.</Empty> : [...days].map(([day, items]) => {
        const lead = items.reduce((a, b) => (b.weight > a.weight ? b : a)), rest = items.filter((e) => e !== lead && e.weight >= NOTE), notes = items.filter((e) => e !== lead && e.weight < NOTE);
        return (
          <section key={day} className="edition">
            <h2>{day === state.clock.day ? "Hoje" : day === state.clock.day - 1 ? "Ontem" : `Dia ${day}`}<small>{items[0].when.weekday}</small></h2>
            <Story e={lead} lead={lead.weight >= 0.5} />
            <div className="columns">{rest.map((e) => <Story key={e.id} e={e} />)}</div>
            {notes.length > 0 && <More label={`Notas do dia (${notes.length})`} open={rest.length === 0}><div className="columns">{notes.map((e) => <Story key={e.id} e={e} />)}</div></More>}
          </section>);
      })}
      {data?.more && <button className="button" onClick={() => setSize(size + 60)}>Edições anteriores</button>}
    </div>
  );
}

function Story({ e, lead = false }: { e: Entry; lead?: boolean }) {
  return (
    <article className={lead ? "lead" : e.weight >= 0.7 ? "story major" : e.weight >= 0.4 ? "story" : "story note"}>
      {e.vits.length > 0 && <Faces ids={e.vits} size={lead ? 60 : e.weight >= 0.4 ? 34 : 24} max={lead ? 4 : 2} />}
      <div><p className="kicker">{NAME[e.section]}{e.scope === "private" ? ", entre quatro paredes" : ""} · {e.when.time}{e.place_name && ` · ${e.place_name}`}</p><p className="copy">{e.text}</p></div>
    </article>
  );
}
