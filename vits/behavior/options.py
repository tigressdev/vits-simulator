"""Eligibility: what this person could actually do now, and why the rest is out of reach.

Nothing here has a preference. An option exists only when age, place, opening hours, objects,
money, people and prior conditions allow it. Scoring happens later, in utility.py.
"""
from __future__ import annotations

from ..biology.body import discomfort, read
from ..economy import household, market
from ..psychology import memory
from ..psychology.memory import DAY
from ..society import relations, schedule
from ..vocab import (AFFECTION, ATTRACTION, BLADDER, ENERGY, FAMILIARITY, HUNGER, RESENTMENT, TRUST)

# Activities that another person may politely interrupt.
SOFT = frozenset(("a_toa", "ver_tv", "ler", "descansar", "navegar", "musica", "projeto", "estudar", "cuidar_da_casa", "trabalhar",
                  "caminhar", "explorar", "esperar", "bico", "campanha", "mutirao", "vitcoin", "pagar_contas"))
IDLE = frozenset(("a_toa", "esperar", "descansar", "ver_tv", "navegar"))
BUSY = frozenset(("trabalhar", "bico", "campanha", "mutirao"))
BREAK = 90       # minutes between two interruptions of someone who is working
SETTLED = 10     # nobody is interrupted right after starting something
# What a person may be doing (or going through) that makes a helping hand meaningful.
HELPABLE = frozenset(("cuidar_da_casa", "projeto", "trabalhar", "bico", "campanha", "mutirao", "estudar", "pagar_contas"))
VISIT = frozenset(("conversar", "brincar", "desabafar", "ajudar", "ensinar", "pedir_desculpas", "presentear", "confrontar",
                   "cobrar", "sair_juntos", "propor_acordo", "pedir_emprestimo", "debater", "flertar"))
PUBLIC_WORK = frozenset(("lugar.feira", "lugar.estacao", "lugar.salao", "lugar.grafica", "lugar.camara", "lugar.cozinha"))


class Option:
    __slots__ = ("a", "target", "place", "thing", "travel", "minutes", "cost", "info", "scale", "extra", "appt", "story")

    def __init__(self, a, place, travel=0, minutes=None, target="", thing=None, cost=None, info=None, scale=1.0, extra=(), appt=None, story=None):
        self.a, self.place, self.travel, self.target = a, place, travel, target
        self.minutes = a.minutes if minutes is None else minutes
        self.thing, self.cost = thing, a.cost if cost is None else cost
        self.info = info or {}
        self.scale = scale    # quality of the object, expected acceptance...
        self.extra = extra    # context contributions: (component, label, value)
        self.appt = appt
        self.story = story    # fields of a relationship move; its memories come in ``extra``, already with two sides

    @property
    def key(self) -> str:
        return f"{self.a.id}>{self.target}" if self.target else self.a.id


def label_of(w, o: Option) -> str:
    return o.a.label.format(**words(w, o.info, o.target, o.place))


def words(w, info: dict, target: str = "", place: str = "") -> dict:
    return {"alvo": w.vits[target].name if target else "alguém", "lugar": w.content.places[place]["loc"] if place else "por aí",
            "prato": info.get("prato", "o que tinha"), "projeto": info.get("projeto", "um projeto"),
            "objeto": info.get("objeto", "um objeto"), "compromisso": info.get("compromisso", "um compromisso")}


# -- individual actions -----------------------------------------------------------------------
def solo(w, v, m, blocked: list) -> list[Option]:
    lite = w.mode == "lite"
    out: list[Option] = []
    for a in w.content.solo:
        if lite and not a.lite or not a.min_age <= v.age <= a.max_age:
            continue
        if a.cooldown:
            last = v.last.get(a.id)
            if last is not None and m.t - last < a.cooldown:
                blocked.append((a, "fez há pouco"))
                continue
        if a.below and any(m.needs[i] > x for i, x in a.below):
            continue
        build = SPECIAL.get(a.id)
        got = build(w, v, m, a) if build else generic(w, v, m, a)
        if isinstance(got, str):
            if got:
                blocked.append((a, got))
            continue
        for o in got:
            if o.cost and o.cost > m.purse:
                blocked.append((a, "sem dinheiro"))
            else:
                out.append(o)
    return out


def generic(w, v, m, a):
    """Actions tied to a home object, to the current place or to a list of public places."""
    if "daytime" in a.requires and not 6.5 <= m.hour <= 20.5:
        return "tarde demais" if m.hour > 12 else "cedo demais"
    origin = v.place or v.home
    if isinstance(a.where, list):
        out = []
        for place in a.where:
            travel = w.content.travel(origin, place)
            if schedule.is_open(w, place, m.t + travel, a.minutes):
                out.append(Option(a, place, travel, info={"lugar": place}))
        return out or "fechado"
    if a.where == "here" and origin != v.home:
        if origin.startswith("casa.") or w.content.places[origin].get(a.service, True):
            return [Option(a, origin)]
    house = w.houses[v.home]
    if a.service:
        services = w.content.places[origin].get("services", ())
        if a.service in services and origin != v.home:
            return [Option(a, origin)]
        thing, why = household.find_thing(w, house, a.service, v)
        if thing is None:
            return why
        q = w.content.objects[thing.type]["quality"]
        return [Option(a, v.home, w.content.travel(origin, v.home), thing=thing.id, scale=q)]
    return [Option(a, v.home, w.content.travel(origin, v.home))]


def _sleep(w, v, m, a):
    origin = v.place or v.home
    if m.needs[ENERGY] > 88 or (m.night < 0 and m.needs[ENERGY] > 40):
        return "sem sono"
    house = w.houses[v.home]
    bed = household.bed_for(w, house, v)
    q = w.content.objects[bed.type]["quality"] if bed else 0.55
    return [Option(a, v.home, w.content.travel(origin, v.home), thing=bed.id if bed else None, scale=q)]


def _nap(w, v, m, a):
    limit = 62 if v.age >= 65 or v.age < 7 else 46
    if m.needs[ENERGY] > limit or m.hour > 17.5 or m.night > 0.5 or v.place != v.home:
        return "sem sono" if m.needs[ENERGY] > limit else "não é hora"
    thing, why = household.find_thing(w, w.houses[v.home], "nap", v)
    return why if thing is None else [Option(a, v.home, thing=thing.id, scale=w.content.objects[thing.type]["quality"])]


def _cook(w, v, m, a):
    house = w.houses[v.home]
    if house.pantry < 1:
        return "despensa vazia"
    if house.portions >= max(1, len(house.residents) // 2):
        return "já tem comida pronta"
    if any(w.acts[w.vits[x].act].key == "cozinhar" for x in w.at[house.id] if x != v.id and w.vits[x].act is not None):
        return "alguém já está cozinhando"
    if not 5.5 <= m.hour <= 22:
        return "não é hora"
    got = generic(w, v, m, a)
    if isinstance(got, str):
        return got
    # expected consequence: the cook will also eat
    after = min(100.0, m.needs[HUNGER] + 58)
    meal = 0.8 * w.p.need_weight * (m.disc[HUNGER] - discomfort(after, w.p.need_curve))
    extra = [("context", "Depois vai ter comida pronta", meal)]
    if (11 <= m.hour <= 12.75 or 18 <= m.hour <= 20.25) and len(w.at[house.id]) > 1:
        extra.append(("context", "Hora de pôr a mesa", 0.7 * (0.5 + v.drives[10])))
    hungry = sum(1 for x in house.residents if x != v.id and w.vits[x].place == house.id and read(w.vits[x], m.t, w.p)[HUNGER] < 62)
    if hungry:
        extra.append(("context", f"{hungry} com fome em casa", 0.32 * min(4, hungry) * (0.5 + v.drives[10])))
    got[0].extra = tuple(extra)
    return got


def _leftovers(w, v, m, a):
    house = w.houses[v.home]
    if house.portions < 1:
        return "não sobrou comida"
    if not household.edible(w.content, v, house.dish):
        return f"não pode comer {w.content.dishes[house.dish]['name']}"
    got = generic(w, v, m, a)
    if not isinstance(got, str):
        got[0].info = {"prato": w.content.dishes[house.dish]["name"]}
    return got


def _snack(w, v, m, a):
    return "despensa vazia" if w.houses[v.home].pantry < 0.3 else generic(w, v, m, a)


def _work_lunch(w, v, m, a):
    s = m.shift
    if not s or v.place != s[2] or s[3] != "job" or not 10.75 <= m.hour <= 15:
        return ""
    return [Option(a, v.place)]


def _kitchen(w, v, m, a):
    if not (11.5 <= m.hour <= 14.5 or 17.8 <= m.hour <= 20.2):
        return "fora do horário"
    return generic(w, v, m, a)


def _phone(w, v, m, a):
    return [Option(a, v.place or v.home)] if v.phone else "sem celular"


def _project(w, v, m, a):
    if v.project["progress"] >= 1:
        return ""
    return [Option(a, v.home, w.content.travel(v.place or v.home, v.home), info={"projeto": v.project["name"]})]


def _music(w, v, m, a):
    got = generic(w, v, m, a)
    if isinstance(got, str) and got != "ocupado" and v.drives[16] > 0.55 and schedule.is_open(w, "lugar.salao", m.t, a.minutes):
        return [Option(a, "lugar.salao", w.content.travel(v.place or v.home, "lugar.salao"))]
    return got


def _retreat(w, v, m, a):
    place = v.place or v.home
    if place != v.home and v.faith["community"] and w.content.institutions[v.faith["community"]]["place"] == place:
        return [Option(a, place)]
    return [Option(a, v.home, w.content.travel(place, v.home))]


def _shift(w, v, m, a):
    s = m.shift
    kind = "job" if a.id == "trabalhar" else "school"
    if not s or s[3] != kind:
        return ""
    travel = w.content.travel(v.place or v.home, s[2])
    if m.t + travel < s[0] - 25:
        return "ainda não começou"
    if m.t + travel > s[1] - 25:
        return "o turno acabou"
    begin = max(m.t + travel, s[0])
    minutes = s[1] - begin if kind == "school" else min(a.minutes, s[1] - begin)
    if kind == "job" and s[1] - begin - minutes < 30:
        minutes = s[1] - begin
    base = w.p.duty_weight * m.duty * (1.0 if kind == "job" else 1.05)
    extra = [("duty", "Turno de trabalho" if kind == "job" else "Aula", base)]
    if kind == "job":
        pay = v.job["wage"] * minutes / max(60, s[1] - s[0])
        extra.append(("money", "Pagamento do turno", money_pull(w, v, m, pay)))
        if w.houses[v.home].crisis_days:
            extra.append(("context", "A casa está no aperto", 0.8 * v.drives[10] + 0.4 * v.drives[0]))
    return [Option(a, s[2], travel, minutes, extra=tuple(extra), scale=1.0)]


def money_pull(w, v, m, amount: float) -> float:
    """How attractive (or painful) a sum is, given what the person has at hand."""
    base = amount / (amount + 900.0 + 0.55 * m.purse + 0.12 * m.cash)
    return w.p.money_cost * base * (0.45 + 0.9 * m.tight + 0.5 * v.drives[1] + 0.3 * v.drives[0])


def _odd_job(w, v, m, a):
    if m.in_shift or v.age > 68 or (v.job and v.job["active"] and v.job["wage"] >= 900 and m.tight < 0.5):
        return ""
    if m.tight < 0.15 and m.purse > 1500:
        return "não precisa"
    got = generic(w, v, m, a)
    if not isinstance(got, str):
        for o in got:
            o.extra = (("money", "Dinheiro no fim do dia", money_pull(w, v, m, a.wage)),)
    return got


def _groceries(w, v, m, a):
    house = w.houses[v.home]
    goal = household.pantry_goal(house)
    if house.pantry > 0.55 * goal:
        return "despensa cheia"
    if m.cash + m.purse * 0.6 < 2 * household.food_price(w):
        return "sem dinheiro para a feira"
    got = generic(w, v, m, a)
    if not isinstance(got, str):
        for o in got:
            o.extra = (("context", "Despensa quase vazia", 3.0 * (1 - house.pantry / goal) * (0.45 + 0.5 * v.traits[1] + 0.4 * v.drives[10])),)
    return got


def _upgrade(w, v, m, a):
    plan = household.wish(w, v)
    if plan is None:
        return "nada que caiba no bolso"
    got = generic(w, v, m, a)
    if not isinstance(got, str):
        name = w.content.objects[plan["type"]]["name"]
        for o in got:
            o.cost = 0
            o.info = {"objeto": name.lower(), "plano": plan}
            o.extra = (("context", plan["reason"].capitalize(), plan["value"]),
                       ("money", f"Preço: {plan['price'] / 100:.0f} coroas", -money_pull(w, v, m, plan["price"])))
    return got


def _repair(w, v, m, a):
    house = w.houses[v.home]
    broken = [t for t in house.things if t.broken and not t.users and "repair" in w.content.objects[t.type]]
    if not broken:
        return ""
    t = max(broken, key=lambda t: (w.content.objects[t.type]["price"], -t.id))
    if max(m.cash, m.purse) < w.content.objects[t.type]["repair"] * 100:
        return "sem dinheiro para as peças"
    return [Option(a, v.home, w.content.travel(v.place or v.home, v.home), thing=t.id, info={"objeto": w.content.objects[t.type]["name"].lower()},
                   extra=(("context", "Alguém precisa consertar", 1.1 + 0.8 * v.traits[1]),))]


def _vitcoin(w, v, m, a):
    if not v.phone and not v.vitcoin:
        return "sem celular"
    order = market.plan(w, v)
    if order is None:
        return "nada a fazer na bolsa"
    return [Option(a, v.place or v.home, info={"ordem": order})]


def _pay_debts(w, v, m, a):
    mine = [d for d in w.debts if d["debtor"] == v.id or (d["debtor"] == v.home and v.home == v.house)]
    if not mine:
        return ""
    funds = m.purse + m.cash
    if funds < 100:
        return "sem dinheiro para pagar"
    d = min(mine, key=lambda d: (d["due"], d["id"]))
    days = (d["due"] - m.t) / DAY
    pressure = 2.4 if days < 0 else 1.5 if days < 2 else 0.5
    able = min(1.0, funds / d["amount"])
    return [Option(a, v.home, w.content.travel(v.place or v.home, v.home), info={"divida": d["id"]},
                   extra=(("duty", f"Dívida: {d['reason']}", pressure * able * (0.4 + 0.8 * v.traits[1] + 0.3 * v.traits[5])),))]


def _tidy(w, v, m, a):
    if v.place != v.home:
        return ""
    level = household.tidiness(w.houses[v.home], m.t)
    if level > 62:
        return "a casa está em ordem"
    return [Option(a, v.home, extra=(("context", "A casa pede arrumação", 1.7 * (1 - level / 100) * (0.4 + 0.8 * v.traits[1])),))]


def _campaign(w, v, m, a):
    if not (v.job and v.job.get("campaigner")) or w.politics["state"] != "campanha":
        return ""
    return generic(w, v, m, a)


def _joint_effort(w, v, m, a):
    if m.in_shift:
        return ""
    from ..society.cooperation import mutirao_pull
    got = generic(w, v, m, a)
    if not isinstance(got, str):
        for o in got:
            o.extra = mutirao_pull(w, v)
    return got


def _protest(w, v, m, a):
    if not v.politics or v.politics["engagement"] < 0.55 or w.politics["state"] != "campanha":
        return ""
    if not 8 <= m.hour <= 18:
        return "ninguém veria"
    place = "lugar.varela" if v.politics["property"] > 0 else "lugar.camara"
    return [Option(a, place, w.content.travel(v.place or v.home, place), info={"lugar": place})]


def _wait(w, v, m, a):
    return [Option(a, v.place or v.home, extra=(("context", "Está ocupado, a vez já vem", 5.0),))] if m.queue else ""


def _idle(w, v, m, a):
    return [Option(a, v.place or v.home)]


def _appointments(w, v, m, a):
    out = []
    for x in v.appointments:
        if x["kind"] != a.id:
            continue
        travel = w.content.travel(v.place or v.home, x["place"])
        if m.t + travel < x["start"] - schedule.NOTICE - 12 or m.t + travel > x["latest"]:
            continue
        # whoever arrives early waits and stays until the end
        minutes = a.minutes if a.id == "votar" else max(10, x["end"] - m.t - travel)
        out.append(Option(a, x["place"], travel, minutes, info={"compromisso": x["label"], "ref": x["ref"]}, appt=x,
                          extra=(("duty", f"Compromisso: {x['label']}", x["pull"] * (0.6 + 0.4 * m.duty)),)))
    return out or ""


SPECIAL = {
    "dormir": _sleep, "cochilar": _nap, "cozinhar": _cook, "comer_em_casa": _leftovers, "lanchar": _snack,
    "almoco_no_trabalho": _work_lunch, "refeicao_comunitaria": _kitchen, "navegar": _phone, "projeto": _project, "musica": _music,
    "recolher_se": _retreat, "trabalhar": _shift, "escola": _shift, "bico": _odd_job, "fazer_compras": _groceries,
    "comprar_objeto": _upgrade, "consertar": _repair, "vitcoin": _vitcoin, "pagar_contas": _pay_debts, "cuidar_da_casa": _tidy,
    "campanha": _campaign, "mutirao": _joint_effort, "protestar": _protest, "esperar": _wait, "a_toa": _idle,
    "ritual": _appointments, "convivio": _appointments, "assembleia": _appointments, "votar": _appointments, "cena": _appointments, "turno_estacao": _appointments,
    "refeicao_em_familia": lambda *_: "", "insone": lambda *_: "",
    **{k: (lambda w, v, m, a: _story_alone(w, v, m, a)) for k in ("encontro", "verificar", "rever_lembranca", "carta", "escolher_a_si")},
}


def _story_alone(w, v, m, a):
    """Solitary actions of the relationship layer. They only exist in its scenarios."""
    from ..story import dates, moves
    return dates.appointments(w, v, m, a) if a.id == "encontro" else moves.SPECIAL[a.id](w, v, m, a)


# -- interactions --------------------------------------------------------------------------------
def approachable(w, x) -> bool:
    if x.act is None:
        return x.place != "" and not x.asleep
    act = w.acts[x.act]
    if act.phase != "act" or act.key not in SOFT:
        return False
    if act.key in BUSY and w.time - x.last.get("~pausa", -BREAK) < BREAK:
        return False
    return act.key in IDLE or w.time - act.start >= SETTLED


def needs_a_hand(w, x) -> bool:
    if x.age >= 74 or w.houses[x.home].crisis_days or x.act is not None and w.acts[x.act].key in HELPABLE:
        return True
    return read(x, w.time, w.p)[ENERGY] < 30


def interest(v, m, other: str) -> float:
    r = v.rel.get(other)
    if r is None:
        return 0.02
    x = 0.8 * r[AFFECTION] + 0.7 * r[ATTRACTION] + 0.35 * r[FAMILIARITY] + 0.35 * r[RESENTMENT]
    if other in m.wanted:
        x += 0.6
    return x + 0.4 * m.person.get(other, 0.0)


def guilt_towards(w, v) -> dict[str, float]:
    """People this person feels they wronged recently, unless already apologised."""
    out: dict[str, float] = {}
    for x in v.memories:
        if x["val"] < 0 and x["about"] and ("culpa" in x["tags"] or x["act"] in ("discutir", "confrontar")):
            if x["src"] == "autoral" or w.time - x["t"] < 12 * DAY:
                for who in x["about"]:
                    if not memory._speaks(w, v, x, who):
                        continue
                    last = v.last.get(f"pedir_desculpas>{who}")
                    if last is None or last < x["t"]:
                        out[who] = max(out.get(who, 0.0), -x["val"] * x["imp"])
    return out


def tellable(w, v, target) -> str:
    """The piece of news v would most like to share with this person, if any."""
    best, top = "", 0.34
    for fid, k in v.knows.items():
        if target.id in k["told"] or (fid in w.public and w.time - w.public[fid] > 3 * DAY):
            continue
        f = w.fact(fid)
        if target.id in f["about"] and "breach" not in f:
            continue
        r = v.rel_to(target.id)
        will = 0.85 - f["secrecy"] * (0.5 + 0.55 * v.traits[5]) + 0.35 * r[TRUST] + 0.25 * v.traits[2] - 0.2 * v._cache.control
        for who, harm in f["harm"].items():  # people protect those they love, and themselves
            will -= harm * (0.9 if who == v.id else max(0.0, v.rel[who][AFFECTION]) * 0.8 if who in v.rel else 0.0)
        if fid in w.public:
            will = 0.6
        if will > top:
            best, top = fid, will
    return best


def _social_ok(w, v, x, a, m, r, here: bool):
    """Pre-conditions of an interaction, from the initiator's point of view. Returns (ok, info)."""
    info: dict = {}
    for need in a.requires:
        if need == "burden":
            ok = m.emo[3] > 0.36 or m.emo[8] > 0.3 or m.emo[2] > 0.4
        elif need == "trusts_target":
            ok = r[TRUST] >= 0.35 and x.age >= 12
        elif need == "helpable":
            ok = needs_a_hand(w, x)
        elif need == "child_involved":
            ok = v.age < 15 or x.age < 15
        elif need == "mentor":
            ok = v.age >= x.age + 8 and x.age < 35
        elif need == "news":
            fid = tellable(w, v, x) if w.on["gossip"] else ""
            ok = bool(fid)
            info["fato"] = fid
        elif need == "vote_pending":
            ok = w.politics["state"] == "campanha" and x.age >= 16
        elif need == "quarrel":
            ok = r[RESENTMENT] >= 0.34 or (m.emo[1] > 0.5 and r[RESENTMENT] >= 0.12)
        elif need == "grievance_with_target":
            ok = r[RESENTMENT] >= 0.36
        elif need == "guilt":
            if m.guilt == {}:
                m.guilt = guilt_towards(w, v) or {"": 0.0}
            ok = x.id in m.guilt
        elif need == "attracted":
            ok = r[ATTRACTION] >= 0.3
        elif need == "dating_ready":
            ok = r[ATTRACTION] >= 0.36 and r[AFFECTION] >= 0.25
        elif need == "daytime":
            ok = 8 <= m.hour <= 20.5
        elif need == "commitment_ready":
            ok = (r[ATTRACTION] >= 0.5 and r[AFFECTION] >= 0.58 and r[TRUST] >= 0.52 and relations.agreement(w, v.id) is None
                  and relations.agreement(w, x.id) is None)
        elif need == "needs_loan":
            ok = m.purse < 400 and m.tight > 0.35
        elif need == "target_can_lend":
            ok = x.adult and bool(x.pension or (x.job and x.job["wage"] >= 900))
        elif need == "target_owes":
            ok = any(d["creditor"] == v.id and d["debtor"] == x.id and d["due"] < m.t + 2 * DAY for d in w.debts)
        else:
            raise KeyError(need)
        if not ok:
            return False, info
    return True, info


def social(w, v, m, blocked: list) -> list[Option]:
    lite = w.mode == "lite"
    place = v.place or v.home
    if m.in_shift and m.t - v.last.get("~pausa", -BREAK) < BREAK:
        return []  # back to work: one break at a time
    here = [x for x in w.at[place] if x != v.id] if v.place else []
    ranked = sorted(here, key=lambda x: (-interest(v, m, x), x))[:3 if lite else 5]
    out: list[Option] = []
    for tid in ranked:
        x = w.vits[tid]
        if not approachable(w, x):
            continue
        out += _pairings(w, v, x, m, place, 0, True, lite)
    if 7.5 <= m.hour <= 21.5 and not m.in_shift:
        gone = w.story["away"] if w.story is not None else ()
        absent = [x for x, r in v.rel.items() if x not in here and r[FAMILIARITY] >= 0.22 and w.vits[x].home != v.home and x not in gone]
        absent.sort(key=lambda x: (-interest(v, m, x), x))
        for tid in absent[:1 if lite else 4]:
            out += _at_distance(w, v, w.vits[tid], m, lite)
        away = [x for x, r in v.rel.items() if x not in here and w.vits[x].home == v.home and w.vits[x].phone and x not in gone]
        if v.phone and away and not lite:
            out += _calls(w, v, w.vits[max(away, key=lambda x: (interest(v, m, x), x))], m)
    return out


def _pairings(w, v, x, m, place, travel, here, lite, only=None) -> list[Option]:
    r = v.rel_to(x.id)
    romance = None
    if w.story is not None:
        from ..story import hooks, standing
    guess = 0.62 + 0.30 * r[AFFECTION] + 0.16 * r[FAMILIARITY] - 0.35 * r[RESENTMENT]
    if here and x.act is not None and w.acts[x.act].key in BUSY:
        guess -= 0.22
    guess = max(0.15, min(1.0, guess))
    out = []
    for a in w.content.social:
        if a.remote or lite and not a.lite or v.age < a.min_age or (only is not None and a.id not in only):
            continue
        last = v.last.get(f"{a.id}>{x.id}")
        rest = a.cooldown if w.story is None or not a.grudge else a.cooldown * hooks.pause(w, v.id, x.id, a.id)
        if last is not None and m.t - last < max(rest, 45):
            continue
        if a.pace and m.t - v.last.get(a.id, -a.pace) < a.pace:
            continue
        if a.adult:
            if romance is None:
                romance = relations.can_romance(w, v, x)
            if not romance:
                continue
        elif a.min_age and x.age < a.min_age:
            continue
        ok, info = _social_ok(w, v, x, a, m, r, here)
        if not ok or a.cost > m.purse:
            continue
        why = standing.approach(w, v, x.id, a.id) if w.story is not None else None
        out.append(Option(a, "lugar.orla" if a.id == "sair_juntos" else place, travel, target=x.id, info=info, scale=1.0 if a.grudge else guess, extra=(why,) if why else ()))
    return out


def _at_distance(w, v, x, m, lite) -> list[Option]:
    """Calling, or walking to where the person is likely to be. Nobody knows for sure who is home."""
    out = _calls(w, v, x, m)
    s = schedule.shift_on(x, m.t)
    place, sure = x.home, 0.62
    if s and s[0] - 30 <= m.t <= s[1]:
        if s[2] not in PUBLIC_WORK:
            return out
        place, sure = s[2], 0.8
    elif not 8.5 <= m.hour <= 20.5:
        return out
    travel = w.content.travel(v.place or v.home, place)
    if m.horizon is not None and m.t + travel + 25 > m.horizon or m.t - v.last.get(f"porta>{x.id}", -DAY) < 0.6 * DAY:
        return out
    if v.age < 13 and m.hour > 18.5:
        return out
    got = _pairings(w, v, x, m, place, travel, False, lite, VISIT)
    if v.phone and x.phone:
        sure = 0.85
    for o in got:
        o.scale *= sure
        o.info["visita"] = True
    return out + got


def _calls(w, v, x, m) -> list[Option]:
    if not (v.phone and x.phone):
        return []
    a = w.content.actions["telefonar"]
    last = v.last.get(f"{a.id}>{x.id}")
    if last is not None and m.t - last < a.cooldown:
        return []
    r = v.rel_to(x.id)
    return [Option(a, v.place or v.home, target=x.id, scale=max(0.2, min(1.0, 0.7 + 0.3 * r[AFFECTION] - 0.4 * r[RESENTMENT])))]


def available(w, v, m, blocked: list) -> list[Option]:
    """All eligible options, in a stable order."""
    out = solo(w, v, m, blocked)
    if m.critical == BLADDER and not any(o.a.id == "usar_banheiro" for o in out) and any(a.id == "usar_banheiro" and why == "ocupado" for a, why in blocked):
        m.queue = True
        out += _wait(w, v, m, w.content.actions["esperar"])
    if w.story is not None and w.p.carry_layer >= 0.5:
        from ..story import carry
        why = carry.motive(w, v)
        if why:
            for o in out:
                if o.a.id in carry.OWN:
                    o.extra = (*o.extra, *why)
    out += social(w, v, m, blocked)
    if w.story is not None:
        from ..story import hooks
        out += hooks.options(w, v, m, blocked)
    return out


__all__ = ["Option", "available", "approachable", "label_of", "words", "money_pull", "tellable"]
