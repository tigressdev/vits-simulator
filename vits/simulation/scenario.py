"""Builds worlds: the authored city, synthetic cities of any size, and controlled variations.

A synthetic city is described by a short text ("sintetica:300") that is saved with the state,
so its derived content can be rebuilt exactly when a snapshot is loaded.
"""
from __future__ import annotations

import copy
from functools import lru_cache

from .. import vocab as V
from ..biology import genetics
from ..content import Content, cents, load
from ..economy import household
from ..psychology import traits as T
from ..psychology.emotions import USUAL
from ..psychology.memory import learn, remember
from ..society import relations
from . import engine
from .clock import DAY, START
from .distributions import categorical
from .rng import RngHub
from .world import House, Vit, World, new_stats

AUTHORED = "porto_da_lua"
STORY = "v03"                  # the same city with the relationship layer and its branches
KIN = {"affection": 0.55, "trust": 0.50, "familiarity": 0.90, "respect": 0.40, "resentment": 0.05}
UNSPECIFIED_DRIVE = 0.12
UNDATED_UNION = 3650 / 365.25  # years
PORTRAIT = {"skin": ("#f0d3bd", "#ecc6a6", "#d9a47c", "#b97f57", "#8f5b3a", "#6b4029"), "hair": ("#2a1c18", "#3b2620", "#5a3a28", "#8a5a34", "#b9b2a8", "#1d1a1e"),
            "cloth": ("#8a3a45", "#0f5f66", "#a5642b", "#3f5f8a", "#5b6b3a", "#6a4a7a"), "style": ("curto", "repartido", "rabo", "coque", "crespo_curto", "cacheado_medio", "liso_longo", "chanel"),
            "face": ("oval", "redondo", "longo", "quadrado")}


def build(seed: int = 0, mode: str = "deep", scenario: str = AUTHORED, overrides: dict | None = None, switches: dict | None = None,
          content: Content | None = None, tweak=None, trace: int = 2) -> World:
    """Create and open a world at day 1, 06:00. ``tweak(world)`` runs before the first decision."""
    w = World(seed, mode, overrides, switches, content or content_for(scenario))
    w.scenario, w.trace = scenario, trace
    w.origin = {"seed": int(seed), "mode": mode, "scenario": scenario, "overrides": dict(overrides or {}), "switches": dict(switches or {}), "trace": trace}
    w.rng.day = 1
    w.politics = {"fee": w.p.station_fee, "state": "campanha", "stall_rent": 0.0}
    for inst in w.content.institutions.values():
        deposit(w, inst["id"], cents(inst["cash"]))
    for hid, info in w.content.houses.items():
        furnish(w, hid, info, [x["id"] for x in w.content.vits.values() if x["house"] == hid])
    for raw in w.content.vits.values():
        person(w, raw)
    for v in w.vits.values():
        T.refresh(w, v)
    w._index()
    for raw in w.content.vits.values():
        background(w, raw)
    for v in w.vits.values():
        v.emotions, v.emo_t = list(v._cache.baseline), START
    commitments(w)
    if w.content.story is not None:
        from ..story.state import open_story
        open_story(w)
    if tweak:
        tweak(w)
        for v in w.vits.values():
            T.refresh(w, v)
        w._index()
    engine.open_world(w)
    if w.story is not None:
        from ..story.state import begin
        begin(w)
    return w


def deposit(w, account: str, amount: int) -> None:
    if amount > 0:
        w.ledger.post(w.time, "ext.abertura", account, amount, "saldo inicial", "saldo inicial")


def furnish(w, hid: str, info: dict, members: list[str]) -> None:
    h = w.houses[hid] = House(hid, members)
    deposit(w, hid, cents(info["cash"]))
    h.pantry = float(info["pantry"])
    h.tidy = 55.0 + 35.0 * w.rng.fixed("arrumacao", hid)
    for o in info["objects"]:
        for _ in range(o["n"]):
            household.add_thing(w, h, o["type"], o.get("wear", 0.15))
    for d in info["debts"]:
        household.owe(w, hid, d["creditor"], cents(d["amount"]), d["reason"], d["due_in_days"], "inicial")
    w.couples += [list(c) for c in info.get("couples", ())]


def person(w, raw: dict) -> Vit:
    """Turn an authored (or generated) record into simulation state."""
    v = Vit.__new__(Vit)
    v.id, v.name, v.house, v.home, v.age = raw["id"], raw["name"], raw["house"], raw["house"], raw["age"]
    v.parents = list(raw["parents"])
    text = ("gender", "role", "education", "voice", "bio", "public", "secret", "contradiction", "hook", "humor", "aspiration", "look", "v01", "absent_parent")
    v.card = {k: raw[k] for k in text if k in raw}
    v.card["notes"] = {o: b["note"] for o, b in raw["bonds"].items() if "note" in b}
    v.traits = [float(raw["traits"][k]) for k in V.TRAITS]
    v.drives = [float(raw["drives"].get(k, 0.0 if k == "romance" and v.age < 18 else UNSPECIFIED_DRIVE)) for k in V.DRIVES]
    v.traits0, v.drives0 = list(v.traits), list(v.drives)
    v.body = [float(raw["body"][k]) for k in V.BODY]
    v.allergies, v.diet = list(raw.get("allergies", ())), raw.get("diet", "")
    draw = lambda what, k: w.rng.fixed(what, v.id, k)  # noqa: E731 - tiny local shorthand
    v.satiation, v.sat_t = [0.45 * draw("saciedade", k) for k in V.DRIVES], START
    lo = {"hunger": 46, "energy": 78, "hygiene": 48, "bladder": 34, "social": 46, "fun": 44}
    v.needs = [lo[k] + 20.0 * draw("inicio", k) for k in V.NEEDS]
    v.needs_t, v.gain, v.effort, v.asleep, v.sleep_tau = START, None, 0.0, False, 1.0
    v.emotions, v.emo_t, v.expect = [0.5] * len(V.EMOTIONS), START, list(USUAL)
    v.rel, v.met, v.memories, v.knows, v.habits, v.last, v.clocks, v.urges = {}, {}, [], {}, {}, {}, {}, {}
    v.place, v.act, v.ready_at, v.appointments, v.queue = v.home, None, 0, [], []
    v.self_image = [float(raw["self_image"][k]) for k in V.IMAGE]
    v.politics = dict(raw["politics"]) if v.age >= 18 else {}
    v.behaviour, v.views = [], {}
    v.fears = [dict(f) for f in raw["fear"]]
    v.wants = [{"key": "autoral", "text": x["text"], "match": x["match"], "weight": x["weight"], "src": "autoral", "born": START, "until": START + 45 * DAY}
               for x in raw["want"]]
    v.milestones = [{"text": m["text"], "when": m["when"], "done": 0} for m in raw["milestone"]]
    v.project = {"name": raw["project"]["name"], "drives": raw["project"]["drives"], "progress": round(0.08 + 0.3 * draw("projeto", "avanco"), 4), "sessions": 0}
    v.faith = dict(raw["faith"])
    v.stance, v.voted = [0.0, 0.0, 0.0] if v.politics else [], ""
    job = raw.get("job")
    v.job = dict(job, wage=cents(job["wage"]), active=True) if job else None
    v.pension = cents(raw.get("pension", 0))
    family = v.drives[V.DRIVE_IX["family"]]
    v.share = round(0.30 + 0.45 * family + (0.10 if v.age >= 30 else 0.0), 4) if v.age >= 18 else 0.0
    v.vitcoin = round(raw["money"].get("vitcoin", 0) * 1000)
    v.phone = v.id in w.content.houses[v.house]["phones"]
    v.stats, v.log, v.awake_since, v._cache = new_stats(), [], START, None
    from ..psychology.selfimage import initial_behaviour
    v.behaviour = initial_behaviour(v)
    w.vits[v.id] = v
    deposit(w, v.id, cents(raw["money"]["wallet"]))
    return v


def _kin_default(age_a: int, age_b: int) -> list[float]:
    r = [KIN.get(k, 0.0) for k in V.RELATION]
    if age_b < 13:
        r[V.AFFECTION] += 0.12
    return r


def background(w, raw: dict) -> None:
    """Bonds, first meetings, memories and what each person already knows."""
    v = w.vits[raw["id"]]
    for other in w.houses[v.house].members:
        if other != v.id:
            v.rel[other] = _kin_default(v.age, w.vits[other].age)
    for other, dims in raw["bonds"].items():
        r = v.rel.setdefault(other, [0.0, 0.05, 0.0, 0.0, 0.15, 0.0, 0.25])
        for k, x in dims.items():
            if k != "note":
                r[V.REL_IX[k]] = float(x)
        back = w.content.vits[other]["bonds"]
        if v.id not in back and w.vits[other].house != v.house:
            # nobody is known by a stranger: the unwritten side exists, milder and explicit
            w.vits[other].rel.setdefault(v.id, [0.35 * max(0.0, r[0]), 0.15, 0.0, 0.0, 0.15, 0.0, round(0.75 * r[V.FAMILIARITY], 3)])
    for m in raw["memory"]:
        when = START - m["days_ago"] * DAY
        v.memories.append({"id": w.new_id(), "event": None, "t": when, "text": m["text"], "about": [x for x in m["about"] if x != v.id], "wit": [],
                           "val": m["valence"], "imp": m["importance"], "conf": 1.0, "tags": list(m["tags"]), "act": "historia", "src": "autoral", "n": 0, "last": when})
    for fid, f in w.content.facts.items():
        if v.id in f["known_by"]:
            learn(w, v, fid, 1.0, "origem")
            v.knows[fid]["told"] = [x for x in f["known_by"] if x != v.id]


def commitments(w) -> None:
    for v in w.vits.values():
        for other, r in v.rel.items():
            near = w.vits[other].home == v.home
            days = 0.4 if near else 1 + 8 * w.rng.fixed("ultimo_contato", *sorted((v.id, other)))
            v.met[other] = [START - round(days * DAY), round(30 * r[V.FAMILIARITY])]
    for a, b in w.couples:
        union = w.content.unions.get(tuple(sorted((a, b))))
        years = union["years"] if union else UNDATED_UNION  # couples of generated cities have no written history
        w.agreements.append({"a": a, "b": b, "kind": "exclusivo", "since": START - round(years * 365.25) * DAY})
    for d in w.content.personal_debts:
        if d["debtor"] in w.vits:
            household.owe(w, d["debtor"], d["creditor"], cents(d["amount"]), d["reason"], d["due_in_days"], "pessoal")


# -- synthetic cities ---------------------------------------------------------------------------------------
_A = ("Al", "Ber", "Ca", "Do", "Eli", "Fa", "Gui", "He", "Ira", "Jo", "Lau", "Mi", "Na", "Ode", "Pe", "Ra", "Sa", "Ta", "Ul", "Va", "Xi", "Ze")
_B = ("ra", "li", "mo", "no", "ce", "di", "gu", "la", "be", "ri", "ta", "vi")
_C = ("na", "do", "ia", "to", "el", "sa", "nis", "ra", "mir", "ca", "l", "r")


def _name(n: int) -> str:
    a, b, c = _A[n % 22], _B[(n // 22 + n * 5) % 12], _C[(n // 264 + n * 7) % 12]
    return a + b + c


def _jobs(base: Content) -> list[dict]:
    seen, out = set(), []
    for v in base.vits.values():
        j = v.get("job")
        if j and not j.get("campaigner") and j["title"] not in seen:
            seen.add(j["title"])
            out.append(j)
    return out


@lru_cache(maxsize=8)
def content_for(scenario: str) -> Content:
    """The content of a scenario. Synthetic ones extend the authored world with generated people."""
    if scenario == AUTHORED:
        return load()
    kind, _, rest = scenario.partition(":")
    if kind == STORY:
        from ..story import overlay
        return overlay.compose(overlay.parse(scenario))
    if kind != "sintetica":
        raise ValueError(f"unknown scenario {scenario!r}")
    n, _, city = rest.partition("/")
    return synthetic(int(n), int(city or 0))


def synthetic(n: int, city: int = 0) -> Content:
    """A generated population in households. Same rules, no authored story."""
    base = load()
    c = copy.copy(base)
    c.hash = f"{base.hash}+{n}/{city}"
    c.places = {k: p for k, p in base.places.items() if p["kind"] != "home"}
    c.houses, c.vits, c.facts, c.seeds, c.personal_debts, c.unions = {}, {}, {}, {}, [], {}
    c.institutions = {k: dict(i) for k, i in base.institutions.items()}
    rng = RngHub(10_000_019 * (city + 1) + n)
    rng.day = 1
    copula, jobs = T.make_copula(base), _jobs(base)
    faiths = [k for k, i in base.institutions.items() if i["kind"] == "comunidade"] + [""]
    payroll: dict[str, float] = {}
    latents: dict[str, list[float]] = {}
    count, h = 0, 0
    while count < n:
        h += 1
        hid = f"casa.s{h:04d}"
        u = lambda what, who=hid: rng.uniform(what, who)  # noqa: E731
        size = min(n - count, 1 + categorical(u("tamanho"), (0.14, 0.24, 0.24, 0.22, 0.10, 0.06)))
        parents = 1 if size == 1 or u("familia") < 0.3 else 2
        base_age = 26 + int(34 * u("idade"))
        ages = [base_age, base_age + int(9 * u("idade")) - 4][:parents]
        for _ in range(size - parents):
            ages.append(max(1, min(base_age - 19, int(1 + 24 * u("idade")))) if u("filho") < 0.85 or base_age < 40 else base_age + 24 + int(8 * u("idade")))
        ids = [f"vit.s{count + i + 1:05d}" for i in range(size)]
        rich = u("riqueza")
        c.places[hid] = {"id": hid, "loc": f"na casa {h}", "name": f"Casa {h}", "short": f"Casa {h}", "kind": "home", "x": round(8 + 84 * u("x")), "y": round(8 + 60 * u("y")),
                         "noise": round(u("barulho"), 2)}
        beds = [{"type": "cama_premium" if rich > 0.7 else "cama_basica", "n": size, "wear": 0.3}]
        c.houses[hid] = {"id": hid, "name": f"da casa {h}", "order": h, "title": f"Casa {h}", "cash": round(15 + 400 * rich ** 3), "pantry": 2 * size, "fixed": round(2.5 + 1.6 * size + 8 * rich ** 3, 1),
                         "property_value": round(300 + 2500 * rich ** 2), "debts": [], "phones": [x for x, a in zip(ids, ages) if a >= 12 and u("telefone", x) < 0.8],
                         "couples": [ids[:2]] if parents == 2 else [], "colors": {"main": "#6b6257", "soft": "#e6ded2", "ink": "#2f2a25", "accent": "#b8863e"}, "crest": "varanda",
                         "objects": beds + [{"type": k, "n": m, "wear": 0.4} for k, m in (("geladeira", 1), ("fogao", 1), ("vaso", 1 + size // 4), ("chuveiro", 1), ("sofa", 1), ("mesa_jantar", 1), ("estante", 1))]
                         + ([{"type": "televisao", "n": 1, "wear": 0.3}] if rich > 0.3 else [])}
        for i, (vid, age) in enumerate(zip(ids, ages)):
            child = i >= parents and age < base_age
            traits = T.synthetic_traits(rng, base, vid, copula)
            drives = T.synthetic_drives(rng, base, vid, traits, age < 18)
            body, latents[vid] = genetics.make_body(rng, base.registry, vid, hid, [latents[x] for x in ids[:parents]] if child else [])
            community = faiths[int(rng.uniform("comunidade", vid) * len(faiths))]
            raw = {"id": vid, "name": _name(count + i), "house": hid, "age": age, "parents": ids[:parents] if child else [], "gender": "f" if rng.uniform("grafia", vid) < 0.5 else "m",
                   "role": "morador de cidade sintética", "traits": dict(zip(V.TRAITS, traits)), "drives": dict(zip(V.DRIVES, drives)), "body": dict(zip(V.BODY, body)),
                   "self_image": {k: 0.25 + 0.5 * rng.uniform("autoimagem", vid) for k in V.IMAGE}, "fear": [], "want": [], "milestone": [], "memory": [], "bonds": {},
                   "project": {"name": "um projeto próprio", "drives": {V.DRIVES[max(range(17), key=drives.__getitem__)]: 0.7}}, "money": {"wallet": round(3 + 60 * rich * rng.uniform("bolso", vid), 2)},
                   "faith": {"community": community, "conviction": rng.uniform("fe", vid), "practice": rng.uniform("fe", vid), "authority": rng.uniform("fe", vid), "tolerance": 0.3 + 0.7 * rng.uniform("fe", vid)},
                   "look": {k: v[int(rng.uniform("retrato", vid) * len(v))] for k, v in PORTRAIT.items()}}
            if age >= 18:
                raw["politics"] = {k: round(2 * rng.uniform("politica", vid) - 1, 3) for k in ("property", "distribution", "regime", "culture")} | {
                    "openness": rng.uniform("politica", vid), "engagement": rng.uniform("politica", vid)}
                if age >= 66:
                    raw["pension"] = 5.0
                elif rng.uniform("emprego", vid) < 0.75:
                    j = dict(jobs[int(rng.uniform("cargo", vid) * len(jobs))])
                    if j["place"].startswith("casa."):  # craftspeople work in their own home
                        j["place"] = hid
                    raw["job"] = j
                    payroll[j["employer"]] = payroll.get(j["employer"], 0.0) + j["wage"] * len(j["days"])
            c.vits[vid] = raw
        count += size
    for k, week in payroll.items():
        if k in c.institutions:  # revenue scales with staff, otherwise a larger city would be bankrupt by construction
            c.institutions[k]["revenue"] = round(1.10 * week / 5, 1)
            c.institutions[k]["cash"] = round(week, 1)
    _acquaintances(c, rng)
    return c


def _acquaintances(c: Content, rng: RngHub) -> None:
    """Sparse social graph: about eight acquaintances per person, more likely among neighbours."""
    ids = list(c.vits)
    n = len(ids)
    for i, a in enumerate(ids):
        for _ in range(4):
            step = int(1 + (n - 1) * rng.uniform("vizinho", a) ** 3)
            b = ids[(i + step) % n]
            if c.vits[a]["house"] == c.vits[b]["house"] or b in c.vits[a]["bonds"]:
                continue
            fam = round(0.25 + 0.45 * rng.uniform("vizinho", a), 3)
            for x, y in ((a, b), (b, a)):
                c.vits[x]["bonds"][y] = {"affection": round(0.9 * rng.uniform("vinculo", x) - 0.2, 3), "trust": round(0.6 * rng.uniform("vinculo", x), 3), "familiarity": fam,
                                         "respect": round(0.5 * rng.uniform("vinculo", x), 3)}


__all__ = ["build", "content_for", "synthetic", "AUTHORED", "remember", "relations"]
