"""Cooperation in two places: the joint effort at the station and an isolated roof-repair game.

The station part feeds the simulation. The game is self-contained and pure (no World), so the
laboratory can compare strategies, stakes and populations, and check them against the Nash
equilibria of the one-shot version. Nobody in the simulation is assumed to be a perfect
optimiser: equilibria are a ruler, not a prediction.
"""
from __future__ import annotations

import itertools
import math

from ..simulation.clock import day_of
from ..vocab import AFFECTION, TRUST

MEMORY_DAYS = 8


# -- the joint effort at the station ------------------------------------------------------------
def circle(v) -> list[str]:
    """People whose example matters to v."""
    return [o for o, r in v.rel.items() if r[TRUST] > 0.35 and r[AFFECTION] > 0.25]


def mutirao_pull(w, v) -> tuple:
    """Context terms for joining: how much is left to do, and whether the people v trusts took part."""
    city = w.city
    todo = 1.0 - city["repair"]
    if todo <= 0:
        return (("context", "A obra acabou", -4.0),)
    out = [("context", "A ala norte precisa de gente", 0.9 * todo + 0.05 * max(0.0, city["crack"] - 14))]
    if w.on["relations"]:
        day, near = day_of(w.time), circle(v)
        if near:
            log = city["contributions"]
            went = sum(1 for o in near if o in log and day - log[o][0] <= MEMORY_DAYS) / len(near)
            out.append(("context", "Gente próxima também foi" if went > 0.2 else "Quase ninguém próximo foi", 2.0 * (went - 0.2) * (0.5 + v.traits[3])))
    return tuple(out)


def contribute(w, v, hours: float) -> None:
    city = w.city
    city["hours"] = round(city["hours"] + hours, 3)
    log = city["contributions"].setdefault(v.id, [0, 0.0, 0])
    log[0], log[1], log[2] = day_of(w.time), round(log[1] + hours, 3), log[2] + 1


# -- the roof game --------------------------------------------------------------------------------
class RoofGame:
    """n neighbours share a leaking roof.

    Each round every neighbour may work (cost ``cost``). Work adds ``lift`` to the state of the
    roof, rain removes ``decay``, and everybody enjoys ``benefit * state`` whether they worked
    or not. With benefit*lift < cost < n*benefit*lift it is a social dilemma.
    """

    def __init__(self, n: int = 6, benefit: float = 5.0, cost: float = 1.0, lift: float = 0.09, decay: float = 0.30, state: float = 0.5):
        if n < 2 or min(benefit, cost, lift) <= 0:
            raise ValueError("roof game needs n >= 2 and positive benefit, cost and lift")
        self.n, self.benefit, self.cost, self.lift, self.decay, self.state0 = n, benefit, cost, lift, decay, state

    @property
    def dilemma(self) -> bool:
        gain = self.benefit * self.lift
        return gain < self.cost < self.n * gain

    def next_state(self, state: float, workers: int) -> float:
        return min(1.0, max(0.0, state - self.decay) + self.lift * workers)

    def payoffs(self, state: float, moves) -> list[float]:
        after = self.next_state(state, sum(moves))
        return [self.benefit * after - self.cost * m for m in moves]


def nash_pure(game: RoofGame, state: float, threshold: int = 0) -> list[tuple[int, ...]]:
    """All pure equilibria of ONE round, by enumeration (n <= 12).

    ``threshold`` > 0 switches to the step version: the roof only improves when at least that
    many people work, which turns the dilemma into a coordination problem.
    """
    if game.n > 12:
        raise ValueError("enumeration is limited to 12 players")

    def pay(moves):
        if threshold and sum(moves) < threshold:
            after = game.next_state(state, 0)
            return [game.benefit * after - game.cost * m for m in moves]
        return game.payoffs(state, moves)

    out = []
    for moves in itertools.product((0, 1), repeat=game.n):
        base = pay(moves)
        for i in range(game.n):
            other = list(moves)
            other[i] = 1 - other[i]
            if pay(other)[i] > base[i] + 1e-12:
                break
        else:
            out.append(moves)
    return out


def optimum_workers(game: RoofGame, state: float) -> int:
    """Number of workers that maximises the sum of payoffs in one round."""
    return max(range(game.n + 1), key=lambda k: (game.n * game.benefit * game.next_state(state, k) - game.cost * k, -k))


POLICIES = ("sempre", "nunca", "condicional", "reciprocidade", "personalidade")


class Neighbour:
    """One player. ``person`` holds the few personal quantities the utility policy reads (0..1)."""

    def __init__(self, policy: str, person: dict | None = None):
        if policy not in POLICIES:
            raise ValueError(f"unknown policy {policy!r}")
        self.policy = policy
        self.person = {"cooperation": 0.5, "trust": 0.5, "security": 0.5, "reputation_care": 0.5, "threshold": 0.4, **(person or {})}
        self.image: dict[int, float] = {}  # running share of rounds in which each other neighbour worked

    def decide(self, i: int, game: RoofGame, state: float, last: list[int] | None, u: float) -> int:
        p, others = self.person, [j for j in range(game.n) if j != i]
        seen = sum(last[j] for j in others) / len(others) if last else None
        if self.policy == "sempre":
            return 1
        if self.policy == "nunca":
            return 0
        if self.policy == "condicional":  # works while enough others did, starts by trusting
            return int(p["trust"] > 0.35) if seen is None else int(seen >= p["threshold"])
        if self.policy == "reciprocidade":  # treats the group as it has been treated, with memory
            mean = p["trust"] if not self.image else sum(self.image.values()) / len(self.image)
            return int(u < min(0.97, max(0.03, mean)))
        value, _ = self.utility(i, game, state, seen)
        return int(u < 1 / (1 + math.exp(-value / 0.35)))

    def utility(self, i: int, game: RoofGame, state: float, seen: float | None) -> tuple[float, dict]:
        """Difference in utility between working and not working, by component."""
        p = self.person
        expected = p["trust"] if seen is None else 0.5 * seen + 0.5 * (sum(self.image.values()) / len(self.image) if self.image else seen)
        k = expected * (game.n - 1)
        gain = game.next_state(state, k + 1) - game.next_state(state, k)
        parts = {
            "benefício próprio": game.benefit * gain,
            "custo": -game.cost * (1.45 - 0.9 * p["security"]),
            "cooperação": 1.1 * (p["cooperation"] - 0.35) + game.benefit * gain * (game.n - 1) * 0.18 * p["cooperation"],
            "reciprocidade": 1.0 * (expected - 0.45),
            "reputação": 0.7 * p["reputation_care"] * (0.3 + 0.7 * expected) - 0.15,
            "urgência": 0.8 * max(0.0, 0.5 - state),
        }
        return sum(parts.values()), parts

    def watch(self, i: int, moves: list[int]) -> None:
        for j, m in enumerate(moves):
            if j != i:
                old = self.image.get(j)
                self.image[j] = m if old is None else 0.7 * old + 0.3 * m


def play(game: RoofGame, players: list[Neighbour], rounds: int, rng, label: str = "telhado") -> dict:
    """Run the repeated game. ``rng`` is an RngHub, so runs are paired across policies."""
    if len(players) != game.n:
        raise ValueError("one player per neighbour")
    state, last = game.state0, None
    states, workers, earned = [], [], [0.0] * game.n
    for r in range(rounds):
        rng.day = r + 1
        moves = [p.decide(i, game, state, last, rng.uniform(label, str(i))) for i, p in enumerate(players)]
        for i, x in enumerate(game.payoffs(state, moves)):
            earned[i] += x
        for i, p in enumerate(players):
            p.watch(i, moves)
        state = game.next_state(state, sum(moves))
        states.append(state)
        workers.append(sum(moves))
        last = moves
    return {"states": states, "workers": workers, "payoff": [x / rounds for x in earned], "cooperation": sum(workers) / (rounds * game.n)}


def neighbour_from(v, w=None) -> dict:
    """Read the game's personal quantities from a Vit (real personality, not a label)."""
    wallet = w.ledger.balance(v.id) + 0.4 * w.ledger.balance(v.home) if w else 1500
    return {"cooperation": 0.4 * v.traits[3] + 0.3 * v.drives[6] + 0.3 * v.drives[11], "trust": 0.25 + 0.5 * v.traits[3] + 0.15 * v.traits[2],
            "security": wallet / (wallet + 1800), "reputation_care": 0.6 * v.drives[2] + 0.4 * v.drives[6], "threshold": 0.65 - 0.5 * v.traits[3]}
