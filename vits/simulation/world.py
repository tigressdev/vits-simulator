"""Canonical simulation state, shared by Lite, Deep, the API and the experiments.

Only plain data lives here. Rules live in the subject packages (psychology, economy, ...),
which receive the ``World`` and act on it. Everything that can influence the future is part
of ``to_dict``; caches that can be recomputed are rebuilt by ``refresh`` after loading.
"""
from __future__ import annotations

from bisect import bisect_left, insort

from .. import vocab as V
from ..content import Content, load
from ..economy.ledger import Ledger
from .clock import START
from .rng import RngHub
from .scheduler import Agenda

SCHEMA = 2

# Each Deep effect can be switched off on its own; Lite is one documented combination.
FEATURES = {
    "drives": "17 motivações em competição, com saciedade. Desligado: só as três maiores, sem saciedade.",
    "emotions": "Estados psicológicos mudam e influenciam escolhas.",
    "memory": "Lembranças episódicas influenciam escolhas e respostas.",
    "impulses": "Impulsos com relógio de Weibull.",
    "relations": "Sete dimensões por vínculo. Desligado: só afeto e familiaridade mudam.",
    "habits": "Aprendizado com o resultado das próprias ações.",
    "wants": "Desejos e medos atuais pesam na escolha.",
    "gossip": "Segredos e novidades circulam entre pessoas.",
    "influence": "Conversas e assembleias mudam posições políticas.",
    "self_image": "Autoimagem, comportamento e imagem pública evoluem separados.",
    "development": "Traços e motivações mudam com experiências marcantes.",
    "sleep_noise": "Barulho e estresse alteram o sono de quem é sensível.",
    "variability": "Temperatura plena, exploração e oscilações de duração. Desligado: variabilidade reduzida.",
}
LITE = {k: False for k in FEATURES}
DEEP = {k: True for k in FEATURES}


class Params:
    """Model coefficients as attributes. Overrides are explicit and saved with the state."""

    def __init__(self, content: Content, overrides: dict | None = None):
        self.overrides = dict(overrides or {})
        for name, meta in content.param_meta.items():
            setattr(self, name, float(self.overrides.get(name, meta["value"])))
        unknown = [k for k in self.overrides if k not in content.param_meta]
        if unknown:
            raise ValueError(f"unknown parameters: {unknown}")


class _Plain:
    """Slots-based record with symmetrical dict conversion."""
    __slots__ = ()

    def to_dict(self) -> dict:
        return {k: getattr(self, k) for k in self.__slots__}

    @classmethod
    def from_dict(cls, d: dict):
        o = cls.__new__(cls)
        for k in cls.__slots__:
            setattr(o, k, d[k])
        return o


class Thing(_Plain):
    """A physical object with price, wear and simultaneous users."""
    __slots__ = ("id", "type", "wear_h", "fail_h", "broken", "users", "owner", "bought")

    def __init__(self, id: int, type: str, fail_h: float, wear_h: float = 0.0, owner: str = "", bought: int = 0):
        self.id, self.type, self.fail_h, self.wear_h = id, type, fail_h, wear_h
        self.broken, self.users, self.owner, self.bought = False, [], owner, bought


class House(_Plain):
    __slots__ = ("id", "members", "residents", "things", "pantry", "portions", "dish", "dish_day", "tidy", "tidy_t", "beds",
                 "crisis_days", "last_crisis", "expected_cost", "history")

    def __init__(self, id: str, members: list[str]):
        self.id, self.members, self.residents = id, members, list(members)
        self.things: list[Thing] = []
        self.pantry, self.portions, self.dish, self.dish_day = 0.0, 0, "", 0
        self.tidy, self.tidy_t = 70.0, START
        self.beds: dict[str, int] = {}
        self.crisis_days, self.last_crisis, self.expected_cost = 0, -99, 0
        self.history: list[list] = []  # [day, cash, pantry, open debt]

    def to_dict(self):
        return dict(super().to_dict(), things=[t.to_dict() for t in self.things])

    @classmethod
    def from_dict(cls, d):
        h = super().from_dict(d)
        h.things = [Thing.from_dict(t) for t in d["things"]]
        return h


class Act(_Plain):
    """An activity in progress. Joint activities list every participant, initiator first."""
    __slots__ = ("id", "key", "vits", "place", "thing", "house", "start", "end", "nominal", "event", "info", "phase")

    def __init__(self, id, key, vits, place, start, end, nominal, info, phase="act", thing=None, house=""):
        self.id, self.key, self.vits, self.place = id, key, vits, place
        self.start, self.end, self.nominal, self.info, self.phase = start, end, nominal, info, phase
        self.thing, self.house, self.event = thing, house, None


STRANGER = (0.0, 0.05, 0.0, 0.0, 0.1, 0.0, 0.0)


def new_stats() -> dict:
    """Counters and integrals used by reports. No rule reads them to decide anything."""
    return {"need": [0.0] * 6, "low": [0.0] * 6, "clock": 0, "n": {}, "min": {}, "got": {}, "sleep": 0, "nights": [], "work": 0, "earned": 0,
            "lessons": [], "urges": {}, "met": 0, "refused": 0, "asked": 0, "accepted": 0, "closed_doors": 0, "accidents": 0, "collapses": 0,
            "breaches": 0, "decisions": 0, "entropy": 0.0, "best": 0, "surprise": 0, "same": 0, "prev": "", "school": 0, "speeches": 0, "woken": 0, "projects": []}


class Vit(_Plain):
    """One simulated person. ``card`` holds authored or generated text and never drives behaviour."""
    __slots__ = (
        "id", "name", "house", "home", "age", "parents", "card",
        "traits", "traits0", "drives", "drives0", "satiation", "sat_t", "body", "allergies", "diet",
        "needs", "needs_t", "gain", "effort", "asleep", "sleep_tau",
        "emotions", "emo_t", "expect", "rel", "met", "memories", "knows", "habits", "last", "clocks", "urges",
        "place", "act", "ready_at", "appointments", "queue",
        "self_image", "behaviour", "views", "fears", "wants", "milestones", "project",
        "faith", "politics", "stance", "voted", "job", "pension", "share", "vitcoin", "phone",
        "stats", "log", "awake_since",
        "_cache",  # derived values, rebuilt by refresh()
    )

    def to_dict(self):
        d = {k: getattr(self, k) for k in self.__slots__ if k != "_cache"}
        d["clocks"] = {k: c.to_list() for k, c in self.clocks.items()}
        return d

    @classmethod
    def from_dict(cls, d):
        from .hazard import HazardClock
        v = cls.__new__(cls)
        for k in cls.__slots__:
            if k != "_cache":
                setattr(v, k, d[k])
        v.clocks = {k: HazardClock.from_list(c) for k, c in d["clocks"].items()}
        v._cache = None
        return v

    @property
    def adult(self) -> bool:
        return self.age >= 18

    def rel_to(self, other: str):
        """Directed bond, for reading. Strangers are neutral and unfamiliar."""
        return self.rel.get(other, STRANGER)

    def bond(self, other: str) -> list[float]:
        """Directed bond, for writing: creates it the first time two people matter to each other."""
        r = self.rel.get(other)
        if r is None:
            r = self.rel[other] = list(STRANGER)
        return r


class World:
    """All state plus the shared services (content, parameters, random streams, agenda)."""

    PLAIN = ("time", "mode", "autonomy", "focus", "scenario", "trace", "strategy", "flags", "public", "facts", "politics", "city",
             "scenes", "gatherings", "debts", "agreements", "couples", "chronicle", "pending", "commands", "next_id", "market",
             "stats", "result_history", "switches", "alerts", "origin")

    def __init__(self, seed: int = 0, mode: str = "deep", overrides: dict | None = None,
                 switches: dict | None = None, content: Content | None = None):
        if mode not in V.MODES:
            raise ValueError(f"unknown mode {mode!r}")
        self.content = content or load()
        self.p = Params(self.content, overrides)
        self.rng = RngHub(int(seed))
        self.agenda = Agenda()
        self.ledger = Ledger()
        self.vits: dict[str, Vit] = {}
        self.houses: dict[str, House] = {}
        self.acts: dict[int, Act] = {}
        self.time = START
        self.mode, self.autonomy, self.focus = mode, "autonomous", ""
        self.scenario, self.trace, self.strategy = "porto_da_lua", 2, "mista"
        self.switches = dict(switches or {})  # explicit feature overrides (experiments and the laboratory)
        self.flags: dict[str, int] = {}
        self.public: dict[str, int] = {}
        self.facts: dict[str, dict] = {}  # facts created during the run (authored ones live in content)
        self.politics: dict = {}
        self.city: dict = {}
        self.scenes: dict[str, dict] = {}
        self.gatherings: dict[str, dict] = {}
        self.debts: list[dict] = []
        self.agreements: list[dict] = []
        self.couples: list[list[str]] = []  # unions that already existed, even if the agreement ends later
        self.chronicle: list[dict] = []
        self.pending: dict | None = None
        self.commands: list[dict] = []
        self.alerts: list[dict] = []
        self.next_id = 1
        self.market: dict = {}
        self.result_history: list[dict] = []
        self.stats: dict = {}
        self.origin: dict = {}  # recipe of the opening state, used by replay
        self.story: dict | None = None  # state of the relationship layer (vits/story/state.py); None in version 0.2 scenarios
        self.reply: dict | None = None  # last answer given, read at once by whoever asked; never saved
        self._index()

    # -- features ------------------------------------------------------------------------
    @property
    def seed(self) -> int:
        return self.rng.seed

    def _index(self) -> None:
        """Rebuild caches that depend only on saved state."""
        self.on = {**(DEEP if self.mode == "deep" else LITE), **self.switches}
        self.at: dict[str, list[str]] = {p: [] for p in self.content.places}
        for vid in sorted(self.vits):
            v = self.vits[vid]
            if v.place:
                self.at[v.place].append(vid)
        self.kin: dict[tuple[str, str], str] = {}
        self.compat: dict[tuple[str, str], float] = {}
        self.echoes: dict = {}     # recalled memories by (person, about, theme), rebuilt on demand
        self.ties_by: dict | None = None

    def set_switches(self, switches: dict) -> None:
        unknown = [k for k in switches if k not in FEATURES]
        if unknown:
            raise ValueError(f"unknown features: {unknown}")
        self.switches = dict(switches)
        self.on = {**(DEEP if self.mode == "deep" else LITE), **self.switches}

    # -- small helpers used everywhere ---------------------------------------------------
    def new_id(self) -> int:
        self.next_id += 1
        return self.next_id

    def move(self, v: Vit, place: str) -> None:
        """Change location, keeping the presence index sorted (order never depends on history)."""
        if v.place == place:
            return
        if v.place:
            here = self.at[v.place]
            del here[bisect_left(here, v.id)]
        v.place = place
        if place:
            insort(self.at[place], v.id)

    def loc(self, place: str, v: Vit | None = None) -> str:
        """'em casa', 'na feira'... from the point of view of ``v``."""
        if not place:
            return "no caminho"
        if v is not None and place == v.home:
            return "em casa"
        return self.content.places[place]["loc"]

    def fact(self, fid: str) -> dict:
        return self.content.facts.get(fid) or self.facts[fid]

    def crowns(self, account: str) -> float:
        return self.ledger.balance(account) / 100

    def tell(self, kind: str, text: str, vits=(), place: str = "", weight: float = 0.3, scope: str = "city",
             tags=(), detail: dict | None = None) -> dict:
        """Append to the chronicle. ``scope``: city, house or private (never shown as public news)."""
        if text.endswith("..") and not text.endswith("..."):  # a name that already ends in a full stop
            text = text[:-1]
        e = {"id": self.new_id(), "t": self.time, "kind": kind, "text": text, "vits": list(vits), "place": place,
             "weight": round(weight, 3), "scope": scope, "tags": list(tags)}
        if detail:
            e["detail"] = detail
        self.chronicle.append(e)
        if len(self.chronicle) > 1600:  # drop the least important old half, keep milestones
            old, recent = self.chronicle[:800], self.chronicle[800:]
            self.chronicle = [x for x in old if x["weight"] >= 0.6][-300:] + recent
        return e

    # -- persistence ---------------------------------------------------------------------
    def to_dict(self) -> dict:
        d = {k: getattr(self, k) for k in self.PLAIN}
        d.update(overrides=self.p.overrides, rng=self.rng.to_dict(), agenda=self.agenda.to_dict(), ledger=self.ledger.to_dict(),
                 vits=[self.vits[k].to_dict() for k in sorted(self.vits)],
                 houses=[h.to_dict() for h in self.houses.values()],
                 acts=[self.acts[k].to_dict() for k in sorted(self.acts)])
        if self.story is not None:
            d["story"] = self.story
        return d

    @classmethod
    def from_dict(cls, d: dict, content: Content | None = None) -> "World":
        w = cls(d["rng"]["seed"], d["mode"], d["overrides"], d["switches"], content)
        for k in cls.PLAIN:
            setattr(w, k, d[k])
        w.rng = RngHub.from_dict(d["rng"])
        w.agenda = Agenda.from_dict(d["agenda"])
        w.ledger = Ledger.from_dict(d["ledger"])
        w.vits = {x["id"]: Vit.from_dict(x) for x in d["vits"]}
        w.houses = {x["id"]: House.from_dict(x) for x in d["houses"]}
        w.acts = {x["id"]: Act.from_dict(x) for x in d["acts"]}
        w.story = d.get("story")
        w._index()
        from ..psychology.traits import refresh
        for v in w.vits.values():
            refresh(w, v)
        return w
