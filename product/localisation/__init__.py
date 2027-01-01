"""The English edition of Port-Lune, as a layer over an engine that never learns about it.

Three rules keep the two languages apart:

1. Whatever has structure (events, actions, places, people) is *composed* in English from its data.
2. Authored prose is looked up by position in the source files. Every entry carries a fingerprint of the
   source it translates, so a rewritten original stops matching instead of showing a wrong translation.
3. What is unknown becomes a plain English sentence. Source text is never returned.
"""
from __future__ import annotations

import hashlib
import json
import re
import tomllib
from functools import lru_cache
from pathlib import Path

from vits import vocab as V

from . import words as W

EN = Path(__file__).parent / "en"
KINDS = {"B": "bio", "V": "voice", "C": "contradiction", "A": "aspiration", "S": "secret"}
LISTS = {"m": "memory", "w": "want", "f": "fear", "g": "milestone"}
EXPENSES = ("a burst pipe", "a dentist’s appointment", "a window that will not close", "this week’s medicine", "a fine for leaving rubbish on the wrong pavement", "a uniform that shrank", "a short circuit in the kitchen", "a lost key")
DEBTS = {"segunda metade do telhado": "the second half of the roof", "parcela da cobertura": "an instalment on the penthouse", "conta de gás": "the gas bill", "conserto do telhado da varanda": "the veranda roof", "a primeira Vitcoin": "the first Vitcoin",
         "panfletos da campanha": "campaign leaflets", "contas da casa": "household bills"}


def mark(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:8]


def leaves(data, path=()):
    """Every string of a nested table with its path, in file order."""
    if isinstance(data, str):
        yield path, data
    else:
        for k, x in (data.items() if isinstance(data, dict) else enumerate(data)):
            yield from leaves(x, (*path, str(k)))


@lru_cache(maxsize=None)
def _toml(name: str) -> dict:
    return tomllib.loads((EN / name).read_text(encoding="utf8"))


@lru_cache(maxsize=None)
def _rows(name: str) -> dict[str, list[str]]:
    return {k: rest for k, *rest in (line.split("|") for line in (EN / name).read_text(encoding="utf8").splitlines() if line)}


@lru_cache(maxsize=1)
def cards() -> dict[str, dict]:
    """Character cards in English, in the order of the source cards."""
    out, one = {}, {}
    for line in (EN / "cards.txt").read_text(encoding="utf8").splitlines():
        k, _, text = line.partition(" ")
        if k == "#":
            one = out["vit." + text] = {"memory": [], "want": [], "fear": [], "milestone": []}
        elif k in LISTS:
            one[LISTS[k]].append(text)
        elif k == "P":
            one["project"] = text
        elif k:
            one[KINDS[k]] = text
    return out


@lru_cache(maxsize=1)
def dossiers() -> dict[str, dict]:
    """Volume I of the Family Story Bible: epithet, dossier and open question of each person; motto and crest of each house."""
    return _toml("dossiers.toml")


@lru_cache(maxsize=1)
def scenes() -> dict[str, dict]:
    """Full text of the situations of the first week."""
    out, one, stage, choice = {}, {}, {}, {}
    for line in (EN / "scenes.txt").read_text(encoding="utf8").splitlines():
        k, _, text = line.partition(" ")
        if k == "##":
            one = out[text] = {"stage": []}
        elif k in "TLOA" and k:
            one[{"T": "title", "L": "lead", "O": "opening", "A": "absence"}[k]] = text
        elif k == "-":
            stage = {"prompt": text, "choice": []}
            one["stage"].append(stage)
        elif k == "*":
            cost, _, outcome = text.partition(" => ")
            choice = {"cost": cost, "outcome": outcome, "notes": []}
            stage["choice"].append(choice)
        elif k in ("m", "k", "n"):
            choice["notes"].append(text)
    return out


@lru_cache(maxsize=1)
def choices() -> dict[str, dict]:
    """Title and choice labels of all 48 situations."""
    return json.loads((EN / "scene_choices.json").read_text(encoding="utf8"))


def notes(choice: dict) -> list[str]:
    """Texts a choice leaves behind (memories and headlines), in source order."""
    out = []
    for e in choice["effects"]:
        for k, x in e.items():
            if isinstance(x, dict) and "text" in x:
                out.append(x["text"])
            elif k == "news":
                out.append(x)
    return out


def pairs(content) -> list[tuple[str, str, str]]:
    """(key, source, English) for every authored text of the catalogue. Raises when the two sides differ in shape."""
    out: list[tuple[str, str, str]] = []

    def same(key, a, b):
        if len(a) != len(b):
            raise ValueError(f"{key}: {len(a)} source texts, {len(b)} in English")
        out.extend((f"{key}/{i}", x, y) for i, (x, y) in enumerate(zip(a, b)))

    for vid, en in cards().items():
        raw = content.vits[vid]
        for k in KINDS.values():
            out.append((f"card/{vid}/{k}", raw[k], en[k]))
        out.append((f"project/{vid}", raw["project"]["name"], en["project"]))
        for k in LISTS.values():
            same(f"{k}/{vid}", [x["text"] for x in raw.get(k, [])], en[k])
    for fid, (title, text) in _rows("facts.txt").items():
        out += [(f"fact/{fid}/title", content.facts[fid]["title"], title), (f"fact/{fid}/text", content.facts[fid]["text"], text)]
    if content.story is not None:
        source = {m["id"]: m["text"] for m in content.story.memories if "id" in m}
        out += [(f"shared/{k}", source[k], text) for k, (text,) in _rows("shared_memories.txt").items() if k in source]
        for k in ("memorias", "rastros"):
            same(f"say/{k}", [t for _, t in leaves(content.story.templates[k])], [t for _, t in leaves(_toml("say.toml")[k])])
        source = tomllib.loads((content.root / "story_v03/narrative_templates/remember.toml").read_text(encoding="utf8"))
        a, b = dict(leaves(source)), dict(leaves(_toml("remember.toml")))
        if a.keys() != b.keys():
            raise ValueError(f"remember.toml: {sorted(a.keys() ^ b.keys())[:3]}")
        out += [("/".join(k), a[k], b[k]) for k in a]
    source = tomllib.loads((content.root / "narrative/templates.toml").read_text(encoding="utf8"))
    a, b = dict(leaves(source)), dict(leaves(_toml("templates.toml")))
    if a.keys() != b.keys():
        raise ValueError(f"templates.toml: {sorted(a.keys() ^ b.keys())[:3]}")
    out += [("/".join(k), a[k], b[k]) for k in a]
    for sid, en in scenes().items():
        raw = content.seeds[sid]
        out += [(f"scene/{sid}/{k}", raw[k], en[k]) for k in ("title", "opening", "absence")]
        if len(raw["stage"]) != len(en["stage"]):
            raise ValueError(f"scene {sid}: number of stages")
        for s, t in zip(raw["stage"], en["stage"]):
            out.append((f"scene/{sid}/{s['id']}", s["prompt"], t["prompt"]))
            if len(s["choice"]) != len(t["choice"]):
                raise ValueError(f"scene {sid}/{s['id']}: number of choices")
            for c, d in zip(s["choice"], t["choice"]):
                key = f"scene/{sid}/{s['id']}/{c['id']}"
                out += [(key + "/cost", c["cost"], d["cost"]), (key + "/outcome", c["outcome"], d["outcome"])]
                same(key + "/notes", notes(c), d["notes"])
    return out


class English:
    """Reads one content bundle and answers in English."""

    def __init__(self, content):
        self.content = content
        known = json.loads((EN / "fingerprints.json").read_text(encoding="utf8")) if (EN / "fingerprints.json").exists() else None
        self.stale: list[str] = []
        self.exact: dict[str, str] = {}
        self.by_key: dict[str, str] = {}
        patterns = []
        for key, source, text in pairs(content):
            if known is not None and known.get(key) != mark(source):
                self.stale.append(key)
                continue
            self.by_key[key] = text
            if "{" in source:
                patterns.append((len(source), source, text))
            else:
                self.exact[source.rstrip(".")] = text
        self.patterns = [(self._regex(source), text) for _, source, text in sorted(patterns, key=lambda x: (-x[0], x[1]))]
        people = {v["name"]: W.PEOPLE[k] for k, v in content.vits.items() if k in W.PEOPLE}
        self.people = people
        locs = {p["loc"]: W.PLACES[k][1] for k, p in content.places.items() if k in W.PLACES} | {"em casa": "at home", "no caminho": "on the way"}
        objects = {x["name"]: W.OBJECTS[k] for k, x in content.objects.items() if k in W.OBJECTS}
        from vits.economy.household import UNEXPECTED
        rites = {i["rite"]["label"]: W.RITES[k] for k, i in content.institutions.items() if i.get("rite") and k in W.RITES}
        self.fill = {
            "alvo": people.get, "nome": people.get, "ausente": self._names, "lugar": locs.get, "objeto": lambda x: objects.get(x[:1].upper() + x[1:]),
            "projeto": lambda x: self.exact.get(x), "texto": lambda x: self.exact.get(x), "compromisso": rites.get,
            "casa": {h["name"]: W.HOUSES[k] for k, h in content.houses.items() if k in W.HOUSES}.get,
            "motivo": (dict(zip(UNEXPECTED, EXPENSES, strict=True)) | DEBTS).get,
            "tipo": {"compromisso exclusivo": "an exclusive commitment", "acordo aberto": "an open arrangement", "acordo sem rótulo": "an understanding without a label"}.get,
            "hora": lambda x: x.replace("h", ":"),
        }
        self.occasions = {c["title"]: W.OCCASIONS[k] for k, c in (content.story.chances if content.story else {}).items() if k in W.OCCASIONS}
        self.names = {V.pt(k): text for table in (W.NEEDS, W.DRIVES, W.TRAITS, W.BODY, W.RELATION, W.EMOTIONS) for k, text in table.items()}
        self.kept = {m["id"] for m in content.story.memories if m.get("reserved")} if content.story is not None else set()
        self.cache: dict[str, str] = {}

    @staticmethod
    def _regex(source: str) -> re.Pattern:
        seen: set[str] = set()

        def hole(m):
            k = m.group(1)
            if k in seen:
                return f"(?P={k})"
            seen.add(k)
            return f"(?P<{k}>.+?)"
        return re.compile("".join(hole(re.fullmatch(r"\{(\w+)\}", x)) if re.fullmatch(r"\{\w+\}", x) else re.escape(x) for x in re.split(r"(\{\w+\})", source)))

    def _names(self, text: str) -> str | None:
        got = [self.people.get(x) for x in re.split(r", | e ", text)]
        return None if None in got else join(got)

    # -- lookups ---------------------------------------------------------------------------------------
    def text(self, source: str) -> str:
        """English for a source text, or '' when there is none."""
        if source not in self.cache:
            if len(self.cache) > 20_000:
                self.cache.clear()
            self.cache[source] = self._find(source)
        return self.cache[source]

    def _find(self, source: str) -> str:
        got = self.exact.get(source.rstrip("."))
        if got:
            return got
        for regex, text in self.patterns:
            m = regex.fullmatch(source)
            if not m:
                continue
            given = {k: self.fill[k](x) if k in self.fill else None for k, x in m.groupdict().items()}
            if None not in given.values():
                return sentence(text.format(**given))
        m = re.fullmatch(r"(\w+) me contou: (.+)", source)
        if m and m.group(1) in self.people:
            inner = self.text(m.group(2)[0].upper() + m.group(2)[1:])
            return f"{self.people[m.group(1)]} told me: “{inner}”" if inner else ""
        m = re.fullmatch(r"Vi (\w+) e (\w+) (.+?)\.?", source)
        if m and m.group(1) in self.people and m.group(2) in self.people:
            where = self.fill["lugar"](m.group(3).rstrip(".")) or self.fill["lugar"](m.group(3)) or "about town"
            return f"I saw {self.people[m.group(1)]} and {self.people[m.group(2)]} {where}."
        if source.startswith("Decidi que por enquanto a minha vida"):
            return "I decided that, for now, my life fits inside me."
        m = re.fullmatch(r"(Não deu para pagar tudo em casa esta semana\.) (.+)", source)
        if m:
            return "We could not pay everything at home this week. I learned something from how the grown-ups took it."
        m = re.fullmatch(r"Consegui: (.+)", source)
        if m:
            inner = self.exact.get(m.group(1)[0].upper() + m.group(1)[1:].rstrip("."))
            return f"I did it: {inner[0].lower()}{inner[1:]}." if inner else ""
        m = re.fullmatch(r"A cidade escolheu: (.+?)\. (Eu também|Eu, não)\.", source)
        if m:
            vote = next((W.VOTES[k] for k, o in self.content.options.items() if o["name"].lower() == m.group(1).lower()), None)
            return f"The city chose: {vote}. {'So did I.' if 'tamb' in m.group(2) else 'I did not.'}" if vote else ""
        for title, text in self.occasions.items():
            if source.startswith(title + ". "):
                other = self.people.get(source.rstrip(".").rsplit(" ", 1)[-1])
                good = source[len(title) + 2:].startswith("Fiquei")
                return f"{text}. {'I stayed talking with' if good else 'I did not get along with'} {other}." if other else ""
        return ""

    def key(self, key: str) -> str:
        return self.by_key.get(key, "")

    def card(self, vid: str) -> dict:
        """Public face of a character. Secrets and private memories are not part of it."""
        hook = _rows("cast.txt").get(vid[4:], ["", "", ""])[2]
        return {"id": vid, "name": W.PEOPLE[vid], "house": self.content.vits[vid]["house"], "fullName": full(vid, self.content), "role": W.ROLES[vid], "hook": hook, **dossiers()[vid],
                **{k: self.key(f"card/{vid}/{k}") for k in ("bio", "voice")}}

    def memory(self, m: dict) -> str:
        """First-person memory. Unknown wording becomes a plain sentence built from what the memory is about."""
        if self.reserved(m):
            return self.key(f"shared/{m['ref']}") or "Something remembered in pieces."
        got = self.text(m["text"])
        if got:
            return got
        other = next((W.PEOPLE[x] for x in m.get("about", ()) if x in W.PEOPLE), "")
        act, val = W.ACTIONS.get(m.get("act", "")), m.get("val", 0.0)
        tail = "It did me good." if val > 0.15 else "It did not go well." if val < -0.15 else "I am still not sure what I made of it."
        if act and ("{b}" not in act[2] or other) and " their " not in act[2] and " they " not in act[2]:
            return f"I {act[2].format(b=other)}. {tail}"
        return f"Something happened between {other} and me. {tail}" if other else {"It did me good.": "A good moment that stayed with me.", "It did not go well.": "A bad moment that has not quite left me."}.get(tail, "A moment I keep coming back to.")

    def reserved(self, m: dict) -> bool:
        """Memories the author keeps closed. The interface says that they exist and nothing else."""
        return m.get("ref") in self.kept

    def reason(self, source: str) -> str:
        """Why something cannot be done now."""
        return W.REASONS.get(source) or "This is not possible right now."

    def label(self, source: str) -> str:
        """A line of the engine's decision record, for the Author Lab."""
        if source in W.LABELS:
            return W.LABELS[source]
        if source.startswith("“"):
            return f"“{self.text(source.strip('“”')) or 'A memory about this'}”"
        for head, text in self.names.items():
            if source == head:
                return text
            if source.startswith(head + ":"):
                rest = source[len(head) + 1:].strip()
                return f"{text}: {self.people.get(rest, rest if re.fullmatch(r'[-\d →.,]+', rest) else '')}".rstrip(": ")
            m = re.fullmatch(re.escape(head) + r" por (\w+)", source)
            if m:
                return f"{text} towards {self.people.get(m.group(1), 'them')}"
        for pattern, text in (
            (r"Confiança em (\w+)", "Trust in {}"), (r"Medo de perder (\w+)", "Fear of losing {}"), (r"Acordo com (\w+)", "Commitment to {}"), (r"(\w+) já respondeu a essa pergunta", "{} has already answered that question")):
            m = re.fullmatch(pattern, source)
            if m:
                return text.format(self.people.get(m.group(1), "them"))
        m = re.fullmatch(r"(\d+) min(?:, (\d+) min a pé)?", source)
        if m:
            return f"{m.group(1)} min" + (f", {m.group(2)} min on foot" if m.group(2) else "")
        m = re.fullmatch(r"Custa ([\d,]+) coroas", source)
        if m:
            return f"Costs {m.group(1).replace(',', '.')} crowns"
        for pattern, text in ((r"(\d+) com fome em casa", "{} hungry at home"), (r"Preço: (\d+) coroas", "Price: {} crowns"), (r"Dívida: .+", "A household debt"), (r"O que (\w+) pode abrir: .+", "What {} could open")):
            m = re.fullmatch(pattern, source)
            if m:
                return text.format(*(self.people.get(x, x) for x in m.groups()))
        from vits.behavior.utility import FEAR_PT
        from vits.story import terms as T
        for k, x in FEAR_PT.items():
            if source == f"Medo de {x}":
                return f"Fear of {W.FEARS[k]}"
        for k, x in T.PT.items():
            if source.startswith(f"{x}:"):
                return f"{W.BONDS[k]}: {self.people.get(source.rsplit(' ', 1)[-1], '')}"
        for k, x in T.CLOCK_PT.items():
            if source == x:
                return W.CLOCKS[k]
        if source.startswith("Impulso:"):
            return "An impulse"
        if source.startswith("Como está nestes dias"):
            return "How these days have been"
        return self.text(source) or "Another consideration"


def full(vid: str, content) -> str:
    return f"{W.PEOPLE[vid]} {W.HOUSES[content.vits[vid]['house']]}"


def join(names: list[str]) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1] if names else "nobody"


def sentence(text: str) -> str:
    return text[:1].upper() + text[1:]


_made: dict[int, tuple[object, English]] = {}


def english(content) -> English:
    """One translator per content bundle (bundles are cached by the engine)."""
    got = _made.get(id(content))
    if got is None or got[0] is not content:
        got = _made[id(content)] = (content, English(content))
    return got[1]
