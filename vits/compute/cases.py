"""One case per kernel: where its inputs come from, how a batch runs and how one world is checked.

The same description feeds the tests, the comparison between backends and the benchmark, so the
three always talk about the same calculation. ``n`` worlds are independent repetitions; inputs
recorded from the engine are reused in turn, with new random numbers for each world.
"""
from __future__ import annotations

import random

from .. import vocab as V
from ..content import load
from ..psychology import impulses, traits as T
from ..simulation.clock import START
from ..simulation.scenario import build
from ..society import cooperation as coop
from . import kernels as K, record, reference, streams as R


def np():
    import numpy
    return numpy


class Case:
    name = title = world = ""      # ``world`` says in words what one repetition is
    days = 0.0                     # simulated days covered by one world, 0 when time does not apply
    needs: tuple[dict, ...] = ()   # recordings of the engine: jobs for record.record
    each = 1e5                     # bytes of working memory per world, for the size of a chunk
    discrete: tuple[str, ...] = () # outputs that must match exactly
    shared: tuple[str, ...] = ()   # inputs that are the same for every world: they go to the device once

    def __init__(self, pool=None, records: list[dict] | None = None):
        self.records = records if records is not None else record.gather(list(self.needs), pool)
        self.set_up()

    def set_up(self) -> None: ...

    def inputs(self, n: int, first: int = 0) -> dict:
        """Host arrays for worlds first .. first + n - 1. This is the preparation that stays on the processor."""
        raise NotImplementedError

    def send(self, b, x: dict, dtype=None) -> dict:
        return {k: b.put(v) if hasattr(v, "dtype") else v for k, v in x.items()}

    def batch(self, b, x: dict, i: int, j: int, dtype=None) -> dict:
        """Kernel over worlds i .. j of inputs already on the device. Returns device arrays."""
        raise NotImplementedError

    def one(self, x: dict, i: int) -> dict:
        """The same world by the reference, from the same host inputs."""
        raise NotImplementedError


class Urges(Case):
    name, title, world = "impulsos", "Impulsos (riscos de Weibull)", "7 dias de 30 pessoas, com 5 relógios por pessoa"
    days, each, discrete = 7.0, 150 * 28 * 8 * 3, ("count", "first")
    shared = ("logs", "active")
    needs = tuple({"what": "life", "seed": s, "days": 7} for s in range(4))

    def set_up(self):
        n = np()
        r0 = self.records[0]
        self.names, self.kinds, S = r0["ids"], record.URGES, r0["segments"]
        self.scales = n.array([impulses.SCALE_H[k] for k in self.kinds])
        self.logs = n.stack([n.asarray(r["logs"]).reshape(S, len(self.names), len(self.kinds)).transpose(1, 2, 0).reshape(-1, S) for r in self.records])
        self.active = n.array([r["active"] for r in self.records]).reshape(len(self.records), -1)
        self.law = load().registry["social.limiar"]

    def inputs(self, n, first=0):
        """World w < number of recordings repeats that recording with its own seed: it must give back what the engine did."""
        a = np()
        L = len(self.records)
        seeds = [self.records[w]["seed"] if w < L else 1_000_000 + w for w in range(first, first + n)]
        clocks = [(i, k) for i in self.names for k in self.kinds]
        ages = R.fixed(a, R.fixed_keys(seeds, *[("impulso", i, k) for i, k in clocks]))
        return {"seeds": seeds, "life": a.arange(first, first + n) % L, "keys": R.keys(seeds, "social.limiar", [f"{i}/{k}" for i, k in clocks]),
                "ages": (ages * a.tile(self.scales, len(self.names)) * 60 * 0.8).astype(a.int64), "logs": self.logs, "active": self.active}

    def batch(self, b, x, i, j, dtype=None):
        life = x["life"][i:j]
        return K.urges(b, x["logs"][life], np().tile(self.scales, len(self.names)), x["active"][life], x["ages"][i:j], x["keys"][i:j], START, dtype)

    def one(self, x, i):
        life = int(x["life"][i])
        world = {"logs": self.logs[life].tolist(), "active": self.active[life].tolist(), "ages": x["ages"][i].tolist()}
        return reference.urges(world, x["seeds"][i], self.names, self.kinds, self.scales.tolist(), START, self.law)


class Roof(Case):
    name, title, world = "telhado", "Jogo do telhado", "6 vizinhos sorteados entre os adultos da cidade, 60 rodadas"
    each, rounds = 60 * 6 * 8 * 4, 60
    KEYS = ("cooperation", "trust", "security", "reputation_care", "threshold")

    def set_up(self):
        w = build(0, "deep", trace=0)
        self.cast = [coop.neighbour_from(v, w) for v in w.vits.values() if v.adult]
        self.game = coop.RoofGame(cost=1.0)

    def inputs(self, n, first=0):
        """The same draw of neighbours as EXP-06, so its first 200 worlds are the ones of that experiment."""
        a, seeds = np(), list(range(first, first + n))
        teams = [random.Random(1000 + s).sample(self.cast, self.game.n) for s in seeds]
        return {"seeds": seeds, "teams": teams, "keys": R.keys(seeds, "telhado", map(str, range(self.game.n))), "policy": a.full((n, self.game.n), K.PERSONAL, a.int8),
                "cost": a.full(n, self.game.cost), **{k: a.array([[p[k] for p in t] for t in teams]) for k in self.KEYS}}

    def batch(self, b, x, i, j, dtype=None):
        return K.roof(b, self.game, x["cost"][i:j], x["policy"][i:j], {k: x[k][i:j] for k in self.KEYS}, x["keys"][i:j], self.rounds, dtype)

    def one(self, x, i):
        return reference.roof(self.game, ["personalidade"] * self.game.n, x["teams"][i], x["seeds"][i], self.rounds)


class Ballots(Case):
    name, title, world = "urnas", "Votação sorteada de novo", "uma campanha já vivida e 200 dias de votação possíveis"
    needs = tuple({"what": "ballot", "seed": s} for s in range(8))
    draws, discrete = 200, ("votes",)
    shared = ("go", "how")
    each = 25 * 200 * 8 * 6

    def set_up(self):
        a = np()
        self.names = sorted({i for r in self.records for i in r["ids"]})
        self.go = a.zeros((len(self.records), len(self.names)))
        self.how = a.zeros((len(self.records), len(self.names), 3))
        for w, r in enumerate(self.records):
            at = [self.names.index(i) for i in r["ids"]]
            self.go[w, at], self.how[w, at] = r["go"], a.asarray(r["how"]).reshape(-1, 3)

    def inputs(self, n, first=0):
        seeds = list(range(first, first + n))
        return {"seeds": seeds, "life": np().arange(first, first + n) % len(self.records), "keys": R.keys(seeds, "cedula", self.names), "go": self.go, "how": self.how}

    def batch(self, b, x, i, j, dtype=None):
        life = x["life"][i:j]
        return K.ballots(b, x["go"][life], x["how"][life], x["keys"][i:j], 0, self.draws, dtype)

    def one(self, x, i):
        w = int(x["life"][i])
        return reference.ballots(self.go[w].tolist(), self.how[w].tolist(), x["seeds"][i], self.names, self.draws)


class Heredity(Case):
    name, title, world = "heranca", "Herança em muitas famílias", "400 famílias e 6 gerações"
    families, generations = 400, 6
    each = 400 * 8 * 24

    def inputs(self, n, first=0):
        seeds = list(range(first, first + n))
        return {"seeds": seeds, "keys": R.keys(seeds, "linhagem", reference.LINES)}

    def batch(self, b, x, i, j, dtype=None):
        return K.heredity(b, x["keys"][i:j], self.families, self.generations, dtype=dtype)

    def one(self, x, i):
        return reference.heredity(x["seeds"][i], self.families, self.generations)


class Population(Case):
    name, title, world = "populacao", "Temperamentos correlacionados", "60 pessoas com 9 traços e 17 motivações"
    people = 60
    shared = ("low", "shifts")
    each = 60 * 26 * 8 * 8

    def set_up(self):
        a, c = np(), load()
        self.copula = T.make_copula(c)
        self.names = [f"vit.s{i + 1:05d}" for i in range(self.people)]
        self.low = a.array(self.copula.low)
        self.shifts = a.array([[c.drive_shift[d].get(t, 0.0) for d in V.DRIVES] for t in V.TRAITS])

    def inputs(self, n, first=0):
        seeds = list(range(first, first + n))
        return {"seeds": seeds, "traits": R.keys(seeds, "traco", self.names), "drives": R.keys(seeds, "drive", self.names), "low": self.low, "shifts": self.shifts}

    def batch(self, b, x, i, j, dtype=None):
        law = load().registry
        return K.population(b, x["low"], law["traco.latente"], law["drive.peso"], x["shifts"], x["traits"][i:j], x["drives"][i:j], dtype)

    def one(self, x, i):
        return reference.population(load(), self.copula, x["seeds"][i], self.names)


# -- recorded choices -------------------------------------------------------------------------------------
class Situations:
    """Recorded decisions as padded arrays [decisions, options, ...], longest menus first."""

    def __init__(self, records: list[dict], limit: int | None = None):
        a, c = np(), load()
        w = build(0, "deep", trace=0)
        self.kinds = sorted({x.group for x in c.action_list})
        self.group = [self.kinds.index(x.group) for x in c.action_list]
        self.p = w.p
        flat = {k: a.concatenate([a.asarray(r[k]) for r in records]) for k in ("sizes", "who", "act", "chosen", "rule", "odds", "parts", "crowd", "loads", "satiation")}
        sizes = flat["sizes"].astype(a.int64)
        N, start = len(sizes), a.concatenate([[0], a.cumsum(sizes)[:-1]])
        pick = a.arange(N) if limit is None or limit >= N else a.linspace(0, N - 1, limit).astype(a.int64)
        pick = pick[a.argsort(-sizes[pick], kind="stable")]
        self.sizes = sizes[pick]
        O = int(self.sizes.max())
        self.mask = a.arange(O) < self.sizes[:, None]
        at = a.where(self.mask, start[pick][:, None] + a.arange(O), 0)

        def pad(x, width=None):
            x = x if width is None else x.reshape(-1, width)
            y = x[at]
            y[~self.mask] = 0
            return y
        self.parts, self.act, self.odds = pad(flat["parts"], 18), pad(flat["act"]), pad(flat["odds"])
        self.crowd = pad(flat["crowd"]) if len(flat["crowd"]) else None
        self.loads = pad(flat["loads"], 17) if len(flat["loads"]) else None
        self.satiation = flat["satiation"].reshape(-1, 17)[pick] if len(flat["satiation"]) else None
        self.rule, self.who, self.chosen = flat["rule"].reshape(-1, 3)[pick], flat["who"][pick], flat["chosen"][pick]
        self.groups = a.eye(len(self.kinds))[a.array(self.group)[self.act]] * self.mask[:, :, None]
        self.names = record.people(w)
        self.cast = {"weights": a.array([w.vits[i].drives for i in self.names]), "affinity": a.array([w.vits[i]._cache.affinity for i in self.names]),
                     "temperature": a.array([w.p.temperature_deep * w.vits[i]._cache.temperature for i in self.names]), "explore": a.array([w.p.explore_rate * (0.4 + 1.2 * w.vits[i].traits[0]) for i in self.names])}

    def __len__(self):
        return len(self.sizes)

    def probabilities(self, b):
        """What the engine itself computed for each recorded decision."""
        xp = b.xp
        r = b.put(self.rule)[:, None, :]
        total = xp.clip(b.put(self.parts).sum(axis=2), -self.p.score_limit, self.p.score_limit)
        return K.odds(b, total[:, :, None], b.put(self.mask)[:, :, None], r[..., 0:1], r[..., 1:2], r[..., 2:3])[:, :, 0]

    def split(self) -> dict:
        """The part of each score that stays with the situation when another person takes the place."""
        a, x = np(), self.parts
        warm = x[:, :, 1] + x[:, :, 4] + x[:, :, 5]
        return {"rest": x.sum(axis=2) - x[:, :, 1] - x[:, :, 2] - self.crowd * a.maximum(warm, 0), "bonds": x[:, :, 4] + x[:, :, 5]}

    def plain(self, d: int) -> dict:
        """One decision as ordinary lists, for the reference."""
        n = int(self.sizes[d])
        out = {"parts": self.parts[d, :n].tolist(), "act": self.act[d, :n].tolist(), "rule": self.rule[d].tolist()}
        if self.loads is not None:
            s = self._split = getattr(self, "_split", None) or self.split()
            out |= {"loads": self.loads[d, :n].tolist(), "satiation": self.satiation[d].tolist(), "crowd": self.crowd[d, :n].tolist(), "rest": s["rest"][d, :n].tolist(), "bonds": s["bonds"][d, :n].tolist()}
        return out


class Choices(Case):
    name, title, world = "escolhas", "Utilidade com outros pesos", "290 decisões gravadas do motor, avaliadas com uma combinação própria de pesos"
    needs = ({"what": "decisions", "seed": 0, "days": 0.25, "skip": 1.3, "loads": True},)
    days = 0.25
    shared = ("parts", "mask", "rule", "groups", "base")

    def set_up(self):
        from .backend import Backend
        self.s = Situations(self.records)
        self.base = self.s.probabilities(Backend())
        self.each = self.base.size * 8 * 6

    def inputs(self, n, first=0):
        """Each weight between half and one and a half of its value, drawn from the world's own stream."""
        a = np()
        s = self.s
        u = R.block(a, R.keys(range(first, first + n), "pesos", [""])[:, 0], 1, 18)
        return {"weights": 0.5 + u, "parts": s.parts, "mask": s.mask, "rule": s.rule, "groups": s.groups, "base": self.base}

    def batch(self, b, x, i, j, dtype=None):
        out = K.rescored(b, x["parts"], x["mask"], x["rule"], x["groups"], x["weights"][i:j], self.s.p.score_limit, x["base"], dtype)
        return out

    def one(self, x, i):
        if not hasattr(self, "_plain"):
            self._plain = [self.s.plain(d) | {"p": self.base[d, :int(self.s.sizes[d])].tolist()} for d in range(len(self.s))]
        return reference.rescored(self._plain, len(self.s.kinds), self.s.group, x["weights"][i].tolist(), self.s.p.score_limit)


class Recast(Case):
    name, title, world = "elenco", "A mesma situação, outra pessoa", "12 decisões gravadas, cada uma vivida pelos 30 Vits"
    needs = Choices.needs
    block = 12  # decisions per world
    shared = ("cast.weights", "cast.affinity", "cast.temperature", "cast.explore")

    def set_up(self):
        self.s = Situations(self.records)
        self.each = self.block * self.s.mask.shape[1] * 30 * 8 * 10

    def inputs(self, n, first=0):
        a, s = np(), self.s
        order = a.arange(first * self.block, (first + n) * self.block) * 7 % len(s)  # 7 spreads the menus of a world over the morning
        rest = s.split()
        return {"rest": rest["rest"][order], "bonds": rest["bonds"][order], "crowd": s.crowd[order], "loads": s.loads[order], "satiation": s.satiation[order], "act": s.act[order], "mask": s.mask[order], "order": order,
                **{f"cast.{k}": v for k, v in s.cast.items()}}

    def batch(self, b, x, i, j, dtype=None):
        xp, k, p = b.xp, self.block, self.s.p
        cut = slice(i * k, j * k)
        q = K.recast(b, *(x[y][cut] for y in ("rest", "crowd", "bonds", "loads", "satiation", "act", "mask")), p.explore_band, {y: x[f"cast.{y}"] for y in self.s.cast}, p.drive_contrast, p.drive_satiation, p.drive_weight, p.score_limit, dtype)
        h = K.shannon(xp, q, 1)
        far = []
        for d in range(1, 16):  # every pair of people once or twice, by rotation of the cast
            other = xp.roll(q, -d, axis=2)
            gap = K.shannon(xp, 0.5 * (q + other), 1) - 0.5 * (h + xp.roll(h, -d, axis=1))
            far.append(xp.sqrt(xp.maximum(gap, 0) / np().log(2)))
        return {"distance": xp.stack(far, axis=2).reshape(j - i, k, 30, 15).mean(axis=(1, 3)), "entropy": h.reshape(j - i, k, 30).mean(axis=1)}

    def one(self, x, i):
        from ..experiments.metrics import js_distance, shannon
        s, p, k = self.s, self.s.p, self.block
        if not hasattr(self, "_cast"):
            self._cast = [{"weights": w, "affinity": f, "temperature": t, "explore": e} for w, f, t, e in zip(*(s.cast[y].tolist() for y in ("weights", "affinity", "temperature", "explore")))]
        q = reference.recast([s.plain(int(d)) for d in x["order"][i * k:(i + 1) * k]], self._cast, p.drive_contrast, p.drive_satiation, p.drive_weight, p.score_limit)
        return {"distance": [sum(js_distance(d[v], d[(v + r) % 30]) for d in q for r in range(1, 16)) / (15 * k) for v in range(30)], "entropy": [sum(shannon(d[v]) for d in q) / k for v in range(30)]}


class Savings(Case):
    name, title, world = "caixa", "Dias para pagar uma conta", "8 semanas sorteadas de cada casa e 6 tamanhos de conta"
    needs = tuple({"what": "cash", "seed": s, "days": 36} for s in range(4))
    days, each, discrete, horizon = 56.0, 5 * 56 * 6 * 8 * 2, ("days",), 8
    BILLS = (1000, 2000, 4000, 6000, 10000, 20000)  # centavos
    shared = ("weeks", "bills")

    def set_up(self):
        a = np()
        self.homes = self.records[0]["homes"]
        net = a.array([r["net"] for r in self.records])            # [seeds, houses, days]
        flow = a.diff(net, axis=2)[:, :, 7:]                       # the first week carries the vote and the opening scenes
        whole = flow.shape[2] // 7
        self.weeks = flow[:, :, :whole * 7].reshape(len(net), len(self.homes), whole, 7).transpose(1, 0, 2, 3).reshape(len(self.homes), -1, 7)

    def inputs(self, n, first=0):
        seeds = list(range(first, first + n))
        return {"seeds": seeds, "keys": R.keys(seeds, "caixa", self.homes), "weeks": self.weeks, "bills": np().array(self.BILLS)}

    def batch(self, b, x, i, j, dtype=None):
        return K.savings(b, x["weeks"], x["bills"], x["keys"][i:j], self.horizon, dtype)

    def one(self, x, i):
        return {"days": reference.savings(self.weeks.tolist(), list(self.BILLS), x["seeds"][i], self.homes, self.horizon)}


CASES = {c.name: c for c in (Urges, Roof, Ballots, Heredity, Population, Choices, Recast, Savings)}
