"""What two adults can do about each other: eligibility, motives, answer and consequences.

Same contract as the rest of the city. ``options`` lists what is possible, never what is
desirable. Motives become named parts of the ordinary utility score. The other person answers
with a decision of their own. Nothing here grants affection for money, repeats a request inside
a boundary, or uses what the person deciding could not know.
"""
from __future__ import annotations

import math

from .. import vocab as V
from ..behavior.options import BREAK, BUSY, Option, approachable
from ..psychology import emotions
from ..society import relations, schedule
from ..simulation.clock import DAY
from ..simulation.scheduler import P_IMPULSE
from . import bonds, chemistry, clocks, couples, echo, openness, phases, plastic, pursuit, secrets, standing, tacit, terms as T, views
from .state import climate, climb, count, ensure, feel, log, mate, other, over, shift, tie, ties_of, years

PRIVATE = frozenset(("beijar", "noite_juntos"))
ENDING = frozenset(("terminar", "separar_se", "encerrar_uniao", "pedir_espaco"))
TALKS = ("contar_boato", "confidenciar")
FOLLOW_UP = frozenset(("noite_juntos",))   # never offered to people who do not live together, except after a date
MAX_PEOPLE = 6


def spec(w, a) -> dict | None:
    """Story fields of an action, or None for the actions of version 0.2."""
    return w.content.story.moves.get(a.id if not isinstance(a, str) else a) if w.story is not None else None


def situation(t: dict | None) -> set[str]:
    if t is None:
        return {"novo"}
    if t["climate"] == T.ENDED or t["kind"] == T.PAST:
        return {"passado"}
    if t["climate"] == T.APART:
        return {"separados"}
    if t["kind"] == T.AFFAIR:
        return {"caso"}
    if t["kind"] == T.COURTSHIP:
        out = {"novo", "enrolado"} if t["rung"] >= T.KISS else {"novo"}
        return out | {"crise"} if t["climate"] in (T.CONFLICT, T.DISTANT) else out
    out = {"casal"} if t["kind"] == T.MARRIAGE else {"casal", "namoro"}
    return out | {"crise"} if t["climate"] in (T.CONFLICT, T.DISTANT) else out


def hidden(w, a: str, b: str) -> bool:
    """Is what these two have something they would not do in front of others?"""
    t = tie(w, a, b)
    if t is not None and t["public"]:
        return False
    return any(m and m not in (a, b) for m in (mate(w, a), mate(w, b))) or t is not None and t["kind"] == T.AFFAIR or any(w.content.vits[z].get("spouse") for z in (a, b))


def present(w, place: str, but=()) -> list:
    """People awake in a place who could notice something."""
    return [w.vits[o] for o in w.at.get(place, ()) if o not in but and not w.vits[o].asleep and w.vits[o].age >= 10]


# -- eligibility ------------------------------------------------------------------------------------------------
def _date_open(w, a: str, b: str) -> bool:
    return any({d["v"], d["x"]} == {a, b} for d in w.story["date"].values())


def _interested(w, v, x, urges) -> bool:
    return bool({T.COURT, T.LONGING, T.DECIDE} & urges) or feel(w, v.id, x.id, T.DESIRE) >= 0.32


def _fond(w, v, x, t) -> bool:
    """Slow love also asks somebody out: attachment and hope inside a courtship, without any fever."""
    return t is not None and t["kind"] == T.COURTSHIP and v.rel_to(x.id)[V.ATTRACTION] >= 0.3 and feel(w, v.id, x.id, T.HOPE) >= 0.36 and feel(w, v.id, x.id, T.ATTACHMENT) >= 0.2


# Conditions written as functions of what the person who starts knows and feels. m: Moment, t: tie, near: same place.
WHEN = {
    "puxar_assunto": lambda w, v, x, m, t, near, u: v.rel_to(x.id)[V.ATTRACTION] >= 0.25 and _interested(w, v, x, u),
    "relembrar": lambda w, v, x, m, t, near, u: feel(w, v.id, x.id, T.ATTACHMENT) >= 0.25 and (t is not None and years(w, t) > 0.5),
    "elogiar": lambda w, v, x, m, t, near, u: v.rel_to(x.id)[V.ADMIRATION] >= 0.3 or v.rel_to(x.id)[V.ATTRACTION] >= 0.35,
    "flertar": lambda w, v, x, m, t, near, u: v.rel_to(x.id)[V.ATTRACTION] >= 0.3 and (x.id == mate(w, v.id) or _interested(w, v, x, u)) and _discreet(w, v, x, near),
    "mensagem": lambda w, v, x, m, t, near, u: not near and (_interested(w, v, x, u) or t is not None and t["climate"] == T.APART),
    "convidar_cafe": lambda w, v, x, m, t, near, u: not _date_open(w, v.id, x.id) and (_interested(w, v, x, u) or _fond(w, v, x, t)),
    "convidar_jantar": lambda w, v, x, m, t, near, u: not _date_open(w, v.id, x.id) and (_interested(w, v, x, u) or T.CARE in u),
    "sair_juntos": lambda w, v, x, m, t, near, u: near and not hidden(w, v.id, x.id) and v.rel_to(x.id)[V.ATTRACTION] >= 0.2 and 8 <= m.hour <= 21 and (x.id == mate(w, v.id) or _interested(w, v, x, u)),
    "oferecer_presente": lambda w, v, x, m, t, near, u: near and m.purse >= 2100 and (bool(u) or x.id == mate(w, v.id)),
    "dar_dinheiro": lambda w, v, x, m, t, near, u: near and m.purse >= 6000 and bonds.power_gap(w, x.id, v.id) > 0.15 and t is not None and t["rung"] >= T.DATE,
    "perguntar_passado": lambda w, v, x, m, t, near, u: near and feel(w, x.id, v.id, T.DISCLOSURE) < 0.6,
    "declarar_se": lambda w, v, x, m, t, near, u: near and (feel(w, v.id, x.id, T.DESIRE) >= 0.4 or feel(w, v.id, x.id, T.ATTACHMENT) >= 0.4) and bool(u) and _discreet(w, v, x, near),
    "falar_do_que_somos": lambda w, v, x, m, t, near, u: near and (T.DECIDE in u or feel(w, v.id, x.id, T.HOPE) < 0.4),
    "combinar_exclusividade": lambda w, v, x, m, t, near, u: near and mate(w, v.id) in ("", x.id) and mate(w, x.id) in ("", v.id) and relations.agreement(w, v.id, x.id) is None and feel(w, v.id, x.id, T.ATTACHMENT) >= 0.3,
    "assumir_em_publico": lambda w, v, x, m, t, near, u: near and t is not None and not t["public"] and not mate(w, v.id) and not mate(w, x.id) and len(present(w, v.place, (v.id, x.id))) > 0,
    "beijar": lambda w, v, x, m, t, near, u: near and v.rel_to(x.id)[V.ATTRACTION] >= 0.3 and (x.id == mate(w, v.id) or _interested(w, v, x, u)) and _alone(w, v, x),
    "noite_juntos": lambda w, v, x, m, t, near, u: near and v.place == v.home == x.home and x.id == mate(w, v.id) and (m.hour >= 20.5 or m.hour < 0.5) and t["climate"] not in (T.CONFLICT, T.APART),
    "cuidar_do_outro": lambda w, v, x, m, t, near, u: near,
    "conversa_franca": lambda w, v, x, m, t, near, u: near and (t["tension"] > 0.3 or any(i["load"] > 0.3 for i in t["issues"])),
    "interrogar": lambda w, v, x, m, t, near, u: near and bool(secrets.suspected(w, v.id, x.id)) and _alone(w, v, x),
    "contar_a_verdade": lambda w, v, x, m, t, near, u: near and T.CONFESS in u and _alone(w, v, x),
    "pedir_espaco": lambda w, v, x, m, t, near, u: near and T.DECIDE in u and bonds.strain(w, v.id, x.id) > 0.25,
    "terminar": lambda w, v, x, m, t, near, u: near and T.DECIDE in u and bonds.satisfaction(w, v.id, x.id) < 0.42,
    "separar_se": lambda w, v, x, m, t, near, u: near and T.DECIDE in u and t["climate"] in (T.CONFLICT, T.DISTANT, T.SUSPICIOUS) and bonds.strain(w, v.id, x.id) > 0.45,
    "encerrar_uniao": lambda w, v, x, m, t, near, u: near and T.DECIDE in u and (w.time - t["entered"]) > 6 * DAY and bonds.satisfaction(w, v.id, x.id) < 0.36,
    "tentar_reconciliacao": lambda w, v, x, m, t, near, u: near and (bool({T.LONGING, T.CARE, T.DECIDE} & u)) and bonds.wish_to_reconcile(w, v.id, x.id) > 0.22 and _alone(w, v, x) and _near_again(t),
    "perdoar": lambda w, v, x, m, t, near, u: near and feel(w, v.id, x.id, T.SCAR) > 0.18 and v.rel_to(x.id)[V.RESENTMENT] < 0.5 and bool(u) and knows_harm(w, v.id, x.id),
}


def _near_again(t: dict) -> bool:
    """Nobody asks somebody to try again out of nowhere: people who parted first need some days of being at ease."""
    return not over(t) or t["thaw"] >= 0.35


def _alone(w, v, x) -> bool:
    return not present(w, v.place or v.home, (v.id, x.id))


def _discreet(w, v, x, near: bool) -> bool:
    """Nobody flirts in front of whoever would be hurt."""
    hurt = {mate(w, v.id), mate(w, x.id)} - {"", v.id, x.id}
    return not near or not any(o.id in hurt for o in present(w, v.place or v.home, (v.id, x.id)))


def knows_harm(w, a: str, b: str) -> bool:
    """Does a know of something that b did and that hurt?"""
    return any(k["p"] >= 0.55 and b in secrets.fact(w, f).get("pair", ()) and a not in secrets.fact(w, f).get("pair", ()) for f, k in w.story["know"][a].items())


def circle(w, v, here: list[str], urged: dict[str, str]) -> dict[str, set[str]]:
    """People worth considering now, each with the urges that point at them."""
    out: dict[str, set[str]] = {}
    for k, who in urged.items():
        out.setdefault(who, set()).add(k)
    for t in ties_of(w, v.id):
        o = other(t, v.id)
        if o in here:
            out.setdefault(o, set())
    near = sorted((o for o in here if o not in out and v.rel_to(o)[V.ATTRACTION] >= 0.3), key=lambda o: (-v.rel_to(o)[V.ATTRACTION], o))
    for o in near[:2]:
        out[o] = set()
    return {k: out[k] for k in sorted(out)[:MAX_PEOPLE]}


def options(w, v, m, blocked: list) -> list[Option]:
    """Romantic and confidential options of an adult at this moment."""
    S = w.story
    if not v.adult or v.id in S["away"] or m.in_shift and m.t - v.last.get("~pausa", -BREAK) < BREAK:
        return []
    place = v.place or v.home
    here = [o for o in w.at[place] if o != v.id] if v.place else []
    urged = clocks.urged(w, v.id) if w.on["impulses"] else {}
    out: list[Option] = []
    for o, urges in circle(w, v, here, urged).items():
        x = w.vits[o]
        near = o in here
        if o in S["away"] or not x.adult or near and not approachable(w, x):
            continue
        out += _towards(w, v, x, m, place, urges, near)
    if here and w.on["gossip"]:
        out += _talks(w, v, m, place, here, urged)
    return out


def _towards(w, v, x, m, place: str, urges: set[str], near: bool) -> list[Option]:
    S, t = w.story, tie(w, v.id, x.id)
    kinds, rung = situation(t), t["rung"] if t else (T.NOTICED if v.rel_to(x.id)[V.ATTRACTION] >= 0.3 else T.KNOWN)
    closed = S["wait"].get(f"{v.id}>{x.id}", 0) > w.time or pursuit.resting(w, v.id, x.id)
    romance = clocks.may(w, v, x)
    lite, out = w.mode == "lite", []
    for aid, s in w.content.story.moves.items():
        a = w.content.actions[aid]
        if not a.social or aid in TALKS or lite and not a.lite:
            continue
        if "qualquer" not in s["with"] and not kinds & set(s["with"]) or rung < s.get("step", 0):
            continue
        if a.adult and (closed or not romance) or a.cost > 0.5 * m.purse:
            continue
        last = v.last.get(f"{aid}>{x.id}")
        rest = a.cooldown * (2.0 if "casal" in kinds and a.group == "romance" else 1.0)
        if last is not None and m.t - last < max(rest, 45) or a.pace and m.t - v.last.get(aid, -a.pace) < a.pace:
            continue
        if aid in FOLLOW_UP and v.home != x.home or v.last.get(f"não>{aid}>{x.id}", -DAY) > m.t - DAY:
            continue
        distant = not near
        if distant and not (a.remote and v.phone and x.phone and 7.5 <= m.hour <= 22.5 and not m.in_shift and not at_work(x, m.t)):
            continue
        if not WHEN[aid](w, v, x, m, t, near, urges):
            continue
        o = build(w, v, x, a, s, m, t, urges, place)
        out.append(o)
    # going to find somebody: only when it is nobody's business but theirs
    if not near and urges and not m.in_shift and 9 <= m.hour <= 20.5 and v.home != x.home and not hidden(w, v.id, x.id) and not closed:
        out += _visit(w, v, x, m, t, kinds, rung, urges, romance)
    return out


def at_work(x, t: int) -> bool:
    """Working hours are public knowledge: nobody sends a personal message expecting an answer from a counter."""
    s = schedule.shift_on(x, t)
    return bool(s and s[0] <= t <= s[1])


def _visit(w, v, x, m, t, kinds, rung, urges, romance) -> list[Option]:
    """Walk to where the other person probably is, with something to say."""
    aid = ""
    if kinds & {"separados", "passado", "crise"} and T.LONGING in urges:
        aid = "tentar_reconciliacao"
    elif T.DECIDE in urges and rung >= T.DATE and kinds & {"novo", "caso"}:
        aid = "terminar" if bonds.satisfaction(w, v.id, x.id) < 0.30 and feel(w, v.id, x.id, T.HOPE) < 0.34 else "falar_do_que_somos"
    elif romance and kinds & {"novo", "passado"}:
        aid = "puxar_assunto"
    if not aid or m.t - v.last.get(f"porta>{x.id}", -DAY) < 0.6 * DAY:
        return []
    a, s = w.content.actions[aid], w.content.story.moves[aid]
    last = v.last.get(f"{aid}>{x.id}")
    if last is not None and m.t - last < a.cooldown or aid == "tentar_reconciliacao" and (bonds.wish_to_reconcile(w, v.id, x.id) <= 0.22 or not _near_again(t)):
        return []
    from ..behavior.options import PUBLIC_WORK
    s_ = schedule.shift_on(x, m.t)
    where = s_[2] if s_ and s_[0] - 30 <= m.t <= s_[1] and s_[2] in PUBLIC_WORK else x.home
    travel = w.content.travel(v.place or v.home, where)
    if m.horizon is not None and m.t + travel + 25 > m.horizon:
        return []
    o = build(w, v, x, a, s, m, t, urges, where)
    o.travel, o.info, o.scale = travel, {"visita": True}, 0.7 * o.scale
    return [o]


def _talks(w, v, m, place: str, here: list[str], urged: dict[str, str]) -> list[Option]:
    """Stories about other people, and one's own secret told to a friend."""
    out, lite = [], w.mode == "lite"
    pool = sorted((o for o in here if w.vits[o].age >= secrets.INNOCENT and v.rel_to(o)[V.FAMILIARITY] >= 0.3 and v.rel_to(o)[V.RESENTMENT] < 0.5 and o not in w.story["away"]),
                  key=lambda o: (-v.rel_to(o)[V.TRUST], o))[:1 if lite else 3]
    for o in pool:
        x = w.vits[o]
        if not approachable(w, x):
            continue
        a = w.content.actions["contar_boato"]
        last = v.last.get(f"{a.id}>{o}")
        if (last is None or m.t - last >= a.cooldown) and m.t - v.last.get(a.id, -a.pace) >= a.pace:
            fid = secrets.tellable(w, v, x)
            if fid:
                out.append(build(w, v, x, a, w.content.story.moves[a.id], m, tie(w, v.id, o), set(), place, {"fato": fid}))
        a = w.content.actions["confidenciar"]
        if T.CONFESS in urged and v.rel_to(o)[V.TRUST] >= 0.42 and _alone(w, v, x):
            last = v.last.get(f"{a.id}>{o}")
            own = own_secret(w, v, o)
            if own and (last is None or m.t - last >= a.cooldown) and m.t - v.last.get(a.id, -a.pace) >= a.pace:
                out.append(build(w, v, x, a, w.content.story.moves[a.id], m, tie(w, v.id, o), {T.CONFESS}, place, {"fato": own}))
    return out


def own_secret(w, v, to: str) -> str:
    """Something of one's own that this friend does not know from v, and that would not hurt them."""
    pool = []
    for fid, k in w.story["know"][v.id].items():
        f = secrets.fact(w, fid)
        mine = v.id in f.get("pair", ()) or v.id in f.get("involved_characters", ())
        if mine and k["p"] >= 0.85 and to not in k["told"] and to not in f.get("hurts", {}) and to not in f.get("pair", ()) and not f.get("silent") and not secrets.is_public(w, fid) and f.get("short"):
            pool.append((f.get("secrecy", 0.5), fid))
    return max(pool)[1] if pool else ""


# -- motives ---------------------------------------------------------------------------------------------------------
def guess(w, v, x, a) -> float:
    """How likely v believes a yes to be. A belief, not the true probability."""
    r = v.rel_to(x.id)
    n = w.story["count"].get(f"nao:{v.id}>{x.id}", 0)
    z = 0.45 + 0.35 * feel(w, v.id, x.id, T.HOPE) + 0.20 * r[V.AFFECTION] + 0.15 * r[V.FAMILIARITY] - 0.30 * r[V.RESENTMENT] - 0.06 * min(5, n) + 0.10 * (phases.mind(w, v)[0][8] - 0.5)
    return max(0.12, min(1.0, z))


def build(w, v, x, a, s: dict, m, t: dict | None, urges: set[str], place: str, info: dict | None = None) -> Option:
    """An option with every motive attached, each with its own name."""
    p, name, extra = w.p, x.name, []
    flip = -1.0 if a.grudge and a.id in ENDING else 1.0
    for dim, load in s.get("pull", {}).items():
        z = 0.5 * p.tie_weight * load * feel(w, v.id, x.id, T.BOND_IX[dim])
        if z:
            extra.append(("relation", f"{T.PT[dim]}: {name}", z))
    force = max((clocks.strength(w, v.id, k, x.id) for k in s.get("clock", ()) if k in urges), default=0.0)
    if force:
        k = max((k for k in s["clock"] if k in urges), key=lambda k: clocks.strength(w, v.id, k, x.id))
        extra.append(("impulse", T.CLOCK_PT[k], 1.25 * p.impulse_weight * force))
    e = echo.recall(w, v, x.id, s.get("theme", ""))
    if e.good is not None:
        extra.append(("memory", f"“{e.good['text']}”", flip * p.echo_weight * e.pos))
    if e.bad is not None:
        extra.append(("memory", f"“{e.bad['text']}”", -flip * p.echo_weight * e.neg))
    if e.ambivalence > 0.1 and a.group in ("romance", "cuidado"):
        extra.append(("memory", "Sente duas coisas ao mesmo tempo", -0.55 * e.ambivalence))
    if a.id in ENDING:
        extra.append(("fear", f"Medo de perder {name}", -p.loss_weight * bonds.fear_of_loss(w, v.id, x.id)))
        extra.append(("relation", "O que ainda funciona entre os dois", -1.6 * bonds.satisfaction(w, v.id, x.id)))
    elif a.id in ("tentar_reconciliacao", "perdoar"):
        extra.append(("fear", f"Medo de perder {name}", 0.8 * p.loss_weight * bonds.fear_of_loss(w, v.id, x.id)))
    if t is not None and (a.id in NAMING or a.id == "tentar_reconciliacao" and over(t)):
        why = own_reason(t, v.id)
        if why:
            extra.append(("relation", "O motivo do fim" if over(t) else "Quanto de si quer entregar", -3.4 * why))
        z = said_at_home(w, v, x)
        if z and a.id in NAMING:
            extra.append(("fear", "O que vão dizer em casa", z))
    elif t is not None and a.adult and a.group == "romance" and over(t) and own_reason(t, v.id):
        extra.append(("relation", "O motivo do fim", -1.8 * own_reason(t, v.id)))
    if a.adult and s.get("breach", 0) > 0:
        extra += scruples(w, v, x, s["breach"], near=v.place == x.place)
    if a.adult or a.id == "tentar_reconciliacao" and over(t):
        why, z = haste(w, v, x, a.id, s)
        if z:
            extra.append(("fear", why, z))
    z = phases.lean(w, v, a) + 0.7 * phases.warmth(w, v, x, a)
    if z:
        extra.append(("emotion", f"Como está nestes dias: {phases.label(w, v.id).lower()}", z))
    z = firmness(w, x.id, v.id, a)
    if z:
        extra.append(("fear", f"{name} já respondeu a essa pergunta", 0.8 * z))
    if a.adult:
        why, z = openness.asymmetry(w, v, x)
        if z:
            extra.append(("fear", why, z))
        z = pursuit.tired(w, v.id, x.id)
        if z > 0.05:
            extra.append(("context", "Cansaço de procurar em vão", -w.p.pursuit_weight * z))
    if a.id in ("contar_boato", "confidenciar") and info:
        extra.append(("context", "Uma história que pede para ser contada", 1.1 * (secrets.urge_to_tell(w, v, x, info["fato"]) if a.id == "contar_boato" else 0.6)))
    if a.id == "contar_a_verdade":
        extra.append(("fear", f"Medo de perder {name}", -0.55 * p.loss_weight * bonds.fear_of_loss(w, v.id, x.id)))
    return Option(a, "lugar.orla" if a.id == "sair_juntos" else place, target=x.id, info=info, scale=1.0 if a.grudge else guess(w, v, x, a), extra=tuple(extra), story=s)


def said_at_home(w, v, x) -> float:
    """What it costs v to name x in front of the family, in utils (zero or negative).

    Built from what the adults of the house feel about x and about the family of x, weighed by
    how much v cares for each of them. Whoever lives alone answers only to the neighbours.
    """
    worst = 0.0
    theirs = [o for o in w.houses[x.home].residents if o != x.id and w.vits[o].age >= 18] if x.home != v.home else []
    for h in w.houses[v.home].residents:
        if h in (v.id, x.id) or w.vits[h].age < 18:
            continue
        r = w.vits[h].rel_to(x.id)
        fond = max(0.0, r[V.AFFECTION])
        z = max([r[V.RESENTMENT] - 0.5 * fond, *(0.7 * w.vits[h].rel_to(o)[V.RESENTMENT] - 0.4 * fond for o in theirs)])
        worst = max(worst, z * (0.4 + 0.6 * max(0.0, v.rel_to(h)[V.AFFECTION])))
    return -2.8 * worst * (0.6 + 0.8 * v.drives[10]) - 1.2 * secrets.voice(w, v.id)["fear"]


def own_reason(t: dict, who: str) -> float:
    """Weight of the subject that made ``who`` leave, or that keeps ``who`` from giving it a name."""
    return max((i["load"] for i in t["issues"] if i["who"] == who and (i["topic"] == "liberdade" or over(t))), default=0.0)


def firmness(w, who: str, to: str, a) -> float:
    """What an earlier no still weighs, in utils. Asking the same big question again is not another draw of the same lot."""
    if a.id not in BIG:
        return 0.0
    n = w.story["count"].get(f"firme:{who}>{to}:{a.id}", 0.0)
    return -1.6 * n * math.exp(-(w.time - w.story["count"][f"firme.t:{who}>{to}:{a.id}"]) / DAY / 60) if n else 0.0


def caution(w, v) -> float:
    """How slowly somebody lets things happen, 0..1."""
    tr = phases.mind(w, v)[0]
    return min(1.0, max(0.0, 0.55 * (1 - tr[6]) + 0.30 * (1 - tr[7]) + 0.25 * tr[4] - 0.05))


def haste(w, v, x, aid: str, s: dict) -> tuple[str, float]:
    """How early a further step feels to v, in utils (zero or negative), and the name of that feeling.

    A step that was already taken costs nothing. A new one gets easier as the days go by since
    the last one, and more slowly for careful people. Two people who had parted need to grow used
    to each other again first: every good contact thaws a part of the distance.
    """
    t, goal = tie(w, v.id, x.id), AIMS.get(aid, s.get("reach", 0))
    if t is None or goal < T.FLIRT:
        return "", 0.0
    if over(t):
        k = (1.0 - t["thaw"]) * (0.75 + 0.9 * feel(w, v.id, x.id, T.SCAR))
        return "Ainda é estranho estar perto", -1.5 * w.p.pace_weight * max(0.0, k)
    if goal <= t["rung"] and not (aid in NAMING and t["kind"] not in (T.DATING, T.MARRIAGE)):
        return "", 0.0
    days = (w.time - t["stepped"]) / DAY
    jump = 1.0 + 0.35 * max(0, goal - t["rung"] - 1)
    return "Ainda é cedo", -w.p.pace_weight * jump * math.exp(-days / (4.0 + 17.0 * caution(w, v)))


NAMING = frozenset(("combinar_exclusividade", "assumir_em_publico"))
BIG = NAMING | {"tentar_reconciliacao", "declarar_se"}
AIMS = {"convidar_cafe": T.DATE, "convidar_jantar": T.DATE, "combinar_exclusividade": T.OPEN, "assumir_em_publico": T.OPEN, "noite_juntos": T.INTIMATE, "tentar_reconciliacao": T.DATE}


def scruples(w, v, x, breach: float, near: bool) -> list[tuple[str, str, float]]:
    """What v thinks about the other person's commitment and about being seen."""
    out = []
    m = mate(w, x.id)
    if m and m != v.id:
        k = 0.30 + 0.8 * v.drives[11] + 0.5 * v.traits[5] + 0.3 * v.drives[12] + 0.5 * max(0.0, v.rel_to(m)[V.AFFECTION])
        out.append(("commitment", f"{x.name} tem compromisso com {w.vits[m].name}", -0.62 * w.p.fidelity_weight * breach * k))
    if near and hidden(w, v.id, x.id):
        n = len(present(w, v.place, (v.id, x.id)))
        if n:
            out.append(("fear", "Tem gente olhando", -breach * min(1.8, 0.7 * n) * (0.5 + secrets.voice(w, v.id)["fear"])))
    return out


def away_spouse(w, v, breach: float) -> float:
    """A visitor may have somebody waiting in another city. The number is the commitment, 0..1."""
    k = w.content.vits[v.id].get("spouse", 0.0)
    return -w.p.fidelity_weight * breach * (0.55 + 1.2 * v.traits[5] + 1.5 * k) if k else 0.0


def fidelity(w, v, to: str, breach: float) -> float:
    """What it costs to cross a line with ``to``, given what v owes to somebody else. Zero or negative."""
    m = relations.breaches(w, v, to)
    if not m or breach <= 0:
        return 0.0
    t = tie(w, v.id, m)
    if t is not None and t["climate"] == T.ENDED:
        return 0.0
    r = v.rel_to(m)
    tr, dr = phases.mind(w, v)
    excuse = (1 - tr[5]) * (0.4 + 0.6 * dr[2]) + 0.25 * tr[6]
    k = 0.55 + 1.2 * v.traits[5] + 1.5 * feel(w, v.id, m, T.COMMITMENT) + 0.5 * max(0.0, r[V.AFFECTION]) - 1.0 * r[V.RESENTMENT] - 1.1 * clocks.retaliation(w, v, m) - 0.8 * excuse
    k = max(0.15, k) * (tacit.ease(w, v.id, m, to) if tacit.on(w) else 1.0)
    return -w.p.fidelity_weight * breach * k * (0.5 if t is not None and t["climate"] == T.APART else 1.0)


# -- the other person's answer ------------------------------------------------------------------------------------------
def answer(w, x, v, a, s: dict) -> list[tuple[str, float]]:
    """Terms that x adds to an ordinary answer. Uses only what x feels, remembers and knows. Money is never one of them."""
    p, out = w.p, []
    if a.id in ENDING:
        return out  # nobody needs permission to leave
    if x.needs[V.ENERGY] < 14 and a.id in PRIVATE:
        return [("exausto demais para decidir", -99.0)]
    for dim, load in s.get("answer", {}).items():
        z = p.tie_weight * load * feel(w, x.id, v.id, T.BOND_IX[dim])
        if z:
            out.append((T.PT[dim].lower(), z))
    theme = s.get("theme", "")
    if w.on["memory"]:
        e = echo.recall(w, x, v.id, theme)
        out += [("lembranças boas", p.echo_weight * e.pos), ("lembranças ruins", -p.echo_weight * e.neg)]
    if theme:
        pos, neg, reading = echo.appraise(w, x, v.id, theme)
        out.append((reading["sense"], 1.5 * pos - 1.9 * neg))
    if a.adult:
        from .hooks import drawn
        if not drawn(w, x, v) and s.get("breach", 0.0) >= 0.35:
            out.append(("não é por aí", -99.0))
        out.append(("compromisso com outra pessoa", fidelity(w, x, v.id, s.get("breach", 0.0)) + away_spouse(w, x, s.get("breach", 0.0))))
        out += [(label, 0.9 * z) for _, label, z in scruples(w, x, v, s.get("breach", 0.0), near=x.place == v.place)]
        why, z = haste(w, x, v, a.id, s)
        if z:
            out.append((why.lower(), 0.8 * z))
        why, z = openness.asymmetry(w, x, v)
        if z:
            out.append((why.lower(), z))
    t = tie(w, x.id, v.id)
    if t is not None and a.group in ("romance", "cuidado"):
        z = {T.CONFLICT: -1.7, T.APART: -0.8, T.SUSPICIOUS: -0.8, T.DISTANT: -0.5, T.RECONCILED: 0.7}.get(t["climate"], 0.0)
        if z:
            out.append((f"o clima entre os dois: {T.CLIMATE_PT[t['climate']].lower()}", z * (1.0 if a.id != "tentar_reconciliacao" else 0.35)))
    if t is not None and (a.id in NAMING or a.id == "tentar_reconciliacao" and over(t)):
        # what ended it, or what keeps it without a name, is still there until somebody talks about it
        why = own_reason(t, x.id)
        if why:
            out.append(("o motivo do fim" if over(t) else "quanto de si quer entregar", -3.8 * why))
        if a.id in NAMING:
            out.append(("o que vão dizer em casa", said_at_home(w, x, v)))
    z = phases.warmth(w, x, v, a)
    if z:
        out.append((f"como está nestes dias: {phases.label(w, x.id).lower()}", z))
    z = firmness(w, x.id, v.id, a)
    if z:
        out.append(("já respondi a essa pergunta", z))
    if t is not None and a.adult and a.id not in NAMING and a.group == "romance" and over(t) and own_reason(t, x.id):
        out.append(("o motivo do fim", -2.0 * own_reason(t, x.id)))
    if a.id == "tentar_reconciliacao":
        if over(t):
            why, z = haste(w, x, v, a.id, s)
            if z:
                out.append((why.lower(), 0.8 * z))
        out.append(("vontade de reatar", 3.0 * bonds.wish_to_reconcile(w, x.id, v.id) - 0.6))
        out.append(("medo de perder", 0.6 * p.loss_weight * bonds.fear_of_loss(w, x.id, v.id)))
    return out


def declined(w, v, x, a, s: dict, reply: dict | None) -> None:
    """A no is a no: a pause that grows with each refusal and with how clear it was."""
    key = f"{v.id}>{x.id}"
    if reply is None:  # nobody said no: the telephone rang in an empty room
        w.story["wait"][key] = max(w.story["wait"].get(key, 0), w.time + round(0.4 * DAY))
        log(w, "recusa", [v.id, x.id], "não atendeu", act=a.id, p=None, place=v.place or v.home, far=True, unanswered=True)
        count(w, "sem_resposta")
        if not pursuit.on(w):
            bonds.surprise(w, v.id, x.id, 0.25)
        if a.adult:
            pursuit.unheard(w, v.id, x.id)
        return
    if a.adult:
        n = w.story["count"][f"nao:{key}"] = w.story["count"].get(f"nao:{key}", 0) + 1
        phases.refused(w, v, x, a, n)
        plastic.refused(w, v, x, 1.0 - reply["p"])
        pursuit.refused(w, v.id, x.id, 1.0 - reply["p"])
        clear = 1.0 - reply["p"]
        days = min(45.0, (0.8 + 1.1 * (n - 1)) * (0.6 + 2.2 * clear))
        w.story["wait"][key] = max(w.story["wait"].get(key, 0), w.time + round(days * DAY))  # never shortens a limit already set
    if a.id in BIG:
        k = f"{x.id}>{v.id}:{a.id}"
        w.story["count"][f"firme:{k}"] = min(4.0, 1.0 - firmness(w, x.id, v.id, a) / 1.6)
        w.story["count"][f"firme.t:{k}"] = w.time
    why = min((z for z in reply["terms"]), key=lambda z: z[1])[0]
    log(w, "recusa", [v.id, x.id], why, act=a.id, p=reply["p"], place=v.place or v.home, far=v.place != x.place)
    count(w, f"recusa_{a.id}")
    b = ensure(w, v.id, x.id)
    if not (a.adult and pursuit.on(w)):           # nor something new and intriguing
        bonds.surprise(w, v.id, x.id, 0.12)
    if a.adult and pursuit.on(w):  # V0.4: a no is never a reason to want more
        b[T.DESIRE] *= 1.0 - 0.20 * (1.0 - reply["p"])
    elif a.adult:  # some want more what was denied, others let go. Neither may insist.
        pride = 0.55 * v.drives[2] + 0.35 * v.traits[8] - 0.55 * v.traits[4] - 0.10
        b[T.DESIRE] = min(1.0, max(0.0, b[T.DESIRE] + 0.22 * pride * (1 - b[T.DESIRE]) if pride > 0 else b[T.DESIRE] * (1 + 0.35 * pride)))
        if x.traits[8] > 0.6 and v.drives[2] > 0.5:  # being told no by somebody sure of themselves can also impress
            relations.change(w, v, x.id, ((V.ADMIRATION, 0.5), (V.RESPECT, 0.4)), 0.10)
    if a.id == "tentar_reconciliacao":
        bonds.wound(w, v.id, x.id, 0.05)
    clocks.spend(w, v.id, next((k for k in s.get("clock", ()) if clocks.strength(w, v.id, k, x.id) > 0), ""))


# -- what stays -----------------------------------------------------------------------------------------------------------
def after(w, act, a, s: dict | None, v, x, q: dict, done: float, seen: list) -> dict | None:
    """Consequences of any contact in story mode. Returns the log entry of a story move, or None."""
    warm = (s or {}).get("heat", 0.0)
    known = tie(w, v.id, x.id) is not None or f"{v.id}>{x.id}" in w.story["bond"] or f"{x.id}>{v.id}" in w.story["bond"]
    if s is None:
        phases.befriended(w, v, x, a, q, done)
        for me, o in ((v, x), (x, v)):
            near = INNER.get(a.id, 0.0)
            if chemistry.on(w):
                chemistry.meet(w, me, o, "passagem" if "remoto" in act.info else "intima" if near else "conversa", q[me.id], done)
            plastic.lived(w, me, o, q[me.id], done, near, 0.0, a.id if w.p.cause_ledger >= 0.5 else "")
            openness.explore(w, me, o, q[me.id], done, near)
        if a.id in ("conversar", "desabafar", "fofocar") and done >= 0.4 and views.on(w) and q[x.id] > 0 and w.rng.uniform("contar", v.id) < 0.18:
            views.tell(w, v, x)
        standing.lived(w, v, x, a, q, done)
        if known:
            for me, o in ((v, x), (x, v)):
                bonds.meet(w, me.id, o.id, q[me.id], done, 0.0)
            couples.after_contact(w, v.id, x.id, a.id, q[x.id], act.id)
        return None
    others = [o for o in seen if o.id != x.id]
    before = tie(w, v.id, x.id)
    e = log(w, "contato", [v.id, x.id], a.id, act=a.id, place=act.place, start=act.start, q=[round(q[v.id], 3), round(q[x.id], 3)], done=round(done, 2), seen=[o.id for o in others],
            far="remoto" in act.info, clima=before["climate"] if before else "", tie=before["kind"] if before else "", rung=before["rung"] if before else 0, secret=hidden(w, v.id, x.id))
    colour(w, e, a.id, s, v, x)
    count(w, f"acao_{a.id}")
    if a.id in ("convidar_cafe", "convidar_jantar") and clocks.strength(w, v.id, T.DECIDE, x.id) > 0:
        e["talk"] = True  # the invitation comes with a subject
    for k in s.get("clock", ()):
        if clocks.strength(w, v.id, k, x.id) > 0:
            clocks.spend(w, v.id, k)
    if done < 0.4:
        e["cut"] = True
        return e
    if max(q.values()) > 0:
        k = T.pair(v.id, x.id)
        w.story["often"][k] = w.story["often"].get(k, 0.0) + done
    for me, o in ((v, x), (x, v)):
        bonds.meet(w, me.id, o.id, q[me.id], done, warm)
    if warm < 0.05:
        bonds.surprise(w, x.id, v.id, s.get("signal", 0.5), 1.0 if a.major or s.get("reach", 0) >= T.DATE else 0.3)
    both = q[v.id] > 0 and q[x.id] > 0
    if before is not None and over(before):
        before["thaw"] = min(1.0, before["thaw"] + (w.p.thaw_rate * (1 - before["thaw"]) if both else -0.05)) if before["thaw"] or both else 0.0
    if a.adult and both:
        reach(w, v, x, min(s.get("reach", 0), T.FLIRT) if a.id == "convidar_jantar" else s.get("reach", 0), f"{v.name} {a.past.format(alvo=x.name)}", warm)
    if a.adult and warm >= 0.3 and "remoto" not in act.info:
        expose(w, v, x, others, warm, e, act.place)
    if a.id in EFFECT:
        EFFECT[a.id](w, v, x, act, q, both, others, e)
    burden = s.get("breach", 0.0) * (0.15 + 0.55 * v.traits[5]) if a.adult and s.get("breach", 0) >= 0.4 and relations.breaches(w, v, x.id) else 0.0
    phases.lived(w, v, x, a, s, q, done, burden)
    phases.awaken(w, v, x, a, s, q, done)
    if a.id not in ENDING:
        for me, o in ((v, x), (x, v)):
            if chemistry.on(w):
                chemistry.meet(w, me, o, "passagem" if "remoto" in act.info else "encontro" if warm >= 0.5 else "intima" if warm >= 0.2 or a.id in INNER else "conversa", q[me.id], done)
            openness.explore(w, me, o, q[me.id], done, max(INNER.get(a.id, 0.0), 0.35 if a.adult else 0.2))
            plastic.lived(w, me, o, q[me.id], done, max(INNER.get(a.id, 0.0), warm, 0.35 if a.adult else 0.0), 0.8 if me is x and s.get("theme") in phases.ATTENTIVE else 0.0, a.id)
    standing.lived(w, v, x, a, q, done)
    if a.adult and s.get("reach", 0) >= T.FLIRT:
        pursuit.answered(w, v.id, x.id, q[x.id])
    remember_contact(w, v, x, a, s, q, e, act)
    couples.after_contact(w, v.id, x.id, a.id, q[x.id], act.id)
    return e


INNER = {"desabafar": 0.45, "confidenciar": 0.45, "perguntar_passado": 0.40, "conversa_franca": 0.35, "ensinar": 0.25, "ajudar": 0.25, "debater": 0.20, "relembrar": 0.30}   # how private an hour is, without being romantic
CHATTY = frozenset(("puxar_assunto", "relembrar", "mensagem", "sair_juntos", "encontro", "perguntar_passado"))


def colour(w, e: dict, act: str, s: dict, v, x) -> None:
    """What the entry needs to be told well: the thing given, the subject, the reading and the memory behind it.

    Drawn from fixed numbers of the event, so no other draw of the simulation moves.
    """
    k = f"vez:{act}:{T.pair(v.id, x.id)}"
    n = w.story["count"].get(k, 0)
    w.story["count"][k] = n + 1
    e["first"] = n == 0
    said = w.content.story.templates
    if act in ("oferecer_presente", "presentear"):
        pool = said["presentes"].get(v.id, said["presentes"]["qualquer"])
        e["thing"] = pool[int(w.rng.fixed("coisa", e["id"]) * len(pool))]
    if act in CHATTY:
        pool = [*said["assuntos"].get(v.id, ()), *said["assuntos"].get(x.id, ())] or said["assuntos"]["qualquer"]
        e["topic"] = pool[int(w.rng.fixed("tema", e["id"]) * len(pool))]
    theme = s.get("theme", "")
    own = echo.own_reading(w, x.id, theme, v.id)
    if own:
        e["sense"], e["says"] = own["sense"], own["says"]
    for me, o in ((x, v), (v, x)):
        m = echo.recall(w, me, o.id, theme).main
        if m is not None and m["imp"] >= 0.55 and o.id in m["about"] and w.time - m["t"] > 3 * DAY:
            e["echo"], e["echo_of"] = m["text"], me.id
            break


def reach(w, v, x, rung: int, cause: str, warm: float) -> None:
    """A new step of intimacy, and what it turns the tie into."""
    t = tie(w, v.id, x.id)
    now = t["rung"] if t else 0
    if t is not None and over(t) and rung >= T.DATE:
        t["thaw"] = min(1.0, t["thaw"] + 0.15 * (1 - t["thaw"]))
        if t["thaw"] >= 0.55:      # one evening is an evening; several may be a beginning
            reopen(w, v, x, cause, rung)
        return
    if rung <= now or rung >= T.OPEN:
        return
    committed = any(m and m not in (v.id, x.id) for m in (mate(w, v.id), mate(w, x.id)))
    kind = ""
    if t is None or t["kind"] in (T.PAST, T.COURTSHIP) or t["climate"] == T.ENDED:
        kind = T.AFFAIR if rung >= T.KISS and committed else T.COURTSHIP if t is None else ""
    if t is None and (rung < T.PERSONAL or not (clocks.may(w, v, x) and clocks.may(w, x, v))):
        return  # a friendly talk between people who could never be a couple is just that
    climb(w, v.id, x.id, rung, cause, kind)


def reopen(w, v, x, cause: str, rung: int = 0) -> None:
    """Two people who had been together are close again. What they lived does not have to be lived again."""
    committed = any(m and m not in (v.id, x.id) for m in (mate(w, v.id), mate(w, x.id)))
    climb(w, v.id, x.id, rung, cause, T.AFFAIR if committed and rung >= T.KISS else T.COURTSHIP)


def expose(w, v, x, others: list, depth: float, e: dict, place: str) -> None:
    """If somebody was owed the truth, this now exists as a fact, with witnesses and sometimes with a trace."""
    fid = secrets.record(w, v.id, x.id, others, depth, e["id"], place)
    if fid:
        e["fid"] = fid
        for one, two in ((v.id, x.id), (x.id, v.id)):
            if mate(w, one) and mate(w, one) != two:
                secrets.trace(w, one, two, fid)
                emotions.feel(w, w.vits[one], {"stress": 0.10 * depth * (0.4 + w.vits[one].traits[5])})


def remember_contact(w, v, x, a, s: dict, q: dict, e: dict, act) -> None:
    """Both keep their own version, with a good and a bad side."""
    pool = w.content.templates["memory"].get(a.id)
    if not pool:
        return
    did, seen = 0, [w.vits[y] for y in e["seen"]]
    for me, o, first in ((v, x, True), (x, v, False)):
        z = q[me.id]
        guilt = 0.0
        if a.adult and s.get("breach", 0) >= 0.4 and relations.breaches(w, me, o.id):
            guilt = s["breach"] * (0.15 + 0.55 * me.traits[5])
        pos, neg = max(0.0, 0.25 + 0.75 * z) if z > 0 else 0.0, max(guilt, -z)
        weight = 0.16 + 0.42 * abs(z) + 0.22 * s.get("heat", 0.0) + (0.12 if a.major else 0.0) + 0.15 * guilt
        if weight < 0.40:
            continue
        side = "torn" if pos > 0.2 and neg > 0.2 and "torn" in pool else "good" if z >= 0 else "bad"
        lines = pool.get(side if first or f"{side}_r" not in pool else f"{side}_r") or pool.get("good" if z >= 0 else "bad")
        if not lines:
            continue
        text = lines[int(w.rng.uniform("frase", me.id) * len(lines))].format(alvo=o.name, lugar=w.loc(act.place, me) if "remoto" not in act.info else "ao telefone")
        cat = "segredo_a_dois" if guilt else {"tentar_reconciliacao": "reconciliacao", "perdoar": "perdao", "terminar": "separacao", "separar_se": "separacao", "encerrar_uniao": "separacao"}.get(a.id, "")
        if not views.on(w):
            echo.keep(w, me, text, pos, neg, min(0.92, weight), (o.id,), a.tags, cat, e.get("thing", ""), a.id, [y for y in e["seen"]], event=e["id"])
            continue
        shut = hidden(w, v.id, x.id) or a.id in PRIVATE | ENDING or "remoto" in act.info
        if not did:
            did = views.deed(w, a.id, act.place, v.id, x.id, e["seen"], True, shut, e["id"])
            views.witnesses(w, v, x, did, shut, seen, f"Vi {v.name} e {x.name} {w.loc(act.place)}.", q)
        role = "agiu" if first else "recebeu"
        name, pos, neg = views.read(w, me, o.id, role, pos, neg)
        m = echo.keep(w, me, text, pos, neg, min(0.92, weight), (o.id,), a.tags, cat, e.get("thing", ""), a.id, [y for y in e["seen"]], event=e["id"])
        views.attach(w, me, m, did, role, name, {o.id: {"role": "recipient" if first else "actor"}})


# -- effects of specific moves -----------------------------------------------------------------------------------------------
def _ask_out(kind: str):
    def effect(w, v, x, act, q, both, others, e):
        from . import dates
        e["date"] = dates.plan(w, v, x, kind)
        if e["date"] and e.get("talk"):
            w.story["date"][e["date"]]["talk"] = v.id
    return effect


def _gift(w, v, x, act, q, both, others, e):
    """A thing given. What it means is up to whoever receives it."""
    pos, neg, r = echo.appraise(w, x, v.id, "presente")
    receive(w, v, x, pos, neg, 0.10)
    standing.benefit(w, v.id, x.id, w.content.actions[act.key].cost, "presente", neg)
    e["sense"], e["pos"], e["neg"] = r["sense"], round(pos, 2), round(neg, 2)


def amount_of(w, v) -> int:
    """A sum v would offer: noticeable for others, small for v."""
    share = 0.02 + 0.05 * w.rng.uniform("quantia", v.id)
    return max(500, min(6000, 100 * round(w.ledger.balance(v.id) * share / 100)))


def _money(w, v, x, act, q, both, others, e):
    """Money changes hands. Affection does not come with it: only the reading of the person who took it."""
    amount = min(amount_of(w, v), w.ledger.balance(v.id) // 3)
    if amount < 100:
        return
    w.ledger.post(w.time, v.id, x.id, amount, "ajuda particular", f"{v.name} deu dinheiro a {x.name}")
    flow = w.story["flow"]
    flow[f"{v.id}>{x.id}"] = flow.get(f"{v.id}>{x.id}", 0.0) + amount
    pos, neg, r = echo.appraise(w, x, v.id, "dinheiro")
    receive(w, v, x, pos, neg, 0.12)
    standing.benefit(w, v.id, x.id, amount, "dinheiro", neg)
    e["amount"], e["sense"], e["pos"], e["neg"] = amount, r["sense"], round(pos, 2), round(neg, 2)
    count(w, "dinheiro_dado", amount)
    if mate(w, v.id) and mate(w, v.id) != x.id:
        fid = secrets.affair(w, v.id, x.id)
        if fid in w.story["fact"]:
            secrets.trace(w, v.id, x.id, fid)


def receive(w, v, x, pos: float, neg: float, size: float) -> None:
    """Relief and weight are separate consequences of the same gesture. Neither touches attraction or desire."""
    relations.change(w, x, v.id, ((V.TRUST, 0.4), (V.RESPECT, 0.2)), size * pos)
    relations.change(w, x, v.id, ((V.TRUST, -0.7), (V.RESPECT, -0.5), (V.RESENTMENT, 0.8)), size * neg)
    emotions.feel(w, x, {"satisfaction": 0.3 * pos - 0.2 * neg, "safety": 0.15 * pos, "stress": 0.25 * neg, "frustration": 0.2 * neg})


def _ask_past(w, v, x, act, q, both, others, e):
    if both:
        shift(w, x.id, v.id, {"disclosure": 0.10})
        shift(w, v.id, x.id, {"attachment": 0.03})


def _declare(w, v, x, act, q, both, others, e):
    if both:
        shift(w, v.id, x.id, {"hope": 0.15, "disclosure": 0.12})
        shift(w, x.id, v.id, {"desire": 0.12, "novelty": 0.05})
        if (t := tie(w, v.id, x.id)) is not None and over(t):
            reopen(w, v, x, f"{v.name} disse a {x.name} o que ainda sentia")


def _define(w, v, x, act, q, both, others, e):
    """Asking what the two are. The honest answer depends on the one who was asked."""
    serious = 0.5 * feel(w, x.id, v.id, T.COMMITMENT) + 0.4 * feel(w, x.id, v.id, T.ATTACHMENT) + 0.2 * x.traits[5] + 0.2 * (1 - x.drives[4]) - 0.25 * bool(mate(w, x.id))
    promise = w.rng.uniform("promessa", x.id) < 1 / (1 + math.exp(-(serious - 0.42) / 0.12))
    e["promise"] = promise
    bonds.surprise(w, v.id, x.id, 0.85 if promise else 0.1)
    t = tie(w, v.id, x.id)
    if promise:
        shift(w, v.id, x.id, {"commitment": 0.10, "attachment": 0.05})
        shift(w, x.id, v.id, {"commitment": 0.08})
        if t is not None:
            t["promised"] = {"by": x.id, "t": w.time, "kept": False}
            count(w, "promessas")
    else:
        bonds.wound(w, v.id, x.id, 0.10)
        if t is not None:
            couples.add_issue(w, t, v.id, "futuro", 0.35)
        emotions.feel(w, v, {"rejection": 0.3, "hope": -0.2})


def _agree(w, v, x, act, q, both, others, e):
    if not both or mate(w, v.id) not in ("", x.id) or mate(w, x.id) not in ("", v.id):
        return
    def settled(z):
        return 0.5 * z.drives[10] + 0.3 * z.drives[12] + 0.3 * z.drives[0] + 0.3 * z.traits[5] - 0.6 * z.drives[4] - 0.3 * z.drives[14]
    total = settled(v) + settled(x)
    kind = "exclusivo" if total > 0.25 else "sem_rotulo" if total > -0.45 else "aberto"
    relations.agree(w, v.id, x.id, kind)
    e["agreement"] = kind
    if kind != "sem_rotulo":
        climb(w, v.id, x.id, T.OPEN, f"{v.name} e {x.name} combinaram como ia ser", T.DATING if kind == "exclusivo" else "")
    for one, two in ((v.id, x.id), (x.id, v.id)):
        shift(w, one, two, {"commitment": 0.22 if kind == "exclusivo" else 0.08, "attachment": 0.08})


def _public(w, v, x, act, q, both, others, e):
    """Being introduced as who one is. For somebody who was hidden before, this weighs double."""
    t = tie(w, v.id, x.id) or climb(w, v.id, x.id, T.DATE, "aproximação")
    if not both:  # said aloud, and it did not sound right
        bonds.wound(w, x.id, v.id, 0.05)
        return
    climb(w, v.id, x.id, T.OPEN, f"{v.name} apresentou {x.name} como quem é", T.DATING if not mate(w, v.id) and not mate(w, x.id) else "")
    t["public"] = True
    old = echo.recall(w, x, "", "publico")
    bonds.surprise(w, x.id, v.id, 1.0)
    bonds.mend(w, x.id, v.id, 0.25)
    relations.change(w, x, v.id, ((V.TRUST, 1.0), (V.AFFECTION, 0.5), (V.RESPECT, 0.6)), 0.14 * (1 + old.neg))
    shift(w, x.id, v.id, {"commitment": 0.12, "attachment": 0.08})
    shift(w, v.id, x.id, {"commitment": 0.10})
    fid = secrets.affair(w, v.id, x.id)
    if fid in w.story["fact"]:
        secrets.publish(w, fid, f"{v.name} apresentou {x.name} diante de todos")
    w.tell("assumido", f"{v.name} apresentou {x.name} como quem é, {w.loc(act.place)}.", [v.id, x.id], act.place, 0.72, "city", ["amor"])


def _kiss(w, v, x, act, q, both, others, e):
    for one, two in ((v, x), (x, v)):
        b = ensure(w, one.id, two.id)
        b[T.DESIRE] *= 0.94
    clocks.soothe(w, v.id) if q[v.id] > 0.3 else None
    if both and act.info.get("noite") and v.home != x.home:
        from . import dates
        dates.after_kiss(w, v, x)


def _night(w, v, x, act, q, both, others, e):
    """Told as a closed door. Consent was given by both before it closed."""
    for one, two in ((v, x), (x, v)):
        b = ensure(w, one.id, two.id)
        b[T.DESIRE] *= 0.45
        if q[one.id] > 0:
            b[T.ATTACHMENT] += w.p.tie_step * (0.6 + 0.6 * one.traits[4]) * (1 - b[T.ATTACHMENT])
        clocks.soothe(w, one.id)
    e["fade"] = True


def _care(w, v, x, act, q, both, others, e):
    if both:
        bonds.mend(w, x.id, v.id, 0.03)
        for one, two in ((v.id, x.id), (x.id, v.id)):
            shift(w, one, two, {"attachment": 0.012, "commitment": 0.01}, scale=1.0 / (1.0 + w.p.habit * w.story["often"].get(T.pair(v.id, x.id), 0.0)))


def _frank(w, v, x, act, q, both, others, e):
    """The overdue conversation. When it goes well, the subject loses weight; when it does not, it gains a scene."""
    t = tie(w, v.id, x.id)
    pool = sorted(t["issues"], key=lambda i: (-i["load"], i["topic"]))
    if not pool:
        return
    i = pool[0]
    e["topic"], e["text"], e["whose"] = i["topic"], i.get("text", couples.TOPICS.get(i["topic"], "")), i["who"]
    heard = max(0.0, (q[v.id] + q[x.id]) / 2)
    i["load"] = min(1.0, max(0.0, i["load"] * (1 - 0.45 * heard) if both else i["load"] + 0.10 * (1 - i["load"])))
    if both and "root" in i:  # what the subject is made of changes less than how much it weighs today
        i["root"] = round(i["root"] * (1 - 0.18 * heard), 3)
    if both:
        for one, two in ((v.id, x.id), (x.id, v.id)):
            bonds.mend(w, one, two, 0.06)
            shift(w, one, two, {"commitment": 0.03, "disclosure": 0.04})


def _question(w, v, x, act, q, both, others, e):
    fid = secrets.suspected(w, v.id, x.id)
    if fid:
        e["fid"], e["answer"] = fid, secrets.question(w, v, x, fid, act.place)


def _truth(w, v, x, act, q, both, others, e):
    """Telling what was hidden, unasked. It hurts the same and scars less."""
    fid = next((f for f, who in clocks.burdens(w, v) if who == x.id), "")
    if not fid:
        return
    e["fid"] = fid
    k = w.story["know"][v.id][fid]
    if x.id not in k["told"]:
        k["told"].append(x.id)
    secrets.learn(w, x.id, fid, 1.0, "confissao", v.id, f"{v.name} contou por conta própria")
    count(w, "confissoes")
    emotions.feel(w, v, {"stress": -0.25, "rejection": 0.05})
    relations.change(w, x, v.id, ((V.RESPECT, 0.5), (V.TRUST, 0.3)), 0.08)


def lower(w, text: str) -> str:
    """A sentence that comes after a colon: small letter, unless it starts with a name."""
    first = text.split(" ")[0]
    return text if first in {v.name for v in w.vits.values()} else text[0].lower() + text[1:]


def _confide(w, v, x, act, q, both, others, e):
    fid = act.info.get("fato")
    if fid:
        e["fid"] = fid
        e["said"] = lower(w, secrets.pass_on(w, v, x, fid, act.place, others, True, "confissao"))
        shift(w, v.id, x.id, {"disclosure": 0.12})
        emotions.feel(w, v, {"stress": -0.18, "loneliness": -0.2})
        relations.change(w, x, v.id, ((V.TRUST, 0.6), (V.AFFECTION, 0.3)), 0.08)


def _story(w, v, x, act, q, both, others, e):
    fid = act.info.get("fato")
    if fid and fid in w.story["know"][v.id]:
        e["fid"] = fid
        e["said"] = lower(w, secrets.pass_on(w, v, x, fid, act.place, others, w.rng.uniform("sem_querer", v.id) > 0.25 * v.traits[6]))


def _space(w, v, x, act, q, both, others, e):
    boundary(w, x.id, v.id, 9.0 + 12.0 * w.rng.uniform("tempo", v.id), f"{v.name} pediu um tempo")
    bonds.surprise(w, x.id, v.id, 0.1)
    shift(w, v.id, x.id, {"desire": -0.15})


def boundary(w, who: str, toward: str, days: float, cause: str) -> None:
    """``who`` may not propose anything romantic to ``toward`` for some days."""
    key = f"{who}>{toward}"
    w.story["wait"][key] = max(w.story["wait"].get(key, 0), w.time + round(days * DAY))
    log(w, "limite", [toward, who], cause, days=round(days, 1))
    pursuit.limit(w, who, toward)
    from . import dates
    dates.call_off(w, toward, who)


def _finish(w, v, x, act, q, both, others, e):
    t = tie(w, v.id, x.id)
    if couples.end(w, t, v.id, f"{v.name} terminou"):
        secrets.close(w, t["fact"])
        boundary(w, x.id, v.id, 14.0, "terminaram")
        for one, two in ((v.id, x.id), (x.id, v.id)):
            shift(w, one, two, {"commitment": -0.7, "hope": -0.5})
        emotions.feel(w, x, {"rejection": 0.5, "loneliness": 0.3, "hope": -0.3})


def _part(w, v, x, act, q, both, others, e):
    couples.separate(w, tie(w, v.id, x.id), v.id, f"{v.name} pediu distância")
    emotions.feel(w, x, {"rejection": 0.35, "loneliness": 0.25, "stress": 0.25})
    emotions.feel(w, v, {"loneliness": 0.15, "stress": 0.05})


def _close_union(w, v, x, act, q, both, others, e):
    if not couples.end(w, tie(w, v.id, x.id), v.id, f"{v.name} disse que tinha acabado"):
        e["preserved"] = True
        return
    emotions.feel(w, x, {"rejection": 0.6, "loneliness": 0.4, "hope": -0.4})


def _again(w, v, x, act, q, both, others, e):
    """Both said yes to trying again. For people who had parted ways it opens a new tie, not the old one."""
    if not both:
        return
    t = tie(w, v.id, x.id)
    cause = f"{v.name} pediu e {x.name} aceitou"
    if t["kind"] == T.PAST or t["climate"] == T.ENDED:
        if mate(w, v.id) or mate(w, x.id) or w.time - t["entered"] > 2 * 365 * DAY:  # too long ago to be taken up where it stopped
            climb(w, v.id, x.id, T.PERSONAL, cause, T.COURTSHIP)
            e["again"] = True
            return
        climb(w, v.id, x.id, T.OPEN, cause, T.DATING)
        relations.agree(w, v.id, x.id, "exclusivo")
        couples.reconcile(w, t, cause)
    else:
        couples.reconcile(w, t, cause)
    for one, two in ((v.id, x.id), (x.id, v.id)):
        secrets.settle(w, one, two)
    e["again"] = True


def _pardon(w, v, x, act, q, both, others, e):
    bonds.mend(w, v.id, x.id, 0.35)
    secrets.settle(w, v.id, x.id)
    r = v.bond(x.id)
    r[V.RESENTMENT] *= 0.6
    emotions.feel(w, v, {"stress": -0.15, "satisfaction": 0.1})
    bonds.surprise(w, x.id, v.id, 0.9)
    t = tie(w, v.id, x.id)
    if t["climate"] in (T.CONFLICT, T.SUSPICIOUS, T.DISTANT):
        climate(w, t, T.THAWING, f"{v.name} disse que tinha passado")


def _outing(w, v, x, act, q, both, others, e):
    if both:
        clocks.soothe(w, v.id)


EFFECT = {"convidar_cafe": _ask_out("cafe"), "convidar_jantar": _ask_out("jantar"), "oferecer_presente": _gift, "dar_dinheiro": _money, "perguntar_passado": _ask_past, "declarar_se": _declare,
          "falar_do_que_somos": _define, "combinar_exclusividade": _agree, "assumir_em_publico": _public, "beijar": _kiss, "noite_juntos": _night, "cuidar_do_outro": _care,
          "conversa_franca": _frank, "interrogar": _question, "contar_a_verdade": _truth, "confidenciar": _confide, "contar_boato": _story, "pedir_espaco": _space, "terminar": _finish,
          "separar_se": _part, "encerrar_uniao": _close_union, "tentar_reconciliacao": _again, "perdoar": _pardon, "sair_juntos": _outing}


# -- alone --------------------------------------------------------------------------------------------------------------------
def _alone_option(w, v, m, a, s, target: str, extra=()):
    return [Option(a, v.home, w.content.travel(v.place or v.home, v.home), target=target, info={"alvo": target}, extra=tuple(extra), story=s)]


def _verify(w, v, m, a):
    if not v.adult or v.place != v.home:
        return ""
    who = clocks.doubted(w, v)
    if not who or w.vits[who].home != v.home or w.vits[who].place == v.place:
        return ""
    d = secrets.doubt(w, v.id, who)
    k = clocks.strength(w, v.id, T.CHECK, who)
    return _alone_option(w, v, m, a, w.content.story.moves[a.id], who, (("context", "Uma dúvida que não deixa dormir", 3.4 * d - 1.0), ("relation", f"Ciúme: {w.vits[who].name}", 1.2 * feel(w, v.id, who, T.JEALOUSY)),
                                                                       ("impulse", T.CLOCK_PT[T.CHECK], w.p.impulse_weight * k)))


def _drawer(w, v, m, a):
    """An object kept from somebody opens a memory again."""
    best = max((x for x in v.memories if x.get("obj") and x["about"]), key=lambda x: (x["imp"], x["id"]), default=None)
    if best is None or v.place != v.home:
        return ""
    who = best["about"][0]
    k = clocks.strength(w, v.id, T.LONGING, who)
    return _alone_option(w, v, m, a, w.content.story.moves[a.id], who, (("relation", f"Apego: {w.vits[who].name}", 0.8 * feel(w, v.id, who, T.ATTACHMENT)), ("impulse", T.CLOCK_PT[T.LONGING], 0.8 * w.p.impulse_weight * k)))


def _letter(w, v, m, a):
    """Paper for people who do not have, or do not trust, a telephone."""
    for t in ties_of(w, v.id):
        o = other(t, v.id)
        x = w.vits[o]
        if o in w.story["away"] or x.home == v.home or v.phone and x.phone or feel(w, v.id, o, T.ATTACHMENT) < 0.3:
            continue
        if w.story["wait"].get(f"{v.id}>{o}", 0) > w.time or m.t - v.last.get(f"carta>{o}", -99 * DAY) < w.p.letter_days * DAY:
            continue
        k = clocks.strength(w, v.id, T.LONGING, o)
        if k or v.last.get(f"recebeu>{o}", 0) > v.last.get(f"carta>{o}", 0):
            return _alone_option(w, v, m, a, w.content.story.moves[a.id], o, (("relation", f"Apego: {x.name}", 1.3 * feel(w, v.id, o, T.ATTACHMENT)), ("impulse", T.CLOCK_PT[T.LONGING], w.p.impulse_weight * k),
                                                                             ("fear", "Alguém pode ler", -0.8 * secrets.voice(w, v.id)["fear"] * hidden(w, v.id, o))))
    return ""


def _self(w, v, m, a):
    """Nobody, for a while. A real alternative, not the absence of one."""
    pool = clocks.prospects(w, v)
    if mate(w, v.id) or not v.adult or len(pool) < 1 or w.story["count"].get(f"so:{v.id}", 0) > w.time:
        return ""
    tired = max((bonds.strain(w, v.id, o) for o in pool), default=0.0)
    hope = max((feel(w, v.id, o, T.HOPE) for o in pool), default=0.0)
    return [Option(a, v.home, w.content.travel(v.place or v.home, v.home), extra=(("context", "Cansaço de esperar pelos outros", 2.4 * tired - 1.6 * hope - 0.9), ("drives", "O que quer construir", 0.8 * v.drives[9])), story=w.content.story.moves[a.id])]


SPECIAL = {"verificar": _verify, "rever_lembranca": _drawer, "carta": _letter, "escolher_a_si": _self}


def finished_alone(w, v, act, a, done: float) -> None:
    """Outcome of the actions somebody does without company."""
    who = act.info.get("alvo", "")
    if done < 0.5 or a.id not in SPECIAL:
        return
    count(w, f"acao_{a.id}")
    if a.id == "verificar":
        clocks.spend(w, v.id, T.CHECK)
        secrets.search(w, v, who)
    elif a.id == "rever_lembranca":
        m = echo.awaken(w, v, who)
        log(w, "lembranca", [v.id, who], "abriu a gaveta", text=m["text"] if m else "", obj=(m or {}).get("obj", ""))
        shift(w, v.id, who, {"attachment": 0.03, "hope": 0.03})
    elif a.id == "carta":
        v.last[f"carta>{who}"] = w.time
        clocks.spend(w, v.id, T.LONGING)
        log(w, "carta", [v.id, who], "saudade", sent=True)
        w.agenda.at(w.time + round((0.8 + 1.2 * w.rng.uniform("correio", v.id)) * DAY), "story_letter", {"v": v.id, "x": who})
    elif a.id == "escolher_a_si":
        w.story["count"][f"so:{v.id}"] = w.time + 25 * DAY
        log(w, "sozinho", [v.id], "decidiu ficar sem ninguém por um tempo")
        for o in clocks.prospects(w, v):
            shift(w, v.id, o, {"desire": -0.35, "hope": -0.3})
        emotions.feel(w, v, {"confidence": 0.2, "satisfaction": 0.15, "stress": -0.15})
        echo.keep(w, v, "Decidi que por enquanto a minha vida cabe em mim.", 0.6, 0.15, 0.7, [], ["orgulho"], "aspiracao")


def deliver(w, data: dict) -> None:
    """A letter arrives. It is read by whoever it was for, unless somebody else sees it first."""
    v, x = w.vits[data["v"]], w.vits[data["x"]]
    if x.id in w.story["away"]:
        return
    x.last[f"recebeu>{v.id}"] = w.time
    m = echo.awaken(w, x, v.id)
    warm = feel(w, x.id, v.id, T.ATTACHMENT)
    bonds.surprise(w, x.id, v.id, 0.72)
    bonds.meet(w, x.id, v.id, 0.35 + 0.4 * warm, 1.0, 0.25)
    e = log(w, "carta", [v.id, x.id], "chegou", sent=False, text=m["text"] if m else "")
    echo.keep(w, x, secrets.phrase(w, "carta", x.id, v.id, {}), 0.35 + 0.45 * warm, 0.15 + 0.3 * feel(w, x.id, v.id, T.SCAR), 0.6, [v.id], ["amor"], "primeiro_amor" if warm > 0.6 else "", "carta", "carta", event=e["id"])
    t = tie(w, v.id, x.id)
    if t is not None and t["fact"] and not secrets.is_public(w, t["fact"]) and w.rng.uniform("guardou", x.id) < 0.4:  # paper stays in the house
        secrets.drop_clue(w, t["fact"], "carta", x.home, 0.34 + 0.40 * w.rng.uniform("rastro.forca", x.id), x.id, w.content.story.templates["rastros"]["carta"].format(nome=x.name, alvo=v.name))
        count(w, "rastros")


# -- messages that wait ---------------------------------------------------------------------------------------------------------
WORD_WAITS = 14 * 60     # minutes after which silence is taken as silence
WORD_STEP = 35


def leave_word(w, v, x, a) -> None:
    """The other person is busy or asleep. A message is not a visit: it stays there until they look."""
    until, key = w.time + WORD_WAITS, f"{v.id}>{x.id}"
    if w.story["wait"].get(key, 0) < until:
        w.story["wait"][key] = until
    count(w, "recados")
    w.agenda.at(w.time + WORD_STEP, "story_word", {"v": v.id, "x": x.id, "a": a.id, "until": until}, P_IMPULSE, w.rng.tiebreak(w.time, x.id))
    w.agenda.at(w.time + 3, "free", {"v": v.id}, 4, w.rng.tiebreak(w.time + 3, v.id))


def word_read(w, data: dict) -> None:
    """Did they look at it by now? Reading is not accepting: the answer is decided as it always is."""
    from ..society import encounters
    v, x, a = w.vits[data["v"]], w.vits[data["x"]], w.content.actions[data["a"]]
    key, s = f"{v.id}>{x.id}", w.content.story.moves[data["a"]]
    if {v.id, x.id} & set(w.story["away"]) or a.adult and not clocks.may(w, v, x):
        return
    if a.adult and w.story["wait"].get(key, 0) > data["until"]:
        return  # a limit was set after the message was sent
    if w.time >= data["until"]:
        declined(w, v, x, a, s, None)
        return
    hour = w.time % DAY / 60
    if hour < 7.5 or hour > 22.5 or not encounters.reachable(w, x) or not encounters.reachable(w, v) or at_work(x, w.time) or w.pending is not None:
        w.agenda.at(w.time + WORD_STEP, "story_word", data, P_IMPULSE, w.rng.tiebreak(w.time, x.id))
        return
    if w.story["wait"].get(key) == data["until"]:
        del w.story["wait"][key]
    if x.place == (v.place or v.home) and not x.home == v.home:
        return  # they met before the answer was typed
    encounters.approach(w, v, Option(a, v.place or v.home, target=x.id, info={}, story=s))
