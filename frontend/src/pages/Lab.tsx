import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { Dices, Download, FileUp, Play, RotateCcw, Save as SaveIcon, Trash2 } from "lucide-react";
import { get, post, type Chart, type Comparison, type Decision, type Dist, type Experiment, type LabView, type Lives, type LivesForm, type Param, type Save, type SeedView, type VitView } from "../api";
import { useJob, useStore, useView } from "../store";
import { Empty, Face, Loading, Meter, More, Name, Section, Segmented, Tabs, cr, num, percent, span, upper, useWhen, vitPath } from "../ui";
import { DecisionReceipt } from "./Vit";
import { Brief } from "./Street";

const TABS: [string, string][] = [["", "Mundo"], ["pessoa", "Pessoa"], ["decisoes", "Decisões"], ["comparar", "Lite × Deep"], ["experimentos", "Experimentos"], ["modelo", "Modelo"], ["historias", "Histórias"], ["vidas", "Duas vidas"]];

export function Lab({ tab }: { tab: string }) {
  return (
    <div className="page lab">
      <header className="page-title"><h1>Laboratório</h1><p>A bancada por trás da cidade. Tudo aqui mexe na simulação de verdade.</p></header>
      <Tabs items={TABS} current={tab} base="lab" label="Bancadas" />
      {tab === "" ? <World /> : tab === "pessoa" ? <Person /> : tab === "decisoes" ? <Decisions /> : tab === "comparar" ? <Compare /> : tab === "experimentos" ? <Experiments /> : tab === "modelo" ? <Model /> : tab === "vidas" ? <TwoLives /> : <Stories />}
    </div>
  );
}

/** Two taps for whatever cannot be undone. */
function Sure({ children, ask, onYes, disabled, label }: { children: ReactNode; ask: string; onYes: () => void; disabled?: boolean; label?: string }) {
  const [open, setOpen] = useState(false);
  return open ? <span className="sure" role="alertdialog" aria-label={ask}><span>{ask}</span><button type="button" className="danger" onClick={() => { setOpen(false); onYes(); }}>Sim</button><button type="button" autoFocus onClick={() => setOpen(false)}>Não</button></span>
    : <button type="button" className="button" disabled={disabled} aria-label={label} title={label} onClick={() => setOpen(true)}>{children}</button>;
}
function PickVit({ value, onChange, empty }: { value: string; onChange: (id: string) => void; empty?: string }) {
  const { state } = useStore();
  return <label className="pick">Pessoa <select value={value} onChange={(e) => onChange(e.target.value)}>{empty && <option value="">{empty}</option>}{state.vits.map((v) => <option key={v.id} value={v.id}>{v.name}</option>)}</select></label>;
}
/** The person on the bench: the one being followed, unless another was picked. */
function useBench(): [string, (id: string) => void] {
  const { state, people } = useStore(), [id, set] = useState("");
  return [people.has(id) ? id : state.focus || state.vits[0].id, set];
}

// -- world ---------------------------------------------------------------------------------------------------------
const SCENARIOS: [string, string][] = [["porto_da_lua", "Porto da Lua, 30 pessoas"], ["v03", "Porto da Lua, com as histórias da 0.3"], ["sintetica:60/1", "Cidade sintética, 60 pessoas"], ["sintetica:100/1", "Cidade sintética, 100 pessoas"], ["sintetica:300/1", "Cidade sintética, 300 pessoas"]];
function World() {
  const { state, send, command, busy } = useStore(), lab = useView<LabView>("laboratory");
  const [seed, setSeed] = useState(String(state.seed)), [mode, setMode] = useState<"lite" | "deep">(state.mode), [scenario, setScenario] = useState(state.scenario);
  const valid = /^\d{1,9}$/.test(seed), known = SCENARIOS.some(([id]) => id === scenario);
  return (
    <>
      <Section title="Receita deste mundo" aside={`Versão ${lab?.content.slice(0, 8) ?? ""}`}>
        <p>Semente <b>{state.seed}</b>, modo <b>{state.mode === "deep" ? "Deep" : "Lite"}</b>, {state.vits.length} pessoas, {num(state.events)} eventos processados. A mesma receita com os mesmos comandos repete a mesma história.</p>
        <form className="recipe" onSubmit={(e) => e.preventDefault()}>
          <label>Semente <span className="row"><input inputMode="numeric" value={seed} onChange={(e) => setSeed(e.target.value.trim())} aria-invalid={!valid} /><button type="button" className="icon" onClick={() => setSeed(String(Math.floor(Math.random() * 1e6)))} aria-label="Sortear uma semente"><Dices aria-hidden /></button></span></label>
          <label>Cidade <select value={scenario} onChange={(e) => setScenario(e.target.value)}>{!known && <option value={scenario}>{scenario}</option>}{SCENARIOS.map(([id, name]) => <option key={id} value={id}>{name}</option>)}</select></label>
          <Segmented label="Modo inicial" value={mode} options={[["lite", "Lite"], ["deep", "Deep"]]} onChange={setMode} />
          <Sure disabled={!valid || busy} ask="A história atual se perde se não estiver salva. Recomeçar?" onYes={() => void send("reset", { seed: Number(seed), mode, scenario })}><RotateCcw size={18} aria-hidden /> Recomeçar do dia 1</Sure>
        </form>
      </Section>
      <Section title="Profundidade, sem recomeçar">
        <Segmented label="Modo atual" value={state.mode} options={[["lite", "Lite"], ["deep", "Deep"]]} disabled={busy} onChange={(m) => void command("mode", { mode: m })} />
        <p className="quiet">{state.mode === "deep" ? "No Deep, todos os efeitos abaixo estão ligados." : "No Lite, a cidade usa regras mais simples. O que era profundo fica guardado e volta quando você retornar ao Deep."}</p>
        {lab ? <ul className="switches">{lab.features.map((f) => <li key={f.id}><label><input type="checkbox" checked={f.on} disabled={busy} onChange={(e) => void command("switches", { switches: { [f.id]: e.target.checked } })} /><span>{f.text}{f.forced && <small>alterado à mão</small>}</span></label></li>)}</ul> : <Loading />}
      </Section>
      <Section title="Como as notas viram escolha">
        <Segmented label="Estratégia de escolha" value={state.strategy} options={[["mista", "Mista"], ["softmax", "Sorteio pela nota"], ["max", "Sempre a melhor"]]} disabled={busy} onChange={(strategy) => void command("strategy", { strategy })} />
        <p className="quiet">{state.strategy === "max" ? "Sem sorteio: a maior nota vence. Serve de referência; a cidade fica previsível." : state.strategy === "softmax" ? "Opções com notas próximas disputam. Opções ruins quase nunca vencem." : "Sorteio pela nota, com uma pequena chance de experimentar algo quase tão bom."}</p>
      </Section>
      <Saves />
      {lab && <Section title="Contabilidade" aside={`${num(lab.ledger.entries)} lançamentos`}>
        <p>{lab.ledger.problems.length === 0 ? "Toda coroa que saiu de um lugar entrou em outro. Nenhuma divergência." : `Há ${lab.ledger.problems.length} divergências: ${lab.ledger.problems[0]}`}</p>
        <More label="Por onde o dinheiro entra na cidade e sai dela"><table><tbody>{Object.entries(lab.ledger.external).map(([k, v]) => <tr key={k}><td>{k}</td><td>{cr(v)}</td></tr>)}</tbody></table></More>
        {lab.commands.length > 0 && <More label={`Comandos dados (${state.commands})`}><ul className="plain mono">{[...lab.commands].reverse().map((c, i) => <li key={i}>dia {c.when.day}, {c.when.time}: {c.op} {JSON.stringify(c.args)}</li>)}</ul></More>}
      </Section>}
    </>
  );
}

const EXPORTS: [string, string][] = [["estado.json", "Estado completo"], ["sessao.json", "Receita e comandos, para repetir"], ["pessoas.csv", "Pessoas"], ["lacos.csv", "Vínculos"], ["decisoes.csv", "Decisões"], ["cronica.csv", "Acontecimentos"], ["livro-caixa.csv", "Livro-caixa"], ["dias.csv", "Resumo por dia"]];
function Saves() {
  const { send, fail, busy } = useStore(), [saves, setSaves] = useState<Save[] | null>(null), [name, setName] = useState(""), [said, setSaid] = useState(""), file = useRef<HTMLInputElement>(null);
  useEffect(() => { get<{ saves: Save[] }>("saves").then((r) => setSaves(r.saves), fail); }, [fail]);
  const act = (path: string, body: unknown, done: string) => post<{ saves: Save[] }>(path, body).then((r) => { setSaves(r.saves); setSaid(done); setName(""); }, fail);
  const read = async (f: File) => { const s = await send("import", await f.text()); if (s) setSaid(`Estado de ${f.name} carregado.`); };
  return (
    <Section title="Guardar e trocar" aside="Fica na pasta saves, no seu computador">
      <form className="row save" onSubmit={(e) => { e.preventDefault(); void act("save", { name }, "Partida salva."); }}><label className="wide">Nome da partida <input value={name} maxLength={60} placeholder="Opcional" onChange={(e) => setName(e.target.value)} /></label><button className="primary"><SaveIcon size={18} aria-hidden /> Salvar</button></form>
      <p role="status" className="quiet">{said}</p>
      {saves && (saves.length ? <ul className="saves">{saves.map((s) => <li key={s.file}><span><b>{s.name}</b><small>{s.label}, semente {s.seed}, {s.mode === "deep" ? "Deep" : "Lite"}, {num(s.bytes / 1024)} KB</small></span><Sure disabled={busy} ask="Trocar a história atual por esta?" onYes={() => void send("load", { file: s.file }).then((r) => r && setSaid(`${s.name} aberta.`))}>Abrir</Sure><Sure ask="Apagar este arquivo?" label={`Apagar ${s.name}`} onYes={() => void act("delete-save", { file: s.file }, "Partida apagada.")}><Trash2 size={18} aria-hidden /></Sure></li>)}</ul> : <Empty>Nenhuma partida salva ainda.</Empty>)}
      <h3>Exportar</h3>
      <div className="exports">{EXPORTS.map(([f, label]) => <a key={f} href={`/api/export/${f}`} download><Download size={16} aria-hidden /> {label}<small>{f.split(".")[1]}</small></a>)}</div>
      <input ref={file} type="file" accept=".json,application/json" hidden onChange={(e) => { const f = e.target.files?.[0]; if (f) void read(f); e.target.value = ""; }} />
      <button className="button" onClick={() => file.current?.click()}><FileUp size={18} aria-hidden /> Importar um estado</button>
    </Section>
  );
}

// -- person --------------------------------------------------------------------------------------------------------------
function Person() {
  const [id, pick] = useBench(), v = useView<VitView>(`vit/${id}`);
  return <><PickVit value={id} onChange={pick} />{v ? <Bench key={id} v={v} /> : <Loading />}</>;
}
function Bench({ v }: { v: VitView }) {
  const { command, busy } = useStore(), [drives, setDrives] = useState<Record<string, number>>({}), [traits, setTraits] = useState<Record<string, number>>({}), [said, setSaid] = useState("");
  const n = Object.keys(drives).length + Object.keys(traits).length;
  const apply = async (d: Record<string, number>, t: Record<string, number>, done: string) => {
    if (Object.keys(d).length && !(await command("drives", { vit: v.id, drives: d }))) return;
    if (Object.keys(t).length && !(await command("traits", { vit: v.id, values: t }))) return;
    setDrives({}); setTraits({}); setSaid(done);
  };
  const origin = (xs: { id: string; start: number }[]) => Object.fromEntries(xs.map((x) => [x.id, x.start]));
  const slider = (x: { id: string; name: string; value: number; start: number }, edits: Record<string, number>, set: (e: Record<string, number>) => void, locked = false) => {
    const now = edits[x.id] ?? x.value;
    return <li key={x.id} className={x.id in edits ? "edited" : ""}><label><span>{x.name}</span><input type="range" min={0} max={100} value={Math.round(now * 100)} disabled={locked} onChange={(e) => { const to = Number(e.target.value) / 100, next = { ...edits }; if (Math.abs(to - x.value) < 0.005) delete next[x.id]; else next[x.id] = to; set(next); setSaid(""); }} /><output>{num(now * 100)}</output></label></li>;
  };
  return (
    <>
      <div className="bench"><Face id={v.id} size={84} /><p><b>{v.name}</b>, {v.role}, {v.mood}.<br /><span className="quiet">Mudanças valem a partir deste minuto. O passado, as lembranças e os vínculos continuam os mesmos.</span></p></div>
      <Section title="Motivações" aside="Competem pela atenção"><ul className="sliders">{v.drives.map((d) => slider(d, drives, setDrives, d.id === "romance" && v.age < 18))}</ul></Section>
      <Section title="Temperamento"><ul className="sliders">{v.traits.map((t) => slider(t, traits, setTraits))}</ul></Section>
      <div className="apply"><button className="primary" disabled={!n || busy} onClick={() => void apply(drives, traits, `Mudanças aplicadas. Deixe o tempo correr e veja o que ${v.name} escolhe.`)}>{n ? `Aplicar ${n} ${n === 1 ? "mudança" : "mudanças"}` : "Mova um controle para mudar"}</button><button className="text" disabled={busy} onClick={() => void apply(origin(v.age < 18 ? v.drives.filter((d) => d.id !== "romance") : v.drives), origin(v.traits), "Valores do primeiro dia de volta.")}>Voltar aos valores do primeiro dia</button><p role="status">{said}</p></div>
    </>
  );
}

// -- decisions --------------------------------------------------------------------------------------------------------------
function Decisions() {
  const [id, pick] = useBench(), v = useView<VitView>(`vit/${id}`), items = useView<Decision[]>(`vit/${id}/decisoes`), [n, setN] = useState(12);
  if (!v || !items) return <><PickVit value={id} onChange={pick} /><Loading /></>;
  const time = Object.entries(v.stats.minutes).sort((a, b) => b[1] - a[1]), total = time.reduce((s, [, m]) => s + m, 0) || 1;
  return (
    <>
      <PickVit value={id} onChange={pick} />
      <dl className="figures"><div><dt>Decisões próprias</dt><dd>{num(v.stats.decisions)}</dd></div><div><dt>Escolheu a de maior nota</dt><dd>{percent(v.stats.best)}</dd></div><div><dt>Entropia média</dt><dd>{num(v.stats.entropy, 2)}</dd><small>0: sempre óbvia</small></div><div><dt>Temperatura</dt><dd>{num(v.choice.temperature, 2)}</dd><small>experimenta em {percent(v.choice.exploration, 1)}</small></div></dl>
      <Section title="Para onde foi o tempo"><ul className="levels">{time.map(([k, m]) => <li key={k}><span>{upper(k)}</span><Meter value={m / total} tone="house" label={k} /><small>{percent(m / total)}</small></li>)}</ul></Section>
      <Section title="Registro" aside={<a href={vitPath(id, "porque")}>Ver no perfil</a>}>{items.length ? <ol className="decisions">{items.slice(0, n).map((d, i) => <DecisionReceipt key={`${d.t}-${d.kind}-${d.act ?? d.title}`} d={d} open={i === items.findIndex((x) => x.kind !== "resposta")} name={v.name} />)}</ol> : <Empty>Nada registrado ainda. Deixe o tempo correr.</Empty>}{items.length > n && <button className="button" onClick={() => setN(n + 20)}>Ver mais</button>}</Section>
    </>
  );
}

// -- lite and deep --------------------------------------------------------------------------------------------------------------
function Progress({ job, cancel }: { job: { title: string; done: number; total: number; seconds: number } | null; cancel: () => void }) {
  return job && <div className="progress" role="status"><p>{job.title}</p><Meter value={job.total ? job.done / job.total : 0} label="Andamento" /><p className="quiet">{job.total ? `${job.done} de ${job.total}` : "Começando"}, {num(job.seconds)} s</p><button className="text" onClick={cancel}>Cancelar</button></div>;
}
function Compare() {
  const { state } = useStore(), { job, running, start, cancel } = useJob<Comparison>(), [days, setDays] = useState(7), [seeds, setSeeds] = useState(4), [from, setFrom] = useState<"abertura" | "agora">("abertura"), [vit, setVit] = useState(state.focus);
  const r = job?.status === "pronto" ? job.result : null;
  return (
    <>
      <p>As duas cidades partem do mesmo ponto, com a mesma semente. Só muda a profundidade das regras.</p>
      <form className="recipe" onSubmit={(e) => { e.preventDefault(); void start("compare", { days, start: from, seeds: from === "agora" ? 1 : seeds, vit }); }}>
        <Segmented label="Ponto de partida" value={from} options={[["abertura", "Do dia 1"], ["agora", "Deste minuto"]]} onChange={setFrom} />
        <label>Dias <input type="range" min={1} max={21} value={days} onChange={(e) => setDays(Number(e.target.value))} /><output>{days}</output></label>
        {from === "abertura" && <label>Sementes <input type="range" min={1} max={16} value={seeds} onChange={(e) => setSeeds(Number(e.target.value))} /><output>{seeds}</output></label>}
        <PickVit value={vit} onChange={setVit} empty="só a cidade" />
        <button className="primary" disabled={running}><Play size={18} aria-hidden /> Comparar</button>
      </form>
      {running && <Progress job={job} cancel={cancel} />}
      {job?.status === "erro" && <p className="problem">{job.error}</p>}
      {r && <Compared r={r} />}
    </>
  );
}
const NEEDS = ["Fome", "Energia", "Higiene", "Bexiga", "Social", "Diversão"];
function Compared({ r }: { r: Comparison }) {
  const { cat } = useStore(), tally = (xs: string[]) => [...new Set(xs)].map((o) => `${cat.options[o] ?? (o === "empate" ? "Empate" : "sem votação")}${xs.length > 1 ? ` ${xs.filter((x) => x === o).length}` : ""}`).join(", ") || "sem votação";
  return (
    <>
      <Section title={`Depois de ${num(r.days)} dias`} aside={`${r.seeds} ${r.seeds === 1 ? "semente" : "sementes"}, ${r.from_now ? "a partir deste minuto" : "do dia 1"}`}>
        <table className="versus"><thead><tr><th>Medida</th><th>Lite</th><th>Deep</th></tr></thead><tbody>{r.rows.map((x) => <tr key={x.id}><td>{x.label}<small>{x.unit}{x.note && `. ${x.note}`}</small></td>{([["lite", x.lite, x.lite_range], ["deep", x.deep, x.deep_range]] as const).map(([k, m, range]) => <td key={k}><b>{num(m, x.digits)}</b>{r.seeds > 1 && <small>{num(range[0], x.digits)} a {num(range[1], x.digits)}</small>}</td>)}</tr>)}<tr><td>Votação da estação</td><td>{tally(r.results.lite)}</td><td>{tally(r.results.deep)}</td></tr></tbody></table>
        {r.seeds > 1 && <p className="quiet">Embaixo de cada média, o menor e o maior valor entre as sementes.</p>}
        {r.problems.length > 0 && <p className="problem">{r.problems[0]}</p>}
      </Section>
      {r.vit && <Section title={<Name id={r.vit.id} />} aside="Mesma pessoa, regras diferentes">
        <table className="versus"><thead><tr><th>Tempo por dia</th><th>Lite</th><th>Deep</th></tr></thead><tbody>{[...new Set([...Object.keys(r.vit.lite), ...Object.keys(r.vit.deep)])].sort((a, b) => (r.vit!.deep[b] ?? 0) - (r.vit!.deep[a] ?? 0)).map((k) => <tr key={k}><td>{upper(k)}</td><td>{span(r.vit!.lite[k] ?? 0)}</td><td>{span(r.vit!.deep[k] ?? 0)}</td></tr>)}{NEEDS.map((n, i) => <tr key={n}><td>{n}, média</td><td>{num(r.vit!.needs.lite[i])}</td><td>{num(r.vit!.needs.deep[i])}</td></tr>)}</tbody></table></Section>}
      <Section title="Quem mais mudou de vida" aside="Distância entre os dois usos do tempo"><ul className="levels faces-in">{r.people.slice(0, 6).map((p) => <li key={p.id}><Face id={p.id} size={40} /><span><Name id={p.id} /></span><Meter value={p.distance} tone="house" label="Diferença" /><small>{percent(p.distance)}</small></li>)}</ul></Section>
      <Section title="O que aconteceu em cada uma" aside="Primeira semente"><div className="two wide">{(["lite", "deep"] as const).map((k) => <div key={k}><h3>{k === "lite" ? "Lite" : "Deep"}</h3>{r.events[k].length ? <ul className="briefs">{r.events[k].map((e) => <Brief key={e.id} entry={e} />)}</ul> : <Empty>Nada de peso.</Empty>}</div>)}</div></Section>
    </>
  );
}

// -- experiments -----------------------------------------------------------------------------------------------------------------------
function Experiments() {
  const { fail } = useStore(), [all, setAll] = useState<{ experiments: Experiment[]; made_with: string; current: boolean; date: string } | null>(null), { job, running, start, cancel } = useJob<Experiment["result"] & object>();
  useEffect(() => { get<typeof all>("experiments").then(setAll, fail); }, [fail]);
  const [live, setLive] = useState<Record<string, Experiment["result"]>>({}), [asked, setAsked] = useState("");
  useEffect(() => { if (job?.status === "pronto" && job.result && asked) setLive((l) => ({ ...l, [asked]: job.result })); }, [job, asked]);
  if (!all) return <Loading />;
  return (
    <>
      <p>Cada pergunta foi rodada muitas vezes, com sementes pareadas. Os resultados completos vêm prontos; a versão rápida roda aqui, com menos sementes, para você conferir.</p>
      {all.date && <p className="quiet">Resultados completos de {all.date}, com {all.made_with}.{!all.current && " O conteúdo do mundo mudou depois disso: rode de novo para comparar."}</p>}
      {all.experiments.map((x) => {
        const r = live[x.id] ?? x.result, quick = Boolean(live[x.id]);
        return (
          <article key={x.id} className="experiment" id={x.id}>
            <header><span>{x.id}</span><h2>{x.title}</h2><p>{x.question}</p></header>
            {r ? <><p className="answer">{r.answer}</p>
              <ul className="findings">{r.findings.map((f, i) => <li key={i}>{f}</li>)}</ul>
              {r.charts.map((c, i) => <Figure key={i} c={c} />)}
              <p className="quiet">{quick ? "Versão rápida, feita agora: " : ""}{r.n} {r.unit}, {num(r.runs)} simulações, {r.integrity === 0 ? "nenhum erro de integridade" : `${r.integrity} erros de integridade`}.</p></> : <Empty>Ainda sem resultado completo neste pacote.</Empty>}
            <More label="Como foi feito"><p>{x.method}</p></More>
            {running && asked === x.id ? <Progress job={job} cancel={cancel} /> : <button className="button" disabled={running} onClick={() => { setAsked(x.id); void start("experiment", { id: x.id, seeds: x.quick }); }}><Play size={16} aria-hidden /> Rodar a versão rápida ({x.quick} {x.unit})</button>}
            {job?.status === "erro" && asked === x.id && <p className="problem">{job.error}</p>}
          </article>);
      })}
    </>
  );
}
/** Charts are drawn in Python from the measured numbers, and always travel with their table. */
function Figure({ c }: { c: Chart }) {
  return <figure className="drawn"><figcaption>{c.title}</figcaption><div dangerouslySetInnerHTML={{ __html: c.svg }} />{c.note && <p className="quiet">{c.note}</p>}<More label="Ver os números"><div className="scroll"><table><thead><tr>{c.head.map((h, i) => <th key={i}>{h}</th>)}</tr></thead><tbody>{c.rows.map((r, i) => <tr key={i}>{r.map((x, k) => <td key={k}>{x}</td>)}</tr>)}</tbody></table></div></More></figure>;
}

// -- model --------------------------------------------------------------------------------------------------------------------------------------
function Model() {
  const lab = useView<LabView>("laboratory"), { command, busy } = useStore(), [edits, setEdits] = useState<Record<string, number>>({}), [said, setSaid] = useState("");
  const groups = useMemo(() => { const m = new Map<string, Param[]>(); for (const p of lab?.params ?? []) m.set(p.group, [...(m.get(p.group) ?? []), p]); return [...m]; }, [lab]);
  if (!lab) return <Loading />;
  const n = Object.keys(edits).length, changed = lab.params.filter((p) => p.value !== p.default);
  const apply = async (params: Record<string, number>, done: string) => { if (await command("params", { params })) { setEdits({}); setSaid(done); } };
  return (
    <>
      <p>Os {lab.params.length} coeficientes do modelo. Quase todos são hipóteses de projeto, e a etiqueta diz quando há apoio empírico para a forma ou a ordem de grandeza.</p>
      {groups.map(([g, ps]) => <More key={g} label={<>{upper(g)} <small>{ps.length}{ps.some((p) => p.value !== p.default) && ", alterado"}</small></>}><ul className="params">{ps.map((p) => { const now = edits[p.id] ?? p.value, step = (p.range[1] - p.range[0]) / 100, digits = step < 0.001 ? 4 : step < 0.01 ? 3 : step < 0.1 ? 2 : 1;
        return <li key={p.id} className={p.id in edits ? "edited" : p.value !== p.default ? "changed" : ""}><label><span><b>{p.name}</b> <output>{num(now, digits)} {p.unit}</output></span><input type="range" min={p.range[0]} max={p.range[1]} step={step} value={now} onChange={(e) => { setSaid(""); setEdits({ ...edits, [p.id]: Number(e.target.value) }); }} /></label><p>{p.meaning} <small className={"stamp" + (p.evidence === "hipotético" ? "" : " dark")}>{p.evidence}</small></p></li>; })}</ul></More>)}
      <div className="apply"><button className="primary" disabled={!n || busy} onClick={() => void apply(edits, "Coeficientes aplicados a partir deste minuto.")}>{n ? `Aplicar ${n} ${n === 1 ? "mudança" : "mudanças"}` : "Mova um controle para mudar"}</button>{changed.length > 0 && <button className="text" onClick={() => void apply(Object.fromEntries(changed.map((p) => [p.id, p.default])), "Coeficientes de volta ao padrão.")}>Voltar ao padrão</button>}<p role="status">{said}</p></div>
      <Section title="Onde entra o acaso" aside={`${lab.distributions.length} variáveis documentadas`}>{lab.distributions.map((d) => <Law key={d.id} d={d} />)}</Section>
    </>
  );
}
const Q = [0.01, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99];
/** The law itself, drawn from its quantiles: density is what falls between two of them. */
function Law({ d }: { d: Dist }) {
  const q = d.quantiles, span = q ? q[q.length - 1] - q[0] : 0;
  const bars = q && span > 0 ? q.slice(1).map((b, i) => ({ x: (q[i] - q[0]) / span, w: (b - q[i]) / span, h: b > q[i] ? (Q[i + 1] - Q[i]) / ((b - q[i]) / span) : 0 })) : [], top = Math.max(1e-9, ...bars.map((b) => b.h));
  return (
    <More label={<>{d.meaning} <small>{d.family}</small></>}>
      {bars.length > 0 && <svg viewBox="0 0 300 74" className="law" role="img" aria-label={`Metade dos valores fica abaixo de ${num(q![6], 2)}`}>{bars.map((b, i) => <rect key={i} x={b.x * 300} y={58 - (b.h / top) * 54} width={Math.max(0.6, b.w * 300 - 1)} height={(b.h / top) * 54} />)}<path d="M0 58H300" /><text x="0" y="71">{num(q![0], 2)}</text><text x="300" y="71" textAnchor="end">{num(q![12], 2)}</text></svg>}
      <dl className="notes"><div><dt>Efeito no jogo</dt><dd>{d.effect}</dd></div><div><dt>Parâmetros</dt><dd>{Object.entries(d.params).map(([k, v]) => `${k} = ${typeof v === "object" ? JSON.stringify(v) : String(v)}`).join(", ")}{d.units && ` (${d.units})`}</dd></div><div><dt>Quando é sorteada</dt><dd>{d.update}</dd></div>{d.correlations && <div><dt>Dependências</dt><dd>{d.correlations}</dd></div>}<div><dt>Base</dt><dd>{d.evidence}</dd></div></dl>
    </More>
  );
}

// -- stories --------------------------------------------------------------------------------------------------------------------------------------
const STATE: Record<string, string> = { resolvida: "aconteceu", aberta: "em aberto", armada: "marcada", perdida: "passou", esperando: "à espera", dormente: "à espera" };
function Stories() {
  const seeds = useView<SeedView[]>("seeds"), { houses } = useStore(), when = useWhen();
  if (!seeds) return <Loading />;
  const live = seeds.filter((s) => s.status === "implementada"), written = seeds.filter((s) => s.status !== "implementada");
  return (
    <>
      <p>{live.length} histórias têm condições, escolhas e consequências programadas. Outras {written.length} estão escritas e ainda não acontecem na simulação.</p>
      {live.map((s) => (
        <article key={s.id} className="seed">
          <header><h2>{s.title}</h2><small className={"stamp" + (s.runs ? " dark" : "")}>{s.runs ? "aconteceu" : s.ready ? "pode começar" : STATE[s.state] ?? s.state}</small></header>
          <p>{s.logline}</p>
          {s.log.map((x, i) => <p key={i} className="outcome"><b>{when(x.when)}, <Name id={x.vit} />{x.by === "jogador" && " (você)"}:</b> {x.label}. {x.outcome}</p>)}
          <More label="Cenas e escolhas possíveis">{s.stages.map((g) => <div key={g.id} className="stage"><p><b><Name id={g.actor} /></b> {g.prompt}</p><ul className="plain">{g.choices.map((c) => <li key={c.id}>{c.label}{c.cost && <small>{c.cost}</small>}</li>)}</ul></div>)}</More>
        </article>))}
      <Section title="Escritas, ainda sem programação"><ul className="plain">{written.map((s) => <li key={s.id}><b>{s.title}</b>: {s.logline} <small>{s.houses.map((h) => houses.get(h)?.name).filter(Boolean).join(", ")}</small></li>)}</ul></Section>
    </>
  );
}

// -- two lives ------------------------------------------------------------------------------------------------------------------------------------
const TRAITS: [string, string][] = [["honesty", "Honestidade"], ["impulsivity", "Impulsividade"], ["risk_tolerance", "Gosto pelo risco"], ["emotionality", "Emotividade"], ["assertiveness", "Firmeza"]];
const DRIVES: [string, string][] = [["romance", "Romance"], ["autonomy", "Autonomia"], ["security", "Segurança"], ["recognition", "Reconhecimento"], ["adventure", "Aventura"], ["family", "Família"]];
/** Same seed, one difference. The open game is not touched. */
function TwoLives() {
  const { fail } = useStore(), { job, running, start, cancel } = useJob<Lives>(), [form, setForm] = useState<LivesForm | null>(null);
  const [line, setLine] = useState("B"), [seed, setSeed] = useState("7"), [days, setDays] = useState(30), [a, setA] = useState(""), [b, setB] = useState(""), [who, setWho] = useState(""), [what, setWhat] = useState("honesty"), [value, setValue] = useState(0.5), [memory, setMemory] = useState(1);
  useEffect(() => { get<LivesForm>("lives").then(setForm, fail); }, [fail]);
  const names = useMemo(() => new Map(form?.people.map((p) => [p.id, p.name])), [form]);
  if (!form) return <Loading />;
  const story = form.lines.find((l) => l.id === line) ?? form.lines[0], branches = form.branches, groups = [[line, "Desta história"], ...form.lines.filter((l) => l.id !== line).map((l) => [l.id, l.title])], group = TRAITS.some(([k]) => k === what) ? "traits" : "drives";
  const adults = form.people.filter((p) => p.age >= 18), own = (id: string, k: string) => { const p = form.people.find((x) => x.id === id); return p ? p.traits[k] ?? p.drives[k] ?? 0.5 : 0.5; };
  const side = (id: string) => { const x = form.branches.find((y) => y.id === id); return x ? { branches: [x.id, ...x.requires] } : {}; };
  const B = { ...side(b), ...(who ? { who, [group]: { [what]: value } } : {}), ...(memory !== 1 ? { memory } : {}) };
  const valid = /^\d{1,9}$/.test(seed), same = JSON.stringify(side(a)) === JSON.stringify(B), r = job?.status === "pronto" ? job.result : null;
  const pick = (label: string, v: string, set: (x: string) => void) => <label>{label} <select value={v} onChange={(e) => set(e.target.value)}><option value="">Como foi escrita</option>{groups.map(([id, title]) => <optgroup key={id} label={title}>{branches.filter((x) => x.line === id).map((x) => <option key={x.id} value={x.id}>{x.title}</option>)}</optgroup>)}</select>{v && <small>{branches.find((x) => x.id === v)?.changes}</small>}</label>;
  return (
    <>
      <p>A mesma cidade vive duas vezes, com a mesma semente. Você muda uma coisa na segunda vida e vê onde elas se separam. A partida aberta não é tocada.</p>
      <form className="recipe" onSubmit={(e) => { e.preventDefault(); void start("whatif", { line, seed: Number(seed), days, a: side(a), b: B }); }}>
        <label>História <select value={line} onChange={(e) => { setLine(e.target.value); setA(""); setB(""); setWho(""); }}>{form.lines.map((l) => <option key={l.id} value={l.id}>{l.title}</option>)}</select><small>{story.people.map((p) => names.get(p)).filter(Boolean).join(", ")}</small></label>
        <label>Semente <input inputMode="numeric" value={seed} aria-invalid={!valid} onChange={(e) => setSeed(e.target.value.trim())} /></label>
        <label>Dias <input type="range" min={3} max={form.limit} value={days} onChange={(e) => setDays(Number(e.target.value))} /><output>{days}</output></label>
        {pick("Primeira vida", a, setA)}
        {pick("Segunda vida", b, setB)}
        <label>Na segunda, outra pessoa por dentro <select value={who} onChange={(e) => { setWho(e.target.value); setValue(own(e.target.value, what)); }}><option value="">ninguém</option>{adults.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</select></label>
        {who && <><label>O que muda <select value={what} onChange={(e) => { setWhat(e.target.value); setValue(own(who, e.target.value)); }}>{[...TRAITS, ...DRIVES].map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select><small>Na história escrita: {num(own(who, what) * 100)}</small></label><label>Valor <input type="range" min={0} max={100} value={Math.round(value * 100)} onChange={(e) => setValue(Number(e.target.value) / 100)} /><output>{num(value * 100)}</output></label></>}
        <label title="1 é o normal. 0 apaga o peso, não a lembrança.">Lembranças <input type="range" min={0} max={30} value={Math.round(memory * 10)} onChange={(e) => setMemory(Number(e.target.value) / 10)} /><output>{num(memory, 1)}</output></label>
        <p className="quiet">Peso das lembranças na segunda vida: 1 é o normal, 0 apaga o peso e deixa a lembrança.</p>
        <button className="primary" disabled={running || !valid || same}><Play size={18} aria-hidden /> {same ? "Mude alguma coisa na segunda" : "Viver as duas"}</button>
      </form>
      {running && <Progress job={job} cancel={cancel} />}
      {job?.status === "erro" && <p className="problem">{job.error}</p>}
      {r && <>
        <Section title={r.first_here ? `As vidas se separam no dia ${Math.floor(r.first_here.day) + 1}` : "Nenhuma diferença entre estas pessoas"} aside={`${r.question.days} dias, semente ${r.question.seed}`}>
          {r.first_here && <div className="two wide">{(["a", "b"] as const).map((k, i) => <div key={k}><h3>{r.titles[i]}</h3><p>{r.first_here![k]?.text ?? "Nada, nesse momento."}</p></div>)}</div>}
          <p className="quiet">Uma semente mostra um caminho possível. Para saber o que costuma acontecer, veja o relatório de romance, que repete cada pergunta em dezenas de sementes.</p>
        </Section>
        {r.pairs.map((p) => <Section key={p.pair.join()} title={p.pair.map((x) => names.get(x) ?? x).join(" e ")}>
          <p><b>Primeira vida:</b> {p.ends[0]}.<br /><b>Segunda vida:</b> {p.ends[1]}.</p>
          <table className="versus"><thead><tr><th>No fim, de 0 a 100</th><th>1ª vida</th><th>2ª vida</th></tr></thead><tbody>{p.rows.map((x) => <tr key={x.who + x.what}><td>{upper(x.what)}<small>de {names.get(x.who) ?? x.who} por {names.get(x.to) ?? x.to}</small></td><td>{num(x.a * 100)}</td><td>{num(x.b * 100)}</td></tr>)}</tbody></table></Section>)}
        <Section title="O que aconteceu em cada uma"><div className="two wide">{r.worlds.map((w, i) => <div key={i}><h3>{r.titles[i]}</h3>{w.events.length ? <ul className="plain">{w.events.map((e) => <li key={e.id}><b>Dia {Math.floor(e.day) + 1}.</b> {e.text}</li>)}</ul> : <Empty>Nada de peso.</Empty>}{w.problems.length > 0 && <p className="problem">{w.problems[0]}</p>}</div>)}</div></Section>
      </>}
    </>
  );
}
