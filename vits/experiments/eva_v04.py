"""Eva's laboratory (V0.4): the same person, many lives. Reading only: nothing here moves the world.

    python -m vits.experiments.eva_v04 [--jobs 4] [--seeds 16] [--days 90] [arm ...]
    python -m vits.experiments.eva_v04 --collect reports/v04/EVA_LAB_RESULTS.json

The questions come from the author's addendum and from her dossier. They are asked to lives that already
happened: they are not endings anybody asks for, and a pattern that never shows up is reported as never
having shown up. The novel of the dossier is not reproduced. Nothing here is canon.
"""
from __future__ import annotations

import argparse
import gzip
import json
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from .. import vocab as V
from ..compute.backend import CACHE
from ..psychology import memory
from ..simulation import engine
from ..simulation.clock import DAY
from ..simulation.scenario import build
from ..story import acts, terms as T
from ..story.state import tie
from . import v04
from .v04_report import interval, share

HOME = CACHE / "eva_v04"
EVA, BEA, OTA = "vit.eva", "vit.beatriz", "vit.otavio"
TWO = (BEA, OTA)
WHOLE = v04.ARMS["TUDO"]["branches"]
NEAR = f"{WHOLE}+V4-R+P4-MENTORIA+P4-MOSTRA"
NOVEL = f"{NEAR}+P4-PERFIL+P4-ENCANTO"
ARMS = {"V031": v04.FULL, "V04": WHOLE, "R": f"{WHOLE}+V4-R", "TUDO": NEAR, "DOSSIE": NOVEL, "DILEMA": f"{NOVEL}+P4-LOTE", "SEM-R": NOVEL.replace("+V4-R", "")}
LABEL = {"V031": "V0.3.1", "V04": "V0.4", "R": "V0.4 com repercussão", "TUDO": "Eva do jogo, com ocasiões", "DOSSIE": "Eva do dossiê, com ocasiões", "DILEMA": "Eva do dossiê, com o dilema", "SEM-R": "Eva do dossiê, sem repercussão"}
DIMS = ("atração", "afeto", "admiração", "confiança", "respeito", "mágoa", "familiaridade")
IX = (V.ATTRACTION, V.AFFECTION, V.ADMIRATION, V.TRUST, V.RESPECT, V.RESENTMENT, V.FAMILIARITY)
KEEP = ("passo", "vinculo", "limite", "desistencia", "ausencia", "descoberta", "atracao", "quimica", "releitura", "convivio", "confianca", "porta", "sem_porta", "revisao", "soube", "achou", "interesse_percebido", "contato", "recusa")
EXTRA = ("frm", "to", "rung", "what", "act", "accepted", "strings", "amount", "project", "p", "go", "no", "fid", "level", "causes", "talks", "unanswered", "gender")


def _tie(w, a: str, b: str) -> list[float]:
    r = w.vits[a].rel_to(b)
    return [round(r[i], 3) for i in IX]


def run(job: dict) -> dict:
    t0 = time.perf_counter()
    w = build(job["seed"], "deep", f"v03:{job['branches']}", job.get("overrides"), trace=1)
    w.focus = EVA
    S, e, opening = w.story, w.vits[EVA], w.time
    others = [v.id for v in w.vits.values() if v.adult and v.id != EVA]
    met0 = {o: (e.met.get(o) or (0, 0))[1] for o in others}
    seen, last, evs, why, shots, worth, between = -1, 0, [], {}, [], [], []
    bo0 = (w.vits[BEA].met.get(OTA) or (0, 0))[1]

    def photo(day):
        shots.append([day, {o: [_tie(w, EVA, o), _tie(w, o, EVA)] for o in others}])
        between.append([day, _tie(w, BEA, OTA), _tie(w, OTA, BEA)])
        worth.append([day, round(S.get("worth", {}).get(EVA, {}).get("x", 0.0), 3), round(e.project["progress"], 3), e.project["name"]])
    photo(0)
    for d in range(1, job["days"] + 1):
        for q in range(1, 5):
            engine.advance(w, opening + (d - 1) * DAY + q * DAY // 4)
            for x in e.log:
                if x["kind"] == "decisao" and x["t"] > seen:
                    if x["target"] in TWO or x["act"] in ("projeto", "campanha", "estudar"):
                        c = why.setdefault(f"{x['act']}>{x['target']}" if x["target"] else x["act"], {"n": 0, "why": {}})
                        c["n"] += 1
                        for y in x["why"][:3]:
                            if y["v"] > 0:
                                c["why"][y["label"]] = round(c["why"].get(y["label"], 0.0) + y["v"], 3)
            seen = max([seen, *(x["t"] for x in e.log)])
        for x in S["log"]:
            if x["id"] > last and x["kind"] in KEEP and EVA in x["who"] and not (x["kind"] == "contato" and acts.classify(x["act"]) == "friendly_contact" and not set(x["who"][:2]) & set(TWO)):
                evs.append([x["t"] // DAY + 1, x["kind"], x["who"][:6], x["cause"], {z: x[z] for z in EXTRA if z in x}])
        last = max((x["id"] for x in S["log"]), default=last)
        if d % 5 == 0:
            photo(d)
    day = w.time // DAY + 1
    keep = lambda m: {"d": m["t"] // DAY + 1, "text": m["text"], "val": m["val"], "imp": m["imp"], "read": m.get("read", ""), "role": m.get("role", ""), "deed": m.get("deed", 0), "sal": round(memory.salience(m, day, w.p), 3)}
    lived = lambda v, o: [keep(m) for m in w.vits[v].memories if m["about"] and m["about"][0] == o and m["src"] == "vivida"]
    ties = {o: [t["kind"], t["rung"], t["climate"]] for o in others for t in (tie(w, EVA, o),) if t}
    return {"seed": job["seed"], "days": job["days"], "shots": shots, "worth": worth, "worth_all": {k: round(x["x"], 3) for k, x in S.get("worth", {}).items()}, "from": {k: round(x, 3) for k, x in S.get("worth", {}).get(EVA, {}).get("from", {}).items()},
            "events": evs, "why": why, "talks": {o: (e.met.get(o) or (0, 0))[1] - met0[o] for o in others if (e.met.get(o) or (0, 0))[1] > met0[o]}, "ties": ties,
            "memories": {o: [lived(EVA, o), lived(o, EVA)] for o in others if o in TWO or any("deed" in m and m["about"] and m["about"][0] == o for m in e.memories)}, "projects": list(e.stats["projects"]), "between": between, "talks_bo": (w.vits[BEA].met.get(OTA) or (0, 0))[1] - bo0, "others": {o: round(max((w.vits[o].rel_to(x)[V.ATTRACTION] for x in others if x != o), default=0.0), 3) for o in others}, "doors_all": sum(x["kind"] == "porta" for x in S["log"]),
            "problems": engine.problems(w), "seconds": round(time.perf_counter() - t0, 2)}


# -- the questions ----------------------------------------------------------------------------------------------------
def _path(r: dict, o: str, i: int, back: bool = False) -> list[float]:
    return [s[1][o][back][i] for s in r["shots"]]


def _regard(r: dict, o: str) -> list[float]:
    return [0.6 * a + 0.4 * b for a, b in zip(_path(r, o, 2), _path(r, o, 4))]


def _romantic(r: dict, a: str, b: str) -> list[list]:
    return [e for e in r["events"] if e[1] in ("contato", "recusa") and e[2][:2] == [a, b] and acts.classify(e[4]["act"]) == "romantic_initiative"]


def ask(r: dict) -> dict[str, bool]:
    """Yes or no, for one life. The names of the questions are in ``QUESTIONS``."""
    adults = list(r["shots"][0][1])
    att = {o: _path(r, o, 0) for o in adults}
    back = {o: _path(r, o, 0, True) for o in adults}
    reg = {o: _regard(r, o) for o in adults}
    bound = {o for o, (kind, rung, climate) in r["ties"].items() if kind in T.COUPLE and climate != T.ENDED}
    top = [x[1] for x in r["worth"]]
    said = [e for e in r["events"] if e[1] == "limite" and e[2][1] == EVA]                         # [who asked, who has to respect it]
    after = [e for l in said for e in _romantic(r, EVA, l[2][0]) if e[0] > l[0]]
    first = next((x[0] for x in r["worth"] if x[1] >= 0.15), None)
    own = [e for e in r["events"] if e[1] == "porta" and e[2][0] == EVA]
    times = range(len(r["shots"]))
    learned = r["talks"].get(BEA, 0) >= 4 and reg[BEA][-1] >= reg[BEA][0] + 0.05
    talks = sum(r["talks"].values()) or 1
    return {
        "mentoria": learned and max(att[BEA]) < 0.15 and r["from"].get(BEA, 0) > 0,
        "mentora_sem_desejo": learned and max(back[BEA]) < 0.10,
        "afeto_sem_desejo": max(_path(r, BEA, 1)) >= 0.35 and max(att[BEA]) < 0.10,
        "desejo_sem_vinculo": max(att[OTA]) >= 0.30 and OTA not in bound,
        "ele_admira_sem_desejo": max(_path(r, OTA, 2, True)) >= 0.25 and max(back[OTA]) < 0.10,
        "desejo_com_decepcao": any(att[o][i] >= 0.30 and max(reg[o][:i + 1]) - reg[o][i] >= 0.05 for o in TWO for i in times),
        "duas_pessoas": any(sum(att[o][i] >= 0.30 for o in adults) >= 2 for i in times),
        "os_dois": any(att[BEA][i] >= 0.30 and att[OTA][i] >= 0.30 for i in times),
        "limite_respeitado": bool(said) and not after,
        "limite_quebrado": bool(after),
        "prestigio_sem_volta": any(reg[o][-1] >= 0.35 and max(back[o]) < 0.10 and o not in bound for o in TWO),
        "confianca_e_porta": first is not None and any(e[0] >= first for e in own),
        "porta_recusada": any(not e[4]["accepted"] for e in own),
        "sem_porta": not own and any(e[1] == "sem_porta" and e[2][0] == EVA for e in r["events"]),
        "reviu": any(e[1] == "revisao" and e[2][0] == EVA for e in r["events"]),
        "so_o_projeto": r["worth"][-1][3] != r["worth"][0][3] and all(max(att[o]) < 0.15 for o in TWO),
        "outros_circulos": sum(r["talks"].get(o, 0) for o in TWO) < 0.03 * talks,
        "irmaos_discordam": any(z[k][5] >= r["between"][0][k][5] + 0.15 for z in r["between"] for k in (1, 2)),
        "todos_por_eva": sum(back[o][-1] >= 0.30 for o in adults) >= 5,
    }


QUESTIONS = {"mentoria": "Eva admira Beatriz e ganha confiança com ela, sem desejo", "mentora_sem_desejo": "Beatriz é só mentora, sem atração por Eva", "afeto_sem_desejo": "Eva tem afeto por Beatriz, sem desejo", "desejo_sem_vinculo": "Eva deseja Otávio e nenhum vínculo se forma",
             "ele_admira_sem_desejo": "Otávio admira Eva e não se interessa por ela", "desejo_com_decepcao": "Eva deseja um dos dois e o admira menos", "duas_pessoas": "Eva deseja duas pessoas ao mesmo tempo, quaisquer que sejam", "os_dois": "Eva deseja Beatriz e Otávio ao mesmo tempo",
             "limite_respeitado": "Alguém pôs um limite e Eva parou", "limite_quebrado": "Alguém pôs um limite e Eva insistiu", "prestigio_sem_volta": "Eva admira um dos dois, que não se interessa", "confianca_e_porta": "Eva ganha confiança e depois recebe uma oportunidade", "porta_recusada": "Eva recusa uma oportunidade",
             "sem_porta": "O trabalho de Eva avança e ninguém se oferece", "reviu": "Eva muda de opinião sobre alguém ao descobrir um dano", "so_o_projeto": "Eva termina um projeto sem se envolver com nenhum dos dois", "outros_circulos": "Eva quase não convive com os dois", "irmaos_discordam": "Beatriz e Otávio se desentendem entre si", "todos_por_eva": "Cinco pessoas ou mais atraídas por Eva"}


ROADS = {"vinculo": "vínculo afetivo com Beatriz ou Otávio", "desejo": "desejo por um dos dois, sem vínculo", "mentoria": "admiração e aprendizado, sem desejo", "decepcao": "decepção e distância", "autonomia": "algo próprio que avançou",
         "outros": "a história de amor foi com outra pessoa", "nada": "quase não conviveu com os dois"}


def roads(r: dict) -> list[str]:
    """One life may be on several roads at once, and most are."""
    out = []
    for o in TWO:
        att, aff, reg = _path(r, o, 0), _path(r, o, 1), _regard(r, o)
        k = r["ties"].get(o, ["", 0, ""])
        if k[1] >= T.KISS and k[2] != T.ENDED or k[0] in T.COUPLE:
            out.append("vinculo")
        elif max(att) >= 0.30:
            out.append("desejo")
        elif reg[-1] >= reg[0] + 0.05 and r["talks"].get(o, 0) >= 4:
            out.append("mentoria")
        if max(reg) - reg[-1] >= 0.08:
            out.append("decepcao")
    if any(e[1] == "porta" and e[2][0] == EVA for e in r["events"]) or r["worth"][-1][3] != r["worth"][0][3]:
        out.append("autonomia")
    if any(rung >= T.KISS and climate != T.ENDED and o not in TWO for o, (kind, rung, climate) in r["ties"].items() if kind != T.PAST):
        out.append("outros")
    if sum(r["talks"].get(o, 0) for o in TWO) < 4:
        out.append("nada")
    return [k for k in ROADS if k in out]


def numbers(r: dict) -> dict[str, float]:
    end = r["shots"][-1][1]
    pick = lambda o, i, back=False: end[o][back][i]
    return {"atracao_eva_beatriz": pick(BEA, 0), "atracao_beatriz_eva": pick(BEA, 0, True), "atracao_eva_otavio": pick(OTA, 0), "atracao_otavio_eva": pick(OTA, 0, True),
            "admiracao_beatriz": pick(BEA, 2), "admiracao_otavio": pick(OTA, 2), "confianca_beatriz": pick(BEA, 3), "confianca_otavio": pick(OTA, 3), "conversas_beatriz": r["talks"].get(BEA, 0), "conversas_otavio": r["talks"].get(OTA, 0), "conversas_entre_os_dois": r["talks_bo"], "atraidos_por_eva": sum(z[1][0] >= 0.30 for z in end.values()), "atraidos_por_outra_pessoa": sum(z >= 0.30 for z in r["others"].values()),
            "confianca_em_si": r["worth"][-1][1], "confianca_maxima": max(x[1] for x in r["worth"]), "sessoes": sum(c["n"] for k, c in r["why"].items() if k == "projeto"),
            "portas_aceitas": sum(e[1] == "porta" and e[2][0] == EVA and e[4]["accepted"] for e in r["events"]), "portas_recusadas": sum(e[1] == "porta" and e[2][0] == EVA and not e[4]["accepted"] for e in r["events"]), "portas_na_cidade": r["doors_all"]}


def load(name: str) -> dict[int, dict]:
    p = HOME / f"{name}.jsonl.gz"
    if not p.exists():
        return {}
    with gzip.open(p, "rt", encoding="utf8") as f:
        return {r["seed"]: r for r in map(json.loads, f)}


def collect(path: Path) -> dict:
    out = {"arms": {}, "against": {}}
    lives = {k: load(k) for k in ARMS}
    for k, rows in lives.items():
        if not rows:
            continue
        q, n = [ask(r) for r in rows.values()], len(rows)
        num = [numbers(r) for r in rows.values()]
        ways = Counter("+".join(roads(r)) for r in rows.values())
        out["arms"][k] = {"label": LABEL[k], "branches": ARMS[k], "lives": n, "seeds": sorted(rows), "days": next(iter(rows.values()))["days"], "problems": sum(bool(r["problems"]) for r in rows.values()),
                          "tests": {t: share(sum(x[t] for x in q), n) + [sum(x[t] for x in q)] for t in q[0]}, "numbers": {z: interval([x[z] for x in num]) for z in num[0]},
                          "roads": {z: sum(z in roads(r) for r in rows.values()) for z in ROADS}, "mixes": dict(ways.most_common())}
    for a, b in (("V031", "V04"), ("V04", "R"), ("R", "TUDO"), ("TUDO", "DOSSIE"), ("DOSSIE", "DILEMA"), ("SEM-R", "DOSSIE")):
        both = sorted(set(lives[a]) & set(lives[b]))
        if both:
            x, y = {s: numbers(lives[a][s]) for s in both}, {s: numbers(lives[b][s]) for s in both}
            out["against"][f"{b} - {a}"] = {z: interval([y[s][z] - x[s][z] for s in both]) for z in x[both[0]]}
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
    return out


def main(argv=None) -> None:
    q = argparse.ArgumentParser()
    q.add_argument("arm", nargs="*")
    q.add_argument("--jobs", type=int, default=2)
    q.add_argument("--seeds", type=int, default=16)
    q.add_argument("--first", type=int, default=200)
    q.add_argument("--days", type=int, default=90)
    q.add_argument("--collect", type=Path)
    q = q.parse_args(argv)
    if q.collect:
        collect(q.collect)
        return
    HOME.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(min(4, q.jobs)) as pool:
        for name in q.arm or ARMS:
            old = {s: r for s, r in load(name).items() if r["days"] == q.days}
            todo = [{"seed": s, "days": q.days, "branches": ARMS[name]} for s in range(q.first, q.first + q.seeds) if s not in old]
            if not todo:
                continue
            t0 = time.perf_counter()
            rows = list(pool.map(run, todo))
            with gzip.open(HOME / f"{name}.jsonl.gz", "wt", encoding="utf8") as f:
                for r in sorted([*old.values(), *rows], key=lambda r: r["seed"]):
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
            print(f"{name}: {len(todo)} vidas em {time.perf_counter() - t0:.0f} s, {sum(bool(r['problems']) for r in rows)} com problema", flush=True)


if __name__ == "__main__":
    main()
