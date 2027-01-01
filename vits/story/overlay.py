"""Layers of story over the authored city: original canon, approved expansion, experimental branches.

A scenario is a short text saved with every world, so a snapshot always knows which story it is:

    porto_da_lua          version 0.2, untouched
    v03                   canon + everything Helen approved + declared provisional dressing
    v03:IR-C+YI-B         the same, plus two experimental branches

Composing never writes to the canonical content. The result is a new ``Content`` with the same
character ids, its own fingerprint and a ``story`` attribute holding what the simulation needs.
Every item carries a layer and a source; ``provisional`` never becomes ``approved`` by itself.
"""
from __future__ import annotations

import copy
import hashlib
import tomllib
from functools import lru_cache

from .. import vocab as V
from ..content import DATA, Action, Content, ContentError, load, validate
from . import chances, narrator, phases, roles, scenes, terms as T

ROOT = DATA / "story_v03"
NAME = "v03"
FOLDERS = ("canon", "approved", "scenarios", "relationships", "memories", "secrets", "historical_events", "interpretations", "psychology", "narrative_templates")
KINDS = {"ramo": "Ramo experimental", "contrafactual": "Contrafactual", "controle": "Condição de controle"}
FACT_FIELDS = ("canon_status", "authorial_source", "involved_characters", "actual_truth", "publicly_known", "known_by", "suspected_by", "believed_by",
               "evidence", "discovery_conditions", "historical_timestamp", "possible_consequences")
PATCHES = ("fact", "know", "tie", "bond", "memory", "person", "event", "flag", "external", "params", "clue", "departure", "orientation", "drop_memory", "drop_tie", "drop_debt", "drop_clue", "rhythm", "drop_rhythm", "awakening", "drop_awakening", "phase", "standing", "manner", "horizon", "occasion")


class Story:
    """Authored story data of one scenario. Immutable; shared by every simulation that uses it."""

    def __init__(self):
        self.branches: tuple[str, ...] = ()
        self.hash = ""
        self.lines: dict[str, dict] = {}
        self.catalogue: dict[str, dict] = {}      # every branch that exists, selected or not
        self.facts: dict[str, dict] = {}          # full registry: original, approved and provisional
        self.know: list[dict] = []                # who knows, believes or suspects what when the story opens
        self.ties: dict[str, dict] = {}
        self.bonds: dict[str, dict] = {}
        self.memories: list[dict] = []
        self.people: list[dict] = []              # changes of temperament, with their reasons
        self.events: list[dict] = []
        self.flags: list[str] = []
        self.clues: list[dict] = []
        self.externals: dict[str, dict] = {}
        self.departures: list[dict] = []          # people who leave for good on a given day (experimental branches)
        self.phases: dict[str, dict] = {}         # passing states, the same words for everybody
        self.rhythms: dict[str, dict] = {}        # who moves between them, and what moves each person
        self.awakenings: dict[str, dict] = {}     # attraction the author lets grow, by "who>to"
        self.testimonies: list[dict] = []         # one event, told apart: what happened, what is remembered, what is believed
        self.readings: dict[str, dict[str, dict]] = {}
        self.themes: dict[str, dict] = {}
        self.gossip: dict[str, dict] = {}
        self.pairs: set[str] = set()              # adult pairs the author allows beyond the usual age gap
        self.biology: dict[str, list[str]] = {}   # biological parents, known or not
        self.drawn: dict[str, dict] = {}          # orientation: whom each adult can feel attracted to
        self.reference: dict[str, list[float]] = {}   # drives as approved, before any scenario changes them (V0.3.1)
        self.roles: dict[tuple[str, str], dict] = {}  # who is who inside authored memories (V0.3.1)
        self.standings: dict[str, dict] = {}          # name of a house, ambition and glamour of a person (V0.3.1)
        self.manners: dict[str, dict] = {}            # presence, and how easily somebody is struck or gives up (V0.4)
        self.horizons: dict[str, dict] = {}           # who may still find out something about whom they are drawn to (V0.4)
        self.chances: dict[str, dict] = {}            # occasions to be near somebody (V0.4)
        self.templates: dict[str, dict] = {}
        self.styles: dict[str, dict] = {}
        self.lines_by: dict[str, list[dict]] = {}  # sentences of the narrator, by the kind of entry they tell
        self.moves: dict[str, dict] = {}          # story fields of the romantic actions
        self.scenes: dict[str, dict] = {}


@lru_cache(maxsize=1)
def sources() -> tuple[dict, str]:
    """All overlay files, parsed once, and their fingerprint."""
    digest, raw = hashlib.sha256(), {}
    for p in sorted([ROOT / "parameters.toml", *(f for d in FOLDERS for f in (ROOT / d).glob("*.toml"))]):
        text = p.read_bytes().replace(b"\r\n", b"\n")
        name = p.relative_to(ROOT).as_posix()
        digest.update(name.encode() + b"\0" + text + b"\0")
        try:
            raw[name] = tomllib.loads(text.decode("utf8"))
        except tomllib.TOMLDecodeError as e:
            raise ContentError([f"story_v03/{name}: {e}"]) from e
    return raw, digest.hexdigest()[:12]


def gather(raw: dict, key: str, folder: str = "") -> list[dict]:
    """Every record of one kind, in file order, with the layer of its folder as default status."""
    out = []
    for name, data in raw.items():
        if folder and not name.startswith(folder + "/"):
            continue
        for x in data.get(key, ()):
            out.append(dict(x, _file=name))
    return out


# Portraits of visitors, in the format the interface draws.
LOOK = {"skin": "#d9a47c", "hair": "#3b2620", "cloth": "#5b5f6e", "style": "curto", "face": "oval", "glasses": False, "extra": "nenhum"}
LOOKS = {
    "vit.dora": {"skin": "#d9a47c", "hair": "#2a1c18", "cloth": "#a5642b", "style": "cacheado_medio", "face": "oval"},
    "vit.silvia": {"skin": "#ecc6a6", "hair": "#5a3a28", "cloth": "#6a4a7a", "style": "chanel", "face": "longo"},
    "vit.olga": {"skin": "#8f5b3a", "hair": "#1d1a1e", "cloth": "#0f5f66", "style": "coque", "face": "quadrado"},
    "vit.jonas": {"skin": "#ecc6a6", "hair": "#b9b2a8", "cloth": "#5b6b3a", "style": "repartido", "face": "longo"},
    "vit.alvaro": {"skin": "#f0d3bd", "hair": "#b9b2a8", "cloth": "#3f5f8a", "style": "repartido", "face": "quadrado"},
    "vit.cecilia": {"skin": "#ecc6a6", "hair": "#3b2620", "cloth": "#0f5f66", "style": "curto", "face": "oval"},
    "vit.renato": {"skin": "#d9a47c", "hair": "#b9b2a8", "cloth": "#8a3a45", "style": "crespo_curto", "face": "redondo"},
}


# -- names -------------------------------------------------------------------------------------------------
def catalogue() -> dict[str, dict]:
    return {b["id"]: b for b in gather(sources()[0], "branch", "scenarios")}


def parse(scenario: str) -> tuple[str, ...]:
    """Branches named by a scenario, in canonical order. Raises ValueError with a readable reason."""
    name, _, rest = scenario.partition(":")
    if name != NAME:
        raise ValueError(f"unknown scenario {scenario!r}")
    known, wanted = catalogue(), [x.strip() for x in rest.split("+") if x.strip()]
    for b in wanted:
        if b not in known:
            raise ValueError(f"ramo desconhecido: {b}")
    out = sorted(set(wanted), key=list(known).index)
    for b in out:
        clash = [x for x in known[b].get("excludes", ()) if x in out]
        if clash:
            raise ValueError(f"os ramos {b} e {clash[0]} se contradizem")
        missing = [x for x in known[b].get("requires", ()) if x not in out]
        if missing:
            raise ValueError(f"o ramo {b} depende de {missing[0]}")
    return tuple(out)


def scenario(*branches: str) -> str:
    """Canonical name of a combination of branches."""
    out = parse(f"{NAME}:{'+'.join(branches)}")
    return f"{NAME}:{'+'.join(out)}" if out else NAME


# -- composing -----------------------------------------------------------------------------------------------
@lru_cache(maxsize=48)
def compose(branches: tuple[str, ...] = (), check: bool = True) -> Content:
    base, (raw, stamp) = load(), sources()
    c = copy.copy(base)
    s = c.story = Story()
    s.branches, s.catalogue = branches, catalogue()
    s.hash = f"{stamp}:{'+'.join(branches)}"
    c.hash = f"{base.hash}+{s.hash}"
    c.vits = {k: dict(v) for k, v in base.vits.items()}
    c.facts, c.seeds, c.places, c.houses = dict(base.facts), dict(base.seeds), dict(base.places), dict(base.houses)
    c.templates = dict(base.templates, memory=dict(base.templates["memory"]))
    c.param_meta = dict(base.param_meta)
    for p in raw["parameters.toml"]["param"]:
        c.param_meta[p["id"]] = dict(p, layer="historia")
    _actions(c, base, raw)

    s.lines = {x["id"]: x for x in gather(raw, "storyline", "approved")}
    for x in gather(raw, "place", "scenarios"):
        c.places[x["id"]] = x
    for f in gather(raw, "registry", "canon"):
        _fact(s, dict(f, canon_status="original"), base)
    for f in gather(raw, "fact"):
        _fact(s, f, base)
    s.phases = {x["id"]: x for x in gather(raw, "phase", "psychology")}
    s.testimonies = gather(raw, "testimony")
    chosen = [dict(s.catalogue[b]) for b in branches]
    for group, folder in (("tie", "relationships"), ("bond", "relationships"), ("memory", "memories"), ("person", "approved"), ("event", "historical_events"),
                          ("know", "secrets"), ("clue", "secrets"), ("orientation", "relationships"),
                          ("rhythm", "psychology"), ("awakening", "psychology")):
        for x in gather(raw, group, folder):
            _apply(c, s, group, x)
    s.reference = {k: [float(v["drives"].get(d, 0.0 if d == "romance" and v["age"] < 18 else 0.12)) for d in V.DRIVES] for k, v in c.vits.items()}
    s.roles = {roles.key(x["who"], x["text"]): x for x in gather(raw, "role", "memories")}
    s.standings = {x["who"]: x for x in gather(raw, "standing", "relationships")}
    s.horizons = {x["who"]: x for x in gather(raw, "horizon", "relationships")}
    s.chances = {x["id"]: x for x in gather(raw, "occasion", "scenarios")}
    pool = {x["id"]: x for x in gather(raw, "external", "scenarios")}
    for b in chosen:
        for group in PATCHES:
            for x in b.get(group, ()) if group != "params" else ([b["params"]] if "params" in b else ()):
                x = dict(x) if isinstance(x, dict) else x
                if isinstance(x, dict) and group != "params":
                    x.setdefault("branch", b["id"])
                    x.setdefault("status", "provisional")
                _apply(c, s, group, x, pool)
    gone = {x["id"] for b in chosen for x in b.get("drop_memory", ())}
    for x in gather(raw, "reading", "interpretations"):
        if any(m in x.get("basis", "") for m in gone):
            continue  # without the memory there is no personal reading, only the common one
        s.readings.setdefault(x["who"], {})[x["theme"]] = x
    s.themes = {x["id"]: x for x in gather(raw, "theme", "interpretations")}
    s.gossip = {x["who"]: x for x in gather(raw, "voice", "secrets")}
    for x in gather(raw, "allowance", "relationships"):
        s.pairs.add(T.pair(x["a"], x["b"]))
    s.biology = {x["child"]: list(x["parents"]) for x in gather(raw, "biology", "relationships")}
    phases.prepare(s)
    s.events.sort(key=lambda e: (-e["years"], e["id"]))
    for name, data in raw.items():
        if name.startswith("narrative_templates/"):
            for k, x in data.get("say", {}).items():
                s.templates[k] = {**s.templates.get(k, {}), **x} if isinstance(x, dict) and k in s.templates else x
            for k, x in data.get("style", {}).items():
                s.styles[k] = x
            for k, x in data.get("remember", {}).items():
                c.templates["memory"][k] = x
    s.lines_by = narrator.index(gather(raw, "line", "narrative_templates"))
    for x in gather(raw, "scene", "narrative_templates"):
        if not x.get("branches") or set(x["branches"]) & set(branches):
            if not set(x.get("unless", ())) & set(branches):
                s.scenes[x["id"]] = c.seeds[x["id"]] = _seed(x)
    if s.externals:
        _lodge(c, s, raw)
    if check:
        problems = validate(c) + inspect(c) + phases.inspect(c) + scenes.inspect(c) + narrator.inspect(c) + roles.inspect(c) + chances.inspect(c)
        if problems:
            raise ContentError(problems)
    return c


def _actions(c: Content, base: Content, raw: dict) -> None:
    """Romantic actions join the end of the list, so every index of version 0.2 stays where it was."""
    c.action_list, c.actions = list(base.action_list), dict(base.actions)
    solo, social = list(base.solo), [a for a in base.social if a.id not in ("flertar", "sair_juntos", "propor_acordo")]
    for x in gather(raw, "move", "relationships"):
        old = base.actions.get(x["id"])
        a = Action(x, old.ix if old else len(c.action_list), not x.get("solo", False))
        if old:
            c.action_list[old.ix] = a
        else:
            c.action_list.append(a)
        c.actions[a.id] = a
        c.story.moves[a.id] = x
        if x.get("solo"):
            solo.append(a)
    c.solo, c.social = solo, social
    c.tags = sorted({t for a in c.action_list for t in a.tags})


def _fact(s: Story, f: dict, base: Content) -> None:
    old = base.facts.get(f["fact_id"])
    if old:
        f = {"title": old["title"], "actual_truth": old["text"], "involved_characters": list(old["about"]), "known_by": [{"vit": v, "how": "origem"} for v in old["known_by"]], **f}
    s.facts[f["fact_id"]] = f


def _apply(c: Content, s: Story, group: str, x, pool: dict | None = None) -> None:
    if group == "fact":
        _fact(s, {**s.facts.get(x["fact_id"], {}), **x}, c)
    elif group == "tie":
        s.ties[T.pair(x["a"], x["b"])] = {**s.ties.get(T.pair(x["a"], x["b"]), {}), **x}
    elif group == "drop_tie":
        s.ties.pop(T.pair(x["a"], x["b"]), None)
    elif group == "bond":
        k = T.way(x["from"], x["to"])
        s.bonds[k] = {**s.bonds.get(k, {}), **x}
    elif group == "memory":
        s.memories.append(x)
    elif group == "drop_memory":
        s.memories = [m for m in s.memories if m.get("id") != x["id"]]
    elif group == "person":
        _person(c, s, x)
    elif group == "event":
        s.events.append(x)
    elif group == "know":
        s.know = [k for k in s.know if (k["vit"], k["fact"]) != (x["vit"], x["fact"])] + [x]
    elif group == "clue":
        s.clues.append(x)
    elif group == "drop_clue":
        s.clues = [k for k in s.clues if k["fact"] != x["fact"]]
    elif group == "drop_debt":
        c.personal_debts = [d for d in c.personal_debts if (d["debtor"], d["creditor"]) != (x["debtor"], x["creditor"])]
    elif group == "orientation":
        s.drawn[x["who"]] = {**s.drawn.get(x["who"], {}), **x}
    elif group == "rhythm":
        old = s.rhythms.get(x["who"], {})
        s.rhythms[x["who"]] = {**old, **x, "to": {k: {**old.get("to", {}).get(k, {}), **x.get("to", {}).get(k, {})} for k in {**old.get("to", {}), **x.get("to", {})}}}
    elif group == "phase":
        old = s.phases.get(x["id"], {})
        s.phases[x["id"]] = {**old, **{k: {**old[k], **z} if isinstance(z, dict) and isinstance(old.get(k), dict) else z for k, z in x.items()}}
    elif group == "drop_rhythm":
        s.rhythms.pop(x["who"], None)
    elif group == "awakening":
        k = T.way(x["who"], x["to"])
        s.awakenings[k] = {**s.awakenings.get(k, {}), **x}
    elif group == "drop_awakening":
        s.awakenings.pop(T.way(x["who"], x["to"]), None)
    elif group == "standing":
        s.standings[x["who"]] = {**s.standings.get(x["who"], {}), **x}
    elif group == "manner":
        s.manners[x["who"]] = {**s.manners.get(x["who"], {}), **x}
    elif group == "horizon":
        s.horizons[x["who"]] = {**s.horizons.get(x["who"], {}), **x}
    elif group == "occasion":
        s.chances[x["id"]] = {**s.chances.get(x["id"], {}), **x}
    elif group == "departure":
        s.departures.append(x)
    elif group == "flag":
        s.flags.append(x)
    elif group == "external":
        x = {**pool[x if isinstance(x, str) else x["id"]], **(x if isinstance(x, dict) else {})}
        s.externals[x["id"]] = x
        s.drawn[x["id"]] = {"who": x["id"], "to": x.get("drawn_to", []), "canon": "provisional", "basis": "Pessoa de fora, só neste cenário"}
    elif group == "params":
        for k, v in x.items():
            c.param_meta[k] = dict(c.param_meta[k], value=v)


def _person(c: Content, s: Story, x: dict) -> None:
    """Change the initial temperament of somebody, keeping what it was and why it changed."""
    raw, before = c.vits[x["who"]], {}
    for group in ("traits", "drives", "self_image"):
        if group in x:
            before[group] = {k: raw[group].get(k) for k in x[group]}
            raw[group] = {**raw[group], **x[group]}
    for key in ("fear", "want"):
        if key in x:
            raw[key] = list(raw[key]) + list(x[key])
    if "wallet" in x:
        before["wallet"] = raw["money"]["wallet"]
        raw["money"] = dict(raw["money"], wallet=x["wallet"])
    if "text" in x:
        raw.update(x["text"])
    s.people.append(dict(x, before=before))


def _seed(x: dict) -> dict:
    """A story scene in the shape the director already understands."""
    return {"status": "implementada", "guests": [], "houses": [], "when": [], "lead_h": 3, "opening": "", "absence": "", "retry_days": 2, **x}


def _lodge(c: Content, s: Story, raw: dict) -> None:
    """People from outside live in a boarding house that only exists in scenarios that need it."""
    house = next(x for x in gather(raw, "house", "scenarios"))
    c.houses[house["id"]] = dict(house, phones=[e for e, x in s.externals.items() if x.get("phone", True)])
    for vid, x in s.externals.items():
        c.vits[vid] = _stranger(vid, x, house["id"])


def _stranger(vid: str, x: dict, house: str) -> dict:
    """Fill the many fields a full citizen has, from the few that matter for a visitor."""
    blank = {"parents": [], "bonds": {}, "fear": [], "want": [], "milestone": [], "allergies": [], "politics": {k: 0.0 for k in V.POLITICS} | {"openness": 0.6, "engagement": 0.1},
             "faith": {"community": "", "conviction": 0.1, "practice": 0.0, "authority": 0.2, "tolerance": 0.8}, "body": {k: 0.5 for k in V.BODY},
             "self_image": {k: 0.5 for k in V.IMAGE}, "project": {"name": "resolver o que veio resolver", "drives": {"autonomy": 0.6, "competence": 0.4}},
             "money": {"wallet": 60}, "education": "não informada", "aspiration": "não informada", "contradiction": "não informada", "hook": "não informado",
             "humor": "não informado", "voice": "não informada", "secret": "não informado", "public": x.get("bio", ""), "absent_parent": "fora do elenco"}
    y = {**blank, **{k: v for k, v in x.items() if not k.startswith("_")}, "id": vid, "house": house}
    y["look"] = {**LOOK, **LOOKS.get(vid, {}), **x.get("look", {})}
    y["traits"] = {k: x["traits"].get(k, 0.5) for k in V.TRAITS}
    y["drives"] = {k: x["drives"].get(k, 0.15) for k in V.DRIVES}
    y["memory"] = [{"text": m["text"], "days_ago": round(m["years"] * 365.25), "valence": m["pos"] - m["neg"], "importance": m["importance"], "about": m.get("about", []), "tags": m.get("tags", [])}
                   for m in x.get("past", ())]
    while len(y["memory"]) < 3:
        y["memory"].append({"text": "Desci do trem com uma mala e um endereço.", "days_ago": 1, "valence": 0.1, "importance": 0.2, "about": [], "tags": ["viagem"]})
    return y


# -- checking ---------------------------------------------------------------------------------------------------
def related(c: Content, a: str, b: str) -> bool:
    """Common ancestors within three generations, known to the characters or not. Same rule as ``hooks.blood``."""
    def roots(x):
        out, layer = {x}, [x]
        for _ in range(3):
            layer = [p for y in layer for p in (*c.story.biology.get(y, ()), *c.vits.get(y, {}).get("parents", ()))]
            out.update(layer)
        return out
    return bool(roots(a) & roots(b))


def inspect(c: Content) -> list[str]:
    """Consistency of the story itself: chronology, ages, sources, knowledge and genealogy."""
    from .echo import THEMES_USED
    s, bad, vits = c.story, [], c.vits

    def person(where, vid):
        if vid not in vits:
            bad.append(f"{where}: pessoa desconhecida '{vid}'")
            return False
        return True

    for fid, f in s.facts.items():
        for k in FACT_FIELDS:
            if k not in f:
                bad.append(f"{fid}: falta o campo '{k}'")
        if f.get("canon_status") not in T.STATUS:
            bad.append(f"{fid}: situação de cânone inválida")
        for v in f.get("involved_characters", ()):
            person(fid, v)
        for group in ("known_by", "suspected_by", "believed_by"):
            for k in f.get(group, ()):
                person(fid, k["vit"])
        if f.get("canon_status") in ("original", "approved") and "proposta" in str(f.get("authorial_source", "")).lower():
            bad.append(f"{fid}: proposta da equipe marcada como {f['canon_status']}")
    for vid, v in vits.items():
        if v["age"] >= 18 and not set(s.drawn.get(vid, {"to": ["?"]})["to"]) <= {"f", "m"}:
            bad.append(f"{vid}: falta dizer a orientação, ou dizer que ela não foi declarada")
    for k in s.know:
        person("conhecimento", k["vit"])
        if k["fact"] not in s.facts:
            bad.append(f"conhecimento: fato desconhecido '{k['fact']}'")
        if not k.get("how"):
            bad.append(f"conhecimento de {k['vit']} sobre {k['fact']} sem origem")
    for key, t in s.ties.items():
        if not (person("laço", t["a"]) and person("laço", t["b"])):
            continue
        young = min(vits[t["a"]]["age"], vits[t["b"]]["age"])
        if young - t.get("years", 0) < 18:
            bad.append(f"laço {key}: começou antes dos 18 anos de alguém")
        if related(c, t["a"], t["b"]):
            bad.append(f"laço {key}: parentes biológicos nunca formam par, saibam ou não")
        if t["kind"] not in T.TIE_PT:
            bad.append(f"laço {key}: tipo desconhecido '{t['kind']}'")
        if t.get("climate", T.STABLE) not in T.CLIMATES:
            bad.append(f"laço {key}: clima desconhecido")
    for key, b in s.bonds.items():
        if not (person("vínculo", b["from"]) and person("vínculo", b["to"])):
            continue
        for k, x in b.items():
            if k in T.BOND_IX and not 0 <= x <= 1 or k in V.REL_IX and not -1 <= x <= 1:
                bad.append(f"vínculo {key}.{k}: {x} fora dos limites")
        if min(vits[b["from"]]["age"], vits[b["to"]]["age"]) < 18 and any(b.get(k) for k in ("attraction", "desire", "novelty", "commitment", "hope", "jealousy")):
            bad.append(f"vínculo {key}: dimensão amorosa envolvendo menor")
        if any(b.get(k) for k in ("attraction", "desire", "commitment", "hope", "jealousy")) and related(c, b["from"], b["to"]):
            bad.append(f"vínculo {key}: dimensão amorosa entre parentes biológicos")
    for t in s.testimonies:
        where = f"relato de {t.get('who')} sobre {t.get('fact')}"
        bad += [f"{where}: falta '{k}'" for k in ("happened", "remembers", "believes", "corroborated", "withholds", "meaning", "gaps", "basis") if not t.get(k)]
        if t.get("fact") not in s.facts or person(where, t.get("who")) and t["who"] not in s.facts[t["fact"]].get("involved_characters", ()):
            bad.append(f"{where}: fato desconhecido ou pessoa que não esteve nele")
    for key, k in s.awakenings.items():
        if related(c, k["who"], k["to"]):
            bad.append(f"atração {key}: parentes biológicos")
    for m in s.memories:
        where = f"memória de {m['who']}: {m['text'][:36]}"
        if not person(where, m["who"]):
            continue
        for v in m.get("about", ()):
            person(where, v)
        ago = m.get("years", 0) + m.get("days", 0) / 365.25
        if ago > vits[m["who"]]["age"] - 4:
            bad.append(f"{where}: anterior à idade de quem lembra")
        for v in m.get("about", ()):
            if v in vits and ago > vits[v]["age"] + 0.5:
                bad.append(f"{where}: {v} ainda não tinha nascido")
        if m.get("cat") and m["cat"] not in T.CATEGORIES:
            bad.append(f"{where}: categoria desconhecida '{m['cat']}'")
        if m.get("cat") in ("primeiro_amor", "segredo_a_dois") and vits[m["who"]]["age"] - ago < 18:
            bad.append(f"{where}: romance antes da idade adulta")
        if "pos" not in m or "neg" not in m:
            bad.append(f"{where}: falta o lado bom ou o lado ruim")
        if not m.get("basis"):
            bad.append(f"{where}: sem fonte")
    for e in s.events:
        for v in e.get("who", ()):
            if person(e["id"], v) and vits[v]["age"] < e["years"] - 0.5:
                bad.append(f"evento {e['id']}: {v} ainda não tinha nascido")
    for child, parents in s.biology.items():
        for p in parents:
            if p in vits and child in vits and vits[p]["age"] - vits[child]["age"] < 15:
                bad.append(f"parentesco biológico implausível: {p} e {child}")
    for who, group in s.readings.items():
        person("leitura", who)
        for theme in group:
            if theme not in s.themes:
                bad.append(f"leitura de {who}: tema desconhecido '{theme}'")
    for theme in THEMES_USED:
        if theme not in s.themes:
            bad.append(f"falta descrever o tema '{theme}'")
    for sid, x in s.scenes.items():
        if x.get("line") not in s.lines:
            bad.append(f"cena {sid}: linha de história desconhecida")
        romantic = [st["actor"] for st in x["stage"]] if x.get("romance") else []
        if any(vits[v]["age"] < 18 for v in romantic if v in vits):
            bad.append(f"cena {sid}: menor de idade em cena romântica")
    for b in s.catalogue.values():
        if b.get("line") not in s.lines:
            bad.append(f"ramo {b['id']}: linha de história desconhecida")
        if b.get("kind", "ramo") not in KINDS:
            bad.append(f"ramo {b['id']}: tipo desconhecido")
        for x in (*b.get("excludes", ()), *b.get("requires", ())):
            if x not in s.catalogue:
                bad.append(f"ramo {b['id']}: referência a '{x}', que não existe")
        for k in b:
            if k not in ("id", "line", "title", "kind", "question", "changes", "excludes", "requires", "risk", "_file", "note", "drivers", "clash", "chance", "sameness", *PATCHES):
                bad.append(f"ramo {b['id']}: campo desconhecido '{k}'")
    return bad
