"""Where the time of the reference engine goes, measured before anything is optimised.

Three independent views, because each one lies in its own way:
* samples: every millisecond another thread notes which function is running. Low distortion;
* counts: the standard profiler counts calls exactly (its times inflate small functions, so they
  are not used);
* bench: single operations timed in a loop on a real world, the unit cost of each component.
"""
from __future__ import annotations

import cProfile
import json
import pstats
import statistics
import sys
import threading
import time
from pathlib import Path

from ..simulation import engine, snapshot
from ..simulation.scenario import build

# (key, label, files whose own time belongs to the component). The innermost known frame decides.
COMPONENTS = (
    ("aleatorio", "Números aleatórios e distribuições", ("simulation/rng.py", "simulation/distributions.py")),
    ("utilidade", "Pontuação de utilidade e escolha", ("behavior/utility.py", "behavior/choice.py", "psychology/drives.py")),
    ("opcoes", "Levantamento das opções possíveis", ("behavior/options.py", "society/schedule.py", "content.py")),
    ("weibull", "Riscos de Weibull", ("simulation/hazard.py", "psychology/impulses.py")),
    ("relacoes", "Relações", ("society/relations.py",)),
    ("emocoes", "Emoções", ("psychology/emotions.py",)),
    ("memoria", "Memória", ("psychology/memory.py",)),
    ("agenda", "Agenda de eventos", ("simulation/scheduler.py", "simulation/engine.py")),
    ("decisao", "Situação e execução da decisão", ("behavior/moment.py", "behavior/deciding.py", "behavior/activities.py")),
    ("corpo", "Corpo e sono", ("biology/body.py", "biology/sleep.py", "biology/genetics.py")),
    ("casa", "Casa, objetos e dinheiro", ("economy/household.py", "economy/ledger.py", "economy/market.py")),
    ("cidade", "Encontros, política e histórias", ("society/encounters.py", "society/cooperation.py", "society/politics.py", "society/institutions.py", "narrative/director.py", "narrative/life.py", "narrative/rules.py")),
)
OWNER = {f: key for key, _, files in COMPONENTS for f in files}
LABEL = {key: label for key, label, _ in COMPONENTS} | {"outros": "Outros"}
HOME = str(Path(__file__).resolve().parents[1]).replace("\\", "/") + "/"


def owner(path: str) -> str | None:
    path = path.replace("\\", "/")
    return OWNER.get(path[len(HOME):]) if path.startswith(HOME) else None


class Sampler:
    """Counts which component is running about a thousand times per second."""

    def __init__(self, every: float = 0.001):
        self.every, self.seen, self.functions = every, {}, {}
        self._stop, self._target = threading.Event(), threading.get_ident()

    def _loop(self) -> None:
        while not self._stop.is_set():
            time.sleep(self.every)
            f = sys._current_frames().get(self._target)
            while f is not None:
                key = owner(f.f_code.co_filename)
                if key:
                    name = f"{f.f_code.co_filename.replace(chr(92), '/')[len(HOME):]}:{f.f_code.co_name}"
                    self.functions[name] = self.functions.get(name, 0) + 1
                    break
                f = f.f_back
            else:
                key = "outros"
            self.seen[key] = self.seen.get(key, 0) + 1

    def __enter__(self):
        self._old = sys.getswitchinterval()
        sys.setswitchinterval(1e-4)
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *_):
        self._stop.set()
        self._thread.join()
        sys.setswitchinterval(self._old)


def shares(seeds, days: float) -> dict:
    """Own time of each component during a batch run (no decision log, as in the experiments)."""
    seen, functions, plain, watched = {}, {}, 0.0, 0.0
    for s in seeds:
        w = build(s, "deep", trace=0)
        engine.run_days(w, 1)
        text = snapshot.to_json(w)
        t = time.perf_counter()
        engine.run_days(w, days)
        plain += time.perf_counter() - t
        again, _ = snapshot.load(text)
        again.trace = 0
        t = time.perf_counter()
        with Sampler() as m:
            engine.run_days(again, days)
        watched += time.perf_counter() - t
        for k, n in m.seen.items():
            seen[k] = seen.get(k, 0) + n
        for k, n in m.functions.items():
            functions[k] = functions.get(k, 0) + n
    total = sum(seen.values())
    return {"samples": total, "ms_per_day": 1000 * plain / days / len(seeds), "distortion": watched / plain - 1,
            "components": [{"id": k, "label": LABEL[k], "share": n / total, "ms_per_day": 1000 * plain / days / len(seeds) * n / total} for k, n in sorted(seen.items(), key=lambda kv: -kv[1])],
            "functions": [{"name": k, "share": n / total} for k, n in sorted(functions.items(), key=lambda kv: -kv[1])[:14]]}


def counts(seed: int, days: float) -> dict:
    """Calls per simulated day, from the standard profiler."""
    w = build(seed, "deep", trace=0)
    engine.run_days(w, 1)
    p = cProfile.Profile()
    p.enable()
    engine.run_days(w, days)
    p.disable()
    out: dict[str, int] = {}
    named: dict[str, int] = {}
    for (file, _, name), (_, calls, *_) in pstats.Stats(p).stats.items():
        key = owner(file)
        if key:
            out[key] = out.get(key, 0) + calls
            named[f"{file.replace(chr(92), '/')[len(HOME):]}:{name}"] = calls
    return {"components": {k: round(n / days) for k, n in out.items()}, "functions": {k: round(n / days) for k, n in named.items()}}


def cost(fn, n: int, repeat: int = 5) -> float:
    """Microseconds per call, best of a few rounds."""
    best = float("inf")
    for _ in range(repeat):
        t = time.perf_counter()
        for _ in range(n):
            fn()
        best = min(best, time.perf_counter() - t)
    return 1e6 * best / n


def bench(calls: dict[str, int]) -> list[dict]:
    """Unit costs on a living world, with how many times a simulated day pays each one."""
    from ..behavior import options as O, utility
    from ..behavior.moment import Moment
    from ..biology.body import settle
    from ..psychology import emotions, impulses, memory
    from ..simulation.scheduler import Agenda
    from ..society import relations
    w = build(3, "deep", trace=0)
    engine.run_days(w, 2.25)
    v = max((x for x in w.vits.values() if x.adult and not x.asleep), key=lambda x: len(x.memories))
    settle(v, w.time, w.p)
    m = Moment(w, v)
    menu = O.available(w, v, m, [])
    other = next(iter(v.rel))
    agenda = Agenda()

    def schedule():
        agenda.at(5, "x", {}, 1, 7)
        agenda.pop()

    by = calls.get
    rows = [
        ("aleatorio", "um número aleatório", lambda: w.rng.uniform("medida", "x"), 20000, by("simulation/rng.py:uniform")),
        ("aleatorio", "um valor de distribuição Beta", lambda: w.content.registry["traco.latente"].ppf(0.37), 300, None),
        ("utilidade", "uma opção pontuada", lambda: [utility.score(w, v, m, o) for o in menu], 60, by("behavior/utility.py:score")),
        ("opcoes", "todas as opções de uma decisão", lambda: O.available(w, v, m, []), 60, by("behavior/options.py:available")),
        ("decisao", "a leitura da situação", lambda: Moment(w, v), 300, by("behavior/moment.py:__init__")),
        ("weibull", "seis horas de impulsos de uma pessoa", lambda: impulses.covariates(w, v), 500, by("psychology/impulses.py:refresh")),
        ("emocoes", "estado emocional de agora", lambda: emotions.at(v, w.time), 3000, by("psychology/emotions.py:at")),
        ("memoria", "lembranças que pesam agora", lambda: memory.recall(w, v), 1000, by("psychology/memory.py:recall")),
        ("relacoes", "acordos com alguém", lambda: relations.breaches(w, v, other), 5000, by("society/relations.py:breaches")),
        ("agenda", "um evento marcado e retirado", schedule, 20000, by("simulation/scheduler.py:pop")),
    ]
    out = []
    for key, what, fn, n, per_day in rows:
        us = cost(fn, n) / (len(menu) if what == "uma opção pontuada" else 1)
        out.append({"id": key, "what": what, "us": us, "per_day": per_day, "ms_per_day": us * per_day / 1000 if per_day else None})
    return out


# -- around the engine ---------------------------------------------------------------------------------------
def nothing(x):
    return x


def around() -> dict:
    """What a batch pays besides simulating: creating worlds, saving, talking between processes, aggregating."""
    from ..experiments import metrics, stats
    from ..experiments.runner import Pool, branch
    build(0, "deep", trace=0)
    first = [_timed(lambda s=s: build(s, "deep", trace=0)) for s in range(1, 9)]
    w = build(1, "deep", trace=0)
    engine.run_days(w, 2)
    save, text = _timed(lambda: snapshot.to_json(w)), snapshot.to_json(w)
    load = _timed(lambda: snapshot.load(text))
    measure = _timed(lambda: metrics.report(w))
    with Pool() as pool:
        start = _timed(lambda: pool.map(nothing, range(pool.size)))
        small = _timed(lambda: pool.map(nothing, range(400))) / 400
        heavy = "x" * 2 ** 20
        big = _timed(lambda: pool.map(nothing, [heavy] * 40)) / 40
        t = time.perf_counter()
        runs = pool.map(branch, [{"seed": s, "days": 1} for s in range(4 * pool.size)])
        spent = time.perf_counter() - t
        inside = sum(r["seconds"] for r in runs)
        size = pool.size
    rows = [[r["city"][k] for k in ("need_mean", "entropy", "between")] for r in runs]
    boot = _timed(lambda: [stats.estimate([r[i] for r in rows] * 6) for i in range(3)]) / 3
    return {"world_init_ms": 1000 * statistics.median(first), "save_ms": 1000 * save, "load_ms": 1000 * load, "snapshot_kb": len(text.encode()) / 1024, "report_ms": 1000 * measure,
            "pool_start_ms": 1000 * start, "job_overhead_ms": 1000 * small, "megabyte_ms": 1000 * big, "bootstrap_ms": 1000 * boot,
            "monte_carlo": {"workers": size, "worlds": len(runs), "seconds": spent, "simulating_seconds": inside, "efficiency": inside / size / spent, "days_per_second": len(runs) / spent}}


def _timed(fn) -> float:
    t = time.perf_counter()
    fn()
    return time.perf_counter() - t


# -- what could move to a card ------------------------------------------------------------------------------------
VERDICT = {
    "aleatorio": ("sim, em lote", "O gerador é por contador: cada valor depende só da chave, do dia e da posição. Milhões saem de uma vez, com os mesmos bits."),
    "utilidade": ("sim, sobre decisões gravadas", "A soma de 18 parcelas vira um produto de matrizes. Dentro do motor não compensa: são poucas opções por decisão, e cada ida à placa custa mais que pontuá-las."),
    "opcoes": ("não", "Regras com muitos desvios sobre horários, objetos ocupados e pessoas presentes."),
    "weibull": ("sim, em lote", "Forma fechada e independente entre relógios. Serve para repetir a mesma vida com outra sorte."),
    "relacoes": ("não", "Mudam uma de cada vez, na ordem dos encontros."),
    "emocoes": ("não", "Poucas contas por evento, sempre na ordem do que aconteceu."),
    "memoria": ("não", "Listas de tamanhos diferentes, com texto e etiquetas."),
    "agenda": ("não", "Uma fila ordenada é sequencial por natureza."),
    "decisao": ("não", "Desvios e efeitos sobre o mundo."),
    "corpo": ("não", "Já está em forma fechada e pesa pouco."),
    "casa": ("não", "Livro-caixa em centavos inteiros, um lançamento de cada vez."),
    "cidade": ("em parte", "Encontros não. Votações e o jogo do telhado, sim, quando repetidos muitas vezes."),
}


def run(seeds=(0, 1, 2, 3), days: float = 4) -> dict:
    from .hardware import steady
    n = counts(0, 2)
    with steady() as pinned:
        got, unit = shares(seeds, days), bench(n["functions"])
    top = {c["id"]: c["share"] for c in got["components"]}
    scoring = next((f["share"] for f in got["functions"] if f["name"].endswith("utility.py:score")), 0.0)
    for c in got["components"]:
        c["calls_per_day"] = n["components"].get(c["id"])
        if c["id"] in VERDICT:
            c["batch"], c["why"] = VERDICT[c["id"]]
    return {"method": f"{got['samples']} amostras de {1:g} ms em {len(seeds)} cidades de 30 pessoas, {days:g} dias cada, depois do primeiro dia. Sem registro de decisões, como nos experimentos.",
            **got, "unit_costs": unit, "fast_cores_only": pinned, "around": around(),
            "amdahl": {"scoring_share": scoring, "utility_component_share": top.get("utilidade", 0.0), "most_if_scoring_were_free": 1 / (1 - scoring), "most_if_component_were_free": 1 / (1 - top.get("utilidade", 0.0))}}


def write(folder: Path, data: dict, name: str) -> None:
    from ..experiments.report import rounded
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(json.dumps(rounded(data), ensure_ascii=False, indent=1) + "\n", encoding="utf8")
