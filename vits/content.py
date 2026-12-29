"""Loads, compiles and cross-validates the authored data in ``data/``.

The engine never contains character names or story facts: everything specific to Porto da Lua
comes from here. ``validate`` runs on every load, so a broken reference fails fast and in
one place instead of surfacing as odd behaviour in the middle of a run.
"""
from __future__ import annotations

import hashlib
import tomllib
from functools import lru_cache
from pathlib import Path

from . import vocab as V
from .simulation.distributions import Registry

DATA = Path(__file__).resolve().parent.parent / "data"
SOURCES = ("world", "parameters", "families", "characters", "narrative")

SOLO_REQUIRES = {"pantry", "portion", "at_work", "meal_hours", "daytime", "shift", "school", "wants_money", "low_pantry",
                 "affordable_upgrade", "broken_object", "vitcoin", "payable_debt", "at_home", "campaigner",
                 "vote_pending", "grievance", "queue", "appointment", "served", "never"}
SOCIAL_REQUIRES = {"helpable", "burden", "trusts_target", "child_involved", "mentor", "news", "vote_pending", "quarrel",
                   "grievance_with_target", "guilt", "attracted", "dating_ready", "daytime", "commitment_ready",
                   "needs_loan", "target_can_lend", "target_owes"}


class ContentError(ValueError):
    """The authored data is inconsistent. Lists every problem found, not just the first."""

    def __init__(self, problems: list[str]):
        self.problems = problems
        super().__init__("conteúdo inválido:\n- " + "\n- ".join(problems))

    def __reduce__(self):  # survives the trip back from a worker process
        return ContentError, (self.problems,)


def cents(crowns: float) -> int:
    """Money is stored as whole centavos; crowns only exist at the edges."""
    return round(crowns * 100)


class Action:
    """A compiled action or interaction. Sparse loadings are tuples of (index, value)."""

    __slots__ = ("id", "ix", "label", "doing", "past", "group", "where", "service", "minutes", "needs", "drives", "traits",
                 "image", "emotions", "body", "cost", "wage", "effort", "cooldown", "habituation", "min_age", "max_age",
                 "routine", "major", "lite", "fears", "impulse", "requires", "tags", "social", "remote", "adult", "grudge",
                 "bond", "accept_base", "accept", "good", "bad", "start_cost", "pace", "rest", "below")

    def __init__(self, raw: dict, ix: int, social: bool):
        def sparse(key, index):
            return tuple((index[k], float(v)) for k, v in raw.get(key, {}).items())

        self.id, self.ix, self.social = raw["id"], ix, social
        self.label, self.doing, self.past, self.group = raw["label"], raw["doing"], raw["past"], raw["group"]
        self.where = raw.get("where", "special")
        self.service = raw.get("service", "")
        self.minutes = int(raw["minutes"])
        self.needs = sparse("needs", V.NEED_IX)
        self.drives = sparse("drives", V.DRIVE_IX)
        self.traits = sparse("traits", V.TRAIT_IX)
        self.image = sparse("image", V.IMAGE_IX)
        self.emotions = sparse("emotions", V.EMO_IX)
        self.body = sparse("body", V.BODY_IX)
        self.cost = cents(raw.get("cost", 0))
        self.wage = cents(raw.get("wage", 0))
        self.effort = float(raw.get("effort", 0))
        self.cooldown = round(raw.get("cooldown_h", 0) * 60)
        self.habituation = float(raw.get("habituation_h", 7 if social else 0))
        self.min_age, self.max_age = raw.get("min_age", 0), raw.get("max_age", 200)
        self.routine, self.major, self.lite = (bool(raw.get(k)) for k in ("routine", "major", "lite"))
        self.fears = tuple(raw.get("fears", ()))
        self.impulse = raw.get("impulse", "")
        self.requires = tuple(raw.get("requires", ()))
        self.tags = tuple(raw.get("tags", ()))
        self.remote, self.adult, self.grudge = (bool(raw.get(k)) for k in ("remote", "adult", "grudge"))
        self.bond = sparse("bond", V.REL_IX)
        accept = dict(raw.get("accept", {}))
        self.accept_base = float(accept.pop("base", 0))
        self.accept = tuple((V.REL_IX[k], float(v)) for k, v in accept.items())
        self.good, self.bad = sparse("good", V.REL_IX), sparse("bad", V.REL_IX)
        self.start_cost = float(raw.get("start_cost", 0))  # nerve it takes to begin (utils)
        self.pace = round(raw.get("pace_h", 0) * 60)       # minutes before doing this again with anybody
        self.rest = float(raw.get("rest", 0))              # how much it suits a tired body
        self.below = sparse("below", V.NEED_IX)            # only comes to mind when the need is under this level


class Content:
    """Immutable authored content plus compiled indexes. Shared by every simulation."""

    story = None  # authored data of the relationship layer (vits/story/overlay.py), absent in version 0.2 scenarios

    def __init__(self, root: Path = DATA):
        self.root = root
        files = sorted(p for s in SOURCES for p in (root / s).glob("*.toml"))
        digest, raw = hashlib.sha256(), {}
        for p in files:
            text = p.read_bytes().replace(b"\r\n", b"\n")
            name = p.relative_to(root).as_posix()
            digest.update(name.encode() + b"\0" + text + b"\0")
            try:
                raw[name] = tomllib.loads(text.decode("utf8"))
            except tomllib.TOMLDecodeError as e:
                raise ContentError([f"{name}: {e}"]) from e
        self.hash = digest.hexdigest()[:16]

        self.param_meta = {p["id"]: p for p in raw["parameters/model.toml"]["param"]}
        self.registry = Registry(raw["parameters/distributions.toml"]["dist"])
        self.trait_pairs = {(p["a"], p["b"]): p["rho"] for p in raw["parameters/traits.toml"]["pair"]}
        self.drive_shift = raw["parameters/traits.toml"]["drive_shift"]

        solo = raw["world/actions.toml"]["action"]
        social = raw["world/interactions.toml"]["interaction"]
        self.action_list = [Action(a, i, False) for i, a in enumerate(solo)]
        self.action_list += [Action(a, len(solo) + i, True) for i, a in enumerate(social)]
        self.actions = {a.id: a for a in self.action_list}
        self.solo = [a for a in self.action_list if not a.social]
        self.social = [a for a in self.action_list if a.social]
        self.tags = sorted({t for a in self.action_list for t in a.tags})

        self.objects = {o["id"]: o for o in raw["world/objects.toml"]["object"]}
        self.places = {p["id"]: p for p in raw["world/places.toml"]["place"]}
        self.institutions = {i["id"]: i for i in raw["world/institutions.toml"]["institution"]}
        self.dishes = {d["id"]: d for d in raw["world/dishes.toml"]["dish"]}
        fam = raw["families/families.toml"]
        self.houses = {h["id"]: h for h in sorted(fam["house"], key=lambda h: h["order"])}
        self.personal_debts = fam["personal_debt"]
        self.unions = {tuple(sorted((u["a"], u["b"]))): u for u in fam.get("union", ())}  # marriages as history, not as rules
        self.vits: dict[str, dict] = {}
        for house in self.houses:
            for v in raw[f"characters/{house.split('.')[1]}.toml"]["vit"]:
                self.vits[v["id"]] = dict(v, house=house)
        self.facts = {f["id"]: f for f in raw["narrative/facts.toml"]["fact"]}
        self.seeds = {s["id"]: s for s in raw["narrative/seeds.toml"]["seed"]}
        self.templates = raw["narrative/templates.toml"]
        self.politics = raw["world/politics.toml"]
        self.options = {o["id"]: o for o in self.politics["option"]}
        problems = validate(self)
        if problems:
            raise ContentError(problems)

    def travel(self, a: str, b: str) -> int:
        """Walking minutes between two places."""
        if a == b:
            return 0
        p, q = self.places[a], self.places[b]
        return round(2 + 0.34 * ((p["x"] - q["x"]) ** 2 + (p["y"] - q["y"]) ** 2) ** 0.5)


# -- validation ------------------------------------------------------------------------------
def _walk_conditions(conds):
    for c in conds:
        for key, arg in c.items():
            if key == "any":
                yield from _walk_conditions(arg)
            else:
                yield key, arg


def validate(c: Content) -> list[str]:
    """Every cross-reference, genealogy and age rule. Returns readable problems."""
    from .narrative.rules import EFFECTS, PREDICATES  # the rule names live next to their code

    bad: list[str] = []
    accounts = set(c.vits) | set(c.houses) | set(c.institutions)

    def known(where, kind, name, pool):
        if name not in pool:
            bad.append(f"{where}: {kind} desconhecido '{name}'")

    def account(where, name):
        if not str(name).startswith("ext."):
            known(where, "conta", name, accounts)

    def keys(where, mapping, allowed):
        for k in mapping:
            if k not in allowed:
                bad.append(f"{where}: chave desconhecida '{k}'")

    for a in c.action_list:
        for r in a.requires:
            known(a.id, "requisito", r, SOCIAL_REQUIRES if a.social else SOLO_REQUIRES)
        for f in a.fears:
            known(a.id, "medo", f, V.FEARS)
        if a.impulse and a.impulse not in V.IMPULSES:
            bad.append(f"{a.id}: impulso desconhecido '{a.impulse}'")
        if isinstance(a.where, list):
            for p in a.where:
                known(a.id, "lugar", p, c.places)
    services = {s for o in c.objects.values() for s in o["services"]}
    for a in c.solo:
        if a.service and a.where in ("home", "here"):
            known(a.id, "serviço", a.service, services)

    # characters
    children: dict[str, list[str]] = {}
    for vid, v in c.vits.items():
        w = vid
        adult = v["age"] >= 18
        for p in v["parents"]:
            known(w, "pessoa", p, c.vits)
            if p in c.vits:
                children.setdefault(p, []).append(vid)
                if c.vits[p]["age"] - v["age"] < 15:
                    bad.append(f"{w}: diferença de idade implausível para {p}")
        if len(v["parents"]) < 2 and v["age"] < 50 and not v.get("absent_parent") and v["parents"]:
            bad.append(f"{w}: responsável ausente não documentado")
        keys(f"{w}.traits", v["traits"], V.TRAITS)
        if len(v["traits"]) != len(V.TRAITS):
            bad.append(f"{w}: precisa dos {len(V.TRAITS)} traços")
        keys(f"{w}.drives", v["drives"], V.DRIVES)
        keys(f"{w}.body", v["body"], V.BODY)
        keys(f"{w}.self_image", v["self_image"], V.IMAGE)
        for group in ("traits", "drives", "body", "self_image"):
            for k, x in v[group].items():
                if not 0 <= x <= 1:
                    bad.append(f"{w}.{group}.{k}: {x} fora de 0..1")
        if not adult:
            if v["drives"].get("romance", 0) > 0:
                bad.append(f"{w}: menor de idade com motivação romântica")
            if "politics" in v:
                bad.append(f"{w}: menor de idade com posição política")
            if "job" in v:
                bad.append(f"{w}: menor de idade com emprego")
        else:
            keys(f"{w}.politics", v["politics"], V.POLITICS)
            if len(v["politics"]) != len(V.POLITICS):
                bad.append(f"{w}: política incompleta")
        if v["faith"]["community"]:
            known(w, "comunidade", v["faith"]["community"], c.institutions)
        if "job" in v:
            account(w, v["job"]["employer"])
            known(w, "lugar", v["job"]["place"], c.places)
        for f in v["fear"]:
            for t in f["tags"]:
                known(w, "medo", t, V.FEARS)
        for want in v["want"]:
            m = want["match"]
            keys(f"{w}.want", m, ("action", "target", "place", "seed"))
            for a in m.get("action", ()):
                known(f"{w}.want", "ação", a, c.actions)
            if "target" in m:
                known(f"{w}.want", "pessoa", m["target"], c.vits)
            if "seed" in m:
                known(f"{w}.want", "semente", m["seed"], c.seeds)
        if len(v["memory"]) < 3:
            bad.append(f"{w}: menos de três memórias")
        for m in v["memory"]:
            for p in m["about"]:
                known(f"{w}.memory", "pessoa", p, c.vits)
            if m["days_ago"] / 365.25 > v["age"] - 2:
                bad.append(f"{w}: memória anterior à idade: {m['text'][:40]}")
        for other, bond in v["bonds"].items():
            known(f"{w}.bonds", "pessoa", other, c.vits)
            keys(f"{w}.bonds.{other}", bond, V.RELATION + ("note",))
            if other == vid:
                bad.append(f"{w}: vínculo consigo")
            if bond.get("attraction", 0) > 0 and other in c.vits and (not adult or c.vits[other]["age"] < 18):
                bad.append(f"{w}: atração envolvendo menor de idade")
        for needed in ("role", "bio", "public", "secret", "contradiction", "hook", "humor", "aspiration", "education", "voice"):
            if not v.get(needed):
                bad.append(f"{w}: campo '{needed}' vazio")

    # families
    if len(c.houses) == 5 and len(c.vits) != 30:
        bad.append(f"esperados 30 Vits, encontrados {len(c.vits)}")
    for h in c.houses.values():
        for o in h["objects"]:
            known(h["id"], "objeto", o["type"], c.objects)
        for p in h["phones"]:
            known(h["id"], "pessoa", p, c.vits)
        for d in h["debts"]:
            account(h["id"], d["creditor"])
        for a, b in h.get("couples", []):
            known(h["id"], "pessoa", a, c.vits)
            known(h["id"], "pessoa", b, c.vits)
        known(h["id"], "lugar", h["id"], c.places)

    for (a, b), u in c.unions.items():
        known("união", "pessoa", a, c.vits)
        known("união", "pessoa", b, c.vits)
        if a in c.vits and b in c.vits and min(c.vits[a]["age"], c.vits[b]["age"]) - u["years"] < 18:
            bad.append(f"união {a} e {b}: alguém teria casado antes dos 18 anos")

    # facts
    for f in c.facts.values():
        for p in [*f["known_by"], *f["harm"], *f["about"]]:
            known(f["id"], "pessoa", p, c.vits)
        for pol in f.get("policy", ()):
            known(f["id"], "motivação", pol["via"], V.DRIVES)
            known(f["id"], "proposta", pol["option"], ("cooperativa", "concessao", "adiamento"))

    # conditions, scenes and effects
    flags_set, flags_read = {"estacao_decidida", "quorum_alto"}, set()

    def conditions(where, conds):
        for key, arg in _walk_conditions(conds):
            known(where, "predicado", key, PREDICATES)
            if key in ("flag", "flag_not"):
                flags_read.add((where, arg))
            if isinstance(arg, dict):
                for k in ("vit", "from", "to", "a", "b"):
                    if k in arg:
                        known(where, "pessoa", arg[k], c.vits)
                for k in ("debtor", "creditor", "account"):
                    if k in arg:
                        account(where, arg[k])
                if "fact" in arg:
                    known(where, "fato", arg["fact"], c.facts)
            elif key in ("fact_secret", "public_fact"):
                known(where, "fato", arg, c.facts)

    for vid, v in c.vits.items():
        for m in v["milestone"]:
            conditions(f"{vid}.milestone", m["when"])
    implemented = 0
    for s in c.seeds.values():
        w = f"semente {s['id']}"
        for h in s["houses"]:
            known(w, "casa", h, c.houses)
        if s["status"] != "implementada":
            continue
        implemented += 1
        known(w, "lugar", s["place"], c.places)
        for p in s["required"] + s["guests"]:
            known(w, "pessoa", p, c.vits)
        conditions(w, s["when"])
        stages = {st["id"] for st in s["stage"]}
        for st in s["stage"]:
            known(w, "pessoa", st["actor"], c.vits)
            if len(st["choice"]) < 2:
                bad.append(f"{w}: estágio {st['id']} sem alternativa")
            for ch in st["choice"]:
                cw = f"{w}/{ch['id']}"
                keys(cw, ch.get("drives", {}), V.DRIVES)
                keys(cw, ch.get("traits", {}), V.TRAITS)
                keys(cw, ch.get("image", {}), V.IMAGE)
                for f in ch.get("fears", ()):
                    known(cw, "medo", f, V.FEARS)
                if not ch.get("cost") or not -4 <= ch.get("base", 0) <= 4:  # the cost doubles as the reason of the weight
                    bad.append(f"{cw}: escolha sem custo descrito ou com peso de contexto fora de -4..4")
                for p, dims in ch.get("bonds", {}).items():
                    known(cw, "pessoa", p, c.vits)
                    keys(cw, dims, V.RELATION)
                if "next" in ch:
                    known(cw, "estágio", ch["next"], stages)
                conditions(cw, ch.get("requires", []))
                for e in ch["effects"]:
                    for key, arg in e.items():
                        known(cw, "efeito", key, EFFECTS)
                        if key == "flag":
                            flags_set.add(arg)
                        elif key == "flag_if_present":
                            flags_set.add(arg["flag"])
                        elif key == "again":
                            known(cw, "semente", arg["seed"], c.seeds)
                        elif key == "reveal":
                            known(cw, "fato", arg["fact"], c.facts)
                        elif key == "rel":
                            known(cw, "pessoa", arg["from"], c.vits)
                            known(cw, "pessoa", arg["to"], c.vits)
                            keys(cw, [k for k in arg if k not in ("from", "to")], V.RELATION)
                        elif key == "memory" and arg["who"] != "presentes":
                            known(cw, "pessoa", arg["who"], c.vits)
                        elif key == "emotion":
                            keys(cw, [k for k in arg if k != "who"], V.EMOTIONS)
    if implemented < 5 or len(c.seeds) < 20:
        bad.append(f"storybase insuficiente: {implemented} implementadas de {len(c.seeds)}")
    for where, flag in flags_read:
        if flag not in flags_set:
            bad.append(f"{where}: ninguém aciona a marca '{flag}'")
    return bad


@lru_cache(maxsize=4)
def load(root: str | None = None) -> Content:
    """Shared, cached content. Pass a path to test alternative data sets."""
    return Content(Path(root) if root else DATA)
