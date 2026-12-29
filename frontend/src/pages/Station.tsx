import type { StationView } from "../api";
import { useMedia, useStore, useView } from "../store";
import { skyColor } from "../town";
import { Empty, Face, Faces, Lines, Loading, Meter, Names, OPTION_COLOR, Section, cr, hour, num, percent, useWhen, weekdayName } from "../ui";

type Option = keyof typeof OPTION_COLOR;
const ORDER: Option[] = ["cooperativa", "concessao", "adiamento"];

export function Station() {
  const s = useView<StationView>("station"), { state } = useStore(), when = useWhen();
  if (!s) return <div className="page"><Loading /></div>;
  const left = s.vote_day - state.clock.day, name = (o: string) => s.options.find((x) => x.id === o)?.name ?? (o === "empate" ? "Empate" : o);
  const open = s.state !== "decidida";
  return (
    <div className="page station">
      <header className="page-title"><h1>Estação da Lua</h1><p>{s.regime !== "atual" ? <>Hoje funciona como <b>{name(s.regime).toLowerCase()}</b>. </> : null}{open ? left > 0 ? `A cidade vota em ${left} ${left === 1 ? "dia" : "dias"}.` : "A votação é hoje." : `A cidade decidiu: ${name(s.result).toLowerCase()}.`}</p></header>
      <Crack s={s} />
      <Section title="O que está em jogo" aside={open ? `Dia ${s.vote_day}, das ${hour(s.vote_hours[0])} às ${hour(s.vote_hours[1])}` : undefined}>
        <ul className="ballot">{s.options.map((o) => <li key={o.id} className={s.result === o.id && !open ? "won" : ""} style={{ "--o": OPTION_COLOR[o.id] } as React.CSSProperties}><i aria-hidden /><div><h3>{o.name}</h3><p>{o.text}</p></div></li>)}</ul>
      </Section>
      {s.history.length > 0 && <Section title="As urnas">{[...s.history].reverse().map((h) => <div key={h.t} className="count"><p><b>{name(h.result)}</b>, {when(h.when)}. Votaram {percent(h.turnout)} dos {s.eligible} adultos.</p><Split votes={h.votes} name={name} /></div>)}</Section>}
      <Section title={open ? "Como a cidade se inclina" : "Se a votação fosse hoje"} aside="O que cada adulto prefere agora">
        <Lines title="Preferência por dia" x={s.polls.map((p) => p.day)} format={(v) => num(v)} series={ORDER.map((o) => ({ id: o, name: name(o).toLowerCase(), color: OPTION_COLOR[o], dash: o === "concessao", values: s.polls.map((p) => p[o]) }))} />
        <div className="camps">{ORDER.map((o) => { const them = s.leaning.filter((x) => x.option === o); return them.length > 0 && <div key={o} style={{ "--o": OPTION_COLOR[o] } as React.CSSProperties}><h3><i aria-hidden />{name(o)} <small>{them.length}</small></h3><p>{them.map((x) => <span key={x.id} className={x.margin < 0.25 ? "unsure" : ""} title={x.margin < 0.25 ? "por pouco" : "convicto"}><Face id={x.id} size={42} tab="quem" /></span>)}</p></div>; })}</div>
        <p className="quiet">Retratos claros: a pessoa está quase em dúvida. Preferir não é votar: o comparecimento depende de engajamento, trabalho, cansaço e do exemplo dos próximos.</p>
      </Section>
      <Section title="Assembleias">{s.assemblies.length ? <ol className="assemblies">{[...s.assemblies].reverse().map((a, i) => <li key={i}><h3>{when(a.when)}, {a.present} pessoas</h3><Split votes={a.split} name={name} />{a.speakers.length > 0 && <p>Falaram: <Names ids={a.speakers} />.</p>}{a.revealed.length > 0 && <p>Veio a público: {a.revealed.join("; ")}.</p>}</li>)}</ol> : <Empty>A primeira assembleia ainda não aconteceu.</Empty>}</Section>
      {s.facts.length > 0 && <Section title="O que já se sabe em público"><ul className="facts">{s.facts.map((f) => <li key={f.id}><h3>{f.title}</h3><p>{f.text}</p><small>{when(f.when)}</small></li>)}</ul></Section>}
      <Section title="Comunidades"><ul className="communities">{s.communities.map((c) => <li key={c.id}><h3>{c.name}</h3><p>{c.creed}</p><small>{c.rite.label}: {weekdayName(c.rite.weekday)}, das {hour(c.rite.start)} às {hour(c.rite.end)}. Caixa: {cr(c.cash)}.</small>{c.members.length > 0 && <Faces ids={c.members} size={32} max={9} />}</li>)}</ul></Section>
      <Section title="Quem cuida da cidade">
        <table><thead><tr><th>Instituição</th><th>Decide</th><th>Caixa</th></tr></thead><tbody>{s.institutions.map((i) => <tr key={i.id}><td>{i.name}</td><td>{i.decides.join("; ")}</td><td>{cr(i.cash)}</td></tr>)}</tbody></table>
        <Lines title="Vitcoin, a moeda fictícia" x={s.market.history.map((_, i) => i + 1)} format={cr} zero={false} height={120} series={[{ id: "v", name: "preço", color: "#3f5da3", values: s.market.history }]} />
        <p className="quiet">Preço da comida hoje: {num(s.market.food, 2)} vezes o normal. O Vitcoin só existe aqui dentro e não usa cotação real.</p>
      </Section>
    </div>
  );
}

/** The crack at scale on a ruler, next to the mark where the north wing closes. The sky shows through it. */
function Crack({ s }: { s: StationView }) {
  const { state: { clock: { light } } } = useStore(), sky = skyColor(light, 0), W = useMedia("(min-width: 640px)") ? 800 : 340;
  const max = Math.max(s.closing, s.crack) * 1.12, x = (mm: number) => 12 + (mm / max) * (W - 24), fixed = s.repair >= 1, right = x(s.crack);
  const stars = [[22, 22], [58, 60], [40, 88], [92, 30], [116, 74], [166, 40], [214, 84], [262, 26], [318, 62], [372, 34], [430, 80]], clouds = [30, 236, 410].filter((c) => c + 56 < right);
  return (
    <figure className="crack">
      <svg viewBox={`0 0 ${W} 150`} role="img" aria-label={`Rachadura de ${num(s.crack, 1)} milímetros. A ala fecha com ${num(s.closing)}.`}>
        <rect x="0" y="0" width={W} height="106" fill="#d79a6c" /><g stroke="#8a4f34" strokeWidth="1" opacity=".55">{Array.from({ length: 7 }, (_, r) => <g key={r}><path d={`M0 ${r * 16 + 9}H${W}`} />{Array.from({ length: Math.ceil(W / 42) }, (_, i) => <path key={i} d={`M${i * 42 + (r % 2) * 21} ${r * 16 + 9}v16`} />)}</g>)}</g>
        {!fixed && <path d={(() => { const w = right - 12, j = [0, 5, -4, 6, -2, 4, 0]; return `M12 0${j.map((d, i) => `L${12 + d} ${(i * 106) / 6}`).join("")}${[...j].reverse().map((d, i) => `L${12 + w + d * 0.7} ${106 - (i * 106) / 6}`).join("")}Z`; })()} fill={sky} stroke="#1b2a28" strokeWidth="2.6" strokeLinejoin="round" />}
        {!fixed && light < 0.3 && <g fill="#f7efd2">{stars.filter(([a]) => a < right - 14).map(([a, b]) => <circle key={a} cx={a} cy={b} r="1.6" />)}</g>}
        {!fixed && light >= 0.3 && clouds.map((c, i) => <path key={c} d={`M${c} ${i % 2 ? 40 : 66}q9-13 19-3q9-7 16 3z`} fill="#fffaf0" stroke="#1b2a28" strokeWidth="1.2" />)}
        <path d={`M${x(s.closing)} 0V112`} stroke="#fffaf0" strokeWidth="2.4" strokeDasharray="6 4" /><text x={x(s.closing) - 5} y="16" textAnchor="end" className="on-wall">fecha a ala</text>
        <rect x="0" y="106" width={W} height="44" fill="#f0d58c" stroke="#1b2a28" strokeWidth="1.4" />
        {Array.from({ length: Math.floor(max) + 1 }, (_, i) => <path key={i} d={`M${x(i)} 106v${i % 5 ? 8 : 15}`} stroke="#1b2a28" strokeWidth="1.2" />)}{Array.from({ length: Math.floor(max / 5) + 1 }, (_, i) => <text key={i} x={x(i * 5)} y="136" textAnchor="middle" className="rule">{i * 5}</text>)}<text x={W - 6} y="143" textAnchor="end" className="rule">mm</text>
      </svg>
      <figcaption><p><b>{fixed ? "Consertada" : `${num(s.crack, 1)} mm`}</b>{fixed ? " A ala norte está inteira." : ` Começou com ${num(s.crack_start)} mm e cresce ${num(s.growth, 2)} por dia.`}{s.closed && " A ala está fechada."}</p>
        <div><span>Obra</span><Meter value={s.repair} tone="good" label="Obra concluída" /><small>{percent(s.repair)}, {cr(s.spent)} em material. {s.repair < 1 && s.hours >= 0.05 && `${num(s.hours, 1)} horas de mutirão esperam material. `}Fundo da obra: {cr(s.fund)}.</small></div></figcaption>
    </figure>
  );
}

function Split({ votes, name }: { votes: Partial<Record<Option, number>>; name: (o: string) => string }) {
  const total = ORDER.reduce((n, o) => n + (votes[o] ?? 0), 0);
  if (!total) return null;
  return <div className="split"><div aria-hidden>{ORDER.map((o) => (votes[o] ?? 0) > 0 && <i key={o} style={{ flexGrow: votes[o], background: OPTION_COLOR[o] }} />)}</div><p>{ORDER.map((o) => <span key={o}><i style={{ background: OPTION_COLOR[o] }} />{name(o)} <b>{votes[o] ?? 0}</b></span>)}</p></div>;
}
