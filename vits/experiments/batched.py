"""Experiments that repeat one piece of the model many thousands of times.

The engine runs first and writes down real situations (compute/record.py). The kernels of
compute/kernels.py then redraw or re-score them in bulk, on the processor or on an NVIDIA card.
They need NumPy and SciPy, which the game does not; without them these experiments say so.
"""
from __future__ import annotations

from ..content import cents, load
from .charts import HUES, REST, chart, number

SEA, BRICK, BLUE, OCHRE, PLUM = HUES
OPTIONS = (("Cooperativa", SEA), ("Concessão", BRICK), ("Adiamento ou empate", REST))


def pct(x: float, digits: int = 0) -> str:
    return f"{number(100 * float(x), digits)}%"


def recording(what: str, **fields) -> dict:
    return {"do": "record", "what": what, **fields}


# -- EXP-11: luck on election day ---------------------------------------------------------------------------
def ballot_jobs(n: int, live: bool) -> list[dict]:
    return [recording("ballot", seed=s) for s in range(n)]


def read_ballots(jobs, results, n) -> dict:
    import numpy as np

    from ..compute import kernels as K, streams as R
    from ..compute.backend import execute, joined
    draws = 20_000 if n >= 100 else 4_000
    names = sorted({i for r in results for i in r["ids"]})
    go, how = np.zeros((n, len(names))), np.zeros((n, len(names), 3))
    for w, r in enumerate(results):
        at = [names.index(i) for i in r["ids"]]
        go[w, at], how[w, at] = r["go"], np.asarray(r["how"]).reshape(-1, 3)
    keys, step = R.keys([r["seed"] for r in results], "cedula", names), 1000
    # one item is a block of a thousand elections of one campaign, so a chunk can hold any mixture
    blocks = [(w, d) for d in range(0, draws, step) for w in range(n)]

    def make(b):
        g, h, k = b.put(go), b.put(how), b.put(keys)

        def run(i, j):
            out = []
            for d in sorted({d for _, d in blocks[i:j]}):
                w = [x for x, y in blocks[i:j] if y == d]
                out.append(K.ballots(b, g[w[0]:w[-1] + 1], h[w[0]:w[-1] + 1], k[w[0]:w[-1] + 1], d, step))
            return {key: b.xp.concatenate([o[key] for o in out]) for key in out[0]}
        return run
    parts, info = execute(len(blocks), len(names) * step * 40, make)
    got = joined(parts)
    mean = lambda key: got[key].reshape(draws // step, n, *got[key].shape[1:]).mean(axis=0)  # noqa: E731
    P, changed, seats = mean("wins"), mean("changed"), mean("turnout")
    real = np.array([r["result"] for r in results])
    whole = P.mean(axis=0)
    luck = float((P * (1 - P)).sum(axis=1).mean() / (whole * (1 - whole)).sum())
    top = P.max(axis=1)
    open_, sure = float((top < 0.6).mean()), float((top >= 0.9).mean())
    happened = [int((real == k).sum()) for k in range(3)]
    given = float(P[np.arange(n), real].mean())
    came = float(np.mean([sum(r["votes"]) / len(r["ids"]) for r in results]))
    expected = float((seats / np.array([len(r["ids"]) for r in results])).mean())
    order = np.argsort(P[:, 0])
    return {
        "answer": f"A campanha decide {pct(1 - luck)} do resultado e o dia da votação decide {pct(luck)}. Com a mesma campanha e as mesmas preferências, {pct(open_)} das cidades ainda poderiam terminar de outro jeito com facilidade.",
        "findings": [
            f"Em {pct(sure)} das campanhas o vencedor aparece em pelo menos 9 de cada 10 votações sorteadas. Em {pct(open_)} nenhum resultado chega a 6 de cada 10.",
            f"As chances calculadas combinam com o que o motor viveu: em média {pct(whole[0])}, {pct(whole[1])} e {pct(whole[2])} para cooperativa, concessão e adiamento, contra {happened[0]}, {happened[1]} e {happened[2]} em {n} cidades. O resultado que de fato saiu tinha {pct(given)} de chance, em média.",
            f"Se todos os adultos votassem, o vencedor mudaria em {pct(changed.mean())} das votações sorteadas.",
            f"O sorteio usa a intenção declarada na manhã da votação ({pct(expected)} de comparecimento). No motor compareceram {pct(came)}, porque a vida atrapalha alguns no caminho."],
        "numbers": {"luck_share": luck, "open": open_, "decided": sure, "mean_chance": whole.tolist(), "engine_results": happened, "chance_of_what_happened": given, "changed_if_all_voted": float(changed.mean()), "ballots_per_campaign": draws,
                    "intended_turnout": expected, "engine_turnout": came, "chances": np.round(P, 4).tolist(), "compute": info},
        "charts": [
            chart("lines", title="Chance de cada resultado, campanha a campanha", x=list(range(1, n + 1)), series=[{"label": label, "y": (100 * P[order, k]).round(2).tolist(), "hue": hue} for k, (label, hue) in enumerate(OPTIONS)],
                  unit=f"% de {number(draws, 0)} votações sorteadas", x_name="Campanhas, da menos à mais cooperativa", digits=0, floor=0, ceiling=100),
            chart("shares", title="O previsto e o vivido", rows=[{"label": "Chance média calculada", "values": dict(zip("abc", whole.tolist()))}, {"label": f"Resultados do motor em {n} cidades", "values": dict(zip("abc", [x / n for x in happened]))}],
                  parts=[(k, label, hue) for k, (label, hue) in zip("abc", OPTIONS)], counts=False)]}


# -- EXP-12: what weighs in a choice ------------------------------------------------------------------------------
WEIGHTS = {"needs": "need_weight", "drives": "drive_weight", "personality": "personality_weight", "emotion": "emotion_weight", "relation": "relation_weight", "memory": "memory_weight", "duty": "duty_weight", "impulse": "impulse_weight",
           "habit": "habit_weight", "want": "want_weight", "fear": "fear_weight", "time": "time_cost", "money": "money_cost", "effort": "effort_cost", "repeat": "repeat_weight", "overlap": "overlap_cost"}


def choice_jobs(n: int, live: bool) -> list[dict]:
    return [recording("decisions", seed=s, days=1, skip=1 + s % 5) for s in range(n)]


def ranges() -> list[tuple[float, float]]:
    """Each component as a multiple of its present weight, within the interval explored in EXP-S."""
    from ..behavior.utility import PARTS
    meta = load().param_meta
    out = []
    for part in PARTS:
        m = meta.get(WEIGHTS.get(part, ""))
        out.append((m["range"][0] / m["value"], m["range"][1] / m["value"]) if m else (0.5, 1.5))
    return out


def sobol(f, N: int, k: int, draws: int = 400, seed: int = 0) -> dict:
    """First-order (Saltelli et al., 2010) and total (Jansen, 1999) indices with bootstrap intervals.

    f has one row per evaluation, in the order A, B, AB_1 .. AB_k, and one column per output.
    """
    import numpy as np
    A, B, AB = f[:N], f[N:2 * N], f[2 * N:].reshape(k, N, -1)

    def indices(pick):
        a, b, ab = A[pick], B[pick], AB[:, pick]
        var = np.concatenate([a, b]).var(axis=0)
        return (b * (ab - a)).mean(axis=1) / var, 0.5 * ((a - ab) ** 2).mean(axis=1) / var
    rng = np.random.default_rng(seed)
    first, total = indices(np.arange(N))
    again = [indices(rng.integers(0, N, N)) for _ in range(draws)]
    q = lambda i: np.quantile([r[i] for r in again], (0.025, 0.975), axis=0)  # noqa: E731
    return {"first": first, "total": total, "first_ci": q(0), "total_ci": q(1)}


def read_choices(jobs, results, n) -> dict:
    import numpy as np

    from ..behavior.utility import PART_PT, PARTS
    from ..compute import kernels as K, streams as R
    from ..compute.backend import Backend, execute, joined
    from ..compute.cases import Situations
    full = n >= 8
    s = Situations(results, 2400 if full else 300)
    N, k = (1024 if full else 128), len(PARTS)
    lo, hi = np.array(ranges()).T
    u = R.block(np, R.keys([20], "sobol", ("A", "B"))[0], 1, N * k).reshape(2, N, k)
    A, B = lo + u * (hi - lo)
    mixed = np.repeat(A[None], k, axis=0)
    for i in range(k):
        mixed[i, :, i] = B[:, i]
    W = np.concatenate([A, B, mixed.reshape(-1, k)])
    base = s.probabilities(Backend())

    def make(b):
        x = [b.put(y) for y in (s.parts, s.mask, s.rule, s.groups, W, base)]
        return lambda i, j: K.rescored(b, x[0], x[1], x[2], x[3], x[4][i:j], s.p.score_limit, x[5])
    parts, info = execute(len(W), base.size * 8 * 6, make)
    got = joined(parts)
    outputs = (("moved", "A escolha em si", got["moved"]), ("entropy", "Imprevisibilidade", got["entropy"]), ("social", "Tempo de convívio", got["kinds"][:, s.kinds.index("social")]))
    S = sobol(np.stack([o[2] for o in outputs], axis=1), N, k)
    order = np.argsort(-S["total"].max(axis=1))
    label = lambda i: PART_PT[PARTS[i]]  # noqa: E731
    lead = [label(int(np.argmax(S["total"][:, j]))) for j in range(3)]
    alone = [float(min(1.0, max(0.0, S["first"][:, j].sum()))) for j in range(3)]  # the estimate of a sum can leave 0..1 by chance
    joint = [1 - x for x in alone]
    minor = [label(i) for i in order[::-1][:4]]
    best = base.argmax(axis=1)
    changed = float(got["moved"].mean())
    return {
        "answer": f"No instante da escolha, o que mais pesa é “{lead[0]}”. Mexer em todos os pesos ao mesmo tempo, dentro das faixas do modelo, desloca {pct(changed)} da probabilidade das escolhas, em média.",
        "findings": [
            f"Na imprevisibilidade quem manda é “{lead[1]}”, e no tempo de convívio, “{lead[2]}”.",
            f"Parte do efeito só aparece quando dois ou mais pesos mudam juntos: {pct(joint[0])} para a escolha, {pct(joint[1])} para a imprevisibilidade e {pct(joint[2])} para o convívio.",
            f"Pesos que quase não mudam a escolha do minuto: {', '.join(x.lower() for x in minor)}. Podem importar em situações raras ou no longo prazo, que o EXP-S mede.",
            f"São {number(len(s), 0)} decisões reais de {n} cidades, refeitas com {number(len(W), 0)} combinações de pesos: {number(len(s) * len(W) / 1e6, 1)} milhões de decisões."],
        "numbers": {"decisions": len(s), "variants": len(W), "first": {label(i): S["first"][i].tolist() for i in range(k)}, "total": {label(i): S["total"][i].tolist() for i in range(k)}, "total_ci": {label(i): S["total_ci"][:, i].tolist() for i in range(k)},
                    "outputs": [o[0] for o in outputs], "only_in_combination": joint, "mean_moved": changed, "mean_best_probability": float(base[np.arange(len(best)), best].mean()), "ranges": dict(zip(PARTS, zip(lo.tolist(), hi.tolist()))), "compute": info},
        "charts": [
            chart("grid", title="Parte da variação que cada peso explica", columns=[o[1] for o in outputs], rows=[label(i) for i in order], cells=[[100 * float(max(0, S["total"][i, j])) for j in range(3)] for i in order], digits=0, lo=0,
                  note="Índice total de Sobol, em %. Conta o efeito direto e as combinações, por isso as colunas podem passar de 100."),
            chart("intervals", title="Efeito total sobre a escolha", rows=[{"label": label(i), "value": 100 * float(S["total"][i, 0]), "lo": 100 * float(S["total_ci"][0, i, 0]), "hi": 100 * float(S["total_ci"][1, i, 0]), "hue": SEA} for i in order[:8]], unit="% da variação", digits=0, zero=True)]}


# -- EXP-13: the same situation, someone else ------------------------------------------------------------------------
def cast_jobs(n: int, live: bool) -> list[dict]:
    return [recording("decisions", seed=100 + s, days=1, skip=1 + s % 5, loads=True) for s in range(n)]


def read_cast(jobs, results, n) -> dict:
    import numpy as np

    from ..compute import kernels as K
    from ..compute.backend import execute
    from ..compute.cases import Situations
    c = load()
    s = Situations(results, 4000 if n >= 8 else 400)
    split, p, J = s.split(), s.p, len(s.names)

    def make(b):
        x = [b.put(y) for y in (split["rest"], s.crowd, split["bonds"], s.loads, s.satiation, s.act, s.mask)]
        cast = {k: b.put(v) for k, v in s.cast.items()}

        def run(i, j):
            q = K.recast(b, *(y[i:j] for y in x), p.explore_band, cast, p.drive_contrast, p.drive_satiation, p.drive_weight, p.score_limit)
            best = q.argmax(axis=1)
            return {"far": K.distances(b, q) * (j - i), "other": (best[:, :, None] != best[:, None, :]).sum(axis=0), "n": b.xp.asarray([j - i])}
        return run
    parts, info = execute(len(s), s.mask.shape[1] * J * 8 * 12, make)
    total = len(s)
    far, other = sum(x["far"] for x in parts) / total, sum(x["other"] for x in parts) / total
    a, z = np.triu_indices(J, 1)
    order = np.argsort(far[a, z])
    name = [c.vits[i]["name"] for i in s.names]
    pair = lambda i: f"{name[a[i]]} e {name[z[i]]}"  # noqa: E731
    near, wide = order[:5], order[::-1][:5]
    homes = sorted(c.houses, key=lambda h: c.houses[h]["order"])
    at = {h: [i for i, v in enumerate(s.names) if c.vits[v]["house"] == h] for h in homes}
    cell = [[float(np.mean([far[i, j] for i in at[g] for j in at[h] if i != j])) for h in homes] for g in homes]
    inside, across = float(np.mean([cell[i][i] for i in range(5)])), float(np.mean([cell[i][j] for i in range(5) for j in range(5) if i != j]))
    alone = far + 9 * np.eye(J)
    closest = alone.min(axis=1)
    unique = int(np.argmax(closest))
    return {
        "answer": f"Trocando só o temperamento e as motivações, dois Vits quaisquer prefeririam coisas diferentes em {pct(other[a, z].mean())} das mesmas situações. Nenhum par é igual: o mais parecido ({pair(near[0])}) diverge em {pct(other[a[near[0]], z[near[0]]])}.",
        "findings": [
            f"O par mais distante é {pair(wide[0])}: {pct(other[a[wide[0]], z[wide[0]]])} das melhores opções mudam de um para o outro.",
            f"Quem menos se parece com qualquer outra pessoa é {name[unique]}.",
            f"{'Quem mora junto é mais parecido' if inside < 0.95 * across else 'Morar junto não iguala'}: a distância média é {number(inside, 2)} dentro das casas e {number(across, 2)} entre casas.",
            f"Na 0.1 havia dois pares com decisões idênticas em todas as situações: Tomás e Célia, Yara e Vera. Aqui eles divergem em {pct(other[name.index('Tomás'), name.index('Célia')])} e {pct(other[name.index('Yara'), name.index('Vera')])} das situações.",
            f"São {number(total, 0)} decisões gravadas em {n} cidades, cada uma refeita pelas 30 pessoas. Necessidades, vínculos, lembranças e dinheiro ficam com a situação."],
        "numbers": {"decisions": total, "mean_distance": float(far[a, z].mean()), "mean_other_choice": float(other[a, z].mean()), "nearest": [[pair(i), float(far[a[i], z[i]]), float(other[a[i], z[i]])] for i in near],
                    "farthest": [[pair(i), float(far[a[i], z[i]]), float(other[a[i], z[i]])] for i in wide], "within_house": inside, "between_houses": across, "distances": np.round(far, 4).tolist(), "names": name, "compute": info},
        "charts": [
            chart("bars", title="Na mesma situação, quanto a melhor opção muda", rows=[{"label": pair(i), "value": 100 * float(other[a[i], z[i]]), "hue": BRICK} for i in wide] + [{"label": pair(i), "value": 100 * float(other[a[i], z[i]]), "hue": SEA} for i in near[::-1]],
                  unit="% das situações, pares mais distantes e mais próximos", digits=0, reference=("média de todos", 100 * float(other[a, z].mean()))),
            chart("grid", title="Distância entre as casas", columns=[c.houses[h]["name"] for h in homes], rows=[c.houses[h]["name"] for h in homes], cells=cell, digits=2, lo=0, note="Distância de Jensen-Shannon entre as escolhas na mesma situação. 0: iguais. 1: nada em comum.")]}


# -- EXP-14: the same life, other luck ---------------------------------------------------------------------------------
URGE_PT = {"contact": "Procurar alguém", "novelty": "Fazer algo novo", "romance": "Romance", "unburden": "Desabafar", "confront": "Tirar satisfação"}


def luck_jobs(n: int, live: bool) -> list[dict]:
    return [recording("life", seed=s, days=7) for s in range(n)]


def read_luck(jobs, results, n) -> dict:
    import numpy as np

    from ..compute.backend import execute, joined
    from ..compute.cases import Urges
    again = 1000 if n >= 8 else 200
    case = Urges(records=results)
    x = case.inputs(n * again, first=n)  # worlds after the recordings: same lives, new thresholds

    def make(b):
        y = case.send(b, x)
        return lambda i, j: {"count": case.batch(b, y, i, j)["count"]}
    parts, info = execute(n * again, case.each, make)
    kinds, people = len(case.kinds), len(case.names)
    count = joined(parts)["count"].reshape(again, n, people, kinds)
    on = case.active.reshape(n, people, kinds)
    real = np.zeros((n, people, kinds), int)
    for w, r in enumerate(results):
        for a, k, _ in r["fired"]:
            real[w, a, k] += 1
    mean, var = count.mean(axis=0), count.var(axis=0)
    rows, numbers = [], {}
    for k, key in enumerate(case.kinds):
        m, v = mean[:, :, k][on[:, :, k]], var[:, :, k][on[:, :, k]]
        life = float(m.var() / (m.var() + v.mean()))
        numbers[key] = {"per_week": float(m.mean()), "engine_per_week": float(real[:, :, k][on[:, :, k]].mean()), "due_to_life": life}
        rows.append({"label": URGE_PT[key], "values": {"life": life, "luck": 1 - life}})
    lo, hi = np.quantile(count, 0.025, axis=0), np.quantile(count, 0.975, axis=0)
    inside = float(((real >= lo) & (real <= hi))[on].mean())
    who = mean.sum(axis=2).mean(axis=0)
    c = load()
    name = [c.vits[i]["name"] for i in case.names]
    top = np.argsort(-who)
    total = float(real.sum() / n / people)
    shares = [numbers[k]["due_to_life"] for k in case.kinds]
    return {
        "answer": f"{'Mais o acaso' if max(shares) < 0.5 else 'As duas coisas'}. Quem a pessoa é e o que ela vive explicam de {pct(min(shares))} a {pct(max(shares))} da variação no número de impulsos por semana, conforme o impulso. O resto é sorte.",
        "findings": [
            f"Cada pessoa tem em média {number(total, 1)} impulsos por semana no motor. Repetindo a mesma semana com outra sorte, a média é {number(float(mean.sum(axis=2).mean()), 1)}.",
            f"Quem mais sente impulsos é {name[top[0]]} ({number(float(who[top[0]]), 1)} por semana). Quem menos sente é {name[top[-1]]} ({number(float(who[top[-1]]), 1)}).",
            f"O número vivido no motor cai dentro da faixa de 95% prevista em {pct(inside)} dos relógios.",
            f"São {number(count.shape[0] * n, 0)} semanas sorteadas a partir de {n} gravadas."],
        "numbers": {"kinds": numbers, "within_95": inside, "redraws": again, "compute": info},
        "charts": [
            chart("shares", title="O que explica o número de impulsos na semana", rows=rows, parts=[("life", "Pessoa e semana vivida", SEA), ("luck", "Sorte", REST)], counts=False),
            chart("bars", title="Impulsos por pessoa, por semana", rows=[{"label": URGE_PT[k], "value": numbers[k]["per_week"], "hue": SEA} for k in case.kinds], unit="média por semana", digits=2)]}


# -- EXP-15: when cooperation falls apart ---------------------------------------------------------------------------------
def map_jobs(n: int, live: bool) -> list[dict]:
    return []


def read_map(jobs, results, n) -> dict:
    import numpy as np

    from ..compute import kernels as K, streams as R
    from ..compute.backend import execute, joined
    from ..society.cooperation import RoofGame
    game, rounds = RoofGame(), 60
    costs, levels = np.round(np.arange(0.4, 2.01, 0.2), 2), np.round(np.arange(0.9, 0.05, -0.1), 2)
    # (mean willingness, mean trust, cost): the map, then the same middle neighbourhood with two levels of initial trust
    cell = [(k, 0.5, c) for k in levels for c in costs] + [(0.5, t, c) for t in (0.1, 0.9) for c in costs]
    W = len(cell) * n
    u = R.block(np, R.keys(range(n), "vizinhanca", map(str, range(game.n))), 1, 4)          # the same neighbourhoods in every cell
    keys = R.keys(range(n), "telhado", map(str, range(game.n)))
    around = lambda which, i: np.clip(np.repeat([c[which] for c in cell], n)[:, None] + 0.2 * (np.tile(u[:, :, i], (len(cell), 1)) - 0.5), 0.01, 0.99)  # noqa: E731
    person = {"cooperation": around(0, 1), "trust": around(1, 0)}
    person["threshold"] = 0.65 - 0.5 * person["trust"]
    for i, k in ((2, "security"), (3, "reputation_care")):
        person[k] = np.tile(0.2 + 0.6 * u[:, :, i], (len(cell), 1))
    cost, all_keys, policy = np.repeat([c[2] for c in cell], n), np.tile(keys, (len(cell), 1)), np.full((W, game.n), K.PERSONAL, np.int8)

    def make(b):
        c, k, q, x = b.put(cost), b.put(all_keys), b.put(policy), {a: b.put(v) for a, v in person.items()}

        def run(i, j):
            r = K.roof(b, game, c[i:j], q[i:j], {a: v[i:j] for a, v in x.items()}, k[i:j], rounds)
            return {"cooperation": r["cooperation"], "final": r["final"]}
        return run
    parts, info = execute(W, rounds * game.n * 8 * 4, make)
    got = joined(parts)
    share, roof = (got[k].reshape(len(cell), n).mean(axis=1) for k in ("cooperation", "final"))
    side = len(levels) * len(costs)
    M, F = share[:side].reshape(len(levels), -1), roof[:side].reshape(len(levels), -1)
    doubt, faith = share[side:].reshape(2, -1)
    trust = float(np.abs(faith - doubt).max())
    alone = game.benefit * game.lift

    def limit(row):
        """Cost at which participation crosses one half, by straight interpolation. None when it does not cross."""
        for a in range(len(costs) - 1):
            if row[a] >= 0.5 > row[a + 1]:
                return float(costs[a] + (row[a] - 0.5) / (row[a] - row[a + 1]) * (costs[a + 1] - costs[a]))
        return None
    tips = [limit(r) for r in M]

    def say(i):
        if tips[i] is not None:
            return f"cai abaixo da metade quando o custo passa de {number(tips[i], 2)}"
        return f"fica acima da metade até o custo {number(float(costs[-1]), 1)}" if M[i, -1] >= 0.5 else f"já começa abaixo da metade, com custo {number(float(costs[0]), 1)}"
    pick = [0, 4, 8]
    return {
        "runs": W,
        "answer": f"Entre vizinhos dispostos a cooperar ({number(float(levels[1]), 1)} de 1), a participação {say(1)}. Entre vizinhos pouco dispostos ({number(float(levels[-2]), 1)}), {say(len(levels) - 2)}.",
        "findings": [
            f"Cada ajuda devolve {number(alone, 2)} a quem a deu. Com custo {number(float(costs[-1]), 1)}, mais de quatro vezes isso, ainda ajudam de {pct(M[:, -1].min())} a {pct(M[:, -1].max())} dos vizinhos, conforme a disposição.",
            f"Confiar no começo {'quase não muda o fim' if trust < 0.03 else 'muda o fim'}: trocar a confiança inicial de 0,1 para 0,9 altera a participação em no máximo {number(100 * trust, 1)} {'ponto' if trust < 0.015 else 'pontos'}. A partir da segunda rodada cada um se guia pelo que viu os outros fazerem.",
            f"O telhado termina quase inteiro (mais de 90%) em {pct((F > 0.9).mean())} das combinações e quase no chão (menos de 10%) em {pct((F < 0.1).mean())}.",
            f"São {number(W, 0)} vizinhanças de {game.n} pessoas por {rounds} rodadas. As mesmas vizinhanças e os mesmos sorteios aparecem em todas as combinações."],
        "numbers": {"costs": costs.tolist(), "willingness": levels.tolist(), "participation": M.tolist(), "roof": F.tolist(), "tipping_cost": tips, "trust_effect_max": trust, "low_trust": doubt.tolist(), "high_trust": faith.tolist(), "neighbourhoods": n, "compute": info},
        "charts": [
            chart("grid", title="Participação conforme disposição e custo", columns=[number(float(c), 1) for c in costs], rows=[f"disposição {number(float(t), 1)}" for t in levels], cells=(100 * M).round(2).tolist(), digits=0, lo=0, hi=100, corner="custo", note="Percentual de vizinhos que trabalham em cada rodada."),
            chart("lines", title="Como a participação cede", x=costs.tolist(), series=[{"label": f"Disposição {number(float(levels[i]), 1)}", "y": (100 * M[i]).round(2).tolist(), "hue": h} for i, h in zip(pick, (SEA, OCHRE, BRICK))], unit="% dos vizinhos por rodada", x_name="Custo do trabalho", digits=0, floor=0, ceiling=100)]}


# -- EXP-16: how many ordinary days pay a bill -------------------------------------------------------------------------------
BILLS = (10, 20, 40, 60, 100, 150, 200)


def saving_jobs(n: int, live: bool) -> list[dict]:
    return [recording("cash", seed=300 + s, days=36) for s in range(n)]


def read_savings(jobs, results, n) -> dict:
    import numpy as np

    from ..compute.backend import execute, joined
    from ..compute.cases import Savings
    case = Savings(records=results)
    case.BILLS, case.horizon = tuple(cents(b) for b in BILLS), 26  # up to half a year of ordinary weeks
    case.each = 5 * 7 * case.horizon * len(BILLS) * 8 * 2
    worlds = 20_000 if n >= 20 else 2_000
    x = case.inputs(worlds)

    def make(b):
        y = case.send(b, x)
        return lambda i, j: case.batch(b, y, i, j)
    parts, info = execute(worlds, case.each, make)
    days = joined(parts)["days"]
    never = 7 * case.horizon + 1
    c = load()
    names = [c.houses[h]["name"] for h in case.homes]
    median = np.median(days, axis=0)
    fails = (days == never).mean(axis=0)
    weekly = case.weeks.sum(axis=2).mean(axis=1) / 100
    at = BILLS.index(60)
    quick, slow = int(np.argmin(median[:, at])), int(np.argmax(median[:, at] + fails[:, at]))
    words = lambda h: f"{names[h]} não junta esse dinheiro em meio ano" if median[h, at] >= never else f"{names[h]} leva {number(float(median[h, at]), 0)} dias"  # noqa: E731
    return {
        "answer": f"Sem mudar nenhum hábito, uma conta de 60 coroas custa tempos muito diferentes: {words(quick)}, e {words(slow)} (mediana).",
        "findings": [
            "Saldo médio de uma semana comum, em coroas: " + ", ".join(f"{k} {number(float(v), 1, True)}" for k, v in zip(names, weekly)) + ".",
            "Chance de meio ano não bastar para pagar 60 coroas: " + ", ".join(f"{k} {pct(f)}" for k, f in zip(names, fails[:, at])) + ".",
            "Esta conta é só de caixa. No EXP-08 a mesma despesa cai sobre pessoas que reagem: trabalham mais, gastam menos, pedem ajuda. A diferença entre os dois mede quanto o comportamento amortece.",
            f"São {number(worlds, 0)} futuros por casa, montados com semanas inteiras observadas em {n} cidades."],
        "numbers": {"bills": list(BILLS), "median_days": median.tolist(), "never": fails.tolist(), "weekly_balance": weekly.tolist(), "homes": names, "horizon_days": 7 * case.horizon, "observed_weeks_per_house": int(case.weeks.shape[1]), "compute": info},
        "charts": [
            chart("lines", title="Dias comuns para juntar o valor de uma conta", x=list(BILLS), series=[{"label": k, "y": median[h].tolist(), "hue": HUES[h]} for h, k in enumerate(names)], unit=f"dias, mediana (o teto de {never - 1} quer dizer mais de meio ano)", x_name="Tamanho da conta, em coroas", digits=0, floor=0),
            chart("bars", title="Saldo de uma semana comum", rows=[{"label": k, "value": max(0.0, float(v)), "hue": HUES[h]} for h, (k, v) in enumerate(zip(names, weekly))], unit="coroas por semana (saldo negativo aparece como zero)", digits=1)]}

