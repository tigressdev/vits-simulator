import { useMemo } from "react";
import type { Entry, State, Thread, VitView } from "../api";
import { useStore, useView } from "../store";
import { TownPane } from "../App";
import { Face, Faces, NeedRow, Section, cr, useWhen, vitPath } from "../ui";

const TICKETS = new Set(["cena", "assembleia", "ritual", "votacao"]);

export function Street({ town }: { town: boolean }) {
  const { state, news } = useStore();
  const start = state.clock.t < 480 && state.commands === 0;
  const tickets = state.threads.filter((t) => TICKETS.has(t.kind)), voices = state.threads.filter((t) => !TICKETS.has(t.kind));
  return (
    <>
      {town && <TownPane />}
      <div className="page">
        {start ? <Prologue state={state} /> : state.headline && <Headline entry={state.headline} />}
        {state.alerts.length > 0 && <Alerts state={state} />}
        <Section title="Fios soltos" aside="O que pode acontecer, com ou sem você">
          {tickets.length > 0 && <div className="tickets">{tickets.map((t, i) => <Ticket key={i} thread={t} />)}</div>}
          <ul className="voices">{voices.map((t, i) => <Voice key={i} thread={t} />)}</ul>
        </Section>
        <Following />
        {news.length > 0 && <Section title="Agora há pouco" aside={<a href="#/gazeta">Abrir a Gazeta</a>}><ul className="briefs">{news.slice(0, 6).map((e) => <Brief key={e.id} entry={e} />)}</ul></Section>}
      </div>
    </>
  );
}

function Prologue({ state }: { state: State }) {
  const days = state.city.vote_day - state.clock.day;
  const authored = state.scenario === "porto_da_lua";
  return (
    <article className="prologue">
      <h1>{authored ? "A estação está rachando" : "Uma cidade desconhecida"}</h1>
      {authored
        ? <p>Cinco casas, trinta pessoas e uma parede que cede um pouco por dia. Em {days} dias a cidade vota o que fazer com a Estação da Lua. Até lá cada um cuida da própria vida, das próprias contas e dos próprios segredos. Ninguém espera por você.</p>
        : <p>{state.vits.length} pessoas geradas pela simulação, sem história escrita. Aqui dá para ver o que as regras produzem sozinhas.</p>}
      <p className="quiet">Deixe o tempo correr nos botões de velocidade, toque num lugar para ver quem está lá ou <a href="#/elenco">escolha alguém para acompanhar</a>.</p>
    </article>
  );
}

export function Headline({ entry }: { entry: Entry }) {
  const when = useWhen();
  return (
    <article className="headline">
      {entry.vits.length > 0 && <div className="cast">{entry.vits.slice(0, 3).map((id, i) => <Face key={id} id={id} size={i ? 64 : 104} />)}</div>}
      <h1>{entry.text}</h1>
      <p className="quiet">{when(entry.when)}{entry.place_name && `, ${entry.place_name}`}</p>
    </article>
  );
}

function Alerts({ state }: { state: State }) {
  const { people } = useStore();
  return <ul className="alerts">{state.alerts.slice(-3).reverse().map((a, i) => <li key={i}><Face id={a.vit} size={36} /><span><b>{people.get(a.vit)?.name}</b> {a.text}</span></li>)}</ul>;
}

/** Things with an hour and a place look like tickets: they can be missed. */
function Ticket({ thread: t }: { thread: Thread }) {
  const { houses, places } = useStore(), when = useWhen(), h = t.house ? houses.get(t.house) : undefined;
  return (
    <article className={"ticket " + t.kind} style={{ "--h": h?.colors.main ?? "#183c39", "--hs": h?.colors.soft ?? "#e4ead9" } as React.CSSProperties}>
      <div className="stub">{t.when ? <><b>{when(t.when).split(", ").pop()}</b><span>{when(t.when).includes(",") ? when(t.when).split(", ")[0] : "hoje"}</span></> : <span>a qualquer hora</span>}</div>
      <div><h3>{t.kind === "votacao" || t.kind === "assembleia" ? <a href="#/estacao">{t.title}</a> : t.title}</h3><p>{t.text}</p><footer>{t.vits.length > 0 && <Faces ids={t.vits} size={32} max={5} />}{t.place && <small>{places.get(t.place)?.name}</small>}</footer></div>
    </article>
  );
}

function Voice({ thread: t }: { thread: Thread }) {
  const { houses } = useStore(), id = t.vits[0], bill = t.kind === "conta";
  return (
    <li className={t.kind}>
      {id ? <Face id={id} size={52} /> : null}
      <p>{t.kind === "desejo" ? <q>{t.text}</q> : t.text}<small>{id ? <a href={vitPath(id, t.kind === "desejo" ? "quem" : "")}>{t.title}</a> : t.title}{bill && t.house && <> · <a href={`#/casa/${t.house.slice(5)}`}>caixa: {cr(houses.get(t.house)?.cash ?? 0)}</a></>}</small></p>
    </li>
  );
}

function Following() {
  const { state } = useStore(), v = useView<VitView>(state.focus ? `vit/${state.focus}` : "");
  const strip = useMemo(() => state.vits.map((p) => p.id), [state.vits.length, state.seed, state.scenario]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!state.focus) return <Section title="Quem você quer acompanhar?" aside={`${state.vits.length} vidas em andamento`}><div className="strip">{strip.slice(0, 60).map((id) => <span key={id}><Face id={id} size={64} /><small>{state.vits.find((p) => p.id === id)?.name}</small></span>)}</div></Section>;
  if (!v) return null;
  return (
    <Section title={`Você acompanha ${v.name}`} aside={<a href="#/elenco">Trocar</a>}>
      <div className="follow"><Face id={v.id} size={96} /><div><p><a href={vitPath(v.id)}>{v.doing.text}</a>, {v.mood}</p><ul className="needs compact">{v.needs.map((n) => <NeedRow key={n.id} need={n} compact />)}</ul></div></div>
    </Section>
  );
}

export function Brief({ entry }: { entry: Entry }) {
  const when = useWhen();
  return <li className={entry.weight >= 0.7 ? "big" : ""}><Faces ids={entry.vits} size={30} max={2} /><p>{entry.text}<small>{when(entry.when)}{entry.place_name && `, ${entry.place_name}`}</small></p></li>;
}
