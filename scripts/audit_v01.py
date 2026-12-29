"""Causal audit of the VITS 0.1 baseline.

The original package in ``legacy/v0.1`` is never modified. This script:

1. re-runs the original ``check.py`` protocol (50 seeds, 14 days, 4 conditions)
   and compares it with the ``resultados.txt`` shipped in the package;
2. re-implements ``step`` with switchable flags, proves the clone is identical to
   the original when every flag is at its default, and only then uses the flags
   to locate the origin of the 47 / 0 / 3 asymmetry;
3. measures side findings (order dependence, vanished money, identity collisions,
   relationship semantics).

Usage:  python scripts/audit_v01.py [--seeds 50] [--out reports/baseline_v01.json]
"""
from __future__ import annotations

import argparse
import ast
import importlib.util
import itertools
import json
import math
import os
import platform
import random
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEGACY = ROOT / "legacy" / "v0.1"
sys.dont_write_bytecode = True


def load_legacy():
    """Import the untouched original module under a private name."""
    spec = importlib.util.spec_from_file_location("vits_v01_lab", LEGACY / "lab.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


lab = load_legacy()

DEFAULT_FLAGS = dict(
    vote_rule="original",      # original | drive_only | no_cash | no_trust | coin
    turnout="original",        # original | universal
    noise=None,                # None = mode default
    assembly_weight=None,      # None = by drive, number = same for everybody
    memory_encounter=True,     # memory term on the encounter utility (Deep)
    memory_assembly=True,      # memory term on the assembly utility (Deep)
    faith_utility=True,        # +2 on communal work for same organised faith
    faith_response=True,       # +0.08 on acceptance for same organised faith
    hazard=True,               # Weibull impulse clock (Deep)
    cash_work_bonus=True,      # +3 to work when the house has less than 40
    house_order=None,          # permutation of household processing order
    member_order=None,         # permutation of residents inside each household
    minors_blocked=True,
)


def clone_step(s, mode, flags):
    """Flagged clone of the original step(). Defaults must equal the original."""
    f = {**DEFAULT_FLAGS, **flags}
    s["dia"] += 1
    d = s["dia"]
    pop = s["pessoas"]
    before = {k: p.copy() for k, p in pop.items()}
    names = list(pop)
    if f["house_order"] is not None:
        rank = {lab.HOUSES[h]: i for i, h in enumerate(f["house_order"])}
        names.sort(key=lambda n: rank[pop[n]["casa"]])  # stable inside each house
    if f["member_order"] is not None:
        blocks = [names[i:i + 6] for i in range(0, len(names), 6)]
        names = [b[k] for b in blocks for k in f["member_order"]]
    for name in names:
        p = pop[name]
        q = before[p["alvo"]]
        house = p["casa"]
        cash = s["caixa"][house]
        r = random.Random(f"{s['seed']}/{name}/{d}")
        adult = p["idade"] >= 18
        same = int(p["fé"] == q["fé"] != "livre")
        u = list(lab.WEIGHTS[p["drive"]])
        if f["assembly_weight"] is not None:
            u[3] = f["assembly_weight"]
        u[1] += .18 * (int(p["iniciativa"]) - 3)
        u[0] += .18 * (int(p["cautela"]) - 3)
        if f["cash_work_bonus"]:
            u[0] += 3 * (cash < 40)
        u[1] += p["confiança"] / 4
        if f["faith_utility"]:
            u[2] += same * 2
        if not adult:
            u[0] = u[3] = -100
        p["energia"] = min(100, p["energia"] + 30 - (15 if d % 3 == 0 else 5) * p["sono"])
        if mode == "deep":
            t = p["espera"]
            p["pressão"] += (((t + 1) / 4) ** 1.6 - (t / 4) ** 1.6) * math.exp(.12 * u[1])
            p["espera"] += 1
            u[1] += (3 * (p["pressão"] >= p["limiar"]) if f["hazard"] else 0) \
                + (p["memória"] if f["memory_encounter"] else 0)
            if f["memory_assembly"]:
                u[3] += int(q["memória"] > 0)
        noise = f["noise"] if f["noise"] is not None else (.28 if mode == "lite" else 1.15)
        scores = [x + r.uniform(-noise, noise) for x in u]
        choice = max(range(4), key=scores.__getitem__)
        action = lab.ACTIONS[choice]
        delta = 0
        overridden = False
        if p["energia"] < 35:
            overridden = True
            action = "descanso"
            p["energia"] = min(100, p["energia"] + 34)
        else:
            p["energia"] -= [34, 22, 28, 26][choice]
            if choice == 0:
                delta = 9
            if choice == 1:
                bonus = .08 * same if f["faith_response"] else 0
                response = 1 if r.random() < .42 + .04 * q["confiança"] + bonus else -1
                p["confiança"] = max(-5, min(8, p["confiança"] + response))
                p["memória"] = max(-2, min(2, .7 * p["memória"] + response))
                p.update(pressão=0, espera=0, limiar=r.expovariate(1))
                action += " · " + ("acolhida" if response > 0 else "recusa")
            if choice == 2 and adult and cash >= 2:
                delta = -2
                s["fundo"] += 2
            if choice == 3 and d <= 7:
                s["urna"][name] = vote(p, q, cash, f, s["seed"], name)
        s["caixa"][house] += delta
        s["log"].append(dict(dia=d, nome=name, alvo=p["alvo"], ação=action, modo=mode,
                             pontos=[round(x, 2) for x in scores], saldo=delta,
                             energia=round(p["energia"]), confiança=p["confiança"]))
        noiseless = max(range(4), key=u.__getitem__)
        s.setdefault("_diag", []).append((overridden, choice, noiseless != choice))
    if d == 7 and f["turnout"] == "universal":
        for name in names:
            p = pop[name]
            if p["idade"] >= 18:
                s["urna"][name] = vote(p, before[p["alvo"]], s["caixa"][p["casa"]], f, s["seed"], name)
    if d == 7:
        votes = list(s["urna"].values())
        s["resultado"] = ("cooperativa" if sum(votes) > len(votes) / 2 else
                          ("concessão" if sum(votes) < len(votes) / 2 else "adiamento"))
    for h in lab.HOUSES:
        cost = 10 if s["resultado"] == "cooperativa" else 12
        missing = max(0, cost - s["caixa"][h])
        s.setdefault("_vanished", Counter())[h] += missing
        s["caixa"][h] = max(0, s["caixa"][h] - cost)
    return s


def vote(p, q, cash, f, seed, name):
    by_drive = p["drive"] in ("justiça", "vínculo", "tradição")
    by_trust = p["confiança"] >= 4 and q["drive"] == "justiça"
    by_cash = cash < 20
    rule = f["vote_rule"]
    if rule == "original":
        return int(by_drive or by_trust or by_cash)
    if rule == "drive_only":
        return int(by_drive)
    if rule == "no_cash":
        return int(by_drive or by_trust)
    if rule == "no_trust":
        return int(by_drive or by_cash)
    if rule == "coin":
        return int(random.Random(f"coin/{seed}/{name}").random() < .5)
    raise ValueError(rule)


def run_clone(seed, mode, flags, days=14):
    s = lab.init(seed)
    for _ in range(days):
        clone_step(s, mode, flags)
    return s


def _original_job(job):
    label, mode, opts, seed = job
    s = lab.run(seed, mode, **opts)
    acts = Counter(x["ação"].split(" ·")[0] for x in s["log"])
    return label, seed, s["resultado"], acts, dict(s["urna"])


def _clone_job(job):
    label, mode, flags, seed = job
    s = run_clone(seed, mode, flags)
    urn = s["urna"]
    people = s["pessoas"]
    coop = sum(urn.values())
    clause = Counter()
    for n, v in urn.items():
        p = people[n]
        if v:
            clause["drive" if p["drive"] in ("justiça", "vínculo", "tradição") else "cash_or_trust"] += 1
        else:
            clause["concession_by_default"] += 1
    return dict(label=label, seed=seed, result=s["resultado"], coop=coop, conc=len(urn) - coop,
                voters=dict(urn), clause=dict(clause), vanished=dict(s["_vanished"]),
                overridden=sum(1 for o, *_ in s["_diag"] if o), fund=s["fundo"],
                flipped_by_noise=sum(1 for *_, n in s["_diag"] if n), profile=action_profile(s),
                cash=dict(s["caixa"]),
                actions=dict(Counter(x["ação"].split(" ·")[0] for x in s["log"])))


def action_profile(s):
    """Relative action frequency of every person (their behavioural fingerprint)."""
    keys = lab.ACTIONS + ["descanso"]
    counts = defaultdict(Counter)
    for x in s["log"]:
        counts[x["nome"]][x["ação"].split(" ·")[0]] += 1
    return {n: [round(c[k] / sum(c.values()), 4) for k in keys] for n, c in counts.items()}


def identifiability(rows):
    """Leave-one-seed-out nearest-centroid accuracy: can we tell who is who by actions?"""
    names = list(rows[0]["profile"])
    dim = len(rows[0]["profile"][names[0]])
    total = {n: [sum(r["profile"][n][k] for r in rows) for k in range(dim)] for n in names}
    hits = trials = 0
    confusion = Counter()
    for r in rows:
        centroids = {n: [(total[n][k] - r["profile"][n][k]) / (len(rows) - 1) for k in range(dim)] for n in names}
        for n in names:
            v = r["profile"][n]
            guess = min(names, key=lambda m: (sum((a - b) ** 2 for a, b in zip(v, centroids[m])), m))
            hits += guess == n
            trials += 1
            if guess != n:
                confusion[f"{n}→{guess}"] += 1
    return dict(accuracy=round(hits / trials, 4), ci95=wilson(hits, trials), chance=round(1 / len(names), 4),
                trials=trials, most_confused=confusion.most_common(8))


def _equivalence_job(job):
    mode, seed = job
    a = lab.run(seed, mode)
    b = run_clone(seed, mode, {})
    b.pop("_diag"), b.pop("_vanished")
    return a == b


def wilson(k, n, z=1.959964):
    if n == 0:
        return [0.0, 1.0]
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(max(0.0, mid - half), 4), round(min(1.0, mid + half), 4)]


def summarise(rows):
    n = len(rows)
    out = Counter(r["result"] for r in rows)
    return dict(
        seeds=n,
        outcomes={k: out.get(k, 0) for k in ("cooperativa", "concessão", "adiamento")},
        outcome_ci95={k: wilson(out.get(k, 0), n) for k in ("cooperativa", "concessão", "adiamento")},
        margin_distribution={str(k): v for k, v in sorted(Counter(r["coop"] - r["conc"] for r in rows).items())},
        mean_turnout=round(sum(r["coop"] + r["conc"] for r in rows) / n, 2),
        mean_coop_votes=round(sum(r["coop"] for r in rows) / n, 2),
        mean_concession_votes=round(sum(r["conc"] for r in rows) / n, 2),
    )


def parse_shipped_results():
    parsed = {}
    for line in (LEGACY / "resultados.txt").read_text(encoding="utf8").splitlines()[1:]:
        label, rest = line.split(" {", 1)
        first, second = ("{" + rest).split("} {")
        parsed[label] = [ast.literal_eval(first + "}"), ast.literal_eval("{" + second)]
    return parsed


def static_findings():
    """Facts that follow from the shipped tables, no simulation needed."""
    cast = lab.CAST
    adults = [c for c in cast if int(c["idade"]) >= 18]
    coop_drives = {"justiça", "vínculo", "tradição"}
    by_name = {c["nome"]: c for c in cast}
    non_reciprocal = [dict(quem=c["nome"], alvo=c["alvo"], alvo_do_alvo=by_name[c["alvo"]]["alvo"])
                      for c in cast if by_name[c["alvo"]]["alvo"] != c["nome"]]
    trust_clause_people = [c["nome"] for c in adults if by_name[c["alvo"]]["drive"] == "justiça"]
    trust_clause_useful = [n for n in trust_clause_people if by_name[n]["drive"] not in coop_drives]
    groups = defaultdict(list)
    for c in cast:
        same = c["fé"] == by_name[c["alvo"]]["fé"] != "livre"
        groups[(c["drive"], c["iniciativa"], c["cautela"], same, int(c["idade"]) >= 18)].append(c["nome"])
    return dict(
        adults=len(adults),
        electorate_if_everybody_voted_by_drive=dict(
            cooperativa=sum(c["drive"] in coop_drives for c in adults),
            concessão=sum(c["drive"] not in coop_drives for c in adults)),
        adults_by_drive=dict(Counter(c["drive"] for c in adults)),
        assembly_weight_by_drive={k: w[3] for k, w in lab.WEIGHTS.items()},
        assembly_is_top_or_tied_for={k: w[3] >= max(w) for k, w in lab.WEIGHTS.items()},
        trust_clause=dict(applies_to=trust_clause_people, changes_vote_of=trust_clause_useful,
                          conclusion="cláusula inerte: todos os alcançados já votariam cooperativa pelo drive"
                          if not trust_clause_useful else "cláusula ativa"),
        non_reciprocal_targets=non_reciprocal,
        distinct_decision_profiles=len(groups),
        identical_profiles=[v for v in groups.values() if len(v) > 1],
    )


def inheritance_drift(n=20000, generations=6):
    """Variance of the v0.1 noise-sensitivity trait along synthetic generations.

    Same rule as init(): mean of the registered parents + N(0, .13), clipped to [0, 1].
    A stationary model of inheritance would keep the population variance constant.
    """
    r = random.Random(20260101)
    out = {}
    for label, k in (("um ascendente registrado", 1), ("dois ascendentes registrados", 2)):
        pop = [r.betavariate(2, 2) for _ in range(n)]
        rows = []
        for g in range(generations + 1):
            m = sum(pop) / n
            rows.append(dict(geração=g, variância=round(sum((x - m) ** 2 for x in pop) / n, 4),
                             fração_nas_bordas=round(sum(x in (0, 1) for x in pop) / n, 4)))
            pop = [min(1, max(0, sum(r.choice(pop) for _ in range(k)) / k + r.gauss(0, .13))) for _ in range(n)]
        out[label] = rows
    return out


def order_dependence(rows_by_perm):
    base = rows_by_perm[0]
    changed_result = changed_cash = 0
    n = len(base)
    for i in range(n):
        if any(perm[i]["result"] != base[i]["result"] for perm in rows_by_perm[1:]):
            changed_result += 1
        if any(perm[i]["cash"] != base[i]["cash"] for perm in rows_by_perm[1:]):
            changed_cash += 1
    return dict(seeds=n, seeds_with_different_final_cash=changed_cash, seeds_with_different_vote_result=changed_result)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=50)
    ap.add_argument("--out", default=str(ROOT / "reports" / "baseline_v01.json"))
    ap.add_argument("--workers", type=int, default=max(1, min(10, (os.cpu_count() or 4) - 4)))
    args = ap.parse_args()
    t0 = time.perf_counter()
    seeds = range(args.seeds)

    original_conditions = [
        ("Lite", "lite", {}),
        ("Deep", "deep", {}),
        ("Deep sem memória recente", "deep", {"memory": False}),
        ("Deep sem afinidade religiosa", "deep", {"faith": False}),
    ]
    ablations = [
        ("lite/original", "lite", {}),
        ("lite/comparecimento universal", "lite", {"turnout": "universal"}),
        ("lite/universal, só drive", "lite", {"turnout": "universal", "vote_rule": "drive_only"}),
        ("lite/voto só por drive", "lite", {"vote_rule": "drive_only"}),
        ("lite/sem cláusula de caixa", "lite", {"vote_rule": "no_cash"}),
        ("lite/sem cláusula de confiança", "lite", {"vote_rule": "no_trust"}),
        ("lite/voto por moeda justa", "lite", {"vote_rule": "coin"}),
        ("lite/peso igual de assembleia", "lite", {"assembly_weight": 2.5}),
        ("lite/ruído do Deep", "lite", {"noise": 1.15}),
        ("lite/sem bônus de trabalho por caixa", "lite", {"cash_work_bonus": False}),
        ("deep/original", "deep", {}),
        ("deep/ruído do Lite", "deep", {"noise": .28}),
        ("deep/sem memória na assembleia", "deep", {"memory_assembly": False}),
        ("deep/sem memória no encontro", "deep", {"memory_encounter": False}),
        ("deep/sem relógio Weibull", "deep", {"hazard": False}),
        ("deep/sem bônus de fé no mutirão", "deep", {"faith_utility": False}),
        ("deep/comparecimento universal", "deep", {"turnout": "universal"}),
        ("deep/voto por moeda justa", "deep", {"vote_rule": "coin"}),
    ]
    perms = [list(range(5)), [4, 3, 2, 1, 0], [2, 0, 4, 1, 3], [1, 4, 0, 3, 2]]
    member_perms = [list(range(6)), [5, 4, 3, 2, 1, 0], [2, 0, 4, 1, 5, 3], [3, 5, 1, 4, 0, 2]]

    with ProcessPoolExecutor(args.workers) as pool:
        eq = list(pool.map(_equivalence_job, [(m, s) for m in ("lite", "deep") for s in seeds], chunksize=5))
        if not all(eq):
            raise SystemExit("clone diverges from the original: ablations would be meaningless")
        orig = list(pool.map(_original_job, [(l, m, o, s) for l, m, o in original_conditions for s in seeds], chunksize=5))
        abl = list(pool.map(_clone_job, [(l, m, fl, s) for l, m, fl in ablations for s in seeds], chunksize=5))
        order_rows = {
            mode: [list(pool.map(_clone_job, [(f"{mode}/ordem", mode, {"house_order": p}, s) for s in seeds], chunksize=5))
                   for p in perms] for mode in ("lite", "deep")}
        member_rows = {
            mode: [list(pool.map(_clone_job, [(f"{mode}/ordem", mode, {"member_order": p}, s) for s in seeds], chunksize=5))
                   for p in member_perms] for mode in ("lite", "deep")}

    shipped = parse_shipped_results()
    reproduced = {}
    for label, *_ in original_conditions:
        rows = [r for r in orig if r[0] == label]
        acts, outs = Counter(), Counter()
        for r in rows:
            acts.update(r[3])
            outs[r[2]] += 1
        reproduced[label] = dict(actions=dict(acts), outcomes=dict(outs),
                                 matches_shipped=(args.seeds == 50 and [dict(acts), dict(outs)] == shipped[label]))

    by_label = defaultdict(list)
    for r in abl:
        by_label[r["label"]].append(r)

    def voter_table(rows):
        people = {c["nome"]: c for c in lab.CAST}
        came = Counter(n for r in rows for n in r["voters"])
        coop = Counter(n for r in rows for n, v in r["voters"].items() if v)
        return [dict(nome=n, drive=people[n]["drive"], compareceu_em=came[n], votou_cooperativa_em=coop[n])
                for n in sorted(came, key=lambda n: (-came[n], n))]

    lite, deep = by_label["lite/original"], by_label["deep/original"]
    vanished = {}
    for label in ("lite/original", "deep/original"):
        tot = Counter()
        for r in by_label[label]:
            tot.update(r["vanished"])
        vanished[label] = {h: round(tot[h] / args.seeds, 2) for h in lab.HOUSES}

    report = dict(
        generated_by="scripts/audit_v01.py",
        environment=dict(python=platform.python_version(), platform=platform.platform(), workers=args.workers),
        protocol=dict(seeds=args.seeds, seed_range=[0, args.seeds - 1], days=14, people=30),
        original_reproduction=reproduced,
        all_conditions_match_shipped_results=all(v["matches_shipped"] for v in reproduced.values()),
        clone_identical_to_original_runs=len(eq),
        static=static_findings(),
        ablations={k: summarise(v) for k, v in by_label.items()},
        voters=dict(lite=voter_table(lite), deep=voter_table(deep)),
        rest_overrides_scored_choice=dict(
            lite=round(sum(r["overridden"] for r in lite) / (args.seeds * 420), 4),
            deep=round(sum(r["overridden"] for r in deep) / (args.seeds * 420), 4)),
        unpaid_expense_silently_erased_per_run=vanished,
        fund_accumulated_never_spent=dict(
            lite=round(sum(r["fund"] for r in lite) / args.seeds, 1),
            deep=round(sum(r["fund"] for r in deep) / args.seeds, 1)),
        order_between_households={m: order_dependence(v) for m, v in order_rows.items()},
        order_inside_household={m: order_dependence(v) for m, v in member_rows.items()},
        choices_flipped_by_noise=dict(
            lite=round(sum(r["flipped_by_noise"] for r in lite) / (args.seeds * 420), 4),
            deep=round(sum(r["flipped_by_noise"] for r in deep) / (args.seeds * 420), 4)),
        inheritance_variance_drift=inheritance_drift(),
        behavioural_identifiability=dict(lite=identifiability(lite), deep=identifiability(deep)),
        elapsed_seconds=round(time.perf_counter() - t0, 2),
    )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf8")
    main()
