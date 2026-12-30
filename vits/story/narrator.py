"""Turns entries of the story log into sentences, in Portuguese, without a language model.

The narrator reads; it never decides. It gets one entry that already happened and looks for
the authored line that fits it best: same action, same outcome, same people, same climate. A
line used before loses its turn, so the same evening is not told twice with the same words.

What a line may do: choose the manner, the gesture, the object that the engine recorded and
the irony. What it may not do: name somebody who was not there, state an amount, a decision or
a consequence that is not in the entry. ``tests/test_story_rules.py`` checks the whole pool.

Tokens: {a} who acts, {b} the other one, {a:ele/ela} by gender, {lugar} {hora} {dia} {coisa}
{valor} {tema} {assunto} {diz} {sentido} {lembranca} {vista} {par} and the ones a kind adds.
"""
from __future__ import annotations

import re

from ..simulation.clock import DAY, weekday
from . import terms as T

TOKEN = re.compile(r"\{([a-z_]+)(?::([^{}/]*)/([^{}]*))?\}")
DAYS = ("segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo")
HOURS = ("meia-noite", "uma", "duas", "três", "quatro", "cinco", "seis", "sete", "oito", "nove", "dez", "onze", "meio-dia")
TENS = {0: "", 5: " e cinco", 10: " e dez", 15: " e quinze", 20: " e vinte", 25: " e vinte e cinco", 30: " e meia", 35: " e trinta e cinco", 40: " e quarenta", 45: " e quarenta e cinco",
        50: " e cinquenta", 55: " e cinquenta e cinco"}
UNITS = ("zero", "uma", "duas", "três", "quatro", "cinco", "seis", "sete", "oito", "nove", "dez", "onze", "doze", "treze", "catorze", "quinze", "dezesseis", "dezessete", "dezoito", "dezenove")
DOZENS = ("", "", "vinte", "trinta", "quarenta", "cinquenta", "sessenta", "setenta", "oitenta", "noventa")
CRISIS = frozenset((T.CONFLICT, T.DISTANT, T.SUSPICIOUS, T.APART))
SILENT_KINDS = frozenset(("atracao", "interesse_percebido", "apoio", "impulso", "vinculo", "marcou", "sem_agenda", "marca", "pergunta", "contou"))   # recorded; told by another entry, or not at all
# Portuguese marks the gender of a pair: two women are "as duas". The author writes the usual form and this table does the rest.
PAIRS = tuple((re.compile(rf"\b{m}\b"), f"{{p:{m}/{f}}}") for m, f in (
    ("Nenhum dos dois", "Nenhuma das duas"), ("nenhum dos dois", "nenhuma das duas"), ("Um dos dois", "Uma das duas"), ("um dos dois", "uma das duas"), ("Os dois", "As duas"), ("os dois", "as duas"),
    ("dos dois", "das duas"), ("aos dois", "às duas"), ("pelos dois", "pelas duas"), ("um ao outro", "uma à outra"), ("um com o outro", "uma com a outra"), ("por dois", "por duas")))


# -- words --------------------------------------------------------------------------------------------------
def clock_words(t: int) -> str:
    """'às sete e meia da noite', rounded to five minutes."""
    m = 5 * round((t % DAY) / 5) % DAY
    h, rest = divmod(m, 60)
    turn = "da madrugada" if 0 < h < 5 else "da manhã" if h < 12 else "da tarde" if h < 18 else "da noite"
    if h in (0, 12):
        return f"{'à' if h == 0 else 'ao'} {HOURS[h]}{TENS[rest]}"
    k = h if h < 12 else h - 12
    return f"{'à' if k == 1 else 'às'} {HOURS[k]}{TENS[rest]} {turn}"


def number_words(n: int) -> str:
    """Feminine numbers up to 999, for coroas."""
    if n < 20:
        return UNITS[n]
    if n < 100:
        return DOZENS[n // 10] + (f" e {UNITS[n % 10]}" if n % 10 else "")
    if n == 100:
        return "cem"
    head = ("", "cento", "duzentas", "trezentas", "quatrocentas", "quinhentas", "seiscentas", "setecentas", "oitocentas", "novecentas")[n // 100]
    return head + (f" e {number_words(n % 100)}" if n % 100 else "")


def money_words(cents: int) -> str:
    whole = round(cents / 100)
    return f"{number_words(whole) if whole < 1000 else whole} coroa{'s' if whole != 1 else ''}"


def fill(text: str, words: dict) -> str:
    """Replace the tokens. An unknown one is an error of the author, not of the reader."""
    def one(m):
        key, male, female = m.group(1), m.group(2), m.group(3)
        if male is None:
            return str(words[key])
        return female if words["_" + key] == "f" else male
    out = TOKEN.sub(one, text)
    return out[0].upper() + out[1:] if out else out


# -- choosing ----------------------------------------------------------------------------------------------------
def outcome(e: dict) -> str:
    """good or bad for both, or good only for whoever started (so_a) or for the other (so_b)."""
    q = e.get("q")
    if not q:
        return "any"
    a, b = q
    if (a >= 0) == (b >= 0):
        return "good" if a >= 0 else "bad"
    return "so_a" if a >= 0 else "so_b"


def facts_of(w, e: dict) -> set[str]:
    """What is true about this entry, as short names that a line may ask for."""
    out, minute = set(), e["t"] % DAY
    a, b = e["who"][0], e["who"][1] if len(e["who"]) > 1 else ""
    out.add("madrugada" if minute < 300 else "manha" if minute < 720 else "tarde" if minute < 1080 else "noite")
    for name, key in (("secreto", "secret"), ("remoto", "far"), ("primeira", "first"), ("preservado", "preserved")):
        if e.get(key):
            out.add(name)
    if e.get("seen"):
        out.add("vista")
    climate, kind = e.get("clima", ""), e.get("tie", "")
    if climate in CRISIS:
        out.add("crise")
    if climate:
        out.add(climate)
    if kind:
        out.add({T.MARRIAGE: "casados", T.DATING: "namorados", T.AFFAIR: "caso", T.COURTSHIP: "comeco", T.PAST: "antigo"}[kind])
    if b:
        x, y = w.vits[a], w.vits[b]
        if x.home == y.home:
            out.add("mesma_casa")
        if e.get("place") == x.home:
            out.add("em_casa")
    spot = e.get("place", "")
    if spot == "lugar.pensao":
        out.add("quarto")
    if spot in ("lugar.pensao", "lugar.cafe"):
        out.add("mesa")
    elif spot in ("lugar.orla", "lugar.praca", "lugar.feira", "lugar.estacao"):
        out.add("ar_livre")
    return out


def fits(line: dict, e: dict, out: str, facts: set[str], given=()) -> int:
    """Specificity of a line for an entry, or -1 when it does not apply. ``given``: words supplied from outside the entry."""
    who, score = e["who"], 0
    if "by" in line:
        if line["by"] != who[0]:
            return -1
        score += 3
    if "to" in line:
        if len(who) < 2 or line["to"] != who[1]:
            return -1
        score += 3
    if "pair" in line:
        if set(line["pair"]) != set(who[:2]):
            return -1
        score += 4
    want = line.get("out", "any")
    if want != "any":
        if want != out and not (want == "torn" and out in ("so_a", "so_b")):
            return -1
        score += 1
    for k, x in line.get("is", {}).items():
        if e.get(k) != x:
            return -1
        score += 2
    for f in line.get("if", ()):
        if f not in facts:
            return -1
        score += 1
    for f in line.get("unless", ()):
        if f in facts:
            return -1
    if any(f"{{{k}}}" in t and k not in given and not e.get(NEEDS[k]) for t in line["_all"] for k in NEEDS):
        return -1
    return score


# Tokens that only exist when the engine recorded something.
NEEDS = {"coisa": "thing", "valor": "amount", "tema": "topic", "assunto": "text", "diz": "says", "sentido": "sense", "lembranca": "echo", "vista": "seen", "historia": "said", "objeto": "obj"}


def choose(w, key: str, e: dict, given=()) -> str:
    """Best line for this entry. Lines already told give way to others, even less specific ones."""
    pool = w.content.story.lines_by.get(key) or w.content.story.lines_by.get(key.split(".")[0])
    if not pool:
        return ""
    out, facts, said = outcome(e), facts_of(w, e), w.story["said"]
    best, top = None, -1e9
    for line in pool:
        k = fits(line, e, out, facts, given)
        if k < 0:
            continue
        for i, text in enumerate(line["_all"]):
            tag = f"{line['_n']}.{i}"
            used = said.get(tag)
            stale = 0.0 if used is None else 4.0 * used[0] + 3.0 * max(0.0, 1 - (e["t"] - used[1]) / DAY / 12)
            z = k - stale + 0.9 * w.rng.fixed("narrador", tag, e["id"])
            if z > top:
                best, top = (tag, text), z
    if best is None:
        return ""
    n = said.get(best[0], (0, 0))[0]
    said[best[0]] = [n + 1, e["t"]]
    return best[1]


def words(w, e: dict) -> dict:
    a = w.vits[e["who"][0]]
    b = w.vits[e["who"][1]] if len(e["who"]) > 1 else a
    place = e.get("place") or a.place or a.home
    out = {"a": a.name, "b": b.name, "_a": a.card["gender"], "_b": b.card["gender"], "_p": "f" if a.card["gender"] == b.card["gender"] == "f" else "m", "lugar": w.loc(place) if place else "por aí", "hora": clock_words(e.get("start", e["t"])), "dia": DAYS[weekday(e.get("start", e["t"])) % 7],
           "coisa": e.get("thing", ""), "tema": e.get("topic", ""), "assunto": e.get("text", ""), "diz": e.get("says", ""), "sentido": e.get("sense", ""), "lembranca": e.get("echo", ""), "objeto": e.get("obj", ""),
           "valor": money_words(e["amount"]) if e.get("amount") else "", "historia": e.get("said", ""), "vista": "", "causa": e.get("cause", "")}
    if e.get("seen"):
        x = w.vits[e["seen"][0]]
        out["vista"], out["_vista"] = x.name, x.card["gender"]
    return out


# -- telling -----------------------------------------------------------------------------------------------------------
def tell(w, key: str, e: dict, extra: dict | None = None) -> str:
    text = choose(w, key, e, [k for k, x in (extra or {}).items() if x])
    return fill(text, {**words(w, e), **(extra or {})}) if text else ""


def line(w, e: dict) -> str:
    """The sentence of an entry, with at most one more: what somebody thought, remembered or saw."""
    if e.get("line"):
        return e["line"]
    kind = e["kind"]
    if kind == "contato":
        text = tell(w, e["act"], e) or _plain(w, e)
    elif kind in SILENT_KINDS:
        return ""
    else:
        text = tell(w, _key(e), e, _extra(w, e))
    if text and w.trace:
        more = _aside(w, e)
        if more:
            text = f"{text} {more}"
    if w.trace:
        e["line"] = text
    return text


def _plain(w, e: dict) -> str:
    a = w.content.actions[e["act"]]
    x = words(w, e)
    return f"{x['a']} {a.past.format(alvo=x['b'], lugar=x['lugar'], compromisso='')}."


def _key(e: dict) -> str:
    """Kinds that split into different pools of lines."""
    kind = e["kind"]
    if kind == "clima":
        return f"clima.{e['to']}"
    if kind == "pergunta":
        return f"pergunta.{e['answer']}"
    if kind == "encontro":
        return f"encontro.{e['what']}"
    if kind == "passo":
        return f"passo.{e['rung']}"
    if kind == "fase":
        return f"fase.{e['to']}"
    if kind == "carta":
        return "carta.enviada" if e["sent"] else "carta.recebida"
    if kind == "soube":
        return f"soube.{e['level']}"
    if kind == "recusa":
        return f"recusa.{e['act']}"
    return kind


def _extra(w, e: dict) -> dict:
    """Words of a kind that are not in every entry."""
    out = {}
    if e["kind"] in ("soube", "pergunta", "contou", "achou", "publico") and e.get("fid"):
        from .secrets import saying
        out["historia"] = e.get("said") or saying(w, e["fid"])
    if e["kind"] == "achou":
        out["objeto"] = e["text"]
    return out


def _aside(w, e: dict) -> str:
    """Second sentence, told only when there is something behind it, and not every time."""
    if e["kind"] not in ("contato", "encontro") or e.get("cut"):
        return ""
    pool = []
    if e.get("says") and e["who"][1:]:
        pool.append(("aparte.leitura", 1.0))
    if e.get("echo") and e.get("echo_of"):
        pool.append(("aparte.lembranca", 0.9))
    if e.get("seen") and not e.get("far"):
        pool.append(("aparte.testemunha", 0.7 if e.get("secret") else 0.25))
    for key, k in pool:
        said = w.story["said"].get(f"~{key}>{e['who'][-1]}")
        fresh = 1.0 if said is None else min(1.0, (e["t"] - said[1]) / (5 * DAY))
        if w.rng.fixed("aparte", key, e["id"]) < k * fresh:
            mark = e.get("says") if key == "aparte.leitura" else e.get("echo") if key == "aparte.lembranca" else ""
            if mark and w.story["said"].get(f"“{mark}"):
                continue
            text = tell(w, key, e, _thinker(w, e, key))
            if text:
                w.story["said"][f"~{key}>{e['who'][-1]}"] = [1, e["t"]]
                if mark:
                    w.story["said"][f"“{mark}"] = [1, e["t"]]
                return text
    return ""


def _thinker(w, e: dict, key: str) -> dict:
    """In an aside about a memory, {a} is whoever remembers."""
    if key != "aparte.lembranca":
        return {}
    v = w.vits[e["echo_of"]]
    return {"a": v.name, "_a": v.card["gender"]}


# -- preparing the pool ----------------------------------------------------------------------------------------------------
def index(records: list[dict]) -> dict[str, list[dict]]:
    """Lines by the entry they speak about. Every one gets a number that survives between runs."""
    out: dict[str, list[dict]] = {}
    def pairs(t: str) -> str:
        for rx, to in PAIRS:
            t = "".join(part if part.startswith("{") else rx.sub(to, part) for part in re.split(r"(\{[^{}]*\})", t))
        return t

    for n, x in enumerate(records):
        x = dict(x, _n=n, _all=[pairs(t) for t in ([x["text"]] if isinstance(x["text"], str) else x["text"])])
        for key in ([x["on"]] if isinstance(x["on"], str) else x["on"]):
            out.setdefault(key, []).append(x)
    return out


def inspect(c) -> list[str]:
    """The narrator only names people who are in the entry, and only uses tokens that exist."""
    bad = []
    names = {v["name"]: k for k, v in c.vits.items()}
    known = {"a", "b", "p", "lugar", "hora", "dia", "causa", *NEEDS}
    for key, pool in c.story.lines_by.items():
        for x in pool:
            allowed = {x.get("by"), x.get("to"), *x.get("pair", ()), *x.get("names", ())}
            for t in x["_all"]:
                for m in TOKEN.finditer(t):
                    if m.group(1) not in known:
                        bad.append(f"frase '{key}': palavra desconhecida {{{m.group(1)}}}")
                bare = TOKEN.sub("", t).replace("Porto da Lua", "")
                if "{" in bare or "}" in bare:
                    bad.append(f"frase '{key}': chave solta em “{t[:50]}”")
                for word in re.findall(r"[A-ZÁÂÃÉÊÍÓÔÕÚÇ][a-záâãéêíóôõúç]+", bare):
                    if word in names and names[word] not in allowed:
                        bad.append(f"frase '{key}': cita {word}, que não está no acontecimento")
    return bad
