"""Three contrasting lives per nucleus of characters, chosen by a rule and never by taste.

    python -m vits.experiments.v04_trajectories

The rule: among the confirmation lives, those with the lowest, the middle and the highest final
attraction between the two people of the nucleus (sum of both directions; ties go to the lower seed).
"""
from __future__ import annotations

from ..compute.backend import ROOT
from ..simulation.scenario import build
from . import v04 as X
from .charts import number

TAG = "confirma"
OUT = ROOT / "reports" / "v04" / "CHARACTER_TRAJECTORIES.md"
NUCLEI = (("Íris e Ada", "iris", "ada"), ("Íris e Raul", "iris", "raul"), ("Raul e Yara", "raul", "yara"), ("Eva e Nilo", "eva", "nilo"), ("Eva e Davi", "eva", "davi"), ("Eva e Tomás", "eva", "tomas"), ("Eva e Beatriz", "eva", "beatriz"), ("Eva e Otávio", "eva", "otavio"),
          ("Noa e Tomás", "noa", "tomas"), ("Nina e Luca", "nina", "luca"), ("Nina e Cauê", "nina", "caue"), ("Nina e Gael", "nina", "gael"), ("Cauê e Rosa", "caue", "rosa"), ("Raul e Beatriz", "raul", "beatriz"), ("Davi e Ada", "davi", "ada"))
KINDS = ("passo", "vinculo", "limite", "desistencia", "interesse_renovado", "descoberta", "atracao", "quimica", "ausencia")


def build_text() -> str:
    from .v04_page import sentence
    w = build(0, "deep", "v03", trace=0)
    who = {v.id: v.name for v in w.vits.values()}
    new, old, base = (X.load(f"{a}@{TAG}") for a in ("TUDO", "V031", "V03"))
    n = len(new)
    out = ["# Trajetórias por personagem", "", f"Vidas de {next(iter(new.values()))['days']} dias, V0.4 completa, sementes {min(new)} a {max(new)}. Tudo aqui é **observado** em simulação, com as fichas aprovadas no kit. Nada é cânone.", "",
           "Para cada núcleo aparecem três vidas, escolhidas por regra: a de menor, a do meio e a de maior atração final entre os dois. Os números vão de 0 a 100 e mostram a atração de cada um pelo outro.", ""]
    for title, a, b in NUCLEI:
        a, b = f"vit.{a}", f"vit.{b}"
        ab, ba, p = f"{a}>{b}", f"{b}>{a}", "|".join(sorted((a, b)))
        last = lambda r: r["end"].get(ab, 0.0) + r["end"].get(ba, 0.0)  # noqa: E731
        rank = sorted(new, key=lambda s: (last(new[s]), s))
        pick = [rank[0], rank[n // 2], rank[-1]]
        kiss = lambda rows: sum(p in r["close"] for r in rows.values())  # noqa: E731
        out += [f"## {title}", "", f"Beijo em {kiss(new)} de {n} vidas na V0.4, {kiss(old)} de {len(old)} na V0.3.1 e {kiss(base)} de {len(base)} na V0.3.", ""]
        if max(map(last, new.values())) < 0.10:
            out += ["Em nenhuma das vidas a atração entre os dois passou de quase nada. Não há contraste para mostrar.", ""]
            continue
        for s, label in zip(pick, ("menor", "do meio", "maior")):
            r = new[s]
            z = lambda k, t: number(100 * r[t].get(k, 0.0), 0)  # noqa: E731
            out.append(f"**Semente {s}** (a {label}). {who[a]}: {z(ab, 'start')} → {z(ab, 'end')}. {who[b]}: {z(ba, 'start')} → {z(ba, 'end')}.")
            ev = [e for e in r["events"] if e[1] in KINDS and set(e[2][:2]) == {a, b}]
            head = [e for e in ev if e[1] != "quimica"][:5] or ev[:3]
            out += [f"- dia {e[0]}: {sentence(e, who)}" for e in head] or ["- nenhum acontecimento registrado entre os dois"]
            out.append("")
    return "\n".join(out).rstrip("\n") + "\n"




def main() -> None:
    OUT.write_text(build_text(), encoding="utf8", newline="\n")
    print(OUT.name)


if __name__ == "__main__":
    main()
