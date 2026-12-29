"""Batched calculations of the laboratory, written once for NumPy and for CuPy.

Each kernel repeats equations that already exist in the engine and is checked against them
(reference.py, tests/test_compute.py). There is no second simulator here: people still live in
the event engine, and these functions answer questions that need millions of repetitions of one
piece of it. The first axis is the independent world unless a docstring says otherwise.
"""
from __future__ import annotations

import math

from ..biology.genetics import HERITABLE
from ..psychology.impulses import REFRESH, SHAPE
from . import streams as R

DAWN = 1440
SOLO, NEVER, IF_OTHERS, RECIPROCAL, PERSONAL = range(5)  # policies of the roof game, in the order of cooperation.POLICIES


# -- urges: Weibull proportional hazards along a path of covariates ---------------------------------
def urges(b, logs, scales, active, ages, limit_keys, start: int, dtype=None):
    """Every firing of every clock, by the rules of HazardClock and impulses.refresh.

    logs    log multiplier [worlds, clocks, segments], constant for six hours
    ages    minutes since the last renewal at the start [worlds, clocks]
    start   engine minute of the first segment, needed to know when a day turns
    Returns how many times each clock fired, the minute of its first firing (-1: never) and the
    hazard accumulated since the last one.
    """
    xp = b.xp
    F = dtype or xp.float64
    top = F(1 - 1e-15) if F is xp.float64 else F(1 - 1e-7)
    W, C, S = logs.shape
    k, inv, scale = SHAPE, 1 / SHAPE, xp.asarray(scales, dtype=F) * F(60)
    mult = xp.exp(logs.astype(F))
    origin, seen, acc = -ages.astype(F), xp.zeros((W, C), F), xp.zeros((W, C), F)
    count, first = xp.zeros((W, C), xp.int32), xp.full((W, C), -1, xp.int32)
    drawn, later = xp.ones((W, C), xp.uint64), xp.zeros((W, C), xp.uint64)  # thresholds read today and, after midnight, tomorrow
    one = xp.uint64(1)

    def limit_of(table, n):
        return -xp.log1p(-xp.minimum(R.nth(xp, table, n, F), top))

    def hazard(minute):
        return (xp.maximum(minute - origin, 0) / scale) ** k
    day = start // DAWN + 1
    table = R.base(xp, limit_keys, day)
    limit = limit_of(table, drawn)
    for s in range(S):
        t = s * REFRESH
        if (start + t) // DAWN + 1 != day:
            day += 1
            table, drawn, later = R.base(xp, limit_keys, day), later, xp.zeros((W, C), xp.uint64)
        if s:  # the past is accumulated with the multiplier that was in force
            acc += (hazard(t) - hazard(seen)) * mult[:, :, s - 1]
            seen = xp.full((W, C), t, F)
        left = limit - acc
        due = origin + scale * (hazard(seen) + xp.maximum(left, 0) / mult[:, :, s]) ** inv
        due = xp.where(left <= 0, seen, xp.maximum(xp.ceil(due - 1e-9), seen))
        fire = active & (due < t + REFRESH)
        midnight = day * DAWN - start
        fresh = limit_of(table, drawn + one)
        if midnight < t + REFRESH:  # the segment crosses midnight, so late firings read tomorrow's stream
            late = fire & (due >= midnight)
            fresh = xp.where(late, limit_of(R.base(xp, limit_keys, day + 1), later + one), fresh)
            later += late
            drawn += fire & ~late
        else:
            drawn += fire
        first = xp.where(fire & (count == 0), due.astype(xp.int32), first)
        count += fire
        limit, origin, seen, acc = xp.where(fire, fresh, limit), xp.where(fire, due, origin), xp.where(fire, due, seen), xp.where(fire, 0, acc)
    acc += (hazard(S * REFRESH) - hazard(seen)) * mult[:, :, S - 1]
    return {"count": count, "first": first, "hazard": acc}


# -- the roof game: many neighbourhoods at once -----------------------------------------------------------
def roof(b, game, cost, policy, person, stream_keys, rounds: int, dtype=None):
    """cooperation.play for whole batches. policy and person[...] are [worlds, neighbours], cost is [worlds]."""
    xp = b.xp
    F = dtype or xp.float64
    W, n = policy.shape
    P = {k: x.astype(F) for k, x in person.items()}
    cost = cost.astype(F)[:, None]
    others = (1 - xp.eye(n, dtype=F))
    is_ = [policy == c for c in range(5)]
    state = xp.full((W, 1), game.state0, F)
    image = moves = None
    worked, earned, path = xp.zeros(W, F), xp.zeros((W, n), F), []

    def after(s, workers):
        return xp.minimum(1, xp.maximum(0, s - game.decay) + game.lift * workers)
    for r in range(rounds):
        u = R.nth(xp, R.base(xp, stream_keys, r + 1), 1, F)
        if moves is None:
            expected, enough, mean = P["trust"], P["trust"] > 0.35, P["trust"]
        else:
            seen, mean = moves @ others / (n - 1), image @ others / (n - 1)
            expected, enough = 0.5 * seen + 0.5 * mean, seen >= P["threshold"]
        k = expected * (n - 1)
        gain = after(state, k + 1) - after(state, k)
        value = (game.benefit * gain - cost * (1.45 - 0.9 * P["security"]) + 1.1 * (P["cooperation"] - 0.35) + game.benefit * gain * (n - 1) * 0.18 * P["cooperation"]
                 + (expected - 0.45) + 0.7 * P["reputation_care"] * (0.3 + 0.7 * expected) - 0.15 + 0.8 * xp.maximum(0, 0.5 - state))
        moves = (is_[SOLO] | is_[IF_OTHERS] & enough | is_[RECIPROCAL] & (u < xp.clip(mean, 0.03, 0.97)) | is_[PERSONAL] & (u < 1 / (1 + xp.exp(-value / 0.35)))).astype(F)
        workers = moves.sum(axis=1, keepdims=True)
        state = after(state, workers)
        earned += game.benefit * state - cost * moves
        image = moves if image is None else 0.7 * image + 0.3 * moves
        worked += workers[:, 0]
        path.append(state[:, 0])
    path = xp.stack(path, axis=1)
    return {"cooperation": worked / (rounds * n), "final": path[:, -10:].mean(axis=1), "payoff": earned.mean(axis=1) / rounds, "states": path}


# -- the ballot box: the same campaign, another election day --------------------------------------------------
def ballots(b, go, how, stream_keys, first: int, count: int, dtype=None):
    """Redraws of turnout and vote. go [worlds, adults], how [worlds, adults, 3]; empty seats have go = 0.

    Returns, for ballots ``first`` .. ``first + count - 1``, how often each proposal won, the mean
    turnout in votes, the mean votes of each proposal and the results had everybody voted.
    """
    xp = b.xp
    F = dtype or xp.float64
    days = xp.asarray([(d * R.DAY_GAMMA) & R.MASK for d in range(first + 1, first + count + 1)], dtype=xp.uint64)
    table = R.mix64(xp, stream_keys[:, :, None] ^ days)           # [worlds, adults, ballots]
    goes = R.nth(xp, table, 1, F) < go.astype(F)[:, :, None]
    u = R.nth(xp, table, 2, F) * how.sum(axis=2).astype(F)[:, :, None]
    a = how[:, :, 0].astype(F)[:, :, None]
    ab = (how[:, :, 0] + how[:, :, 1]).astype(F)[:, :, None]
    vote = (u >= a).astype(xp.int8) + (u >= ab).astype(xp.int8)
    exists = (how.sum(axis=2) > 0)[:, :, None]

    def result(mask):
        votes = xp.stack([((vote == k) & mask).sum(axis=1) for k in range(3)], axis=2)  # [worlds, ballots, 3]
        top = votes.max(axis=2, keepdims=True)
        alone = ((votes == top).sum(axis=2) == 1) & (top[:, :, 0] > 0)
        return votes, xp.where(alone, votes.argmax(axis=2), 2)
    votes, won = result(goes)
    _, all_in = result(exists)
    share = lambda x: xp.stack([(x == k).mean(axis=1) for k in range(3)], axis=1)  # noqa: E731
    return {"wins": share(won), "wins_if_all_voted": share(all_in), "turnout": votes.sum(axis=2).mean(axis=1), "votes": votes.mean(axis=1), "changed": (won != all_in).mean(axis=1)}


# -- heredity: whole lineages ------------------------------------------------------------------------------------
def heredity(b, seed_keys, families: int, generations: int, single: float = 0.3, dtype=None):
    """The inheritance rule of biology/genetics.py on many families, with no simulation around it.

    seed_keys has one column per use of chance: two founders, two children, then the generations.
    """
    xp, F = b.xp, dtype or b.xp.float64
    normal = lambda key, day: b.special.ndtri(R.block(xp, key, day, families, F))  # noqa: E731
    founder, spread = math.sqrt(HERITABLE), math.sqrt(HERITABLE / 2)
    a, c = founder * normal(seed_keys[:, 0], 1), founder * normal(seed_keys[:, 1], 1)
    mid = (a + c) / 2
    first, second = mid + spread * normal(seed_keys[:, 2], 1), mid + spread * normal(seed_keys[:, 3], 1)

    def centred(x):
        return x - x.mean(axis=1, keepdims=True)

    def r(x, y):
        x, y = centred(x), centred(y)
        return (x * y).sum(axis=1) / xp.sqrt((x * x).sum(axis=1) * (y * y).sum(axis=1))
    m, f = centred(mid), centred(first)
    out = {"slope": (m * f).sum(axis=1) / (m * m).sum(axis=1), "parent_child": r(mid, first), "siblings": r(first, second), "apart": xp.abs(first - second).mean(axis=1)}
    people, variance = founder * normal(seed_keys[:, 4], 1), []
    for g in range(generations + 1):
        c0 = centred(people)
        variance.append((c0 * c0).mean(axis=1))
        if g == generations:
            break
        order = xp.argsort(R.block(xp, seed_keys[:, 5], g + 2, families), axis=1)  # who meets whom
        mother = xp.take_along_axis(people, order, axis=1)
        father = xp.roll(mother, -1, axis=1)
        alone = R.block(xp, seed_keys[:, 6], g + 2, families, F) < single
        unknown = founder * normal(seed_keys[:, 7], g + 2)  # an absent parent comes from the population
        people = (mother + xp.where(alone, unknown, father)) / 2 + spread * normal(seed_keys[:, 8], g + 2)
    return out | {"variance": xp.stack(variance, axis=1)}


# -- populations: correlated temperaments and motivations ------------------------------------------------------------
def population(b, low, trait_law, drive_law, shifts, trait_keys, drive_keys, dtype=None):
    """traits.synthetic_traits and synthetic_drives for [worlds, people] at once. low: Cholesky factor of the copula."""
    xp, F = b.xp, dtype or b.xp.float64
    z = b.special.ndtri(R.block(xp, trait_keys, 1, low.shape[0], F))
    eps = 1e-15 if F is xp.float64 else 1e-7
    u = xp.clip(b.special.ndtr(z @ low.T.astype(F)), eps, 1 - eps)
    traits = R.ppf(b, trait_law, u)
    own = R.ppf(b, drive_law, R.block(xp, drive_keys, 1, shifts.shape[1], F))
    return {"traits": traits, "drives": xp.clip(own + (traits - 0.5) @ shifts.astype(F), 0.02, 0.98)}


# -- choices: the utility rule over recorded decisions -----------------------------------------------------------------
def odds(b, total, mask, temperature, explore, band):
    """choice.probabilities over the option axis (-2). The last axis holds alternatives (weights or people)."""
    xp = b.xp
    total = xp.where(mask, total, -xp.inf)
    best = total.max(axis=-2, keepdims=True)
    raw = xp.exp((total - best) / temperature)
    near = total >= best - band
    return (1 - explore) * raw / raw.sum(axis=-2, keepdims=True) + explore * near / near.sum(axis=-2, keepdims=True)


def shannon(xp, p, axis: int):
    return -(p * xp.log(xp.where(p > 0, p, 1))).sum(axis=axis)


def rescored(b, parts, mask, rule, groups, weights, limit: float, base=None, dtype=None):
    """What people would choose if the components of utility weighed differently, situation by situation.

    parts [decisions, options, 18], weights [variants, 18], groups [decisions, options, kinds] one-hot.
    Returns per variant: share of each kind of activity, mean entropy and, given the ``base``
    probabilities, how much of the choice moved (total variation distance).
    """
    xp, F = b.xp, dtype or b.xp.float64
    total = xp.clip(parts.astype(F) @ weights.T.astype(F), -limit, limit)
    r = rule.astype(F)[:, None, None, :]
    p = odds(b, total, mask[:, :, None], r[..., 0], r[..., 1], r[..., 2])
    n = p.shape[0]
    D, O, M = p.shape
    out = {"kinds": (p.reshape(D * O, M).T @ groups.reshape(D * O, -1).astype(F)) / n, "entropy": shannon(xp, p, 1).mean(axis=0)}
    if base is not None:
        out["moved"] = 0.5 * xp.abs(p - base[:, :, None]).sum(axis=1).mean(axis=0)
    return out


def recast(b, rest, crowd, bonds, loads, satiation, act, mask, band, cast, contrast: float, relief: float, scale: float, limit: float, dtype=None):
    """The same recorded situations faced by every person of the cast.

    Only temperament, motivations and personal noise are swapped; needs, bonds, memories, money and
    duties stay with the situation. ``rest`` is the score without drives, personality and the
    satiation of company, which is recomputed because it depends on them.
    cast: weights [people, 17], affinity [people, actions], temperature [people], explore [people].
    Returns the probabilities [decisions, options, people].
    """
    xp, F = b.xp, dtype or b.xp.float64
    raw = (cast["weights"].astype(F)[None, :, :] * (1 - relief * satiation.astype(F)[:, None, :])) ** contrast
    push = scale * raw / raw.sum(axis=2, keepdims=True)                       # [decisions, people, drives]
    pull = loads.astype(F) @ push.transpose(0, 2, 1)                          # [decisions, options, people]
    warm = pull + bonds.astype(F)[:, :, None]
    total = rest.astype(F)[:, :, None] + pull + cast["affinity"].astype(F).T[act] + crowd.astype(F)[:, :, None] * xp.maximum(warm, 0)
    return odds(b, xp.clip(total, -limit, limit), mask[:, :, None], cast["temperature"].astype(F), cast["explore"].astype(F), band)


def distances(b, p):
    """Mean Jensen-Shannon distance (square root, base 2) between people over the same decisions, [people, people]."""
    xp = b.xp
    n = p.shape[2]
    h = shannon(xp, p, 1)
    rows = []
    for i in range(n):  # one person against all, so memory stays linear in the cast
        mix = 0.5 * (p[:, :, i:i + 1] + p)
        gap = shannon(xp, mix, 1) - 0.5 * (h[:, i:i + 1] + h)
        rows.append(xp.sqrt(xp.maximum(gap, 0) / math.log(2)).mean(axis=0))
    return xp.stack(rows)


# -- household money: ordinary weeks drawn again -----------------------------------------------------------------------------
def savings(b, weeks, bills, stream_keys, horizon: int, dtype=None):
    """How many ordinary days pay an unexpected bill, if nobody changes a habit because of it.

    weeks [houses, blocks, 7] are net daily flows observed in the engine; each world glues
    ``horizon`` of them at random. Returns the first day on which the accumulated balance covers
    each bill, [worlds, houses, bills], or 7 * horizon + 1 when it never does.
    """
    xp, F = b.xp, dtype or b.xp.float64
    H, B, _ = weeks.shape
    out = []
    for h in range(H):
        u = xp.stack([R.nth(xp, R.base(xp, stream_keys[:, h], w + 1), 1) for w in range(horizon)], axis=1)
        path = xp.cumsum(weeks[h].astype(F)[xp.minimum((u * B).astype(xp.int64), B - 1)].reshape(len(u), -1), axis=1)
        hit = path[:, :, None] >= bills.astype(F)
        out.append(xp.where(hit.any(axis=1), hit.argmax(axis=1) + 1, 7 * horizon + 1))
    return {"days": xp.stack(out, axis=1)}
