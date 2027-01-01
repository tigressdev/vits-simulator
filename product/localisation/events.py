"""One chronicle entry -> English. Composed from the structure of the event, never from its source sentence,
except for authored scenes, which are looked up by situation, stage and choice."""
from __future__ import annotations

import hashlib
import re

from vits.society import encounters  # noqa: F401  (keeps the import order of the engine)

from . import English, choices, full, join, scenes, words as W

GOOD = ("They parted in good spirits.", "Neither of them looked at the clock.", "It went better than either expected.", "There was laughter.")
FAIR = ("", "", "Nothing was settled, nothing was broken.", "It was brief.")
BAD = ("It did not go well.", "The silence afterwards said the rest.", "One of them left first.", "It ended badly.")
MEETINGS = {  # what an encounter is called when it makes the page
    "conversar": "A conversation", "telefonar": "A telephone call", "mensagem": "A message", "carta": "A letter", "discutir": "Raised voices", "confrontar": "Face to face", "debater": "The station, again", "desabafar": "Off the record", "fofocar": "News travels",
    "ajudar": "A helping hand", "ensinar": "A lesson", "brincar": "Playing", "pedir_desculpas": "An apology", "presentear": "A gift", "oferecer_presente": "A gift", "dar_dinheiro": "Quietly settled", "pedir_emprestimo": "A loan", "cobrar": "An old debt",
    "relembrar": "Old times", "puxar_assunto": "First words", "elogiar": "A compliment", "flertar": "Something in the air", "sair_juntos": "Out together", "convidar_cafe": "Coffee for two", "convidar_jantar": "A table for two", "declarar_se": "Said at last",
    "falar_do_que_somos": "The question between them", "beijar": "A kiss", "noite_juntos": "Until morning", "conversa_franca": "An honest talk", "contar_a_verdade": "The truth", "pedir_espaco": "Some distance", "terminar": "The end of something", "perdoar": "Forgiven",
}
KINDS = {  # kind -> (section, headline when nothing better is known)
    "cena": ("society", "A scene in town"), "ausencia": ("society", "An empty chair"), "manchete": ("front", "From the front page"), "marco": ("society", "A personal milestone"), "revelacao": ("front", "Now public"),
    "assembleia": ("politics", "Town assembly"), "votacao": ("politics", "The polls are open"), "resultado": ("politics", "The result"), "campanha": ("politics", "On the campaign trail"), "protesto": ("politics", "Protest"),
    "interdicao": ("politics", "The north wing"), "obra": ("politics", "The north wing"), "encontro": ("society", "Seen about town"), "acordo": ("society", "An understanding"), "rompimento": ("society", "A parting"),
    "assumido": ("society", "An introduction"), "mudanca": ("society", "A change of address"), "descoberta": ("personal", "A discovery"), "segredo": ("personal", "A confidence"), "ajuda": ("society", "Neighbours"),
    "divida": ("economy", "Household accounts"), "compra": ("economy", "A purchase"), "imprevisto": ("economy", "An unexpected expense"), "quebra": ("economy", "Out of order"), "conserto": ("economy", "Repaired"),
    "convivio": ("society", "Out together"), "ritual": ("society", "Community"), "comunidade": ("society", "Community"), "trem": ("personal", "Two-forty in the morning"), "projeto": ("society", "Finished at last"),
    "colapso": ("society", "Exhaustion"), "acidente": ("personal", "An unlucky moment"), "mesa": ("society", "At the table"), "chegada": ("society", "Arrivals"), "partida": ("society", "Farewell"),
}


def pick(options, *key) -> str:
    """A stable choice of wording. It never touches the random streams of the simulation."""
    return options[int(hashlib.sha256("/".join(map(str, key)).encode()).hexdigest()[:8], 16) % len(options)]


def title_of(seed: str) -> str:
    """Name of a situation, from the full text when there is one."""
    return scenes()[seed]["title"] if seed in scenes() else choices()[seed]["title"].split(".")[0] if seed in choices() else "A scene in town"


def opening_of(en: English, seed: str) -> str:
    got = en.key(f"scene/{seed}/opening")
    return got or (choices()[seed]["title"].partition(". ")[2] if seed in choices() else "")


def compose(en: English, w, e: dict) -> dict:
    """{section, headline, text}. Everything in English, in the third person."""
    d, kind, people = e.get("detail") or {}, e["kind"], [W.PEOPLE[x] for x in e["vits"] if x in W.PEOPLE]
    section, head = KINDS.get(kind, ("society", "In Port-Lune"))
    where = W.PLACES[e["place"]][1] if e.get("place") in W.PLACES else ""
    a, b = (people + ["somebody", "somebody"])[:2]
    text = ""
    if d.get("seed"):
        head = title_of(d["seed"])
        if d.get("choice"):
            text = en.key(f"scene/{d['seed']}/{d['stage']}/{d['choice']}/outcome")
            if not text:
                label = choices().get(d["seed"], {}).get("choices", {}).get(d["stage"], {}).get(d["choice"], "")
                who = W.PEOPLE.get(d.get("vit", ""), "")
                text = f"{who} made a choice: {label[:1].lower()}{label[1:]}." if who and label else "A decision was made."
        elif kind == "ausencia":
            text = en.text(e["text"]) or "Somebody who was expected did not come."
        else:
            text = opening_of(en, d["seed"])
    elif kind == "encontro":
        act = W.ACTIONS.get(d.get("act", ""))
        head = MEETINGS.get(d.get("act", ""), head)
        q = list((d.get("q") or {}).values())
        tone = sum(q) / len(q) if q else 0.0
        text = f"{a} {act[2].format(b=b)}{' ' + where if where else ''}." if act else f"{a} and {b} met{' ' + where if where else ''}."
        after = pick(GOOD if tone > 0.35 else BAD if tone < -0.1 else FAIR, e["id"])
        text = f"{text} {after}".strip()
    elif kind == "segredo":
        text = f"{a} let {b} in on something: {en.key('fact/' + d.get('fato', '') + '/text') or 'a story best kept quiet.'}"
    elif kind == "revelacao":
        text, head = en.key("fact/" + d.get("fato", "") + "/text") or "Something that was hidden is now known to everyone.", en.key("fact/" + d.get("fato", "") + "/title") or head
    elif kind == "manchete":
        head, text = en.text(e["text"]) or head, f"The story broke {where}." if where else "The whole city is talking about it."
        head = head.rstrip(".")
    elif kind == "marco":
        goal = en.text(e["text"].partition(": ")[2])
        text = f"{a} has done it: {goal[0].lower()}{goal[1:].rstrip('.')}." if goal else f"{a} reached something long wanted."
    elif kind == "assembleia":
        split = d.get("divisao")
        if split:
            text = f"{len(people)} people attended. A show of hands: " + ", ".join(f"{W.VOTES[k].lower()} {n}" for k, n in split.items() if k in W.VOTES) + "."
        else:
            text = "The assembly did not have enough people to open." if people else "The Council has called an assembly about the future of Royal Station."
    elif kind == "votacao":
        text = "Who will run Royal Station? The ballot boxes are open there until evening."
    elif kind == "resultado":
        votes, pol = w.politics.get("votes") or {}, w.politics
        head = f"{W.VOTES.get(pol.get('result'), 'The result')} wins the station"
        text = ", ".join(f"{W.VOTES[k]} {n}" for k, n in votes.items() if k in W.VOTES) + f". Turnout {pol.get('turnout', 0):.0%}."
    elif kind == "campanha":
        n = re.search(r"(\d+)", e["text"])
        text = f"{a} campaigned {where}" + ((" to one listener." if n.group(1) == "1" else f" in front of {n.group(1)} people.") if n else ".")
    elif kind == "protesto":
        text = f"{a} protested {where}."
    elif kind in ("convivio", "ritual"):
        title = next((t for s, t in en.occasions.items() if e["text"].startswith(s)), "") if kind == "convivio" else next((W.RITES[k] for k, i in w.content.institutions.items() if i.get("rite") and e["text"].startswith(i["rite"]["label"]) and k in W.RITES), "")
        head, text = title or head, f"{join(people[:3] + ([f'{len(people) - 3} others'] if len(people) > 3 else []))} {'were' if len(people) > 1 else 'was'} there."
    elif kind == "comunidade":
        text = f"{a} has started attending a new community."
    elif kind == "trem":
        text = "A train without passengers crossed the city. Officially, there is no such train."
    elif kind == "descoberta":
        text = f"{a} noticed something odd at the station."
    elif kind == "ajuda":
        text = f"A whip-round was held for a neighbour in need{' ' + where if where else ''}."
    elif kind == "interdicao":
        text = "The north wing has been closed: the crack went past the limit." if e["weight"] > 0.9 else "The north wing has reopened."
    elif kind == "obra":
        text = "The north wing is finished. The crack has become a scar."
    elif kind == "assumido":
        text = f"{a} introduced {b} as a partner{' ' + where if where else ''}."
    elif kind == "divida" and len(people) == 2 and "pagou" in e["text"]:
        text = f"{a} paid {b} part of a debt."
    elif kind == "mesa":
        text = f"{len(people)} people sat down to eat together {where}."
    elif kind == "chegada":
        text = "Somebody stepped off the nine o’clock train with a suitcase."
    text = text or en.text(e["text"]) or (f"{join(people[:3])}{' ' + where if where else ''}." if people else "The city went about its business.")
    return {"section": section, "headline": head, "text": text[:1].upper() + text[1:]}


__all__ = ["compose", "pick", "title_of", "opening_of", "full"]
