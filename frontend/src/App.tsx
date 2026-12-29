import { useEffect, useRef, useState } from "react";
import { FastForward, FlaskConical, MapPinned, Newspaper, Pause, Play, TrainFront, Users } from "lucide-react";
import type { Person } from "./api";
import { useMedia, useRoute, useStore, type Speed } from "./store";
import { BUILDINGS, Town } from "./town";
import { Face, Reasons, Sheet, list } from "./ui";
import { Street } from "./pages/Street";
import { Cast } from "./pages/Cast";
import { House } from "./pages/House";
import { Vit } from "./pages/Vit";
import { Gazette } from "./pages/Gazette";
import { Station } from "./pages/Station";
import { Lab } from "./pages/Lab";

const NAV = [["", "Rua", MapPinned], ["elenco", "Elenco", Users], ["gazeta", "Gazeta", Newspaper], ["estacao", "Estação", TrainFront], ["lab", "Laboratório", FlaskConical]] as const;
const OWNER: Record<string, string> = { casa: "elenco", vit: "elenco" };

export function App() {
  const route = useRoute(), [page = "", id = "", tab = ""] = route;
  const wide = useMedia("(min-width: 1024px)"), main = useRef<HTMLElement>(null), first = useRef(true);
  const where = `${page}/${page === "vit" || page === "casa" ? id : ""}`;
  useEffect(() => {
    if (first.current) { first.current = false; return; }
    window.scrollTo(0, 0);
    main.current?.focus({ preventScroll: true });
  }, [where]);
  return (
    <div className="app">
      <button className="skip" onClick={() => main.current?.focus()}>Ir para o conteúdo</button>
      <Masthead />
      {wide && <aside className="stage" aria-label="A cidade agora"><TownPane /><TimeBar /></aside>}
      <Nav current={OWNER[page] ?? page} />
      <main ref={main} tabIndex={-1} className={"at-" + (page || "rua")}>
        <Problem />
        {page === "" ? <Street town={!wide} /> : page === "elenco" ? <Cast /> : page === "casa" ? <House id={`casa.${id}`} key={id} /> : page === "vit" ? <Vit id={`vit.${id}`} tab={tab} key={id} />
          : page === "gazeta" ? <Gazette section={id} /> : page === "estacao" ? <Station /> : page === "lab" ? <Lab tab={id} /> : <p className="empty">Essa rua não existe. <a href="#/">Voltar para a cidade</a></p>}
      </main>
      {!wide && <TimeBar />}
      <Decision />
    </div>
  );
}

export function Opening({ error, retry }: { error: string; retry: () => void }) {
  return <div className="opening"><h1>Porto da Lua</h1>{error ? <><p role="alert">{error}</p><button className="primary" onClick={retry}>Tentar de novo</button></> : <p role="status">Acendendo as luzes da cidade…</p>}</div>;
}

function Masthead() {
  const { state: { clock } } = useStore();
  return <header className="masthead"><a href="#/" className="title">Porto da Lua</a><p><span>{clock.weekday}, dia {clock.day}</span><b>{clock.time}</b></p></header>;
}

function Nav({ current }: { current: string }) {
  return <nav className="nav" aria-label="Seções">{NAV.map(([id, name, Icon]) => <a key={id} href={`#/${id}`} aria-current={current === id ? "page" : undefined}><Icon size={22} aria-hidden /><span>{name}</span></a>)}</nav>;
}

function Problem() {
  const { error, dismiss, state } = useStore();
  return <>
    {error && <div className="problem" role="alert"><p>{error}</p><button className="text" onClick={dismiss}>Entendi</button></div>}
    {state.warnings.map((w) => <p key={w} className="problem soft" role="status">{w}</p>)}
  </>;
}

/** The clock of the city. Speeds change how fast time is asked for, never what happens in it. */
export function TimeBar() {
  const { state, speed, setSpeed, busy, send, news, people } = useStore();
  const step = (body: unknown) => { setSpeed(0); void send("advance", body); };
  if (state.pending) return <section className="time waiting" aria-label="Tempo parado"><Face id={state.pending.vit} size={44} link={false} /><p><b>{people.get(state.pending.vit)?.name} precisa decidir</b><span>{state.pending.title}</span></p><button className="primary" onClick={() => window.dispatchEvent(new Event("decidir"))}>Decidir</button></section>;
  return (
    <section className="time" aria-label="Controle do tempo">
      {news[0] && <p className="ticker" aria-live="polite"><a href="#/gazeta">{news[0].text}</a></p>}
      <div>
        <button className="play" onClick={() => setSpeed(speed ? 0 : 1)} aria-label={speed ? "Pausar" : "Deixar o tempo correr"}>{speed ? <Pause aria-hidden /> : <Play aria-hidden />}</button>
        <div className="segmented" role="group" aria-label="Velocidade">{([1, 2, 4] as Speed[]).map((s) => <button key={s} aria-pressed={speed === s} onClick={() => setSpeed(s)}>{s}×</button>)}</div>
        <button disabled={busy && !speed} onClick={() => step({ minutes: 60 })}>+1 hora</button>
        <button disabled={busy && !speed} onClick={() => step({ minutes: 1440 })}>+1 dia</button>
        <button disabled={busy && !speed} className="icon" onClick={() => step({ until: "novidade" })} aria-label="Avançar até a próxima novidade" title="Até a próxima novidade"><FastForward aria-hidden /></button>
      </div>
    </section>
  );
}

/** The illustrated town and whoever is in the chosen place. */
export function TownPane() {
  const { state, people, houses, places } = useStore();
  const [at, setAt] = useState("");
  const here = state.vits.filter((v) => (v.place || v.doing.to || v.home) === at), place = places.get(at), house = houses.get(at);
  const outside = state.vits.filter((v) => !BUILDINGS[v.place || v.doing.to || v.home]).length;
  const company = (p: Person) => { const names = p.doing.with.map((x) => people.get(x)?.name ?? "").filter((n) => n && !p.doing.text.includes(n)); return names.length > 0 && `, com ${list(names)}`; };
  const minute = state.clock.minute, open = !place?.open || (minute >= place.open[0] * 60 && minute < place.open[1] * 60);
  return (
    <div className="town-pane">
      <Town state={state} selected={at} onPlace={setAt} people={people} houses={houses} />
      {outside > 0 && <p className="outside">{outside} pessoas estão em casas fora desta vista. <a href="#/elenco">Ver as casas</a></p>}
      <Sheet open={Boolean(at)} onClose={() => setAt("")} title={place?.name ?? ""} className="place-sheet">
        <p className="quiet">{house ? house.title : place?.open ? `Abre das ${place.open[0]}h às ${place.open[1]}h. ${open ? "Aberto agora." : "Fechado agora."}` : "Sempre aberto."}</p>
        {here.length ? <ul className="who">{here.map((p) => <li key={p.id}><a href={`#/vit/${p.id.slice(4)}`} onClick={() => setAt("")}><Face id={p.id} size={48} link={false} /><span><b>{p.name}</b><small>{p.place ? p.doing.text : `a caminho, ${p.doing.text}`}{company(p)}</small></span></a></li>)}</ul> : <p className="empty">Ninguém por aqui agora.</p>}
        {house && <a className="button" href={`#/casa/${at.slice(5)}`} onClick={() => setAt("")}>Entrar na casa</a>}
        {(at === "lugar.estacao" || at === "lugar.laboratorio") && <a className="button" href="#/estacao" onClick={() => setAt("")}>Ver a situação da estação</a>}
      </Sheet>
    </div>
  );
}

/** A choice the simulation is waiting for. The figures are the person's own inclination, not advice. */
function Decision() {
  const { state: { pending }, people, command, busy } = useStore();
  const [open, setOpen] = useState(false), key = pending ? `${pending.vit}${pending.when.t}${pending.title}` : "";
  useEffect(() => { setOpen(Boolean(key)); }, [key]);
  useEffect(() => { const on = () => setOpen(true); window.addEventListener("decidir", on); return () => window.removeEventListener("decidir", on); }, []);
  const who = pending && people.get(pending.vit);
  if (!pending || !who) return null;
  const scores = pending.options.map((o) => o.score ?? -Infinity), best = Math.max(...scores);
  return (
    <Sheet open={open} onClose={() => setOpen(false)} title={pending.title} className="decision">
      <div className="scene"><Face id={pending.vit} size={92} link={false} />{(pending.cast ?? []).filter((x) => x !== pending.vit).slice(0, 4).map((x) => <Face key={x} id={x} size={52} link={false} />)}</div>
      <p className="lead">{pending.text}</p>
      <ul className="options">{pending.options.map((o) => (
        <li key={o.id}>
          <button disabled={Boolean(o.blocked) || busy} onClick={() => void command("answer", { option: o.id })}><b>{o.label}</b>{o.cost && <span>{o.cost}</span>}{o.blocked && <em>Não dá: {o.blocked}</em>}{!o.blocked && o.score === best && <em>É para onde {who.name} se inclina</em>}</button>
          {o.why.length > 0 && <details className="more"><summary>O que pesa para {who.name}</summary><Reasons items={o.why} total={o.score} /></details>}
        </li>))}
      </ul>
      <button className="text" disabled={busy} onClick={() => void command("answer", {})}>Deixar {who.name} decidir</button>
    </Sheet>
  );
}
