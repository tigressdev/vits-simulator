"""Two cities, one difference. The question comes as plain data, from the command line or the lab.

    {"line": "B", "pair": ["vit.raul", "vit.yara"], "seed": 7, "days": 30, "mode": "deep",
     "a": {...}, "b": {"branches": ["YI-C"], "who": "vit.tomas", "traits": {"honesty": 0.8}, "drives": {}, "mood": {},
                       "bond": [{"from": "vit.noa", "to": "vit.tomas", "trust": 0.6}], "learn": [["vit.raul", "caso.ivo.yara"]], "forget": [], "memory": 0.0}}

Both cities start from the same seed. Everything named here is checked before anything runs, and
the answer repeats the question, so it can be stored and asked again.
"""
from __future__ import annotations

from .. import vocab as V
from ..story import overlay, terms as T, trajectories as tr
from ..story.measures import MOOD

LIMIT = 60
MEMORY = (0.0, 3.0)
FIELDS = {"branches", "who", "traits", "drives", "mood", "bond", "learn", "forget", "memory"}


class Unclear(ValueError):
    """The question names something that does not exist. The message is written for the person who asked."""


def _unit(x, what: str) -> float:
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not 0 <= x <= 1:
        raise Unclear(f"{what} precisa ficar entre 0 e 1.")
    return float(x)


def world(x: dict | None, mode: str) -> dict:
    """One side of the question as arguments of ``trajectories.play``."""
    x = dict(x or {})
    odd = set(x) - FIELDS
    if odd:
        raise Unclear(f"Não conheço o campo {sorted(odd)[0]}.")
    try:
        name = overlay.scenario(*x.get("branches", ()))
    except ValueError as error:
        raise Unclear(str(error)[0].upper() + str(error)[1:] + ".") from None
    c = overlay.compose(overlay.parse(name))
    who = x.get("who", "")
    if who and who not in c.vits:
        raise Unclear("Essa pessoa não vive nesta cidade.")
    if not who and any(x.get(k) for k in ("traits", "drives", "mood")):
        raise Unclear("Diga de quem é a mudança.")
    for group, names in (("traits", V.TRAITS), ("drives", V.DRIVES), ("mood", MOOD)):
        for k, v in x.get(group, {}).items():
            if k not in names:
                raise Unclear(f"Não conheço {k}.")
            _unit(v, "O valor")
    if who and c.vits[who]["age"] < 18 and "romance" in x.get("drives", {}):
        raise Unclear("Romance é só para adultos.")
    for b in x.get("bond", ()):
        if b.get("from") not in c.vits or b.get("to") not in c.vits or b["from"] == b["to"]:
            raise Unclear("Um vínculo liga duas pessoas da cidade.")
        for k, v in b.items():
            if k in ("from", "to"):
                continue
            if k not in V.RELATION and k not in T.BOND:
                raise Unclear(f"Um vínculo não tem {k}.")
            if not -1 <= float(v) <= 1 or k in T.BOND and v < 0:
                raise Unclear("O valor de um vínculo está fora da faixa.")
        if min(c.vits[b["from"]]["age"], c.vits[b["to"]]["age"]) < 18 and {"attraction", "desire", "commitment", "jealousy", "novelty"} & set(b):
            raise Unclear("Vínculo amoroso é só entre adultos.")
    facts = c.story.facts
    for vid, fid in [*x.get("learn", ()), *x.get("forget", ())]:
        if vid not in c.vits or fid not in facts:
            raise Unclear("Esse segredo ou essa pessoa não existe neste cenário.")
        if facts[fid].get("reserved"):
            raise Unclear("Essa parte da história só a própria pessoa pode contar.")
    for vid, fid in x.get("learn", ()):
        if c.vits[vid]["age"] < 18:
            raise Unclear("Crianças não recebem segredos de adultos.")
    out: dict = {"scenario": name}
    if "memory" in x and x["memory"] is not None:
        if not MEMORY[0] <= float(x["memory"]) <= MEMORY[1]:
            raise Unclear("O peso das lembranças vai de 0 a 3.")
        out["overrides"] = {"echo_weight": float(x["memory"])}
    if any(x.get(k) for k in ("traits", "drives", "mood", "bond", "learn", "forget")):
        out["tweak"] = tr.tuned(who, x.get("traits"), x.get("drives"), x.get("mood"), x.get("bond"), [tuple(p) for p in x.get("forget", ())], [tuple(p) for p in x.get("learn", ())])
    return {**out, "mode": mode}


def words(x: dict | None, names) -> str:
    """The side in one line, for a heading."""
    x, out = x or {}, []
    known = overlay.catalogue()
    out += [known[b]["title"] for b in x.get("branches", ())]
    who = names(x["who"]) if x.get("who") else ""
    n = sum(len(x.get(k) or ()) for k in ("traits", "drives", "mood"))
    if n:
        out.append(f"{who} com {n} {'mudança' if n == 1 else 'mudanças'} de temperamento")
    out += [f"outro começo entre {names(b['from'])} e {names(b['to'])}" for b in x.get("bond", ())]
    out += [f"{names(v)} já sabe" for v, _ in x.get("learn", ())] + [f"{names(v)} não sabe" for v, _ in x.get("forget", ())]
    if x.get("memory") is not None:
        out.append("lembranças sem peso" if x["memory"] == 0 else "lembranças com outro peso")
    return "; ".join(out) or "Como foi escrito"


def check(q: dict) -> dict:
    """The question with every default filled in, or Unclear."""
    line, seed, days, mode = q.get("line", "") or "", q.get("seed", 0), q.get("days", 30), q.get("mode", "deep")
    if line and line not in tr.LINES:
        raise Unclear("Essa história não existe.")
    if isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed < 10 ** 9:
        raise Unclear("A semente é um número inteiro de 0 a 999.999.999.")
    if isinstance(days, bool) or not isinstance(days, (int, float)) or not 1 <= days <= LIMIT:
        raise Unclear(f"Escolha de 1 a {LIMIT} dias.")
    if mode not in ("deep", "lite"):
        raise Unclear("O modo é deep ou lite.")
    pair = list(q.get("pair") or ())
    if pair and len(set(pair)) != 2:
        raise Unclear("Escolha duas pessoas diferentes.")
    if not line and not pair:
        raise Unclear("Escolha uma história ou duas pessoas.")
    a, b = world(q.get("a"), mode), world(q.get("b"), mode)
    c = overlay.compose(overlay.parse(b["scenario"]))
    if any(p not in c.vits for p in pair):
        raise Unclear("Essa pessoa não vive nesta cidade.")
    if pair and any(c.vits[p]["age"] < 18 for p in pair):
        raise Unclear("O laboratório de romance só compara adultos.")
    if (q.get("a") or {}) == (q.get("b") or {}):
        raise Unclear("As duas cidades estão iguais. Mude alguma coisa em uma delas.")
    return {"line": line, "pair": pair, "seed": seed, "days": days, "mode": mode, "a": q.get("a") or {}, "b": q.get("b") or {}}


def ask(q: dict) -> dict:
    """Runs both cities. Top level, so that another process can do it."""
    q = check(q)
    c = overlay.compose(overlay.parse(world(q["b"], q["mode"])["scenario"]))
    names = lambda v: c.vits[v]["name"]  # noqa: E731
    out = tr.fork(world(q["a"], q["mode"]), world(q["b"], q["mode"]), q["seed"], q["days"], q["line"], (tuple(sorted(q["pair"])),) if q["pair"] else ())
    dims = {"love": "amor", "trust": "confiança", "attraction": "atração", "attachment": "apego", "resentment": "mágoa", "hope": "esperança"}
    from ..story.measures import DIMS
    pairs = []
    for key in out["worlds"][0]["final"]:
        x, y = key.split("|")
        rows = [{"who": p, "to": o, "what": n, "a": out["worlds"][0]["final"][key][s][DIMS.index(d)], "b": out["worlds"][1]["final"][key][s][DIMS.index(d)]} for s, p, o in (("ab", x, y), ("ba", y, x)) for d, n in dims.items()]
        ends = [T.TIE_PT[w["final"][key]["kind"]] + ", " + T.CLIMATE_PT[w["final"][key]["climate"]].lower() if w["final"][key].get("kind") else "Nada entre os dois" for w in out["worlds"]]
        pairs.append({"pair": [x, y], "ends": ends, "rows": rows})
    return {"question": q, "titles": [words(q["a"], names), words(q["b"], names)], "first_anywhere": out["first_anywhere"], "first_here": out["first_here"], "pairs": pairs,
            "worlds": [{"events": w["events"], "open": w["open"], "problems": w["problems"]} for w in out["worlds"]]}


def text(r: dict) -> str:
    """The answer for a terminal."""
    q, first = r["question"], r["first_here"]
    names = {k: v["name"] for k, v in overlay.compose().vits.items()}
    out = [f"Semente {q['seed']}, {q['days']} dias.", f"  A: {r['titles'][0]}", f"  B: {r['titles'][1]}", "Primeira diferença entre estas pessoas: " + (f"dia {int(first['day']) + 1}." if first else "nenhuma neste prazo.")]
    for p in r["pairs"]:
        who = " e ".join(names.get(x, x) for x in p["pair"])
        out += ["", f"{who}: {p['ends'][0]} | {p['ends'][1]}"]
        out += [f"  {names.get(x['who'], x['who'])}, {x['what']:<11}{x['a']:>7.2f}{x['b']:>7.2f}".replace(".", ",") for x in p["rows"]]
    for name, w in zip("AB", r["worlds"]):
        out += ["", f"O que aconteceu em {name}:"] + [f"  dia {int(e['day']) + 1}: {e['text']}" for e in w["events"]]
        out += [f"  PROBLEMA: {x}" for x in w["problems"][:3]]
    return "\n".join(out)


def options() -> dict:
    """What can be asked, for a form."""
    c = overlay.compose(())
    return {"lines": [{"id": s, "title": tr.line_of(s)["title"], "people": tr.line_of(s)["people"], "pairs": [list(p) for p in tr.LINES[s][0]]} for s in tr.LINES],
            "branches": [{"id": b["id"], "line": b["line"], "title": b["title"], "question": b["question"], "changes": b["changes"], "kind": b["kind"], "excludes": list(b.get("excludes", ())), "requires": list(b.get("requires", ()))} for b in overlay.catalogue().values()],
            "people": [{"id": k, "name": v["name"], "age": v["age"], "house": v.get("house", ""), "traits": {t: v["traits"][t] for t in V.TRAITS}, "drives": {d: v["drives"].get(d, 0.12) for d in V.DRIVES}} for k, v in c.vits.items()],
            "facts": [{"id": k, "title": f["title"]} for k, f in c.story.facts.items() if not f.get("publicly_known") and not f.get("reserved")], "limit": LIMIT}


__all__ = ["ask", "check", "options", "text", "Unclear"]
