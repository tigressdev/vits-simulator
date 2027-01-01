"""Everything a player may ask the accompanied person to do about somebody else, and whether it can be tried now.

Three things stay apart. What a person spontaneously wants is the engine's business and is never consulted here. What
the player asks for only has to respect facts: age, kinship, presence, knowledge, limits that were set, things that do
not exist yet. What the other person answers is drawn by the engine when the moment comes, and is not announced.
"""
from __future__ import annotations

from dataclasses import dataclass

from vits import vocab as V
from vits.behavior.options import approachable, guilt_towards, tellable
from vits.simulation import clock
from vits.society import relations, schedule
from vits.story import clocks, moves, pursuit, secrets, terms as T
from vits.story.state import feel, mate, over, tie, years

from ..api import people as P
from ..localisation import words as W
from . import reach as R

GROUPS = ("Introduction", "Friendly", "Social", "Romantic", "Emotional", "Invitations", "Professional", "Financial", "Political", "Conflict", "Family", "Remote communication", "Movement")
STATES = {"now": "Available now", "travel": "Available after travelling", "introduction": "Requires an introduction", "contact": "Requires contact information", "closer": "Requires a closer relationship",
          "unavailable": "Recipient unavailable", "later": "Temporarily unavailable", "boundary": "Blocked by a personal boundary"}
OPEN = ("now", "travel")


@dataclass(frozen=True)
class Move:
    """``act``: engine action that carries it. ``mode``: face, call, or any. ``follow``: what the product does with the end of it."""
    id: str
    group: str
    label: str
    act: str = "conversar"
    mode: str = "any"
    follow: str = ""
    romance: bool = False
    hint: str = ""


MOVES = {m.id: m for m in (
    Move("introduce", "Introduction", "Introduce yourself to {b}", mode="face", hint="Say who you are. What comes of it is up to both."),
    Move("ask_introduction", "Introduction", "Ask somebody to introduce you to {b}", follow="intro", hint="They may agree or not, and {b} is asked too."),
    Move("exchange", "Introduction", "Exchange contact details with {b}", "", "face", "exchange", hint="A number if both have a telephone, otherwise an address."),
    Move("talk", "Friendly", "Start a conversation with {b}"),
    Move("know", "Friendly", "Get to know {b}", follow="know", hint="Ask about everyday life."),
    Move("interests", "Friendly", "Ask {b} about interests", follow="interests"),
    Move("past", "Friendly", "Ask {b} about the past", follow="past", hint="{b} chooses what to tell."),
    Move("ambitions", "Friendly", "Talk about {b}’s ambitions", follow="ambitions"),
    Move("mind", "Friendly", "Compliment {b}’s intelligence", follow="mind"),
    Move("news", "Friendly", "Share news with {b}", "fofocar", "face"),
    Move("present", "Friendly", "Give {b} a small gift", "presentear", "face"),
    Move("coffee", "Social", "Invite {b} for coffee", follow="plan:coffee", hint="Two people at a table. Not a date."),
    Move("dinner", "Social", "Invite {b} to dinner", follow="plan:dinner", hint="A longer evening. Not a date."),
    Move("auction", "Social", "Invite {b} to an auction", follow="plan:auction"),
    Move("appearance", "Romantic", "Compliment {b}’s appearance", "elogiar", "face", romance=True),
    Move("closer", "Romantic", "Express attraction to {b}", "puxar_assunto", "face", romance=True, hint="Show interest and see how it is received."),
    Move("flirt", "Romantic", "Flirt with {b}", "flertar", "face", romance=True),
    Move("message", "Romantic", "Send {b} a personal message", "mensagem", "call", romance=True),
    Move("date", "Romantic", "Ask {b} on a date", "convidar_cafe", "any", romance=True),
    Move("date_dinner", "Romantic", "Ask {b} to a dinner for two", "convidar_jantar", "any", romance=True),
    Move("outing", "Romantic", "Go out with {b} now", "sair_juntos", "face", romance=True),
    Move("romantic_present", "Romantic", "Give {b} a personal present", "oferecer_presente", "face", romance=True),
    Move("kiss", "Romantic", "Try to kiss {b}", "beijar", "face", romance=True),
    Move("night", "Romantic", "Spend the night with {b}", "noite_juntos", "face", romance=True),
    Move("confess", "Romantic", "Tell {b} how you feel", "declarar_se", "face", romance=True),
    Move("define", "Romantic", "Ask {b} what you two are", "falar_do_que_somos", "face", romance=True),
    Move("exclusive", "Romantic", "Ask {b} for exclusivity", "combinar_exclusividade", "face", romance=True),
    Move("public", "Romantic", "Introduce {b} as your partner", "assumir_em_publico", "face", romance=True),
    Move("support", "Emotional", "Offer {b} emotional support", "cuidar_do_outro", "face"),
    Move("confide", "Emotional", "Confide in {b}", "desabafar", "face"),
    Move("secret", "Emotional", "Trust {b} with a secret", "confidenciar", "face"),
    Move("remember", "Emotional", "Remember old times with {b}", "relembrar", "face", romance=True),
    Move("boundaries", "Emotional", "Talk about where you and {b} stand", follow="boundaries", mode="face", hint="Ask openly what {b} wants from this, and what not."),
    Move("apologise", "Emotional", "Apologise to {b}", "pedir_desculpas", "face"),
    Move("forgive", "Emotional", "Forgive {b}", "perdoar", "face"),
    Move("honest", "Emotional", "Have an honest talk with {b}", "conversa_franca", "face"),
    Move("meet", "Invitations", "Arrange to meet {b}", follow="plan:walk", hint="A walk on the promenade, on a day that suits both."),
    Move("invite_home", "Invitations", "Invite {b} home", follow="plan:home"),
    Move("event", "Invitations", "Invite {b} to an event", follow="plan:event"),
    Move("mentor", "Professional", "Offer {b} mentorship", "ensinar", "face"),
    Move("advice", "Professional", "Ask {b} for advice", follow="advice"),
    Move("help", "Professional", "Offer {b} a helping hand", "ajudar", "face"),
    Move("loan", "Financial", "Ask {b} for a loan", "pedir_emprestimo", "face"),
    Move("repay", "Financial", "Ask {b} to repay you", "cobrar", "face"),
    Move("money", "Financial", "Help {b} with money", "dar_dinheiro", "face", romance=True),
    Move("debate", "Political", "Debate the station with {b}", "debater", "face"),
    Move("argue", "Conflict", "Argue with {b}", "discutir", "face"),
    Move("confront", "Conflict", "Confront {b}", "confrontar", "face"),
    Move("question", "Conflict", "Ask {b} what is going on", "interrogar", "face"),
    Move("space", "Conflict", "Ask {b} for space", "pedir_espaco", "face", romance=True, hint="Nobody needs permission for this."),
    Move("break_up", "Conflict", "Break up with {b}", "terminar", "face", hint="Nobody needs permission for this."),
    Move("reconcile", "Conflict", "Try again with {b}", "tentar_reconciliacao", "face"),
    Move("play", "Family", "Play with {b}", "brincar", "face"),
    Move("truth", "Family", "Tell {b} the truth", "contar_a_verdade", "face"),
    Move("family", "Family", "Ask {b} how things are at home", follow="family"),
    Move("call", "Remote communication", "Call {b}", "telefonar", "call"),
    Move("find", "Movement", "Go and find {b}", "", "face", "find"),
    Move("come_over", "Movement", "Ask to come over and see {b}", "conversar", "over", hint="By telephone first. {b} waits if it suits."),
)}
ENDINGS = {"terminar": "Break up with {b}", "separar_se": "Ask {b} for a separation", "encerrar_uniao": "End the marriage with {b}"}
AFTER_CALL = {"talk", "know", "interests", "past", "ambitions", "mind", "advice", "family"}            # what can be said over the telephone as well


def label(mv: Move, b: str) -> str:
    return mv.label.format(b=b)


def names(w, *ids) -> str:
    got = [W.PEOPLE[i] for i in ids]
    return ", ".join(got[:-1]) + " or " + got[-1] if len(got) > 1 else got[0] if got else ""


def ending(w, me, x) -> str:
    """Which of the three ways of leaving fits what these two are."""
    t = tie(w, me.id, x.id)
    k = moves.situation(t)
    return "encerrar_uniao" if "separados" in k else "separar_se" if t and t["kind"] == T.MARRIAGE and not over(t) else "terminar"


# -- hard limits ------------------------------------------------------------------------------------------------
SOFT = ("appearance", "closer")           # can be said before anything is felt; then an ordinary conversation carries it


def carrier(w, me, x, mv: Move) -> str:
    """The engine action behind a request."""
    if mv.id == "break_up":
        return ending(w, me, x)
    return "conversar" if mv.id in SOFT and not clocks.may(w, me, x) else mv.act


def _romance(w, me, x, act: str) -> tuple[str, str] | None:
    """Limits of a romantic request. None when it may be tried. Only reasons that the person asking knows."""
    a, b, S, t = W.PEOPLE[me.id], W.PEOPLE[x.id], w.story, tie(w, me.id, x.id)
    until = S["wait"].get(f"{me.id}>{x.id}", 0)
    if act not in moves.ENDING:
        if not clocks.may(w, me, x):
            return "boundary", f"{a} does not see {b} that way for now. Time spent together may change it, or not."
        if until > w.time:
            return "boundary", f"{b} turned something down or asked for space. {a} respects that until {R.when(until)}."
        if pursuit.resting(w, me.id, x.id):
            return "later", f"{a} has decided to let this rest for a while."
    s, kinds = S and w.content.story.moves[act], moves.situation(t)
    rung = max(t["rung"] if t else 0, T.PERSONAL)          # anybody may show a first interest; what comes later needs what comes before
    if act == "pedir_espaco":
        return None
    if not kinds & set(s["with"]):
        return "closer", f"This belongs to another moment of a relationship. {a} and {b} are not there."
    if rung < s.get("step", 0):
        return "closer", f"Too soon: this comes after “{W.RUNGS[s['step']].lower()}”. For now: {W.RUNGS[max(t['rung'] if t else 0, 0)].lower()}."
    return None


def _special(w, me, x, act: str) -> tuple[str, str] | None:
    """Facts without which an action means nothing."""
    a, b, r, t = W.PEOPLE[me.id], W.PEOPLE[x.id], me.rel_to(x.id), tie(w, me.id, x.id)
    hour, purse = w.time % clock.DAY / 60, w.ledger.balance(me.id)
    cost = w.content.actions[act].cost
    if cost > purse:
        return "later", f"{a} cannot pay for this right now."
    if act == "ensinar" and not (me.age >= x.age + 8 and x.age < 35):
        return "boundary", f"Mentoring is for somebody older, towards somebody younger than thirty-five. It does not fit {a} and {b}."
    if act == "desabafar" and (r[V.TRUST] < .35 or x.age < 12):
        return "closer", f"{a} does not trust {b} enough for that yet."
    if act == "brincar" and me.age >= 15 and x.age >= 15:
        return "boundary", "Playing is for when there is a child."
    if act == "debater":
        if min(me.age, x.age) < 16:
            return "boundary", "Politics waits until sixteen."
        if w.politics["state"] != "campanha":
            return "later", "The campaign for the station is not on."
    if act == "fofocar" and not (w.on["gossip"] and tellable(w, me, x)):
        return "later", f"{a} has no news that {b} should hear."
    if act == "discutir" and r[V.RESENTMENT] < .05:
        return "later", f"There is nothing between {a} and {b} to argue about."
    if act == "confrontar" and (r[V.RESENTMENT] < .12 or x.age < 12):
        return "later", f"{a} holds no grievance against {b} that would need this."
    if act == "pedir_desculpas" and x.id not in guilt_towards(w, me):
        return "later", f"{a} has nothing to apologise to {b} for."
    if act in ("pedir_emprestimo", "cobrar") and not (me.adult and x.adult):
        return "boundary", "Money matters are between adults."
    if act == "cobrar" and not any(d["creditor"] == me.id and d["debtor"] == x.id for d in w.debts):
        return "later", f"{b} owes {a} nothing."
    if act == "dar_dinheiro" and purse < 1500:
        return "later", f"{a} has nothing to spare."
    if act in ("conversa_franca", "perdoar", "cuidar_do_outro") and t is None:
        return None if act == "cuidar_do_outro" else ("closer", f"This is for people who share a history. {a} and {b} do not, yet.")
    if act == "conversa_franca" and not t["issues"]:
        return "later", "There is no subject waiting between them."
    if act == "perdoar" and feel(w, me.id, x.id, T.SCAR) < .05 and r[V.RESENTMENT] < .1:
        return "later", f"{a} has nothing to forgive {b} for."
    if act == "relembrar" and (t is None or years(w, t) <= .5):
        return "closer", "They have no old times to remember yet."
    if act == "interrogar" and not secrets.suspected(w, me.id, x.id):
        return "later", f"{a} suspects nothing that would need asking."
    if act == "contar_a_verdade" and not any(who == x.id for _, who in clocks.burdens(w, me)):
        return "later", f"{a} is not hiding anything that {b} should hear."
    if act == "confidenciar" and (r[V.TRUST] < .3 or not me.adult or not x.adult):
        return "closer", f"{a} does not trust {b} enough for that yet."
    if act == "confidenciar" and not moves.own_secret(w, me, x.id):
        return "later", f"{a} has no secret of that kind to tell {b}."
    if act in ("terminar", "separar_se", "encerrar_uniao"):
        if t is None or not moves.situation(t) & set(w.content.story.moves[act]["with"]) or act == "terminar" and t["rung"] < T.DATE:
            return "closer", f"{a} and {b} are not a couple."
    if act == "tentar_reconciliacao":
        if t is None or not moves.situation(t) & {"separados", "passado", "crise"}:
            return "later", "There is nothing to mend between them, or nothing that was broken."
        until = w.story["wait"].get(f"{me.id}>{x.id}", 0)
        if until > w.time:
            return "boundary", f"{b} asked for distance. {a} respects that until {R.when(until)}."
        if over(t) and t["thaw"] < .35:
            return "later", "Too soon. They would need to be at ease with each other again first."
    if act == "combinar_exclusividade" and (mate(w, me.id) not in ("", x.id) or relations.agreement(w, me.id, x.id) is not None):
        return "boundary", f"{a} already has an understanding with somebody."
    if act == "assumir_em_publico" and (t is None or t["public"] or mate(w, me.id)):
        return "later", "There is nothing to announce."
    if act == "noite_juntos" and not (me.home == x.home and x.id == mate(w, me.id) and (hour >= 20.5 or hour < .5)):
        return "later", "For couples who live together, late in the evening."
    if act == "sair_juntos" and not 8 <= hour <= 21:
        return "later", "Not at this hour."
    if act in ("convidar_cafe", "convidar_jantar") and moves._date_open(w, me.id, x.id):
        return "later", "They already have a date arranged."
    return None


def _company(w, me, x, act: str) -> tuple[str, str] | None:
    """Things one does not do in front of others. Only checked when the two are in the same place."""
    here = moves.present(w, me.place, (me.id, x.id))
    if act in ("beijar", "interrogar", "contar_a_verdade", "tentar_reconciliacao", "confidenciar") and here:
        return "later", f"Not in front of {names(w, *[o.id for o in here][:2])}. They would need to be alone."
    if act == "assumir_em_publico" and not here:
        return "later", "Nobody is here to hear it."
    if act in ("flertar", "declarar_se") and not moves._discreet(w, me, x, True):
        return "later", "Somebody who would be hurt by it is in the room."
    return None


def warning(w, me, x, mv: Move) -> str:
    """Something this person knows and the player should, before asking for it."""
    a = W.PEOPLE[me.id]
    if mv.romance and w.content.actions[mv.act].adult and mv.act not in moves.ENDING:
        m = relations.breaches(w, me, x.id)
        if m:
            return f"{a} made a promise to {W.PEOPLE[m]}. This would go against it."
    return ""


# -- state ----------------------------------------------------------------------------------------------------------
def leaving_work(w, me, minutes: int) -> str:
    s = schedule.shift_on(me, w.time)
    return f"{W.PEOPLE[me.id]} is at work until {clock.hhmm(s[1])} and would leave early, without that part of the pay." if s and s[0] <= w.time < s[1] - 20 and me.job else ""


def committed(w, me, minutes: int) -> str:
    """An appointment that this would make them miss."""
    for a in me.appointments:
        if not a["declined"] and w.time < a["start"] and w.time + minutes > a["start"] + 10 and a["start"] - w.time < clock.DAY:
            return f"{W.PEOPLE[me.id]} is expected elsewhere on {R.when(a['start'])} and would not be back in time."
    return ""


def minutes_of(w, mv: Move) -> int:
    return {"exchange": 3, "find": 0}.get(mv.follow) or (w.content.actions[mv.act].minutes if mv.act else 0)


def status(w, meta, me, x, mv: Move) -> dict | None:
    """Whether it can be tried, why not, and how. None for what does not belong between these two people."""
    a, b = W.PEOPLE[me.id], W.PEOPLE[x.id]
    act = carrier(w, me, x, mv)
    out = {"id": mv.id, "group": mv.group, "label": label(mv, b) if mv.id != "break_up" else ENDINGS[act].format(b=b), "hint": mv.hint.format(b=b), "minutes": minutes_of(w, mv), "travel": 0, "at": 0, "how": "", "where": "", "choices": [], "warning": warning(w, me, x, mv)}

    def say(code: str, reason: str = "", **more) -> dict:
        return out | {"state": code, "stateName": STATES[code], "reason": reason, "can": "now" if code in OPEN and not more.get("at") else "queue" if code in OPEN or more.get("queue") else ""} | {k: v for k, v in more.items() if k != "queue"}
    if (mv.romance or mv.id in ("break_up", "reconcile")) and not relations.can_romance(w, me, x):
        return None                                                        # minors and relatives: these words are not even on the page
    if mv.group == "Family" and mv.id == "family" and not R.related(w, me, x) or mv.id == "play" and me.age >= 15 and x.age >= 15 or mv.id == "boundaries" and not relations.can_romance(w, me, x):
        return None
    if x.id in w.story["away"] or me.id in w.story["away"]:
        return say("unavailable", f"{b} is out of town.")
    known = R.acquainted(w, me, x)
    if mv.id == "introduce":
        if known:
            return None
    elif mv.id == "ask_introduction":
        if known and R.has_number(w, meta, me, x):
            return None
        people = R.mutual(w, me, x)
        if not people:
            return say("introduction", f"{a} knows nobody who could do this.")
        if any(e["target"] == x.id and e["me"] == me.id for e in R.state(meta)["errands"]):
            return say("later", "Somebody is already asking. The answer takes a little while.")
        out["choices"] = [{"via": p, "label": W.PEOPLE[p], "note": P.kin(w, x.id, p) and f"{b}’s {P.kin(w, x.id, p)}" or P.kin(w, me.id, p) and f"{a}’s {P.kin(w, me.id, p)}" or "Knows both"} for p in people]
        ways = [R.route(w, meta, me, w.vits[p], True) for p in people]
        best = min(ways, key=lambda r: (r["how"] == "none", r["at"], r["travel"]))
        return say("travel" if best["travel"] else "now", f"{a} would ask {names(w, *people)}.", at=0) if best["how"] != "none" else say("unavailable", f"{names(w, *people)} could help, but cannot be reached now.")
    elif mv.id not in ("find",) and not known:
        return say("introduction", f"{a} and {b} have never met.")
    if mv.id == "exchange":
        if R._given(meta, me, x, "phone") or R._given(meta, me, x, "address") or R.related(w, me, x) or (R.has_number(w, meta, me, x) if me.phone and x.phone else R.has_address(w, meta, me, x)):
            return None
    if mv.id in SOFT and act == "conversar" and (until := w.story["wait"].get(f"{me.id}>{x.id}", 0)) > w.time:
        return say("boundary", f"{b} asked for distance. {a} respects that until {R.when(until)}.")
    if act and w.content.actions[act].adult and mv.romance and (no := _romance(w, me, x, act)):
        return say(*no)
    if act and (no := _special(w, me, x, act)):
        return say(*no)
    asked = R.state(meta)["asked"].get(f"{me.id}>{x.id}:{mv.id}", 0)
    if asked > w.time:
        return say("later", f"{b} was asked recently. Again from {R.when(asked)}.")
    if act and act not in ("conversar", "telefonar", "brincar"):
        last, rest = me.last.get(f"{act}>{x.id}"), w.content.actions[act].cooldown
        if last is not None and w.time - last < max(rest, 45) and act not in moves.ENDING:
            return say("later", f"This was tried recently. Again from {R.when(last + max(rest, 45))}.")
    if mv.follow == "plan:event":
        got = R.events(w, me)
        out["choices"] = [{"via": g["id"], "label": R.title(w, g), "note": f"{R.when(g['start'])} · {P.place(g['place'])}"} for g in got if x.id not in g["invited"] and (x.adult or g["kind"] != "convivio")]
        if not out["choices"]:
            return say("later", "Nothing is announced for the next days that they could go to together." if not got else f"{b} has already been invited to everything that is announced.")
    if mv.follow == "plan:auction" and (no := _auction(w, me, x)):
        return say(*no)
    if mv.follow == "plan:home" and x.home == me.home:
        return None
    if mv.follow.startswith("plan:") and any(i["what"] == "meeting" and i["target"] == x.id for i in R.state(meta)["queue"]) and mv.follow not in ("plan:event", "plan:auction"):
        return say("later", "They already have something arranged.")
    if mv.mode == "call" or mv.mode == "over":
        if me.place and me.place == x.place:
            return None
        if not R.has_number(w, meta, me, x):
            return say("contact", _no_number(w, me, x))
        if not R.within(w.time, R.CALLS):
            return say("later", "Too late, or too early, to ring.")
        return say("now", f"{b} answers if it is a good moment.", how="call") if mv.mode == "call" else say("travel", f"{a} rings first, then goes.", how="over", travel=R.travel(w, me, x.home), where=P.place(x.home))
    return _meet(w, meta, me, x, mv, act, say, out)


def _no_number(w, me, x) -> str:
    a, b = W.PEOPLE[me.id], W.PEOPLE[x.id]
    return f"{a} has no telephone." if not me.phone else f"{b} has no telephone." if not x.phone and R.acquainted(w, me, x) else f"{a} does not have a number for {b}."


def _meet(w, meta, me, x, mv: Move, act: str, say, out: dict) -> dict:
    """The part that depends on where the two people are, as far as the one who starts can know."""
    a, b = W.PEOPLE[me.id], W.PEOPLE[x.id]
    r = R.route(w, meta, me, x, mv.mode == "any")
    if r["how"] == "here":
        if mv.id == "find":
            return None
        if x.asleep:
            return say("unavailable", f"{b} is asleep.", how="here")
        if act and (no := _company(w, me, x, act)):
            return say(*no, how="here")
        if not approachable(w, x):
            return say("unavailable", f"{b} is in the middle of something. {a} can wait for a good moment.", how="here", queue=True)
        late = committed(w, me, out["minutes"])
        return say("later", late) if late else say("now", "", how="here")
    if r["how"] == "none":
        return say("contact", f"{b} is currently elsewhere, and {a} has no way of knowing where." if R.acquainted(w, me, x) else f"{a} has no idea where to find {b}.")
    if r["how"] == "call":
        if r["at"]:
            return say("later", f"Too late, or too early, to ring. Queue it for {R.when(r['at'])}.", how="call", at=r["at"], queue=True)
        return say("now", "By telephone.", how="call")
    place = P.place(r["place"])
    at = W.PLACES.get(r["place"], ("", "across town"))[1]
    if r["at"]:
        why = f"{b} works {at}: {R.hours_of(x)}. {a} could go on {R.when(r['at'])}." if r["how"] == "work" else f"Too late for a visit. {a} could go on {R.when(r['at'])}."
        return say("travel", why, how=r["how"], at=r["at"], travel=r["travel"], where=place)
    late = committed(w, me, r["travel"] + out["minutes"])
    if late:
        return say("later", late)
    why = {"work": f"{b} works there at this hour.", "over": f"{a} rings first, then goes.", "home": f"{a} knocks. {b} may be out."}[r["how"]]
    return say("travel", why, how=r["how"], travel=r["travel"], where=place, warning=out["warning"] or leaving_work(w, me, r["travel"]))


AUCTION = "valenca.leilao"


def auction(w) -> dict | None:
    return next((g for g in w.gatherings.values() if g["kind"] == "convivio" and g["ref"] == AUCTION and g["state"] == "marcado"), None)


def _auction(w, me, x) -> tuple[str, str] | None:
    g, hosts = auction(w), w.content.story.chances[AUCTION]["hosts"]
    if not (me.adult and x.adult):
        return "boundary", "The auctions are for adults."
    if g and x.id in g["invited"]:
        return "later", f"{W.PEOPLE[x.id]} has an invitation already."
    if me.id in hosts or g and me.id in g["invited"]:
        return None
    return "later", "No auction is announced. The de Valence family sends the invitations."


# -- one page -------------------------------------------------------------------------------------------------------------
def paths(w, meta, me, x, rows: list[dict]) -> list[dict]:
    """What could be done about somebody who is out of reach, best first. Each one is an action of the same page."""
    by = {r["id"]: r for r in rows}
    out = []
    for k in ("introduce", "find", "ask_introduction", "call", "come_over"):
        r = by.get(k)
        if r and r["can"] and not (k == "find" and out):
            out.append({"what": k, "label": r["label"], "note": r["reason"] or r["stateName"], "via": "", "choices": r["choices"], "can": r["can"], "at": r["at"]})
    for g in R.events(w, me)[:2]:
        if me.place != x.place and not any(i["gid"] == g["id"] for i in R.state(meta)["queue"]):
            out.append({"what": "attend", "label": f"Attend {P.article(R.title(w, g))}" if R.title(w, g).startswith("The ") else f"Attend “{R.title(w, g)}”", "note": f"{R.when(g['start'])} · {P.place(g['place'])}. Nobody can promise that {W.PEOPLE[x.id]} will be there.", "via": g["id"], "choices": [], "can": "queue", "at": g["start"]})
    return out[:5]


def page(w, meta, me, x) -> dict:
    """Every interaction with one person, grouped, with its state. Read-only."""
    rows = [r for mv in MOVES.values() if (r := status(w, meta, me, x, mv))]
    ways = paths(w, meta, me, x, rows)
    hint = " ".join(f"{p['label']}." for p in ways[:3])
    for r in rows:
        r["instead"] = hint if r["state"] in ("introduction", "contact") or r["state"] == "unavailable" and r["how"] != "here" else ""
        r["whenName"] = R.when(r["at"]) if r["at"] else ""
    here = bool(me.place) and me.place == x.place
    return {"groups": [{"name": g, "moves": got, "open": sum(r["can"] != "" for r in got)} for g in GROUPS if (got := [r for r in rows if r["group"] == g])], "paths": ways, "here": here, "met": R.acquainted(w, me, x),
            "contact": "phone" if R.has_number(w, meta, me, x) else "address" if R.has_address(w, meta, me, x) else "", "work": f"{W.PLACES[x.job['place']][1]}, {R.hours_of(x)}" if R.workplace(w, me, x) else "",
            "learned": [{"text": t} for t in R.state(meta)["learned"].get(f"{me.id}>{x.id}", [])]}


__all__ = ["MOVES", "STATES", "GROUPS", "page", "status", "label"]
