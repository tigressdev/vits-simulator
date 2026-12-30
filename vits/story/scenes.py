"""Conditions and effects that scenes of the story layer add to the vocabulary of narrative/rules.py.

They use the same functions as everyday life. A scene can place somebody in front of a choice;
it cannot make anybody love, forgive or believe.
"""
from __future__ import annotations

from ..content import cents
from ..narrative import rules
from ..simulation.clock import DAY, at, day_of
from . import bonds, couples, echo, phases, secrets, standing, terms as T
from .state import climate, climb, feel, log, mate, shift, tie


# -- conditions -----------------------------------------------------------------------------------------------
def _branch(w, x):
    return w.story is not None and x in w.content.story.branches


def _belief(w, x):
    p = secrets.certainty(w, x["vit"], x["story_fact"])
    return x.get("min", 0.0) <= p <= x.get("max", 1.0)


def _tie(w, x):
    t = tie(w, x["a"], x["b"])
    if t is None:
        return x.get("max_rung", -1) >= 0
    return ("climates" not in x or t["climate"] in x["climates"]) and x.get("min_rung", 0) <= t["rung"] <= x.get("max_rung", 9) and ("kinds" not in x or t["kind"] in x["kinds"])


def _feels(w, x):
    return x.get("min", 0.0) <= feel(w, x["from"], x["to"], T.BOND_IX[x["dim"]]) <= x.get("max", 1.0)


rules.PREDICATES.update({
    "branch": _branch,
    "branch_not": lambda w, x: not _branch(w, x),
    "belief": _belief,
    "tie": _tie,
    "feels": _feels,
    "single": lambda w, x: not mate(w, x),
    "phase": lambda w, x: phases.name(w, x["who"]) in x["in"],
    "in_town": lambda w, x: w.story is not None and x not in w.story["away"],
    "story_public": lambda w, x: secrets.is_public(w, x),
})


# -- effects ---------------------------------------------------------------------------------------------------
def _both(s, x, *keys) -> bool:
    return all(s.reaches(x[k]) for k in keys)


def _set_tie(w, s, x):
    if not _both(s, x, "a", "b"):
        return
    cause = x["cause"]
    t = tie(w, x["a"], x["b"])
    if "rung" in x or "kind" in x or t is None:
        t = climb(w, x["a"], x["b"], x.get("rung", 0), cause, x.get("kind", ""))
    if "climate" in x:
        climate(w, t, x["climate"], cause)
    if "issue" in x:
        i = x["issue"]
        couples.add_issue(w, t, i["who"], i["topic"], i["load"])
        for z in t["issues"]:
            if z["who"] == i["who"] and z["topic"] == i["topic"] and "text" in i:
                z["text"] = i["text"]
    if "relief" in x:
        for i in t["issues"]:
            i["load"] *= 1 - x["relief"]


def _shift(w, s, x):
    if _both(s, x, "from", "to"):
        shift(w, x["from"], x["to"], {k: z for k, z in x.items() if k in T.BOND_IX})


def _wound(w, s, x):
    if _both(s, x, "who", "by"):
        bonds.wound(w, x["who"], x["by"], x["depth"])


def _mend(w, s, x):
    if _both(s, x, "who", "by"):
        bonds.mend(w, x["who"], x["by"], x["amount"])


def _sign(w, s, x):
    if _both(s, x, "who", "about"):
        bonds.surprise(w, x["who"], x["about"], x["signal"])


def _believe(w, s, x):
    for who in s.expand(x["vit"]):
        secrets.learn(w, who, x["story_fact"], x["push"], x["how"], x.get("from", ""), x["cause"])


def _keep(w, s, x):
    for who in s.expand(x["who"]):
        echo.keep(w, w.vits[who], x["text"], x["pos"], x["neg"], x["importance"], x.get("about", ()), x.get("tags", ()), x.get("cat", ""), x.get("object", ""), "cena", s.present,
                  1.0, "vivida" if who in s.present else "soube")


def _clue(w, s, x):
    secrets.drop_clue(w, x["story_fact"], x["what"], x["place"], x["strength"], x.get("holder", ""), x["text"], x.get("days", secrets.CLUE_DAYS), x.get("only", ()))


def _date(w, s, x):
    from . import dates
    if _both(s, x, "from", "to"):
        start = at(day_of(w.time) + x["after_days"], x["hour"])
        dates.book(w, w.vits[x["from"]], w.vits[x["to"]], x.get("kind", "passeio"), x["place"], start, start + x.get("minutes", 75), x.get("label", ""))


def _boundary(w, s, x):
    """In a scene, ``who`` sets the limit and ``toward`` is the one who has to keep it."""
    from .moves import boundary
    if _both(s, x, "who", "toward"):
        boundary(w, x["toward"], x["who"], x["days"], x["cause"])


def _publish(w, s, x):
    secrets.publish(w, x["story_fact"], x["cause"])


def _money(w, s, x):
    if not _both(s, x, "from", "to"):
        return
    amount = min(cents(x["amount"]), w.ledger.balance(x["from"]))
    if amount > 0:
        w.ledger.post(w.time, x["from"], x["to"], amount, "ajuda particular", x["memo"])
        flow = w.story["flow"]
        flow[f"{x['from']}>{x['to']}"] = flow.get(f"{x['from']}>{x['to']}", 0.0) + amount


def _support(w, s, x):
    """Money or a door that somebody opens, with what it costs, what is expected back and whether no was possible."""
    who, giver, amount = x["to"], x["from"], cents(x.get("amount", 0))
    if not s.reaches(who) or giver in w.vits and not s.reaches(giver):
        return
    if amount and not giver.startswith("ext."):
        amount = min(amount, w.ledger.balance(giver))
    if amount > 0:
        w.ledger.post(w.time, giver, who, amount, "apoio aos estudos", x["memo"])
        flow = w.story["flow"]
        flow[f"{giver}>{who}"] = flow.get(f"{giver}>{who}", 0.0) + amount
    standing.benefit(w, giver, who, amount or cents(x.get("worth", 0)), "apoio", x.get("strings", 0.0))
    log(w, "apoio", [giver, who], x["memo"], amount=amount, source=x["source"], strings=x.get("strings", 0.0), conditions=x.get("conditions", ""), expects=x.get("expects", ""), others=list(x.get("others", ())))


def _mark(w, s, x):
    log(w, "marca", [v for v in x.get("who", ())], x["text"], mark=x["id"])


rules.EFFECTS.update({"tie": _set_tie, "feels": _shift, "wound": _wound, "mend": _mend, "sign": _sign, "believe": _believe, "keep": _keep, "clue": _clue, "date": _date,
                      "boundary": _boundary, "publish": _publish, "gift": _money, "support": _support, "mark": _mark})


# -- checks run when a scenario is composed --------------------------------------------------------------------------
def inspect(c) -> list[str]:
    """References that only make sense in the story layer."""
    s, bad = c.story, []

    def person(where, vid):
        if vid not in c.vits:
            bad.append(f"{where}: pessoa desconhecida '{vid}'")

    def fact(where, fid):
        if fid not in s.facts:
            bad.append(f"{where}: fato de história desconhecido '{fid}'")

    def condition(where, conds):
        for cond in conds:
            for k, x in cond.items():
                if k == "any":
                    condition(where, x)
                elif k == "belief":
                    person(where, x["vit"])
                    fact(where, x["story_fact"])
                elif k in ("branch", "branch_not") and x not in s.catalogue:
                    bad.append(f"{where}: ramo desconhecido '{x}'")
                elif k == "tie" and set(x.get("climates", ())) - set(T.CLIMATES):
                    bad.append(f"{where}: clima desconhecido")
                elif k == "feels" and x["dim"] not in T.BOND_IX:
                    bad.append(f"{where}: dimensão desconhecida '{x['dim']}'")
                elif k in ("single", "in_town"):
                    person(where, x)
                elif k == "story_public":
                    fact(where, x)

    def minor(a, b):
        return any(c.vits.get(p, {}).get("age", 99) < 18 for p in (a, b))

    for sid, x in s.scenes.items():
        condition(f"cena {sid}", x["when"])
        for st in x["stage"]:
            for ch in st["choice"]:
                where = f"cena {sid}/{ch['id']}"
                condition(where, ch.get("requires", ()))
                for who, dims in ch.get("ties", {}).items():
                    person(where, who)
                    for k in dims:
                        if k not in T.BOND_IX:
                            bad.append(f"{where}: dimensão desconhecida '{k}'")
                for e in ch["effects"]:
                    for k, z in e.items():
                        if not isinstance(z, dict):
                            continue
                        for p in ("who", "vit", "from", "to", "by", "about", "toward", "a", "b", "holder"):
                            if k not in ("memory", "keep", "reveal", "news", "mark") and isinstance(z.get(p), str) and z[p] not in ("", "presentes", "publico"):
                                if not z[p].startswith(("casa.", "inst.", "ext.")):
                                    person(where, z[p])
                        if "story_fact" in z:
                            fact(where, z["story_fact"])
                        if k in ("tie", "feels", "rel", "date"):
                            a, b = (z["a"], z["b"]) if k == "tie" else (z["from"], z["to"])
                            if minor(a, b) and (k in ("tie", "date") or {"attraction", "desire", "commitment", "jealousy", "hope", "novelty"} & set(z)):
                                bad.append(f"{where}: efeito amoroso envolvendo menor")
                        if k == "keep" and z["who"] != "presentes":
                            person(where, z["who"])
                        if k == "keep" and z.get("cat") and z["cat"] not in T.CATEGORIES:
                            bad.append(f"{where}: categoria de memória desconhecida '{z['cat']}'")
                        if k == "feels":
                            for d in z:
                                if d not in T.BOND_IX and d not in ("from", "to"):
                                    bad.append(f"{where}: dimensão desconhecida '{d}'")
                        if k == "believe" and not z.get("cause"):
                            bad.append(f"{where}: crença sem causa")
    return bad


__all__ = ["inspect", "DAY"]
