"""Numbers of the reachability audit in one file. Reads what ``reach_v04`` and the older labs left in the cache.

    python -m vits.experiments.reach_report          writes VITS_V04_EVA_REACHABILITY_RESULTS.json at the root

Every block says how it was obtained: ``observado`` (whole lives, nothing imposed beyond the scenario),
``controlado`` (a condition written on the first day, or one function replaced), ``calculado`` (the rules asked
directly) or ``roteirizado`` (imposed hours between two people). The life is the unit; arms are paired by seed.
"""
from __future__ import annotations

import itertools
import json
from collections import Counter

from ..compute.backend import ROOT
from ..simulation.scenario import build
from ..society import relations
from ..story import clocks
from . import eva_v04 as eva, reach_findings as said, reach_v04 as lab, v04
from .reach_v04 import BEA, EVA, FOUR, LINE, OLD, OTA
from .v04_report import interval, share

OUT = ROOT / "VITS_V04_EVA_REACHABILITY_RESULTS.json"
WAYS = [f"{a}>{b}" for a, b in FOUR]


# -- who could love whom -----------------------------------------------------------------------------------------------
def map_of_pairs() -> dict:
    """Every pair of adults, classified by the rules alone."""
    w = build(0, "deep", f"v03:{eva.WHOLE}", None, trace=0)
    adults = [v for v in w.vits.values() if v.adult]
    H = w.content.story.horizons

    def way(a, b) -> str:
        if not relations.can_romance(w, a, b):
            return "família"
        if clocks.may(w, a, b):
            return "aberta"
        return "por descoberta" if H.get(a.id, {}).get("open", {}).get(b.card["gender"], 0.0) > 0 else "fechada"
    ways = {(a.id, b.id): way(a, b) for a in adults for b in adults if a is not b}
    pairs = {}
    for a, b in itertools.combinations(sorted(v.id for v in adults), 2):
        x, y = ways[a, b], ways[b, a]
        pairs[f"{a}|{b}"] = "família" if "família" in (x, y) else "fechado pela orientação" if "fechada" in (x, y) else "aberto nos dois sentidos" if x == y == "aberta" else "aberto se houver descoberta"
    written = {f"{b['from']}|{b['to']}" for b in w.content.story.bonds.values()}
    return {"adultos": len(adults), "direcoes": dict(Counter(ways.values())), "pares": dict(Counter(pairs.values())), "mapa": pairs, "sem_ficha_nos_dois_sentidos": sum(f"{a}|{b}" not in written and f"{b}|{a}" not in written for a, b in (p.split("|") for p in pairs)),
            "nunca_por_orientacao_vazia": sorted(v.id for v in adults if all(k != "aberta" and k != "por descoberta" for (a, _), k in ways.items() if a == v.id))}


def diversity(m: dict, arm: str = "TUDO@exato") -> dict:
    """What forty lives did with those pairs. Observed, no condition of this audit."""
    rows = v04.load(arm)
    n, st = len(rows), next(iter(rows.values()))["start"]
    close, end, born, lost, kept = Counter(), Counter(), Counter(), Counter(), Counter()
    advances, accepted, stayed = Counter(), Counter(), Counter()
    both, one = Counter(), Counter()
    for r in rows.values():
        close.update(list(r["close"]))                 # the pair, not the day it happened
        stayed.update(k for k in r["close"] if r["final"].get(k, 0) >= 5)
        for k, z in r["tried"].items():
            p = "|".join(sorted(k.split(">")))
            advances[p] += z["go"]
            accepted[p] += z["yes"]
        for k, z in r["end"].items():
            a, b = k.split(">")
            if z >= LINE:
                end[k] += 1
                (both if r["end"].get(f"{b}>{a}", 0) >= LINE else one)[k] += 1
                born[k] += st.get(k, 0) < LINE
        for k, z in st.items():
            if z >= LINE:
                (kept if r["end"].get(k, 0) >= LINE else lost)[k] += 1
    old = set(next(iter(rows.values()))["old"])
    start = lambda p: (st.get(p.replace("|", ">"), 0.0), st.get(">".join(reversed(p.split("|"))), 0.0))  # noqa: E731
    table = []
    for p, kind in m["mapa"].items():
        x, y = start(p)
        a, b = p.split("|")
        table.append({"par": p, "tipo": kind, "inicio": [x, y], "ja_juntos": p in old, "perto": close[p], "ainda_perto_no_fim": stayed[p], "avancos": advances[p], "avancos_aceitos": accepted[p], "atracao_nos_dois_fim": both[f"{a}>{b}"], "so_um_fim": one[f"{a}>{b}"] + one[f"{b}>{a}"]})
    free = [t for t in table if t["tipo"] in ("aberto nos dois sentidos", "aberto se houver descoberta") and not t["ja_juntos"]]
    group = lambda t: "atração escrita dos dois lados" if min(t["inicio"]) >= 0.20 else "atração escrita de um lado" if max(t["inicio"]) >= 0.20 else "sem atração escrita"  # noqa: E731
    by = {}
    for t in free:
        g = by.setdefault(group(t), {"pares": 0, "formaram_alguma_vez": 0, "formacoes": 0, "vidas_possiveis": 0})
        g["pares"] += 1
        g["formaram_alguma_vez"] += t["perto"] > 0
        g["formacoes"] += t["perto"]
        g["vidas_possiveis"] += n
    new = {t["par"]: t["perto"] for t in free if t["perto"]}
    total = sum(new.values())
    lives = [sum(k in new for k in r["close"]) for r in rows.values()]
    return {"origem": "observado", "vidas": n, "dias": 60, "sementes": [min(rows), max(rows)], "por_inicio": by, "novos": new, "formacoes": total, "contagens_separadas": {"pares_unicos_que_formaram": len(new), "pares_que_podiam": len(free), "formacoes_somadas_nas_vidas": total, "vidas_com_algum_casal_novo": share(sum(z > 0 for z in lives), n), "casais_novos_por_vida": interval(lives),
                                    "eventos_de_avanco_somados": sum(advances[t["par"]] for t in free), "avancos_dos_pares_que_formaram": sum(advances[p] for p in new)}, "maior_fatia": round(max(new.values()) / total, 3), "indice_de_concentracao": round(sum((z / total) ** 2 for z in new.values()), 3),
            "pares_efetivos": round(1 / sum((z / total) ** 2 for z in new.values()), 2), "nasceram": {k: z for k, z in born.most_common() if z}, "sumiram": dict(lost.most_common()), "ficaram": dict(kept.most_common()), "um_lado_so": {k: z for k, z in one.most_common() if z}, "tabela": [t for t in table if t["perto"] or t["so_um_fim"] or t["atracao_nos_dois_fim"]]}


# -- one life, one row ------------------------------------------------------------------------------------------------------
def _at(r: dict, way: str, i: int, k: int = -1) -> float:
    a, b = way.split(">")
    o, side = (b, 0) if a == EVA else (a, 1)
    return r["shots"][k][1][o][side][i]


def life(r: dict) -> dict:
    out = {}
    for x in WAYS:
        name = x.replace("vit.", "")
        for i, dim in ((0, "atracao"), (1, "afeto"), (2, "admiracao"), (3, "confianca")):
            out[f"{dim} {name}"] = _at(r, x, i)
        out[f"atracao maxima {name}"] = max(_at(r, x, 0, k) for k in range(len(r["shots"])))
        h = r["held"].get(x, {"open": 0, "did": 0})
        out[f"podia {name}"], out[f"agiu {name}"] = h["open"], h["did"]
    out |= {"conversas eva-beatriz": r["talks"].get(BEA, 0), "conversas eva-otavio": r["talks"].get(OTA, 0), "projetos de eva": len(r["projects"]), "confianca de eva em si": r["worth"],
            "casais novos": len([k for k in r["city"]["kissed"] if k not in OLD]), "atracoes que nascem": len(r["city"]["crossed"]), "atracoes que somem": len(r["city"]["faded"]), "conversas na cidade": r["city"]["talks"], "pares que conversam": len(r["city"]["pairs"]),
            "admiracao na cidade": r["city"]["admiration"], "registros de laco": r["city"]["rows"], "limites": r["city"]["limits"], "desistencias": r["city"]["tired"]}
    return out


def arm(name: str, base: dict[int, dict]) -> dict:
    rows = lab.load(name)
    if not rows:
        return {}
    n, xs = len(rows), {s: life(r) for s, r in rows.items()}
    means = {k: interval([x[k] for x in xs.values()]) for k in next(iter(xs.values()))}
    same = sorted(set(rows) & set(base))
    diff = {} if name == "C0" or not same else {k: interval([xs[s][k] - life(base[s])[k] for s in same]) for k in means}
    near = {o: share(sum((r["ties"].get(o) or [0, 0])[1] >= 5 for r in rows.values()), n) for o in (BEA, OTA)}
    held = {}
    for x in WAYS:
        hs = [r["held"].get(x) for r in rows.values()]
        hs = [h for h in hs if h]
        if hs:
            against, turns = Counter(), sum(h["open"] for h in hs)
            for h in hs:
                against.update({k: z / turns for k, z in h["against"].items()})
            held[x] = {"vidas": len(hs), "momentos": turns, "agiu": sum(h["did"] for h in hs), "chance_media": round(sum(h["p"] for h in hs) / turns, 3), "contra": {k: round(z, 2) for k, z in sorted(against.items(), key=lambda z: z[1])[:5]}}
    return {"o_que_e": lab.ARMS[name]["what"], "origem": "observado" if name == "C0" else "controlado", "tipo": lab.ARMS[name]["kind"], "vidas": n, "dias": next(iter(rows.values()))["days"], "sementes": sorted(rows), "medias": means, "diferenca_de_C0": diff,
            "chegou_a_030": {x: share(sum(max(_at(r, x, 0, k) for k in range(1, len(r["shots"]))) >= LINE for r in rows.values()), n) for x in WAYS}, "beijo_ou_mais": near, "podia_e_nao_fez": held,
            "casais": dict(Counter(k for r in rows.values() for k in r["city"]["kissed"] if k not in OLD).most_common()), "eva_com": dict(Counter(o for r in rows.values() for o, t in r["ties"].items() if t[1] >= 5).most_common()),
            "sem_romance": share(sum(not any(t[1] >= 5 for t in r["ties"].values()) for r in rows.values()), n), "problemas": sum(bool(r["problems"]) for r in rows.values()), "pares_impedidos": sum(bool(r["barred"]) for r in rows.values()), "quase": sum(sum(r["city"]["almost"].values()) for r in rows.values())}


def written(base: dict[int, dict]) -> dict:
    """Does what is written on the first day decide who becomes a couple? The same seeds, with the attraction, then the whole record, erased or moved.

    ``da_ficha`` are the seven free pairs whose affection is written on both sides."""
    out = {"origem": "controlado"}
    for name in ("C0", "SEM-ESCRITO", "ESCRITO-SORTEADO", "SEM-FICHA", "FICHA-SORTEADA"):
        rows = {s: r for s, r in lab.load(name).items() if s in base}
        if not rows:
            continue
        w0 = next((r["written"] for r in lab.load("SEM-FICHA").values() if r.get("written")), {"apagados": []})
        first = set(w0["apagados"])
        new = {s: [k for k in r["city"]["kissed"] if k not in OLD] for s, r in rows.items()}
        drawn = {s: set((r.get("written") or {}).get("escritos", ())) for s, r in rows.items()}
        n = len(rows)
        out[name] = {"vidas": n, "pares_unicos": len({k for z in new.values() for k in z}), "formacoes": sum(map(len, new.values())), "casais_novos_por_vida": interval([len(z) for z in new.values()]), "vidas_com_algum": share(sum(bool(z) for z in new.values()), n),
                     "entre_os_pares_da_ficha": sum(k in first for z in new.values() for k in z), "entre_os_pares_sorteados": sum(k in drawn[s] for s, z in new.items() for k in z), "sorteados_somados": sum(map(len, drawn.values())), "da_ficha_somados": len(first) * n,
                     "fora_dos_dois": sum(k not in first and k not in drawn[s] for s, z in new.items() for k in z), "quais": dict(Counter(k for z in new.values() for k in z).most_common())}
    return out


def layers(script: str = "stages") -> dict:
    """Orientation, awareness, attraction and the decision to act, counted apart."""
    read = _read(script)
    out = {"origem": "roteirizado"}
    for k, rows in read.items():
        n, day = len(rows), lambda q: sorted(r[q] for r in rows if r[q])  # noqa: E731
        out[k] = {"sementes": n, "precisa_descobrir": sum(r["abre"] for r in rows), "sorteio_abre_a_porta": sum(r["click"] >= 0.35 for r in rows), **{q: {"vezes": len(day(q)), "dia_mediano": day(q)[len(day(q)) // 2] if day(q) else None, "primeiro": day(q)[0] if day(q) else None} for q in ("notou", "descobriu", "atraída", "imaginou um passo")},
                  "soube_e_nao_se_atraiu": sum(bool(r["descobriu"]) and not r["atraída"] for r in rows), "afeto_no_fim": interval([r["afeto"] for r in rows])}
    return out


def autonomy() -> dict:
    """What each of the three does with sixty free days, with Eva in the city and without her."""
    out = {"origem": "controlado"}
    for name in ("C0", "SEM-EVA"):
        rows = {s: r for s, r in lab.load(name).items() if "people" in r}
        for v in (EVA, BEA, OTA):
            if not rows or name == "SEM-EVA" and v == EVA:
                continue
            xs = [r["people"][v] for r in rows.values()]
            mine = [{o: z for o, z in x["talks"].items() if o != EVA} for x in xs]
            love = Counter(o for x in xs for o, t in x["ties"].items() if t[1] >= 5)
            out[f"{v} | {name}"] = {"vidas": len(xs), "projetos_terminados": interval([len(x["projects"]) for x in xs]), "quais": dict(Counter(p for x in xs for p in x["projects"]).most_common(6)), "conversas_sem_contar_eva": interval([sum(z.values()) for z in mine]), "pessoas_com_quem_conversa": interval([len(z) for z in mine]),
                                    "com_quem": dict(sum((Counter(z) for z in mine), Counter()).most_common(6)), "horas": {k: round(sum(x["min"].get(k, 0) for x in xs) / len(xs) / 60, 1) for k, _ in sum((Counter(x["min"]) for x in xs), Counter()).most_common(12)}, "sente_alguma_coisa_por": dict(Counter(o for x in xs for o in x["wants"]).most_common(8)), "intimidade_com": dict(love.most_common()),
                                    "vidas_sem_ninguem": share(sum(not any(t[1] >= 5 for t in x["ties"].values()) for x in xs), len(xs))}
    return out


#: what each proposal asks, what would count for it and what would count against it
CHANGES = ("I-laco", "I-limiar", "I-porta", "I-admira", "I-pergunta", "I-procura", "I-juntos")


def change(name: str, base: dict[int, dict]) -> dict:
    """One proposal against the same seeds without it: variety, coherence, choices, regressions and cost. Never "more romance" alone."""
    rows = {s: r for s, r in lab.load(name).items() if s in base}
    if not rows:
        return {}

    def of(r: dict) -> dict:
        new, fresh = [k for k in r["city"]["kissed"] if k not in OLD], r["fresh"].values()
        sides = [z for x in fresh for z in x[1:]]
        return {"pares que começaram do zero e conversam": len(fresh), "desses, com apego (0,10 ou mais)": sum(any(z[5] >= 0.10 for z in x[1:]) for x in fresh), "desses, com confidência (0,10 ou mais)": sum(any(z[6] >= 0.10 for z in x[1:]) for x in fresh), "desses, com admiração (0,20 ou mais)": sum(any(z[3] >= 0.20 for z in x[1:]) for x in fresh),
                "desses, com confiança (0,30 ou mais)": sum(any(z[2] >= 0.30 for z in x[1:]) for x in fresh), "afeto acima de 0,80 sem apego": sum(z[1] >= 0.80 and z[5] < 0.05 for z in sides), "casais novos": len(new), "atrações que nascem": len(r["city"]["crossed"]), "atrações que somem": len(r["city"]["faded"]), "conversas na cidade": r["city"]["talks"], "pares que conversam": len(r["city"]["pairs"]),
                "projetos de Eva": len(r["projects"]), "limites": r["city"]["limits"], "desistências": r["city"]["tired"], "Eva sem romance": float(not any(t[1] >= 5 for t in r["ties"].values()))}
    xs, ys = {s: of(r) for s, r in rows.items()}, {s: of(base[s]) for s in rows}
    var = lambda rs: Counter(k for r in rs for k in r["city"]["kissed"] if k not in OLD)  # noqa: E731
    spread = lambda c: round(1 / sum((z / sum(c.values())) ** 2 for z in c.values()), 2) if c else 0.0  # noqa: E731
    a, b = var(rows.values()), var([base[s] for s in rows])
    return {"sementes_pareadas": len(rows), "antes": {k: interval([y[k] for y in ys.values()]) for k in next(iter(ys.values()))}, "diferenca": {k: interval([xs[s][k] - ys[s][k] for s in xs]) for k in next(iter(xs.values()))}, "pares_unicos": [len(b), len(a)], "pares_efetivos": [spread(b), spread(a)], "casais_antes": dict(b.most_common()), "casais_depois": dict(a.most_common()),
            "problemas_de_integridade": sum(bool(r["problems"]) for r in rows.values()), "atracao_onde_nao_podia": sum(bool(r["barred"]) for r in rows.values()), "custo_relativo": _read("custo").get("relativo", {}).get(name), "custo_do_motor_contra_ele_mesmo": _read("custo").get("relativo", {}).get("motor de novo")}


def _read(k: str) -> dict:
    f = lab.HOME / f"{k}.json"
    return json.loads(f.read_text(encoding="utf8")) if f.exists() else {}


def work() -> dict:
    """Offers and refusals of ninety days, from the lives of Eva's lab."""
    out = {}
    for name in ("DOSSIE", "DILEMA", "SEM-R"):
        rows = eva.load(name)
        doors = Counter()
        for r in rows.values():
            for z in r["events"]:
                if z[1] == "porta" and z[2][0] == EVA:
                    doors["|".join((z[2][1], "aceitou" if z[4]["accepted"] else "recusou", "com condição" if z[4]["strings"] else "sem condição", z[3]))] += 1
        out[name] = {"vidas": len(rows), "portas": dict(doors.most_common()), "projetos_por_vida": interval([len(r["projects"]) for r in rows.values()])}
    return {"origem": "observado", "dias": 90, **out}


def collect() -> dict:
    read = _read
    m = map_of_pairs()
    base = lab.load("C0")
    arms = {k: a for k in lab.ARMS if (a := arm(k, base))}
    paths = {k: {str(s): [[d, [_at(r, x, i, j) for x in WAYS for i in range(4)]] for j, (d, *_ ) in enumerate(r["shots"])] for s, r in lab.load(k).items()} for k in arms}
    return {"achados_confirmados": [{"origem": k, "achado": x} for k, x in said.CONFIRMED], "hipoteses_abertas": said.OPEN, "decisoes_da_autora": said.DECISIONS, "limites": said.LIMITS,
            "versao": "V0.4 experimental, branch feature/v04-relational-freedom", "linha": LINE, "origens": {"observado": "vidas inteiras, sem nada imposto além do cenário", "controlado": "uma condição escrita no primeiro dia ou uma função trocada", "calculado": "as regras perguntadas direto, sem rodar a cidade", "roteirizado": "horas impostas entre duas pessoas"},
            "calculado": read("fixed"), "roteirizado": {k: read(k) for k in ("scripts", "absence", "fallen")}, "estados_posados": read("minds"), "pares_da_cidade": m, "diversidade": diversity(m), "inicio_escrito": written(base), "orientacao_em_camadas": layers(), "vinculos_do_zero": read("emergence"), "recuo": read("retreat"), "influencia": read("influence"), "consentimento": read("consent"), "autonomia": autonomy(), "autonomia_afetiva": layers("others"),
            "sete_mudancas": {k: z for k in CHANGES if (z := change(k, base))}, "recomendacoes": {k: {"diff": f"reports/v04/propostas/{z['patch']}", "hipotese": z["why"], "recomendacao": z["verdict"]} for k, z in said.CHANGES.items()}, "diffs_conferidos": read("equiv"), "salvar_e_reabrir": read("reabre"), "custo_medido": read("custo"), "trabalho": work(), "bracos": arms, "trajetorias": paths}


def main() -> None:
    d = collect()
    OUT.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
    print(OUT.name, f"{OUT.stat().st_size / 1024:.0f} KB,", len(d["bracos"]), "braços")


if __name__ == "__main__":
    main()
