"""What the player sees. Pure projections of a world, in English, limited to what the accompanied person can know.

Rule of the whole module: another person's needs, feelings, memories, plans and secrets never appear here. They exist only
in ``author.py``. Hidden state is filtered on the server, so the browser has nothing to conceal.
"""
from __future__ import annotations

import re
import tomllib

from vits import vocab as V
from vits.api import views as lab
from vits.behavior import deciding
from vits.economy import household, market
from vits.psychology import drives as D
from vits.simulation import clock
from vits.society import politics, relations
from vits.story.state import tie, ties_of

from .. import civic
from ..localisation import EN, choices, dossiers, english, join, scenes, sentence, words as W
from ..localisation.events import compose, opening_of, pick, title_of
from . import people as P

WEEK = 7 * clock.DAY
PUBLIC = {"manchete", "revelacao", "assembleia", "votacao", "resultado", "campanha", "protesto", "interdicao", "obra", "ritual", "convivio", "ajuda", "assumido"}
GROUPS = {  # engine action -> heading in the list of things to do
    "People": {"conversar", "telefonar", "desabafar", "brincar", "ajudar", "ensinar", "fofocar", "debater", "pedir_desculpas", "presentear", "pedir_emprestimo", "cobrar", "relembrar", "elogiar", "puxar_assunto", "mensagem", "carta", "oferecer_presente",
               "dar_dinheiro", "perguntar_passado", "conversa_franca", "confidenciar", "contar_boato", "contar_a_verdade", "interrogar", "cuidar_do_outro", "perdoar", "convidar_cafe", "convidar_jantar"},
    "Romance": {"flertar", "sair_juntos", "propor_acordo", "declarar_se", "falar_do_que_somos", "combinar_exclusividade", "assumir_em_publico", "beijar", "noite_juntos", "tentar_reconciliacao"},
    "Boundaries": {"pedir_espaco", "terminar", "separar_se", "encerrar_uniao", "discutir", "confrontar", "escolher_a_si", "recolher_se"},
    "City": {"protestar", "campanha", "assembleia", "mutirao", "ritual", "votar", "turno_estacao", "explorar", "caminhar", "convivio"},
    "Work": {"trabalhar", "escola", "bico", "projeto", "estudar", "vitcoin", "pagar_contas"},
}
STATES = {"no vermelho": "In the red", "contando moeda": "Counting coins", "fechando o mês": "Making ends meet", "com folga": "Comfortable"}
CATEGORIES = {"salário": "Wages", "salario": "Wages", "vendas": "Sales", "aluguel": "Rent", "contract": "Industrial contract", "lease": "Warehouse lease", "export": "Industrial order"}
REPLIES = {"resposta": ("Accept", "Decline")}


# -- pieces -------------------------------------------------------------------------------------------------
def act_label(act: str, target: str = "") -> str:
    words = W.ACTIONS.get(act)
    return words[0].format(b=W.PEOPLE.get(target, "somebody")) if words else "Something else"


def group_of(act: str) -> str:
    return next((g for g, acts in GROUPS.items() if act in acts), "Home and self")


def who(w, me, vid: str) -> dict:
    """The short form of a person. Expression and activity only when they can be seen."""
    v = w.vits[vid]
    seen = vid == me.id or P.sees(w, me, v)
    return {"id": vid, "name": W.PEOPLE[vid], "house": v.house, "age": v.age, "face": P.face(w, v) if seen else "calm", "present": seen and vid != me.id, "kin": P.kin(w, me.id, vid) if vid != me.id else ""}


def time_of(w) -> dict:
    return P.stamp(w.time) | {"night": not 360 <= w.time % clock.DAY < 1230, "week": w.time // WEEK + 1, "left": max(0, 7 - clock.day_of(w.time) + 1)}


# -- decisions ------------------------------------------------------------------------------------------------
def question(w, en) -> dict | None:
    """The decision the city is waiting for, in the words of the English edition."""
    p = w.pending
    if p is None:
        return None
    me, name, kind = w.vits[p["vit"]], W.PEOPLE[p["vit"]], p["kind"]
    out = {"kind": kind, "person": p["vit"], "others": [], "prompt": ""}
    if kind == "cena":
        sid, stage = p["seed"], p["stage"]
        whole = scenes().get(sid)
        labels = choices().get(sid, {}).get("choices", {}).get(stage, {})
        out |= {"title": title_of(sid), "opening": opening_of(en, sid), "prompt": en.key(f"scene/{sid}/{stage}") if whole else "", "others": [x for x in w.content.seeds[sid]["required"] if x != p["vit"]]}
        out["options"] = [{"id": o["id"], "label": labels.get(o["id"]) or "Another way", "note": en.key(f"scene/{sid}/{stage}/{o['id']}/cost") if whole else "", "available": not o["blocked"],
                           "reason": "This would need something that is not there." if o["blocked"] else ""} for o in p["options"]]
        out["prompt"] = out["prompt"] or f"What does {name} do?"
    elif kind == "resposta":
        act, other = p["ask"]["act"], p["from"]
        doing = W.ACTIONS[act][1].format(b="you")
        out |= {"title": f"{W.PEOPLE[other]} is waiting for an answer", "opening": f"{W.PEOPLE[other]} is {doing}.", "prompt": f"It is for {name} to say. Either answer is respected.", "others": [other],
                "options": [{"id": "sim", "label": "Say yes", "note": "", "available": True, "reason": ""}, {"id": "nao", "label": "Say no", "note": "", "available": True, "reason": ""}]}
    elif kind == "voto":
        text = tomllib.loads((EN / "options.toml").read_text(encoding="utf8"))
        out |= {"title": "In the voting booth", "opening": f"{name} is holding the ballot paper. The future of Royal Station fits into one cross.", "prompt": "Who should run the station?",
                "options": [{"id": o["id"], "label": W.VOTES[o["id"]], "note": text.get(o["id"], ""), "available": True, "reason": ""} for o in p["options"]]}
    else:
        first = p["options"][0]["id"].split(">")
        wish = act_label(first[0], first[1] if len(first) > 1 else "")
        out |= {"title": "A big step", "opening": f"{name} is thinking about it: {wish[0].lower()}{wish[1:]}.", "prompt": "Time stands still until the decision is made.", "others": [x for x in first[1:] if x in W.PEOPLE],
                "options": [{"id": o["id"], "label": act_label(*o["id"].split(">")), "note": "", "available": True, "reason": ""} for o in p["options"]]}
    out["alone"] = f"Let {name} decide"
    return out


def menu(w, en) -> dict:
    """Everything the accompanied person could do now. Also the list against which an order is checked."""
    me = w.vits[w.focus]
    got = deciding.menu(w, me)
    out, seen = [], set()
    for o in got["options"]:
        key = (o["act"], o["target"])
        if o["act"] in ("cena", "esperar", "insone") or o["act"] not in W.ACTIONS or key in seen:
            continue
        seen.add(key)
        place = o["place"] if o["place"] and o["place"] != me.place else ""
        label = f"{act_label(o['act'])}: {en.key('project/' + me.id)}" if o["act"] == "projeto" and en.key("project/" + me.id) else act_label(o["act"], o["target"])
        out.append({"act": o["act"], "target": o["target"], "place": o["place"], "label": label, "group": group_of(o["act"]), "where": whereabouts(w, me, o["target"]) if place and o["target"] else W.PLACES[place][1] if place in W.PLACES else ""})
    heads = {(a.label.split("{")[0].strip() or a.id): a.id for a in w.content.actions.values()}
    shut, done = [], {o["act"] for o in out}
    for head, why in got["blocked"]:
        act = heads.get(head, "")
        if act in W.ACTIONS and act not in done and act not in ("cena", "esperar", "insone"):
            done.add(act)
            shut.append({"act": act, "label": re.sub(r"\s*(to|with|for)?\s*\{b\}.*", "", W.ACTIONS[act][0]), "reason": en.reason(why)})
    return {"options": out, "unavailable": shut}


def whereabouts(w, me, vid: str) -> str:
    """Where a person who is not here can be looked for, without giving away where they are."""
    usual = P.usual(w, w.vits[vid])
    return usual[0].lower() + usual[1:] if usual else "across town"


def refusal(w, a: dict, en) -> str:
    """An order that turned out to be impossible."""
    head, _, why = a["text"].rstrip(".").partition(": ")
    act = next((x.id for x in w.content.actions.values() if x.label.split("{")[0].strip() == head), "")
    label = re.sub(r"\s*(to|with|for)?\s*\{b\}.*", "", W.ACTIONS[act][0]) if act in W.ACTIONS else "That"
    if why.endswith("no limite"):
        return f"{label}: the body comes first. Something more urgent cannot wait."
    return f"{label}: {en.reason(why)}"


# -- memories --------------------------------------------------------------------------------------------------
def memory(w, en, m: dict) -> dict:
    day = clock.day_of(w.time)
    reserved = en.reserved(m)
    return {"id": m["id"], "when": P.stamp(m["t"]), "text": en.memory(m), "about": [] if reserved else [x for x in m["about"] if x in W.PEOPLE], "tone": "warm" if m["val"] > .15 else "sore" if m["val"] < -.15 else "plain", "weight": round(m["imp"], 2),
            "source": {"viu": "Seen", "testemunhada": "Seen", "ouviu": "Heard from somebody", "rumor": "Heard from somebody", "contada": "Heard from somebody", "autoral": "Before the republic"}.get(m["src"], "Lived"), "sure": m["conf"] >= .6, "reserved": reserved, "age": day - clock.day_of(m["t"]) if m["t"] >= 0 else None}


def memories(w, en) -> dict:
    me = w.vits[w.focus]
    rows = sorted(me.memories, key=lambda m: -m["t"])
    weight: dict[str, float] = {}
    for m in rows:
        for x in m["about"]:
            if x in W.PEOPLE and x != me.id:
                weight[x] = weight.get(x, 0) + m["imp"]
    top = sorted(weight, key=lambda x: (-weight[x], x))[:6]
    past = []
    for c in w.commands:
        if c["op"] == "answer" and c.get("args", {}).get("option"):
            past.append({"when": P.stamp(c["t"])})
    return {"person": who(w, me, me.id), "memories": [memory(w, en, m) for m in rows], "important": [who(w, me, x) | {"count": sum(x in m["about"] for m in rows)} for x in top], "choices": len(past),
            "secrets": [secret(w, en, me, f) for f in me.knows if not (w.fact(f).get("reserved"))]}


def secret(w, en, me, fid: str) -> dict:
    """Something this person knows. How they know it, and whether it is out."""
    k = me.knows[fid]
    how = {"origem": "Known from the start", "testemunha": "Was there", "contaram": f"Heard from {W.PEOPLE.get(k['from'], 'somebody')}", "público": "Public knowledge", "descoberta própria": "Found out alone"}.get(k["how"], "Found out")
    return {"id": fid, "title": en.key(f"fact/{fid}/title") or "A story", "text": en.key(f"fact/{fid}/text") or "Something half understood.", "how": how, "public": fid in w.public, "about": [x for x in w.fact(fid).get("about", ()) if x in W.PEOPLE],
            "sure": k["conf"] >= .7}


# -- relationships -----------------------------------------------------------------------------------------------
def gauge(r) -> list[dict]:
    return [{"id": k, "name": W.RELATION[k], "value": round(r[i], 3)} for i, k in enumerate(V.RELATION)]


def change(now, then) -> str:
    """How the feeling moved since the beginning of the campaign, in words."""
    if then is None:
        return "Met during this campaign"
    warm = (now[0] - then[0]) + .7 * (now[1] - then[1]) - .8 * (now[5] - then[5]) + .4 * (now[2] - then[2])
    return "Much closer than before" if warm > .35 else "Closer than before" if warm > .08 else "Much cooler than before" if warm < -.35 else "Cooler than before" if warm < -.08 else "Much as before"


def union(w, me, other: str) -> dict | None:
    """What the two of them are, as both know it."""
    t = tie(w, me.id, other)
    if t is None or not P.adult(w, me.id, other):
        return None
    wait = w.story["wait"].get(f"{me.id}>{other}", 0)
    return {"kind": W.TIES.get(t["kind"], "Something without a name"), "climate": W.CLIMATES.get(t["climate"], ""), "step": W.RUNGS[min(t["rung"], 7)], "public": t["public"], "since": P.stamp(t["since"]) if t["since"] else None,
            "boundary": f"{W.PEOPLE[other]} asked for space until {P.stamp(wait)['weekday']}" if wait > w.time else ""}


def relation(w, en, me, other: str, opening: dict, deep: bool = False) -> dict:
    r = me.rel_to(other)
    then = opening.get(me.id, {}).get(other)
    met = me.met.get(other)
    out = who(w, me, other) | {"words": P.words_of(r), "change": change(r, then), "tie": union(w, me, other), "times": met[1] if met else 0, "last": P.stamp(met[0]) if met and met[0] > 0 else None}
    if deep:
        out["feelings"] = gauge(r)
        out["before"] = gauge(then) if then else None
        out["memories"] = [memory(w, en, m) for m in sorted((m for m in me.memories if other in m["about"]), key=lambda m: -m["t"])[:30]]
        out["events"] = [event(w, en, e) for e in reversed(w.chronicle) if other in e["vits"] and me.id in e["vits"]][:30]
        out["known"] = [secret(w, en, me, f) for f in me.knows if other in w.fact(f).get("about", ())]
    return out


def relationships(w, en, opening: dict) -> dict:
    me = w.vits[w.focus]
    rows = [(abs(r[0]) + abs(r[1]) * .6 + r[2] * .8 + r[5] * .9 + .3 * r[6], k) for k, r in me.rel.items() if r[V.FAMILIARITY] > .02]
    return {"person": who(w, me, me.id), "people": [relation(w, en, me, k, opening) for _, k in sorted(rows, key=lambda x: (-x[0], x[1]))],
            "strangers": [who(w, me, k) for k in w.vits if k != me.id and me.rel_to(k)[V.FAMILIARITY] <= .02]}


def profile(w, en, vid: str, opening: dict) -> dict:
    """A person as the accompanied one knows them."""
    me, v = w.vits[w.focus], w.vits[vid]
    card = en.card(vid)
    own = vid == me.id          # biographies and dossiers tell things that even the family does not know
    out = who(w, me, vid) | {"fullName": card["fullName"], "role": card["role"], "epithet": card["epithet"], "voice": card["voice"], "houseName": W.HOUSES[v.house], "bio": card["bio"] if own else "", "dossier": card["dossier"] if own else "", "question": card["question"] if own else "", "self": own,
                             "where": P.place(v.place) if P.sees(w, me, v) or vid == me.id else P.usual(w, v) or "Whereabouts unknown", "doing": P.activity(w, v) if P.sees(w, me, v) or vid == me.id else ""}
    if vid != me.id:
        out["relation"] = relation(w, en, me, vid, opening, deep=True)
        out["canSwitch"] = True
    return out


# -- life ------------------------------------------------------------------------------------------------------
def life(w, en) -> dict:
    me = w.vits[w.focus]
    card = en.card(me.id)
    sat = D.satiation_at(me, w.time, w.p)
    top = sorted(range(len(V.DRIVES)), key=lambda i: (-me.drives[i] * (1.2 - sat[i]), i))[:4]
    here = [who(w, me, x) | {"doing": P.activity(w, w.vits[x])} for x in sorted(w.at.get(me.place, ())) if x != me.id and P.sees(w, me, w.vits[x])] if me.place else []
    agenda = []
    for a in lab.agenda_view(w, me):
        label = a["label"]
        if me.job and label == me.job["title"]:
            name = "Work"
        elif label == "Escola":
            name = "School"
        else:
            name = occasion(w, en, label)
        agenda.append({"label": name, "where": P.place(a["place"]), "start": P.stamp(a["start"]["t"]), "end": P.stamp(a["end"]["t"])})
    wants = [t for x in sorted(me.wants, key=lambda x: -x["weight"]) if (t := en.text(x["text"]))][:3]
    salient = [next(m for m in me.memories if m["id"] == x["id"]) for x in lab.memories_view(w, me)[:3]]
    job = me.job
    act = w.acts.get(me.act)
    return {"person": who(w, me, me.id) | {"fullName": card["fullName"], "role": card["role"], "epithet": card["epithet"], "question": card["question"], "houseName": W.HOUSES[me.house], "adult": me.adult}, "where": P.place(me.place) if me.place else "On the way", "doing": P.activity(w, me),
            "until": P.stamp(act.end)["time"] if act and act.phase == "act" and act.end > w.time else "", "mood": P.mood(w, me), "needs": [{"id": n["id"], "name": W.NEEDS[n["id"]], "value": n["value"], "word": P.NEED_WORDS[n["id"]][0 if n["value"] < 25 else 1 if n["value"] < 55 else 2]} for n in lab.needs_view(w, me)],
            "drives": [{"id": V.DRIVES[i], "name": W.DRIVES[V.DRIVES[i]], "value": round(me.drives[i], 2), "met": round(sat[i], 2)} for i in top], "wants": wants,
            "project": {"name": en.key("project/" + me.id), "progress": round(me.project["progress"], 3)} if en.key("project/" + me.id) else None,
            "memories": [memory(w, en, m) for m in salient], "here": here, "agenda": agenda[:5], "purse": round(w.ledger.balance(me.id) / 100), "job": {"active": job["active"], "place": P.place(job["place"])} if job else None,
            "orders": [act_label(q["act"], q.get("target", "")) for q in me.queue]}


def occasion(w, en, label: str) -> str:
    """Name of an appointment."""
    got = next((t for s, t in en.occasions.items() if label.startswith(s)), "") or next((W.RITES[k] for k, i in w.content.institutions.items() if i.get("rite") and k in W.RITES and label.startswith(i["rite"]["label"])), "")
    if got:
        return got
    low = label.lower()
    sid = next((k for k, s in w.content.seeds.items() if s["title"].lower() in low), "")
    if sid:
        return title_of(sid)
    if "assembleia" in low:
        return "The assembly"
    other = next((e for s, e in en.people.items() if re.search(rf"\b{re.escape(s)}\b", label)), "")
    return f"An appointment with {other}" if other else "An appointment"


# -- houses -----------------------------------------------------------------------------------------------------
def house_text() -> dict:
    return tomllib.loads((EN / "houses.toml").read_text(encoding="utf8"))


def houses(w, en) -> list[dict]:
    me, text, out = w.vits[w.focus], house_text(), []
    for h in w.houses.values():
        t, info = text[h.id], lab.house_line(w, h)
        own = h.id == me.house
        out.append({"id": h.id, "name": W.HOUSES[h.id], "epithet": t["epithet"], "title": t["title"], "conflict": t["conflict"] if own else "", "wealth": t["wealth"], "own": own, **{k: dossiers()[h.id][k] for k in ("number", "crest", "motto")}, "state": STATES[info["state"]] if own else "", "colors": info["colors"],
                    "members": [who(w, me, x) for x in h.members], "cash": round(info["cash"]) if own else None})
    return out


def house(w, en, hid: str) -> dict:
    """Own accounts are open; what another family lives on is only what the city can see."""
    me, h, t = w.vits[w.focus], w.houses[hid], house_text()[hid]
    own = hid == me.house
    tree = [{**who(w, me, x["id"]), "generation": x["generation"], "parents": x["parents"]} for x in lab.tree(w, h.members)]
    album = []
    for a in h.members:
        for b in h.members:
            if a < b and P.kin(w, a, b):
                album.append({"a": a, "b": b, "kin": P.kin(w, a, b)})
    out = {"id": hid, "name": W.HOUSES[hid], "own": own, **{k: t[k] for k in ("epithet", "title", "quote", "biography", "public_history", "everyday", "wealth")}, "quoteBy": W.PEOPLE[t["quote_by"]], **dossiers()[hid], "tree": tree, "kinships": album,
           "couples": [c for c in w.couples if c[0] in h.members and c[1] in h.members], "conflict": t["conflict"] if own else "", "accounts": None,
           "chronicle": [event(w, en, e) for e in reversed(w.chronicle) if visible(w, me, e) and set(e["vits"]) & set(h.members)][:12]}
    if own:
        net = market.net_worth(w, h)
        out["accounts"] = {"state": STATES[lab.house_line(w, h)["state"]], "cash": round(net["cash"] / 100), "debt": round(net["debt"] / 100), "property": round(net["property"] / 100), "daily": round(h.expected_cost / 100),
                           "history": [{"day": d[0], "cash": round(d[1] / 100), "debt": round(d[3] / 100)} for d in h.history[-28:]], "moves": moves(w, hid)}
    return out


def account(w, a: str) -> str:
    if a in W.PEOPLE:
        return W.PEOPLE[a]
    if a in W.HOUSES:
        return f"The {W.HOUSES[a]} household"
    if a in W.INSTITUTIONS:
        return W.INSTITUTIONS[a] if isinstance(W.INSTITUTIONS[a], str) else W.INSTITUTIONS[a][0]
    return {"ext.receita": "Out of town", "ext.clientes": "Customers", "ext.visitantes": "Visitors", "ext.previdencia": "State pension", "ext.fornecedores": "Suppliers", "ext.servicos": "Bills and services", "ext.gas": "Gas", "ext.export": "Export order"}.get(a, "Tradespeople")


def moves(w, hid: str) -> list[dict]:
    out = []
    for t, src, dst, cents, cat, _ in w.ledger.recent([hid], 14):
        coming = dst == hid
        out.append({"when": P.stamp(t), "who": account(w, src if coming else dst), "amount": round((cents if coming else -cents) / 100), "label": CATEGORIES.get(cat, "Received" if coming else "Paid")})
    return out


# -- news -------------------------------------------------------------------------------------------------------
def event(w, en, e: dict) -> dict:
    return {"id": e["id"], "when": P.stamp(e["t"]), "kind": e["kind"], "people": [x for x in e["vits"] if x in W.PEOPLE], "weight": e["weight"], **compose(en, w, e)}


def visible(w, me, e: dict) -> bool:
    """Whether the accompanied person can know that this happened."""
    if me.id in e["vits"]:
        return True
    if e["kind"] in PUBLIC and e["scope"] == "city":
        return True
    if e["kind"] in ("cena", "ausencia") and e["scope"] == "city" and not (e.get("place") or "casa.").startswith("casa."):
        return True
    if e["kind"] in ("divida", "compra", "imprevisto", "quebra", "conserto", "mesa", "marco") and set(e["vits"]) & set(w.houses[me.house].members):
        return True
    return e["kind"] in ("compra", "divida", "imprevisto", "quebra", "conserto") and e.get("place") == me.house


SAID = ("{a} and {b} were seen together {where}. Nobody heard what was said.", "A reader writes that {a} and {b} spent time {where}.", "{a} and {b}, {where}, in no hurry. The Gazette draws no conclusions.")


def gazette(w, en) -> dict:
    """The paper, by day. Facts come from events; rumours are marked and never state what really happened."""
    me = w.vits[w.focus]
    days: dict[int, dict] = {}

    def page(t: int) -> dict:
        d = clock.day_of(t)
        return days.setdefault(d, {"day": d, "weekday": P.stamp(t)["weekday"], "facts": [], "personal": [], "rumours": []})
    seen = {m["event"] for m in me.memories if m["event"]}
    for e in reversed(w.chronicle):
        if visible(w, me, e):
            mine = me.id in e["vits"] and e["kind"] not in PUBLIC
            if mine and e["kind"] == "encontro" and e["weight"] < .3 and len(page(e["t"])["personal"]) >= 8:
                continue
            shown = event(w, en, e)
            if e["scope"] == "private" and e["kind"] not in ("encontro", "segredo"):
                shown["people"] = [me.id]        # a private moment does not say who else had it
            page(e["t"])["personal" if mine else "facts"].append(shown)
        elif e["kind"] == "encontro" and e["scope"] == "city" and not (e.get("place") or "casa.").startswith("casa.") and len(e["vits"]) == 2 and all(w.vits[x].adult for x in e["vits"]) and (e.get("detail") or {}).get("act") not in ("telefonar", "mensagem", "carta"):
            p = page(e["t"])
            if len(p["rumours"]) < 4 and (e["weight"] >= .3 or e["id"] in seen):
                a, b = (W.PEOPLE[x] for x in e["vits"])
                p["rumours"].append({"id": e["id"], "when": P.stamp(e["t"]), "kind": "rumour", "people": e["vits"], "weight": e["weight"], "section": "rumour", "headline": "It is said", "text": pick(SAID, e["id"], "said").format(a=a, b=b, where=W.PLACES[e["place"]][1])})
    for m in me.memories:
        if m["t"] >= 0 and m["src"] in ("ouviu", "rumor", "contada"):
            page(m["t"])["rumours"].append({"id": f"m{m['id']}", "when": P.stamp(m["t"]), "kind": "hearsay", "people": [x for x in m["about"] if x in W.PEOPLE], "weight": m["imp"], "section": "rumour", "headline": "Heard in passing", "text": en.memory(m)})
    s = w.politics.get("civic")
    for r in (s or {}).get("records", ()):
        t = (r["day"] - 1) * clock.DAY + civic.HOUR
        if r["strike"]:
            page(t)["facts"].append({"id": f"c{r['day']}", "when": P.stamp(t), "kind": "strike", "people": [], "weight": .8, "section": "economy", "headline": "Half a shift at the Varelli works", "text": f"{r['active']} people downed tools. The order delivered {r['output']:.0f} crowns instead of the usual sum."})
        elif r["day"] == 1:
            title, story = civic.SCENARIOS[s["route"]]
            page(t)["facts"].append({"id": "c0", "when": P.stamp(t), "kind": "industry", "people": [], "weight": .7, "section": "economy", "headline": title, "text": story})
    for p in days.values():
        p["facts"].sort(key=lambda x: (-x["weight"], -x["when"]["t"]))
    return {"days": [days[d] for d in sorted(days, reverse=True)]}


# -- republic ---------------------------------------------------------------------------------------------------
def republic(w, en) -> dict:
    p, me = w.politics, w.vits[w.focus]
    st, cal = w.content.politics["station"], w.content.politics["calendar"]
    text = tomllib.loads((EN / "options.toml").read_text(encoding="utf8"))
    left = p["vote_day"] - clock.day_of(w.time)
    own = None
    if me.politics:
        best, margin = politics.favourite(w, me)
        own = {"leaning": W.VOTES[best], "sure": "certain" if margin > .5 else "leaning" if margin > .15 else "undecided", "voted": bool(me.voted)}
    return {
        "state": {"votacao": "The polls are open", "campanha": "Campaign"}.get(p["state"], "Decided" if p["result"] else "Campaign"), "voteDay": W.DAYS[clock.weekday((p["vote_day"] - 1) * clock.DAY)], "daysLeft": max(0, left), "hours": [clock.hhmm(round(cal[k] * 60)) for k in ("vote_open", "vote_close")],
        "options": [{"id": o, "name": W.VOTES[o], "text": text[o], "votes": (p["votes"] or {}).get(o)} for o in politics.OPTIONS], "result": W.VOTES[p["result"]] if p["result"] else "", "turnout": p["turnout"] if p["result"] else None, "eligible": p["eligible"],
        "polls": [{"day": x[0], "shares": list(x[1:])} for x in p["polls"]], "assemblies": [{"when": P.stamp(a["t"]), "present": len(a["present"]) if isinstance(a["present"], (list, tuple)) else a["present"], "split": {W.VOTES[k]: n for k, n in a["split"].items() if k in W.VOTES}} for a in p["assemblies"]],
        "crack": {"now": round(w.city["crack"], 1), "closing": st["closing_mm"], "closed": w.city["closed"]}, "you": own, "fee": p["fee"] / 100 if p["fee"] > 99 else p["fee"],
        "facts": [{"title": en.key(f"fact/{f}/title") or "Now public", "text": en.key(f"fact/{f}/text") or "Something that was hidden is now known.", "when": P.stamp(t)} for f, t in sorted(w.public.items(), key=lambda x: x[1]) if t > 0],
        "market": {"price": round(w.market["price"] / 100), "history": [round(x / 100) for x in w.market["history"][-14:]]}, "industry": civic.report(w),
    }


# -- summary ----------------------------------------------------------------------------------------------------
def summary(w, en, opening: dict, log: list[dict], week: int) -> dict:
    """What the week meant for the accompanied person, built only from what happened."""
    me = w.vits[w.focus]
    a, b = (week - 1) * WEEK, week * WEEK
    mine = [e for e in w.chronicle if a <= e["t"] < b and me.id in e["vits"]]
    key = sorted((e for e in w.chronicle if a <= e["t"] < b and visible(w, me, e)), key=lambda e: (-e["weight"] - .25 * (me.id in e["vits"]), e["id"]))
    picked, kinds = [], {}
    for e in key:
        if kinds.get(e["kind"], 0) < 2:
            kinds[e["kind"]] = kinds.get(e["kind"], 0) + 1
            picked.append(e)
        if len(picked) == 6:
            break
    moved = []
    for k, r in me.rel.items():
        then = opening.get(me.id, {}).get(k)
        if then and k in W.PEOPLE:
            d = (r[0] - then[0]) + .7 * (r[1] - then[1]) - .8 * (r[5] - then[5])
            moved.append((d, k))
    moved.sort(key=lambda x: (-x[0], x[1]))
    mem = sorted((m for m in me.memories if a <= m["t"] < b and not en.reserved(m)), key=lambda m: -(m["imp"] * (1 + abs(m["val"]))))
    h = w.houses[me.house]
    first = next((d for d in h.history if d[0] >= (week - 1) * 7 + 1), None)
    cash = w.ledger.balance(me.house)
    name = W.PEOPLE[me.id]
    best, worst = (moved[0] if moved and moved[0][0] > .05 else None), (moved[-1] if moved and moved[-1][0] < -.05 else None)
    lines = [f"{name} spent the first week of the republic among {len({x for e in mine for x in e['vits']} - {me.id})} people." if week == 1 else f"Week {week} brought {name} together with {len({x for e in mine for x in e['vits']} - {me.id})} people."]
    if best:
        lines.append(f"Nobody grew closer than {W.PEOPLE[best[1]]}.")
    if worst:
        lines.append(f"With {W.PEOPLE[worst[1]]}, something cooled.")
    p = w.politics
    if p["result"]:
        lines.append(f"The city chose the {W.VOTES[p['result']].lower()} for Royal Station" + (f", and {name} had voted for it." if me.voted and p["result"] == me.voted else "."))
    return {"week": week, "person": who(w, me, me.id), "title": "The first week" if week == 1 else f"Week {week}", "text": " ".join(lines), "moments": [event(w, en, e) for e in sorted(picked, key=lambda e: e["t"])],
            "closer": [relation(w, en, me, k, opening) for d, k in moved[:3] if d > .05], "cooler": [relation(w, en, me, k, opening) for d, k in reversed(moved[-3:]) if d < -.05], "memories": [memory(w, en, m) for m in mem[:3]],
            "choices": [x for x in log if a <= x["t"] < b], "question": open_question(w, en, a, b), "money": {"before": round(first[1] / 100) if first else None, "after": round(cash / 100), "house": W.HOUSES[me.house]}, "city": republic(w, en) if p["result"] else None}


def open_question(w, en, a: int, b: int) -> dict:
    """The author's question about this person, next to what happened around it. The game lists evidence and never answers."""
    me, traces = w.vits[w.focus], []
    for sid, s in w.scenes.items():
        for x in s["log"]:
            if a <= x["t"] < b and x["vit"] == me.id:
                text = en.key(f"scene/{sid}/{x['stage']}/{x['choice']}/outcome")
                traces.append({"when": P.stamp(x["t"]), "title": title_of(sid), "text": text or "A decision was made.", "by": "you" if x["by"] == "jogador" else "them"})
    return {"text": dossiers()[me.id]["question"], "traces": sorted(traces, key=lambda x: x["when"]["t"])}


def catalogue(content) -> dict:
    """The cast before a game begins: public cards, families and the choices of the New Game screen."""
    en, text = english(content), house_text()
    people = []
    for k, c in content.vits.items():
        people.append(en.card(k) | {"age": c["age"], "adult": c["age"] >= 18, "houseName": W.HOUSES[c["house"]], "parents": [x for x in c.get("parents", ()) if x in W.PEOPLE]})
    near = {}
    for k, c in content.vits.items():
        rows = sorted(((sum(abs(x) for x in r if isinstance(x, (int, float))), o) for o, r in rel_of(c) if o in W.PEOPLE), reverse=True)[:5]
        near[k] = [o for _, o in rows]
    for p in people:
        p["close"] = near[p["id"]]
    return {"people": people, "houses": [{"id": h, "name": W.HOUSES[h], "epithet": t["epithet"], "title": t["title"], "biography": t["biography"], "conflict": t["conflict"], **dossiers()[h]} for h, t in text.items()],
            "scenarios": [{"id": k, "title": a, "text": b} for k, (a, b) in civic.SCENARIOS.items()], "models": [{"id": "reference", "title": "Reference", "text": "The first version of the political economy, kept exactly as it was."}, {"id": "balanced", "title": "Balanced", "text": "The reviewed alternative: no bonus for the scheme in force, strikes by chance, votes by one’s own values."}]}


def rel_of(card: dict):
    """Authored bonds of a card, whatever their form."""
    r = card.get("bonds") or {}
    for o, x in r.items():
        yield o, list(x.values()) if isinstance(x, dict) else list(x)


__all__ = ["catalogue", "gazette", "house", "houses", "life", "memories", "menu", "profile", "question", "refusal", "relationships", "republic", "summary", "join", "sentence", "ties_of", "household", "relations"]
