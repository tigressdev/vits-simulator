"""The only doors between the engine and the story layer.

Every call from the engine is guarded by ``w.story is not None``; without a story the engine
runs exactly the code of version 0.2.
"""
from __future__ import annotations

from .. import vocab as V
from ..society import relations
from . import bonds, carry, chances, chemistry, clocks, couples, dates, moves, openness, plastic, pursuit, scenes, secrets, standing, tacit, terms as T, views, visitors
from .state import PEAK, begin, feel, open_story, tie

REACH = 3   # generations of biological ancestry that close the door to romance


# -- who may be together ------------------------------------------------------------------------------------
def _roots(w, a: str) -> set[str]:
    """Biological ancestors, known or not, up to three generations."""
    bio, out, layer = w.content.story.biology, {a}, [a]
    for _ in range(REACH):
        layer = [p for x in layer for p in (*bio.get(x, ()), *(w.vits[x].parents if x in w.vits else ()))]
        out.update(layer)
    return out


def blood(w, a: str, b: str) -> bool:
    """A rule of the author, outside the characters' knowledge: relatives never become a romance."""
    key = ("sangue", a, b) if a < b else ("sangue", b, a)
    got = w.kin.get(key)
    if got is None:
        got = w.kin[key] = bool(_roots(w, a) & _roots(w, b))
    return got


def allowed_gap(w, a, b) -> bool:
    """An age gap beyond the usual limit exists only between adults over 21 named by the author."""
    return min(a.age, b.age) >= 21 and T.pair(a.id, b.id) in w.content.story.pairs


def drawn(w, v, x) -> bool:
    """Can v feel attracted to somebody like x? Used for attraction only, never to judge anybody."""
    return x.card["gender"] in w.content.story.drawn.get(v.id, {}).get("to", ()) or openness.on(w) and openness.includes(w, v.id, x.card["gender"])


def root(w, a: str, b: str) -> float:
    """Attachment, as the part of a bond that a single quarrel does not reach."""
    return feel(w, a, b, T.ATTACHMENT) * w.p.attachment_weight if w.p.attachment_weight <= 1 else min(1.0, feel(w, a, b, T.ATTACHMENT) * w.p.attachment_weight)


def pause(w, a: str, b: str, act: str) -> float:
    """People who share a tie do not have the same argument every day."""
    return 2.6 if act in ("discutir", "confrontar") and tie(w, a, b) is not None else 1.0


def fresh(w, a: str, b: str) -> float:
    """The tenth kind gesture of the week says less than the first one."""
    return 1.0 / (1.0 + w.p.habit * w.story["often"].get(T.pair(a, b), 0.0))


# -- decisions --------------------------------------------------------------------------------------------------
def options(w, v, m, blocked: list) -> list:
    return moves.options(w, v, m, blocked)


def commitment(w, v, o) -> float:
    """Replaces the fixed penalty of version 0.2: what the line means depends on whom it hurts and how much."""
    return moves.fidelity(w, v, o.target, (o.story or {}).get("breach", 0.7))


def answer(w, x, v, a, terms: list) -> list:
    """Adds what the story layer knows about the person answering."""
    s = moves.spec(w, a)
    if s is None:
        return terms + standing.answer(w, x, v, a)
    drop = ("compromisso com outra pessoa", "lembranças")
    return [t for t in terms if t[0] not in drop] + moves.answer(w, x, v, a, s) + standing.answer(w, x, v, a)


def declined(w, v, x, a, unanswered: bool) -> bool:
    s = moves.spec(w, a)
    if s is None:
        return False
    moves.declined(w, v, x, a, s, None if unanswered else w.reply)
    return True


def after(w, act, a, v, x, q: dict, done: float, seen: list) -> dict | None:
    return moves.after(w, act, a, moves.spec(w, a), v, x, q, done, seen)


def scope(w, a, v, x) -> str:
    """Who can read about it in the chronicle."""
    if moves.hidden(w, v.id, x.id) or a.group in ("conflito", "cuidado") or a.id in moves.PRIVATE | {"contar_boato", "confidenciar", "mensagem", "dar_dinheiro", "falar_do_que_somos", "declarar_se"}:
        return "private"
    return "city"


def seen_together(w, v, x, seen: list, act) -> None:
    """Version 0.2 actions that could break an agreement (none is left in story mode)."""
    secrets.record(w, v.id, x.id, [o for o in seen if o.id != x.id], 0.4, act.id, act.place)


# -- time ----------------------------------------------------------------------------------------------------------
def daily(w) -> None:
    bonds.daily(w)
    plastic.daily(w)
    standing.daily(w)
    couples.daily(w)
    pursuit.daily(w)
    tacit.daily(w)
    views.daily(w)
    carry.daily(w)
    chances.daily(w)
    secrets.notice(w)
    for key in [k for k, x in w.story["urge"].items() if w.time - x[0] >= clocks.LASTS]:
        del w.story["urge"][key]
    for key in [k for k, t in w.story["wait"].items() if t <= w.time]:
        del w.story["wait"][key]
    if w.story["days"] is not None:
        from .measures import track
        track(w)


def context(w) -> None:
    clocks.refresh(w)
    chemistry.crossings(w)


HANDLERS = {"story_urge": clocks.ring, "story_letter": moves.deliver, "story_word": moves.word_read, "story_visitor": visitors.arrive, "story_departure": visitors.depart}


# -- integrity --------------------------------------------------------------------------------------------------------
def problems(w) -> list[str]:
    """What must be true at any instant of a world with a story."""
    S, out = w.story, []
    mates: dict[str, list[str]] = {}
    for key, x in S["bond"].items():
        a, b = key.split(">")
        if a not in w.vits or b not in w.vits or a == b:
            out.append(f"{key}: vínculo inexistente")
            continue
        if len(x) != 9 or any(not 0 <= z <= 1 for z in x):
            out.append(f"{key}: dimensão fora de 0..1")
        if x[T.SCAR] > x[PEAK] + 1e-9:
            out.append(f"{key}: cicatriz maior que o pior momento")
        if min(w.vits[a].age, w.vits[b].age) < 18 and any(x[i] > 0.0 for i in (T.DESIRE, T.JEALOUSY, T.COMMITMENT)):
            out.append(f"{key}: dimensão amorosa envolvendo menor")
    for key, t in S["tie"].items():
        a, b = t["a"], t["b"]
        if T.pair(a, b) != key:
            out.append(f"{key}: chave de laço errada")
        if min(w.vits[a].age, w.vits[b].age) < 18:
            out.append(f"{key}: laço amoroso envolvendo menor")
        if blood(w, a, b):
            out.append(f"{key}: laço amoroso entre parentes biológicos")
        if t["climate"] not in T.CLIMATES or t["kind"] not in T.TIE_PT:
            out.append(f"{key}: estado de laço desconhecido")
        if any(not h[4] for h in t["history"]):
            out.append(f"{key}: mudança de laço sem causa registrada")
        if t["kind"] in (T.MARRIAGE, T.DATING) and t["climate"] != T.ENDED:
            for x in (a, b):
                mates.setdefault(x, []).append(key)
        for i in t["issues"]:
            if not 0 <= i["load"] <= 1:
                out.append(f"{key}: assunto fora de 0..1")
    out += [f"{x}: dois compromissos públicos ao mesmo tempo" for x, k in mates.items() if len(k) > 1]
    for vid, mind in S["know"].items():
        for fid, k in mind.items():
            f = secrets.fact(w, fid)
            if not 0 <= k["p"] <= 1 or not k["how"]:
                out.append(f"{vid} sobre {fid}: certeza sem origem")
            if w.vits[vid].age < secrets.INNOCENT and f.get("adult", secrets.kind(f) in secrets.GUILTY):
                out.append(f"{vid}: criança com informação sobre relação de adultos ({fid})")
            if k["how"] in secrets.HEARSAY and k["p"] > w.p.rumour_ceiling + 1e-9:
                out.append(f"{vid} sobre {fid}: boato virou certeza")
    for key in S["tie"]:
        a, b = (w.vits[x] for x in key.split("|"))
        if S["tie"][key]["rung"] >= T.KISS and not (drawn(w, a, b) and drawn(w, b, a)):
            out.append(f"{key}: intimidade fora da orientação de alguém")
    out += plastic.problems(w) + standing.problems(w) + chemistry.problems(w) + pursuit.problems(w) + openness.problems(w) + tacit.problems(w) + views.problems(w) + carry.problems(w)
    if any(x < 0 for x in S["flow"].values()):
        out.append("fluxo de dinheiro negativo")
    for vid in S["away"]:
        if w.vits[vid].place:
            out.append(f"{vid}: ausente e presente ao mesmo tempo")
    return out


__all__ = ["open_story", "begin", "options", "commitment", "answer", "declined", "after", "scope", "daily", "context", "HANDLERS", "problems", "blood", "allowed_gap", "drawn", "fresh", "root", "pause", "relations", "feel", "tie", "scenes",
           "dates", "V"]
