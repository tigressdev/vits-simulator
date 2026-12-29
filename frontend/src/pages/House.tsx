import type { CSSProperties } from "react";
import { TriangleAlert } from "lucide-react";
import type { HouseView, Thing } from "../api";
import { useStore, useView } from "../store";
import { Crest } from "../town";
import { Empty, Face, Lines, Loading, Meter, More, Moves, Name, Names, Reveal, Section, cr, num, thingIcon, useWhen, vitPath } from "../ui";

export function House({ id }: { id: string }) {
  const h = useView<HouseView>(`house/${id}`);
  if (!h) return <div className="page"><Loading /></div>;
  const home = h.home.length;
  return (
    <div className="house" style={{ "--h": h.colors.main, "--hs": h.colors.soft, "--ha": h.colors.accent } as CSSProperties}>
      <header className={"banner " + h.crest}>
        <Crest name={h.crest} colors={h.colors} size={76} />
        <div><p>{h.title}</p><h1>{h.name.startsWith("da casa") ? h.title : `Casa ${h.name}`}</h1></div>
        {h.quote && <blockquote>{h.quote}<cite><Name id={h.quote_by} /></cite></blockquote>}
      </header>
      <div className="page">
        <Section title="Quem mora aqui" aside={home === 0 ? "Casa vazia agora" : home === 1 ? "1 pessoa em casa" : `${home} em casa agora`}>
          <Generations house={h} />
        </Section>
        {h.biography && <Section title="A história da casa">
          {h.conflict && <p className="pull">{h.conflict}</p>}
          <p className="story">{h.biography}</p>
          <More label="O que a cidade conta"><p className="story">{h.public_history}</p></More>
          <More label="O dia a dia"><p className="story">{h.everyday}</p></More>
          <Reveal label="O segredo da casa"><p className="story">{h.behind.secret}</p></Reveal>
        </Section>}
        <Money house={h} />
        <Things house={h} />
        {h.no_bed.length > 0 && <p className="problem soft"><TriangleAlert size={18} aria-hidden /> <span><Names ids={h.no_bed} /> {h.no_bed.length > 1 ? "dormem" : "dorme"} sem cama própria. O sono rende menos.</span></p>}
      </div>
    </div>
  );
}

function Generations({ house: h }: { house: HouseView }) {
  const { people } = useStore(), rows = [...new Set(h.tree.map((x) => x.generation))].sort();
  return (
    <div className="tree">{rows.map((g) => <ul key={g} aria-label={`Geração ${g + 1}`}>{h.tree.filter((x) => x.generation === g).map((x) => {
      const p = people.get(x.id);
      return p && <li key={x.id}><a href={vitPath(x.id)}><Face id={x.id} size={76} link={false} /><b>{p.name}</b><small>{p.age} anos</small></a>{x.parents.length > 0 && <small className="kin">de <Names ids={x.parents} /></small>}</li>;
    })}</ul>)}</div>
  );
}

function Money({ house: h }: { house: HouseView }) {
  const when = useWhen(), x = h.history.map((d) => d.day);
  const income = Object.entries(h.flows).filter(([, v]) => v > 0), spent = Object.entries(h.flows).filter(([, v]) => v < 0);
  return (
    <Section title="Caderno de contas" aside={h.crisis ? "Em crise" : h.state}>
      <dl className="figures">
        <div><dt>Na caixa</dt><dd>{cr(h.cash)}</dd><small>{h.days_of_cash >= 60 ? "folga de meses" : h.days_of_cash < 1 ? "não cobre um dia" : `cobre ${num(h.days_of_cash)} dias`}</small></div>
        <div><dt>Deve</dt><dd>{cr(h.debt)}</dd><small>{h.debts.some((d) => d.late) ? "há conta vencida" : h.debt > 0 ? "ainda no prazo" : "nada em aberto"}</small></div>
        <div><dt>Despensa</dt><dd>{num(h.pantry)} <span>porções</span></dd><small>meta: {num(h.pantry_goal)}{h.portions > 0 && h.dish && ` · ${h.portions} de ${h.dish} no fogão`}</small></div>
        <div><dt>Custo de um dia</dt><dd>{cr(h.expected_cost)}</dd><small>comida, contas e taxa</small></div>
      </dl>
      <Lines title="Caixa e dívidas" x={x} format={cr} series={[{ id: "cash", name: "caixa", color: "#008a72", values: h.history.map((d) => d.cash) }, { id: "debt", name: "dívida", color: "#c24a2c", values: h.history.map((d) => d.debt), dash: true }]} />
      {h.debts.length > 0 && <ul className="bills">{h.debts.map((d) => <li key={d.id} className={d.late ? "late" : ""}><span><b>{d.reason}</b><small>{d.owes ? `para ${d.creditor}` : `${d.debtor} deve à casa`}, vence {when(d.due)}</small></span><em>{cr(d.amount)}</em>{d.late && <strong>vencida</strong>}</li>)}</ul>}
      <div className="two">
        <Flow title="De onde veio" items={income} /><Flow title="Para onde foi" items={spent} />
      </div>
      <More label="Últimos movimentos"><Moves items={h.moves} /></More>
      <More label="Patrimônio">
        <table><tbody><tr><td>Caixa e bolsos</td><td>{cr(h.net.cash + h.net.purses)}</td></tr><tr><td>Móveis e objetos</td><td>{cr(h.net.things)}</td></tr><tr><td>Imóvel</td><td>{cr(h.net.property)}</td></tr><tr><td>Dívidas</td><td>{cr(-h.net.debt)}</td></tr><tr className="sum"><td>Total</td><td>{cr(h.net.net)}</td></tr></tbody></table>
        {h.assets_note && <p className="quiet">{h.wealth_origin && `Origem: ${h.wealth_origin}. `}{h.assets_note}</p>}
      </More>
    </Section>
  );
}
function Flow({ title, items }: { title: string; items: [string, number][] }) {
  return <div><h3>{title}</h3>{items.length ? <table><tbody>{items.map(([k, v]) => <tr key={k}><td>{k}</td><td>{cr(Math.abs(v))}</td></tr>)}</tbody></table> : <Empty>Nada até agora.</Empty>}</div>;
}

function Things({ house: h }: { house: HouseView }) {
  const groups = new Map<string, Thing[]>();
  for (const t of h.things) { const k = `${t.type}${t.used_by.length ? t.id : ""}`; groups.set(k, [...(groups.get(k) ?? []), t]); }
  return (
    <Section title="Coisas da casa" aside={`Arrumação: ${h.tidy} de 100`}>
      <ul className="things">{[...groups.values()].map((g) => {
        const t = g[0], Icon = thingIcon(t.icon), broken = g.filter((x) => x.broken).length;
        return (
          <li key={t.id} className={broken ? "broken" : ""}>
            <Icon size={26} aria-hidden />
            <div><b>{t.name}{g.length > 1 && ` × ${g.length}`}</b><small>{t.used_by.length > 0 ? <>de <Names ids={t.used_by} /> · </> : null}{t.quality === 1 ? "qualidade comum" : t.quality > 1 ? "acima do comum" : "abaixo do comum"}</small>{t.note && <small>{t.note}</small>}</div>
            {t.wear !== null && <div className="wear"><Meter value={Math.max(...g.map((x) => x.wear ?? 0))} tone="mid" label={`Desgaste de ${t.name}`} /><small>{broken ? `${broken > 1 ? broken + " quebrados" : "quebrado"}, conserto ${cr(t.repair ?? 0)}` : "desgaste"}</small></div>}
          </li>);
      })}</ul>
    </Section>
  );
}
