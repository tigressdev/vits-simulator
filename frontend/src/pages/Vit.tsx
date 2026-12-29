import { useState, type CSSProperties } from "react";
import { Hand, ListPlus, Square } from "lucide-react";
import type { Autonomy, Bond, Decision, Impulse, MemoryView, MenuView, PoliticsView, Reason, Secret, VitView } from "../api";
import { useStore, useView } from "../store";
import { Portrait } from "../portrait";
import { Empty, Face, Loading, Meter, More, Moves, Name, Names, NeedRow, Reasons, Reveal, Section, Segmented, Tabs, cr, groupIcon, hour, housePath, list, lower, num, percent, upper, useWhen, weekdayName } from "../ui";

const TABS: [string, string][] = [["", "Hoje"], ["quem", "Quem é"], ["lacos", "Laços"], ["lembrancas", "Lembranças"], ["bolso", "Bolso"], ["porque", "Por quê"]];

export function Vit({ id, tab }: { id: string; tab: string }) {
  const v = useView<VitView>(`vit/${id}`), { houses } = useStore(), h = houses.get(v?.house ?? "");
  if (!v || !h) return <div className="page"><Loading /></div>;
  return (
    <div className="vit" style={{ "--h": h.colors.main, "--hs": h.colors.soft, "--ha": h.colors.accent } as CSSProperties}>
      <header className={"hero " + h.crest}>
        <Portrait look={v.look} age={v.age} colors={h.colors} face={v.face} size={150} label={`Retrato de ${v.name}, ${v.mood}`} bare />
        <div>
          <h1>{v.name}</h1>
          <p>{v.role}, {v.age} anos<br /><a href={housePath(v.house)}>{h.name.startsWith("da casa") ? h.title : `Casa ${h.name}`}</a></p>
          {!v.asleep && <p className="mood">{v.mood}</p>}
        </div>
        <Now v={v} />
      </header>
      <div className="page">
        <Control v={v} />
        <Tabs items={TABS} current={tab} base={`vit/${id.slice(4)}`} label={`Páginas de ${v.name}`} />
        {tab === "" ? <Today v={v} /> : tab === "quem" ? <Who v={v} /> : tab === "lacos" ? <Bonds v={v} /> : tab === "lembrancas" ? <Memories v={v} /> : tab === "bolso" ? <Pocket v={v} /> : <Why v={v} />}
      </div>
    </div>
  );
}

function Now({ v }: { v: VitView }) {
  const { places, people } = useStore(), d = v.doing, end = d.until === null ? "" : clockOf(d.until), others = d.with.filter((x) => !d.text.includes(people.get(x)?.name ?? "?"));
  return <p className="now"><b>{d.text}</b>{others.length > 0 && <>, com <Names ids={others} /></>}<small>{v.place ? places.get(v.place)?.name : "na rua"}{end && `, até ${end}`}{d.ordered && ", a seu pedido"}</small></p>;
}
const clockOf = (t: number) => `${String(Math.floor((t % 1440) / 60)).padStart(2, "0")}:${String(t % 60).padStart(2, "0")}`;

// -- who decides ------------------------------------------------------------------------------------------------------
const HELP: Record<Autonomy, string> = {
  autonomous: "decide tudo sem você. É como as outras pessoas da cidade vivem.",
  hybrid: "cuida da rotina. O tempo para quando a decisão é grande, e a escolha é sua.",
  directed: "só faz o que você mandar. Sem ordem, espera. O corpo ainda cobra emergências.",
};
function Control({ v }: { v: VitView }) {
  const { state, command, people } = useStore(), mine = v.followed;
  return (
    <section className="control" aria-label="Quem decide">
      <Segmented<Autonomy> label={`Quem decide por ${v.name}`} value={mine ? state.autonomy : ""} options={[["autonomous", "Autônomo"], ["hybrid", "Híbrido"], ["directed", "Dirigido"]]} onChange={(autonomy) => void command("autonomy", { autonomy, vit: v.id })} />
      <p>{mine ? <><b>{v.name}</b> {HELP[state.autonomy]}</> : state.focus ? <>Você acompanha <Name id={state.focus} />. Escolha um modo acima para passar a acompanhar {v.name}.</> : <>Escolha um modo para acompanhar {v.name}. {people.size > 1 && "Só uma pessoa por vez."}</>}</p>
    </section>
  );
}

// -- today ----------------------------------------------------------------------------------------------------------------
function Today({ v }: { v: VitView }) {
  const when = useWhen(), { places } = useStore();
  return (
    <>
      <Section title="Como está o corpo"><ul className="needs">{v.needs.map((n) => <NeedRow key={n.id} need={n} />)}</ul></Section>
      <Menu v={v} />
      <Section title="Agenda">
        {v.agenda.length ? <ul className="agenda">{v.agenda.map((a, i) => <li key={i} className={a.declined ? "declined" : ""}><time>{when(a.start)}</time><span><b>{a.label}</b><small>{places.get(a.place)?.name}, até {a.end.time}{a.declined && ". Decidiu não ir"}</small></span></li>)}</ul> : <Empty>Nenhum compromisso marcado.</Empty>}
      </Section>
      <Section title="Como está por dentro" aside="O traço marca o normal desta pessoa">
        <ul className="levels">{v.feelings.map((e) => <li key={e.id}><span>{e.name}</span><Meter value={e.value} start={e.rest} tone="ink" label={e.name} /><small>{shift(e.value - e.rest)}</small></li>)}</ul>
      </Section>
    </>
  );
}
const shift = (d: number) => (Math.abs(d) < 0.05 ? "no normal" : `${Math.abs(d) < 0.15 ? "um pouco" : "bem"} ${d > 0 ? "acima" : "abaixo"}`);

function Menu({ v }: { v: VitView }) {
  const m = useView<MenuView>(`vit/${v.id}/menu`), { state, command, busy } = useStore(), [all, setAll] = useState(false);
  const mine = v.followed && state.autonomy !== "autonomous";
  const order = (o: MenuView["options"][0], now: boolean) => void command("order", { vit: v.id, act: o.act, target: o.target, place: o.place, now });
  return (
    <Section title={mine ? "O que mandar fazer" : "O que passa pela cabeça"} aside={mine ? "Na ordem do que mais atrai" : "Chance de cada escolha, se decidisse agora"}>
      {v.queue.length > 0 && <div className="queue"><p><b>Na fila:</b> {list(v.queue)}.{v.doing.key === "" && " Começa quando o tempo correr."}</p><button className="text" onClick={() => void command("clear_orders", { vit: v.id })}>Limpar</button></div>}
      {mine && v.doing.key !== "" && <button className="text stop" disabled={busy} onClick={() => void command("stop", { vit: v.id })}><Square size={14} aria-hidden /> Parar o que está fazendo</button>}
      {!m ? <Loading what="Pesando as opções" /> : m.busy ? <Empty>{v.name} está {m.busy}. As opções voltam quando isso terminar.</Empty> : (
        <ul className="menu">{m.options.slice(0, all ? 60 : 6).map((o, i) => {
          const Icon = groupIcon(o.group);
          return (
            <li key={i}>
              <Icon size={20} aria-hidden />
              <details><summary><b>{o.label}</b>{!mine && <span className="chance">{percent(o.p)}</span>}</summary><Reasons items={o.why} total={o.score} /></details>
              {mine && <span className="orders"><button disabled={busy} onClick={() => order(o, true)}><Hand size={16} aria-hidden /> Agora</button><button disabled={busy} onClick={() => order(o, false)} aria-label={`Pôr na fila: ${o.label}`} title="Pôr na fila"><ListPlus size={18} aria-hidden /></button></span>}
            </li>);
        })}</ul>)}
      {m && m.options.length > 6 && <button className="text" onClick={() => setAll(!all)}>{all ? "Ver menos" : `Ver as ${m.options.length} opções`}</button>}
      {m && m.blocked.length > 0 && <More label={`O que não dá para fazer agora (${m.blocked.length})`}><ul className="plain">{m.blocked.map(([a, why], i) => <li key={i}><b>{a}</b>: {why}</li>)}</ul></More>}
    </Section>
  );
}

// -- who is this person ------------------------------------------------------------------------------------------------------
function Who({ v }: { v: VitView }) {
  const drives = [...v.drives].sort((a, b) => b.value - a.value);
  return (
    <>
      {v.voice && <blockquote className="voice">{v.voice}</blockquote>}
      {v.bio && <Section title="Biografia"><p className="story">{v.bio}</p>{v.public && <More label="O que a cidade sabe"><p className="story">{v.public}</p></More>}
        <dl className="notes"><div><dt>Contradição</dt><dd>{v.contradiction}</dd></div><div><dt>O que quer da vida</dt><dd>{v.aspiration}</dd></div><div><dt>O que está em aberto</dt><dd>{v.hook}</dd></div>{v.humor && <div><dt>Quando é engraçado</dt><dd>{v.humor}</dd></div>}</dl>
        {v.behind.secret && <Reveal label={`O segredo de ${v.name}`}><p className="story">{v.behind.secret}</p></Reveal>}</Section>}
      {(v.wants.length > 0 || v.fears.length > 0) && <Section title="Quer e teme agora">
        <ul className="wants">{v.wants.map((w, i) => <li key={i} style={{ "--ink": 0.6 + 0.4 * w.weight } as CSSProperties}><q>{w.text}</q>{w.source === "gerado" && <small>nasceu do que viveu</small>}</li>)}</ul>
        {v.fears.length > 0 && <p className="fears">Teme {list(v.fears.map((f) => f.text))}.</p>}
      </Section>}
      <Section title="Temperamento" aside="O traço marca o primeiro dia"><ul className="levels">{v.traits.map((x) => <li key={x.id}><span>{x.name}</span><Meter value={x.value} start={x.start} label={x.name} /><small>{num(x.value * 100)}</small></li>)}</ul>
        <More label="Facetas derivadas"><ul className="levels">{v.facets.map((x) => <li key={x.id}><span>{x.name}</span><Meter value={x.value} label={x.name} /><small>{num(x.value * 100)}</small></li>)}</ul></More></Section>
      <Section title="O que move" aside="Motivações competem entre si"><Drives items={drives.slice(0, 7)} /><More label={`As outras ${drives.length - 7}`}><Drives items={drives.slice(7)} /></More></Section>
      <Images v={v} />
      {v.politics && <Politics v={v} p={v.politics} />}
      <Section title="Fé e corpo">
        <p>{v.faith.community ? <><b>{v.faith.name}</b>. Convicção {num(v.faith.conviction * 100)}, prática {num(v.faith.practice * 100)}, peso da autoridade {num(v.faith.authority * 100)}, tolerância {num(v.faith.tolerance * 100)}.</> : <>Sem comunidade de fé. Tolerância {num(v.faith.tolerance * 100)}.</>}</p>
        <ul className="levels">{v.body.map((x) => <li key={x.id}><span>{x.name}</span><Meter value={x.value} label={x.name} /><small>{num(x.value * 100)}</small></li>)}</ul>
        {(v.diet || v.allergies.length > 0) && <p>{v.diet && `Alimentação: ${v.diet}. `}{v.allergies.length > 0 && `Alergia a ${list(v.allergies)}.`}</p>}
        {v.stats.nights.length > 0 && <p className="quiet">Dorme em média {num(v.stats.sleep_h ?? 0, 1)} horas por noite. Já acordou {v.stats.woken} {v.stats.woken === 1 ? "vez" : "vezes"} com barulho ou preocupação.</p>}
      </Section>
      <Section title="Projeto e marcos"><p><b>{upper(v.project.name)}</b></p><Meter value={v.project.progress} label="Avanço do projeto" /><p className="quiet">{percent(v.project.progress)} pronto, {v.project.sessions} {v.project.sessions === 1 ? "sessão" : "sessões"} de trabalho.</p>
        {v.milestones.length > 0 && <ul className="milestones">{v.milestones.map((m, i) => <li key={i} className={m.done ? "done" : ""}>{m.text}{m.done ? <small>dia {String(m.done)}</small> : <small>ainda não</small>}</li>)}</ul>}
        {v.stats.lessons.length > 0 && <More label="O que a vida mudou"><ul className="plain">{v.stats.lessons.map(([d, t], i) => <li key={i}>dia {d}: {t}</li>)}</ul></More>}
        {v.education && <p className="quiet">Formação: {v.education}.</p>}</Section>
      <p className="quiet center">{num(v.stats.decisions)} decisões próprias em {num(v.stats.days, 1)} dias de história.</p>
    </>
  );
}
function Drives({ items }: { items: VitView["drives"] }) {
  return <ul className="levels">{items.map((d) => <li key={d.id}><span>{d.name}</span><Meter value={d.value} start={d.start} tone="house" label={d.name} /><small>{d.satiation > 0.6 ? "saciada" : d.satiation < 0.2 ? "com sede" : "em parte"}</small></li>)}</ul>;
}

/** Three marks per quality: what the person believes, does, and seems to others. They are allowed to disagree. */
function Images({ v }: { v: VitView }) {
  return (
    <Section title="Três versões da mesma pessoa" aside={`${v.observers} ${v.observers === 1 ? "pessoa a observa" : "pessoas a observam"}`}>
      <p className="legend"><span><i className="believes" />acredita ser</span><span><i className="acts" />faz de fato</span><span><i className="seems" />parece aos outros</span></p>
      <ul className="images">{v.image.map((m) => {
        const gap = m.believes - m.acts;
        return <li key={m.id}><span>{m.name}</span><div role="img" aria-label={`${m.name}: acredita ${num(m.believes * 100)}, faz ${num(m.acts * 100)}, parece ${m.seems === null ? "sem opinião" : num(m.seems * 100)}`}><i className="line" style={{ left: `${Math.min(m.believes, m.acts, m.seems ?? 1) * 100}%`, right: `${100 - Math.max(m.believes, m.acts, m.seems ?? 0) * 100}%` }} /><i className="believes" style={{ left: `${m.believes * 100}%` }} /><i className="acts" style={{ left: `${m.acts * 100}%` }} />{m.seems !== null && <i className="seems" style={{ left: `${m.seems * 100}%` }} />}</div><small>{Math.abs(gap) < 0.12 ? "se conhece bem" : gap > 0 ? "acha que é mais" : "acha que é menos"}</small></li>;
      })}</ul>
    </Section>
  );
}

function Politics({ v, p }: { v: VitView; p: PoliticsView }) {
  const { cat } = useStore();
  return (
    <Section title="Política" aside={`Engajamento ${num(p.engagement * 100)} de 100`}>
      <ul className="axes">{p.axes.map((a) => <li key={a.id}><b>{a.name}</b><div role="img" aria-label={`${a.name}: ${num(a.value, 2)} entre ${a.poles[0]} e ${a.poles[1]}`}><i style={{ left: `${50 + a.value * 50}%` }} /></div><small>{a.poles[0]}</small><small>{a.poles[1]}</small></li>)}</ul>
      <p>Sobre a estação, hoje prefere <b>{cat.options[p.leaning]?.toLowerCase()}</b>{p.margin < 0.25 ? ", por pouco" : p.margin > 1.2 ? ", sem dúvida" : ""}.{p.voted && ` Na última votação, votou em ${cat.options[p.voted]?.toLowerCase()}.`}</p>
      {p.options.map((o) => <More key={o.id} label={`${o.name}: o que pesa`}><Reasons items={o.parts} total={o.u} />{o.money.length > 0 && <><h3>No bolso</h3><Reasons items={o.money} /></>}{o.facts.length > 0 && <><h3>O que sabe</h3><Reasons items={o.facts.map((f): Reason => ({ label: f.title, v: f.v }))} /></>}</More>)}
      <More label={`O que leva ${v.name} às urnas, ou não`}><Reasons items={p.turnout} max={12} /></More>
    </Section>
  );
}

// -- bonds ------------------------------------------------------------------------------------------------------------------------
const DIMS = ["affection", "trust", "attraction", "admiration", "respect", "resentment", "familiarity"];
function Bonds({ v }: { v: VitView }) {
  const bonds = useView<Bond[]>(`vit/${v.id}/lacos`), [all, setAll] = useState(false);
  if (!bonds) return <Loading />;
  const f = v.family;
  return (
    <>
      {(f.parents.length > 0 || f.children.length > 0 || f.siblings.length > 0 || f.partner) && <Section title="Família"><dl className="family">
        {f.partner && <div><dt>Par</dt><dd><Face id={f.partner} size={48} /><Name id={f.partner} /></dd></div>}
        {([["Pais", f.parents], ["Irmãos", f.siblings], ["Filhos", f.children]] as [string, string[]][]).filter(([, ids]) => ids.length > 0).map(([k, ids]) => <div key={k}><dt>{k}</dt><dd>{ids.map((i) => <span key={i}><Face id={i} size={48} /><Name id={i} /></span>)}</dd></div>)}
      </dl>{f.note && <p className="quiet">{upper(f.note)}{/[.!?]$/.test(f.note) ? "" : "."}</p>}</Section>}
      <Section title="Vínculos" aside="Cada lado sente à sua maneira"><ul className="bonds">{bonds.slice(0, all ? 99 : 8).map((b) => <BondCard key={b.id} v={v} b={b} />)}</ul>{bonds.length > 8 && <button className="text" onClick={() => setAll(!all)}>{all ? "Ver menos" : `Ver os ${bonds.length} vínculos`}</button>}</Section>
    </>
  );
}
function BondCard({ v, b }: { v: VitView; b: Bond }) {
  const { people, cat } = useStore(), when = useWhen(), other = people.get(b.id);
  if (!other) return null;
  return (
    <li>
      <Face id={b.id} size={64} tab="lacos" />
      <div>
        <h3><Name id={b.id} tab="lacos" />{b.kin && <small>{b.kin}</small>}{b.agreement && <small className="stamp">{b.agreement}</small>}</h3>
        <p><b>{v.name}</b> {b.words.length ? list(b.words) : "não tem opinião formada"}.</p>
        <p><b>{other.name}</b> {b.back_words.length ? list(b.back_words) : "não tem opinião formada"}.</p>
        {b.note && <p className="quiet">{upper(b.note)}.</p>}
        <More label="Medidas dos dois lados"><table className="mirror"><thead><tr><th>{v.name}</th><th aria-label="Dimensão" /><th>{other.name}</th></tr></thead><tbody>{DIMS.filter((d) => d !== "attraction" || (v.age >= 18 && other.age >= 18)).map((d) => <tr key={d}><td><i style={{ width: `${Math.abs(b.to[d]) * 70}%` }} className={b.to[d] < 0 ? "neg" : ""} />{num(b.to[d] * 100)}</td><th>{cat.names[d]}</th><td><i style={{ width: `${Math.abs(b.back[d]) * 70}%` }} className={b.back[d] < 0 ? "neg" : ""} />{num(b.back[d] * 100)}</td></tr>)}</tbody></table>{b.last && <p className="quiet">Último encontro: {when(b.last)}. {b.times} no total.</p>}</More>
      </div>
    </li>
  );
}

// -- memories ----------------------------------------------------------------------------------------------------------------------
function Memories({ v }: { v: VitView }) {
  const items = useView<MemoryView[]>(`vit/${v.id}/lembrancas`), secrets = useView<Secret[]>(`vit/${v.id}/segredos`), when = useWhen(), [n, setN] = useState(10);
  if (!items || !secrets) return <Loading />;
  return (
    <>
      <Section title="O que ficou na memória" aside="Tinta forte: lembrança nítida">
        {items.length ? <ul className="memories">{items.slice(0, n).map((m) => (
          <li key={m.id} style={{ "--ink": 0.62 + 0.38 * m.salience } as CSSProperties} className={m.valence > 0.15 ? "good" : m.valence < -0.15 ? "bad" : ""}>
            <p>{m.text}</p>
            <small>{m.t < 0 || m.ago_days > 60 ? "antes do começo desta história" : m.when ? when(m.when) : ""}{m.about.length > 0 && <> · sobre <Names ids={m.about} /></>}</small>
            <small>{m.valence > 0.15 ? "boa" : m.valence < -0.15 ? "ruim" : "neutra"}, {percent(m.salience)} nítida{m.recalled > 0 && `, voltou ${m.recalled} ${m.recalled === 1 ? "vez" : "vezes"} à cabeça numa decisão`}{m.confidence < 0.95 && `, certeza ${percent(m.confidence)}`}{m.witnesses.length > 0 && <>. Também viu: <Names ids={m.witnesses} /></>}</small>
          </li>))}</ul> : <Empty>Nada marcante ainda.</Empty>}
        {items.length > n && <button className="text" onClick={() => setN(n + 20)}>Ver mais lembranças</button>}
      </Section>
      <Section title={`O que ${v.name} sabe`} aside="Ninguém sabe tudo">
        {secrets.length ? <ul className="facts">{secrets.map((s) => <li key={s.id}><h3>{s.title}{s.public ? <small className="stamp">público</small> : <small className="stamp dark">segredo</small>}</h3>{s.public ? <p>{s.text}</p> : <Reveal label="Ler"><p>{s.text}</p></Reveal>}<small>{s.how}{s.from && s.from !== v.id && <>, por <Name id={s.from} /></>}, certeza {percent(s.confidence)}{s.told.length > 0 && <>. Contou a <Names ids={s.told} /></>}</small></li>)}</ul> : <Empty>{v.name} ainda não sabe de nada que a cidade não saiba.</Empty>}
      </Section>
    </>
  );
}

// -- pocket --------------------------------------------------------------------------------------------------------------------------
function Pocket({ v }: { v: VitView }) {
  const { places } = useStore(), when = useWhen(), p = v.purse, j = p.job;
  return (
    <>
      <Section title="No bolso"><dl className="figures"><div><dt>Carteira</dt><dd>{cr(p.wallet)}</dd></div>{p.vitcoin > 0 && <div><dt>Vitcoin</dt><dd>{num(p.vitcoin, 3)}</dd><small>vale {cr(p.vitcoin_value)} hoje</small></div>}<div><dt>Põe na casa</dt><dd>{percent(p.share)}</dd><small>do que recebe</small></div>{p.pension > 0 && <div><dt>Pensão</dt><dd>{cr(p.pension)}</dd><small>por dia</small></div>}</dl></Section>
      <Section title="Trabalho">{j ? <p><b>{j.title}</b>{j.active ? "" : " (parado)"}, {j.employer}. {j.days.length === 7 ? "Todos os dias" : list(j.days.map(weekdayName))}, das {hour(j.start)} às {hour(j.end)}, em {places.get(j.place)?.name}. {j.stall ? "Ganha o que a banca vender." : <>Recebe {cr(j.wage)} por dia.</>}</p> : <Empty>{v.age < 18 ? "Estuda." : v.age >= 66 ? "Já se aposentou." : "Sem emprego fixo."}</Empty>}</Section>
      {p.debts.length > 0 && <Section title="Contas em aberto"><ul className="bills">{p.debts.map((d) => <li key={d.id} className={d.late ? "late" : ""}><span><b>{d.reason}</b><small>{d.owes ? `deve a ${d.creditor}` : `${d.debtor} deve`}, vence {when(d.due)}</small></span><em>{cr(d.amount)}</em>{d.late && <strong>vencida</strong>}</li>)}</ul></Section>}
      <Section title="Extrato"><Moves items={p.moves} /></Section>
      <Section title="Desde o começo">{Object.keys(p.flows).length ? <table><tbody>{Object.entries(p.flows).map(([k, x]) => <tr key={k}><td>{k}</td><td>{cr(x)}</td></tr>)}</tbody></table> : <Empty>Nada até agora.</Empty>}</Section>
    </>
  );
}

// -- why -----------------------------------------------------------------------------------------------------------------------------
const STRATEGY: Record<string, string> = { mista: "sorteia entre as melhores opções, com uma pequena chance de experimentar algo quase tão bom", softmax: "sorteia entre as melhores opções, na proporção da nota", max: "fica sempre com a maior nota" };
function Why({ v }: { v: VitView }) {
  const items = useView<Decision[]>(`vit/${v.id}/decisoes`), impulses = useView<Impulse[]>(`vit/${v.id}/impulsos`);
  if (!items) return <Loading />;
  return (
    <>
      <p className="quiet">Cada escolha recebe uma nota, e a nota é a soma das linhas. {v.name} {STRATEGY[v.choice.strategy]}.</p>
      {items.length ? <ol className="decisions">{items.slice(0, 24).map((d, i) => <DecisionReceipt key={`${d.t}-${d.kind}-${d.act ?? d.title}`} d={d} open={i === items.findIndex((x) => x.kind !== "resposta")} name={v.name} />)}</ol> : <Empty>Nenhuma decisão registrada ainda. Deixe o tempo correr um pouco.</Empty>}
      {impulses && impulses.length > 0 && <Section title="Vontades que se acumulam" aside="Relógios de Weibull">
        <ul className="impulses">{impulses.map((c) => <li key={c.id}><h3>{c.name}{c.urge > 0.05 && <small className="stamp">acesa</small>}</h3><Meter value={Math.min(1, c.accumulated / c.threshold)} tone="house" label={`Acúmulo de ${c.name}`} /><p className="quiet">{c.paused ? "Parada agora. " : ""}Chance de surgir nas próximas {num(c.horizon_h)} horas: {percent(c.p_next)}. Já surgiu {c.fired} {c.fired === 1 ? "vez" : "vezes"}.</p>
          <More label="As contas"><table><tbody><tr><td>Intensidade agora</td><td>{num(c.intensity_per_h, 4)} por hora</td></tr><tr><td>Efeito do momento</td><td>× {num(c.multiplier, 2)}</td></tr><tr><td>Acúmulo e limite sorteado</td><td>{num(c.accumulated, 2)} de {num(c.threshold, 2)}</td></tr><tr><td>Chance de já ter surgido a esta altura</td><td>{percent(c.p_cumulative)}</td></tr><tr><td>Forma e escala</td><td>{num(c.shape, 1)} e {num(c.scale_h)} h</td></tr></tbody></table><Reasons items={c.terms} /></More></li>)}</ul></Section>}
    </>
  );
}
/** One line with what weighed most, for whoever will not open the whole account. */
function Gist({ why }: { why: Reason[] }) {
  const say = (xs: Reason[]) => list(xs.map((r) => lower(r.label)));
  const pro = why.filter((r) => r.v >= 0.15).slice(0, 2), con = why.filter((r) => r.v <= -0.15).slice(0, 1);
  if (!pro.length && !con.length) return null;
  return <p className="gist">{pro.length > 0 && <>Pesou a favor: {say(pro)}. </>}{con.length > 0 && <>Contra: {say(con)}.</>}</p>;
}
export function DecisionReceipt({ d, open, name }: { d: Decision; open: boolean; name: string }) {
  const when = useWhen(), { people } = useStore();
  if (d.kind === "resposta") return <li className="receipt answer"><header><time>{when(d.when)}</time><h3>{people.get(d.who ?? "")?.name} propôs: {lower(d.label ?? "")}</h3><p>{name} {d.yes ? "aceitou" : "recusou"}. A chance de aceitar era {percent(d.p ?? 0)}.</p></header><More open={open} label="A conta da resposta"><Reasons items={d.why ?? []} /></More></li>;
  if (d.kind === "cena") return (
    <li className="receipt scene"><header><time>{when(d.when)}</time><h3>{d.title}</h3><p>{d.text}</p></header>
      <ul className="picks">{d.options?.map((o) => <li key={o.id} className={o.id === d.pick ? "on" : ""}><More open={open && o.id === d.pick} label={<>{o.label}{o.p !== undefined && <span className="chance">{percent(o.p)}</span>}</>}>{o.blocked ? <p>Não dava: {o.blocked}</p> : <Reasons items={o.why ?? []} total={o.score} />}</More></li>)}</ul>
      <footer>{d.by === "vit" ? `${name} decidiu` : "Você decidiu"}</footer></li>);
  const others = d.others ?? [], blocked = d.blocked ?? [];
  return (
    <li className="receipt"><header><time>{when(d.when)}</time><h3>{d.label}</h3><p>{d.by === "jogador" ? "A seu pedido" : d.critical !== null && d.critical !== undefined ? "Emergência do corpo" : `Chance de ${percent(d.p ?? 0)} entre ${d.n} opções`}</p><Gist why={d.why ?? []} /></header>
      <More open={open} label="Ver a conta">
        <Reasons items={d.why ?? []} total={d.score} />
        {others.length > 0 && <><h4>O que deixou de lado</h4><ul className="picks">{others.map((o, i) => <li key={i}><More label={<>{o.label}<span className="chance">{percent(o.p)}</span></>}><Reasons items={o.why} total={o.score} /></More></li>)}</ul></>}
        {blocked.length > 0 && <More label={`O que não dava para fazer (${blocked.length})`}><ul className="plain">{blocked.map(([a, w], i) => <li key={i}><b>{a}</b>: {w}</li>)}</ul></More>}
      </More></li>);
}
