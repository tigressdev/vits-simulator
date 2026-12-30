"""What is written about each pair of people, and what is missing. Reads content and an opening day; runs no city."""
from __future__ import annotations

from .. import vocab as V
from ..simulation.scenario import build
from ..society import relations
from ..story import hooks
from ..story.clocks import may


def audit() -> dict:
    w = build(0, "deep", "v03")
    s = w.content.story
    who = [v for v in w.vits.values() if v.id not in w.story["away"]]
    adults = [v for v in who if v.adult]
    authored = {f"{a}>{b}" for a, x in w.content.vits.items() for b in x["bonds"]} | set(s.bonds)
    ways = [(a, b) for a in adults for b in adults if a is not b]
    ok = [(a, b) for a, b in ways if may(w, a, b)]
    both = [(a, b) for a, b in ok if a.id < b.id and may(w, b, a)]
    why = {"parentes ou mesma casa": 0, "diferença de idade": 0, "orientação": 0}
    for a, b in ways:
        if may(w, a, b):
            continue
        if hooks.blood(w, a.id, b.id) or relations.kinship(w, a.id, b.id) not in ("", "spouse"):
            why["parentes ou mesma casa"] += 1
        elif not relations.can_romance(w, a, b):
            why["diferença de idade"] += 1
        else:
            why["orientação"] += 1
    att = lambda a, b: a.rel_to(b.id)[V.ATTRACTION]  # noqa: E731
    one = sorted((f"{a.id}>{b.id}", round(att(a, b), 2), round(att(b, a), 2)) for a, b in ways if att(a, b) >= 0.3 and att(b, a) < 0.15)
    drawn = [f"{a.id}>{b.id}" for a, b in ok if att(a, b) > 0]
    return {
        "adultos": len(adults), "menores": len(who) - len(adults), "direcoes_entre_adultos": len(ways), "direcoes_possiveis": len(ok), "pares_com_reciprocidade_possivel": len(both), "impedidas_por": why,
        "vinculos_escritos_entre_adultos": sum(f"{a.id}>{b.id}" in authored for a, b in ways), "possiveis_sem_vinculo_escrito": sum(f"{a.id}>{b.id}" not in authored for a, b in ok),
        "possiveis_com_atracao_inicial": len(drawn), "possiveis_acima_de_0.30": sum(att(a, b) >= 0.3 for a, b in ok),
        "com_registro_de_vinculo": sum(f"{a.id}>{b.id}" in w.story["bond"] for a, b in ok), "sem_registro": sum(f"{a.id}>{b.id}" not in w.story["bond"] for a, b in ok),
        "atracao_sem_volta": one, "lacos_registrados": {k: [t["kind"], t["rung"], t["climate"]] for k, t in sorted(w.story["tie"].items())},
        "sem_orientacao_declarada": sorted(v.id for v in adults if not s.drawn.get(v.id, {}).get("to")),
        "eva_otavio": {"pode_haver_romance": relations.can_romance(w, w.vits["vit.eva"], w.vits["vit.otavio"]), "diferenca_de_idade": w.vits["vit.otavio"].age - w.vits["vit.eva"].age, "atracao": att(w.vits["vit.eva"], w.vits["vit.otavio"])},
        "quimica_acima_do_vinculo": sorted(((f"{a.id}>{b.id}", round(relations.chemistry(w, a.id, b.id), 2), round(att(a, b), 2)) for a, b in ok if relations.chemistry(w, a.id, b.id) - att(a, b) > 0.45), key=lambda x: -x[1])[:12],
        "assimetria_escrita": sorted(k for k in authored if k.split(">")[0] in w.vits and k.split(">")[1] in w.vits and ">".join(reversed(k.split(">"))) not in authored)}


__all__ = ["audit"]
if __name__ == "__main__":
    import json
    print(json.dumps(audit(), ensure_ascii=False, indent=1))
