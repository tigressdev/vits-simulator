import type { CSSProperties } from "react";
import { useStore } from "../store";
import { Crest } from "../town";
import { Face, cr, housePath, vitPath } from "../ui";

/** The five households as pages of one album. */
export function Cast() {
  const { state, people } = useStore(), many = state.houses.length > 8;
  return (
    <div className="page cast">
      <header className="page-title"><h1>Elenco</h1><p>{state.houses.length} casas, {state.vits.length} pessoas. Cada uma decide sozinha o que fazer agora.</p></header>
      {state.houses.map((h) => (
        <section key={h.id} className={"album " + h.crest + (many ? " small" : "")} style={{ "--h": h.colors.main, "--hs": h.colors.soft, "--ha": h.colors.accent } as CSSProperties}>
          <header><Crest name={h.crest} colors={h.colors} size={54} /><div><h2><a href={housePath(h.id)}>{many ? h.title : h.name}</a></h2>{!many && <p>{h.title}</p>}</div><p className={"cash" + (h.crisis ? " crisis" : "")}><b>{cr(h.cash)}</b><small>{h.crisis ? "em crise" : h.debt > 0 ? `deve ${cr(h.debt)}` : h.state}</small></p></header>
          {!many && h.conflict && <p className="conflict">{h.conflict}</p>}
          <ul>{h.members.map((id) => { const p = people.get(id); return p && <li key={id}><a href={vitPath(id)}><Face id={id} size={74} link={false} /><b>{p.name}</b><small>{p.doing.text}</small></a></li>; })}</ul>
        </section>
      ))}
    </div>
  );
}
