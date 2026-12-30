"""Initiative, answer, tiredness and letting go (V0.4, experimental, off by default).

Six moments that V0.3 kept in one: wanting to approach, approaching, the answer, a limit, giving up,
and wanting again. Somebody who keeps trying alone gets tired. A no never makes anybody want more.

When a stops looking for b, b may feel four different things, measured apart: the person is missed,
the attention is missed, there is relief, or an interest that already existed is felt again. None
of them creates attraction, and most of the time the answer is nothing.

    w.story["chase"]["a>b"] = {want, go, yes, no, mute, tired, rest, left, last, why, asked}
"""
from __future__ import annotations

import math

from .. import vocab as V
from ..psychology import emotions
from ..simulation.clock import DAY
from . import chemistry, terms as T
from .state import feel, log, mate, other, shift, ties_of

WHY_PT = {"recusas": "recusas repetidas", "silencio": "mensagens sem resposta", "sozinho": "só um dos dois procurava", "limite": "um limite pedido", "prioridade": "outra pessoa passou a importar mais"}
FEEL_PT = {"saudade": "falta da pessoa", "atencao": "falta da atenção", "alivio": "alívio", "interesse": "um interesse que já existia", "nada": "nada em especial"}
RECOVER = 45.0          # days for tiredness to fade
SILENCE = 10            # days without the other before absence is felt as absence


def on(w) -> bool:
    return w.story is not None and w.p.pursuit_layer >= 0.5


def of(w, a: str, b: str) -> dict | None:
    return w.story.get("chase", {}).get(f"{a}>{b}")


def _row(w, a: str, b: str) -> dict:
    return w.story.setdefault("chase", {}).setdefault(f"{a}>{b}", {"want": 0, "go": 0, "yes": 0, "no": 0, "mute": 0, "tired": 0.0, "rest": 0, "left": 0, "last": w.time, "why": {}, "asked": False})


def stamina(w, v) -> float:
    """How long somebody keeps trying alone, 0..1."""
    own = chemistry.manner(w, v.id).get("stay")
    if own is not None:
        return own
    t, d = v.traits, v.drives
    return min(0.9, max(0.1, 0.30 + 0.30 * t[8] + 0.20 * d[2] + 0.15 * (1 - t[4]) - 0.20 * d[4]))


def tired(w, a: str, b: str) -> float:
    c = of(w, a, b) if on(w) else None
    return c["tired"] if c else 0.0


def resting(w, a: str, b: str) -> bool:
    """a decided to stop looking for b, for now."""
    c = of(w, a, b) if on(w) else None
    return c is not None and c["rest"] > w.time


def _tire(w, a: str, b: str, amount: float, why: str) -> None:
    if mate(w, a) == b:
        return
    c, v = _row(w, a, b), w.vits[a]
    z = amount * (1.35 - stamina(w, v))
    c["tired"] = min(1.0, c["tired"] + z)
    c["why"][why] = c["why"].get(why, 0.0) + z
    if c["tired"] >= w.p.pursuit_limit and c["rest"] <= w.time:
        leave(w, a, b)


def wanted(w, a: str, b: str) -> None:
    """The wish to approach. Not an approach."""
    if on(w):
        _row(w, a, b)["want"] += 1


def answered(w, a: str, b: str, q: float) -> None:
    """a approached and b said yes. An effort that is always made by the same side also tires."""
    if not on(w):
        return
    c, back = _row(w, a, b), of(w, b, a)
    c["go"] += 1
    c["yes"] += 1
    c["last"], c["asked"] = w.time, False
    share = c["go"] / (c["go"] + (back["go"] if back else 0))
    if c["go"] >= 4 and share > 0.75:
        _tire(w, a, b, 0.22 * (share - 0.75) + (0.05 if q < 0.1 else 0.0), "sozinho")
    else:
        c["tired"] *= 0.85
    if back is not None and back["rest"] > w.time and w.vits[b].rel_to(a)[V.ATTRACTION] >= 0.30:
        back["rest"], back["tired"] = 0, 0.4 * back["tired"]     # the one who was sought before came by their own choice
        log(w, "interesse_renovado", [b, a], f"{w.vits[a].name} procurou por vontade própria")


def refused(w, a: str, b: str, clear: float) -> None:
    if on(w):
        c = _row(w, a, b)
        c["go"] += 1
        c["no"] += 1
        c["last"] = w.time
        _tire(w, a, b, 0.16 + 0.16 * clear, "recusas")


def unheard(w, a: str, b: str) -> None:
    if on(w):
        c = _row(w, a, b)
        c["go"] += 1
        c["mute"] += 1
        c["last"] = w.time
        _tire(w, a, b, 0.07, "silencio")


def limit(w, a: str, b: str) -> None:
    """b set a limit. There is nothing to wait out: a stops."""
    if on(w):
        c = _row(w, a, b)
        c["tired"] = 1.0
        c["why"]["limite"] = c["why"].get("limite", 0.0) + 1.0
        if c["rest"] <= w.time:
            leave(w, a, b)


def leave(w, a: str, b: str) -> None:
    c, v = _row(w, a, b), w.vits[a]
    days = 25.0 + 50.0 * (1.0 - stamina(w, v)) + 20.0 * w.rng.uniform("desistir", a)
    c.update(rest=w.time + round(days * DAY), left=w.time, asked=False)
    why = max(sorted(c["why"]), key=lambda k: c["why"][k], default="recusas")
    shift(w, a, b, {"desire": -0.45, "hope": -0.45})
    log(w, "desistencia", [a, b], WHY_PT[why], go=c["go"], yes=c["yes"], no=c["no"], mute=c["mute"], days=round(days))


def absence(w, b: str, a: str) -> dict[str, float]:
    """What b feels when a stops coming. Each part is read from something else, so they can disagree."""
    x, r, c = w.vits[b], w.vits[b].rel_to(a), of(w, a, b)
    person = min(1.0, 0.65 * feel(w, b, a, T.ATTACHMENT) + 0.45 * max(0.0, r[V.AFFECTION]) * r[V.FAMILIARITY])
    came = min(1.0, c["go"] / 8)
    return {"saudade": round(person, 3), "atencao": round(came * x.drives[2] * (0.45 + 0.55 * x.traits[4]) * (1.0 - 0.5 * person), 3),
            "alivio": round(min(1.0, 0.8 * r[V.RESENTMENT] + 0.45 * came * c["no"] / max(1, c["go"])), 3),
            "interesse": round(max(0.0, r[V.ATTRACTION] - 0.25) * (0.6 + 0.6 * feel(w, b, a, T.NOVELTY)), 3)}


def notice(w, a: str, b: str, c: dict) -> None:
    """Once, some days after a stopped."""
    c["asked"] = True
    m = absence(w, b, a)
    top = max(sorted(m), key=lambda k: m[k])
    what = top if m[top] >= 0.22 else "nada"
    log(w, "ausencia", [b, a], FEEL_PT[what], feels=m, what=what)
    x = w.vits[b]
    if what == "saudade":
        shift(w, b, a, {"hope": 0.05, "novelty": 0.08})
        emotions.feel(w, x, {"loneliness": 0.08})
    elif what == "atencao":                      # pride, not love: nothing about a changes
        emotions.feel(w, x, {"confidence": -0.08, "loneliness": 0.06, "boredom": 0.06})
    elif what == "alivio":
        emotions.feel(w, x, {"stress": -0.10, "safety": 0.05})
        x.bond(a)[V.RESENTMENT] *= 0.85
    elif what == "interesse":
        shift(w, b, a, {"desire": 0.10 * m["interesse"]})


def daily(w) -> None:
    if not on(w):
        return
    keep = math.exp(-1 / RECOVER)
    close = {}
    for v in sorted(w.vits):
        near = [other(t, v) for t in ties_of(w, v) if t["climate"] != T.ENDED and t["kind"] != T.PAST and t["rung"] >= T.KISS]
        if near:
            close[v] = max(sorted(near), key=lambda o: feel(w, v, o, T.ATTACHMENT))
    for key in sorted(w.story.get("chase", {})):
        c = w.story["chase"][key]
        a, b = key.split(">")
        c["tired"] *= keep
        for k in c["why"]:
            c["why"][k] *= keep
        if c["left"] and not c["asked"] and w.time - c["left"] >= SILENCE * DAY and a not in w.story["away"] and b not in w.story["away"]:
            notice(w, a, b, c)
        elif c["go"] >= 2 and c["rest"] <= w.time and w.time - c["last"] < 30 * DAY and close.get(a, b) != b:
            _tire(w, a, b, 0.02 * feel(w, a, close[a], T.ATTACHMENT), "prioridade")


def problems(w) -> list[str]:
    out = []
    for k, c in w.story.get("chase", {}).items():
        a, b = k.split(">")
        if not 0 <= c["tired"] <= 1:
            out.append(f"{k}: cansaço fora de 0..1")
        if min(w.vits[a].age, w.vits[b].age) < 18:
            out.append(f"{k}: procura envolvendo menor")
    return out
