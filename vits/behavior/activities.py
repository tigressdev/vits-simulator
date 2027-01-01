"""Life cycle of an activity: start, travel, interruption, end and consequences.

The end of every activity is computed when it starts, from the exact moments at which a need
becomes critical and from the person's diary. There are no periodic checks, so results do not
depend on how often the interface looks at the world.
"""
from __future__ import annotations

import math

from ..biology import body, sleep
from ..content import cents
from ..economy import household, market
from ..psychology import drives, emotions, selfimage
from ..psychology.memory import learn, remember
from ..simulation.clock import DAY, day_of
from ..simulation.scheduler import P_DECIDE, P_END
from ..simulation.world import Act
from ..society import schedule
from ..vocab import BLADDER, ENERGY, FUN, HUNGER, HYGIENE, clamp
from . import utility

# Need levels at which any ordinary activity is dropped.
ALARM = {BLADDER: 5.0, HUNGER: 3.0, ENERGY: 2.5}
SURVIVAL = frozenset(("dormir", "cochilar", "usar_banheiro", "comer_em_casa", "lanchar", "comer_fora", "refeicao_comunitaria",
                      "almoco_no_trabalho", "refeicao_em_familia", "esperar"))
MORNING = 42  # minutes between the alarm and the moment of leaving
FIXED = frozenset(("trabalhar", "escola", "ritual", "assembleia", "cena", "turno_estacao", "dormir", "esperar", "usar_banheiro", "encontro", "convivio"))


def free(w, v) -> None:
    """Ask the person to decide again in this same minute, in a fair order."""
    w.agenda.at(w.time, "free", {"v": v.id}, P_DECIDE, w.rng.tiebreak(w.time, v.id))


def retry(w, v) -> None:
    """The plan fell through: think again in two minutes (time always moves, so no loop is possible)."""
    w.agenda.at(w.time + 2, "free", {"v": v.id}, P_DECIDE, w.rng.tiebreak(w.time + 2, v.id))


def stand_by(w, v) -> None:
    """Directed control with nothing in the queue: stay put for a quarter of an hour."""
    perform(w, [v], w.content.actions["a_toa"], v.place or v.home, 15, {"ordem": True})


def sleep_in(w, v) -> None:
    """Opening of a scenario: already asleep at home."""
    house = w.houses[v.home]
    perform(w, [v], w.content.actions["dormir"], v.home, 460, {}, household.bed_for(w, house, v), house.id)


def duration(w, v, a, minutes: float) -> int:
    if a.id in FIXED:
        return max(2, round(minutes))
    f = w.content.registry.draw("acao.duracao", w.rng, v.id)
    if not w.on["variability"]:
        f = 1 + 0.35 * (f - 1)
    return max(3, round(minutes * f))


def begin(w, v, o) -> None:
    """Execute the chosen option: walk there first when needed."""
    if o.a.social:
        from ..society.encounters import approach
        approach(w, v, o)
        return
    if o.appt is not None:
        o.info["appt"] = o.appt["id"]
    if o.travel > 0:
        depart(w, v, o.a.id, o.place, o.travel, dict(o.info, minutes=o.minutes, thing=o.thing))
    else:
        arrive_at(w, v, o.a, o.place, o.minutes, o.info, o.thing)


def depart(w, v, key: str, place: str, travel: int, info: dict) -> Act:
    act = Act(w.new_id(), key, [v.id], place, w.time, w.time + travel, travel, info, "travel")
    w.move(v, "")
    v.act = act.id
    act.event = w.agenda.at(act.end, "arrive", {"a": act.id}, P_END, w.rng.tiebreak(act.end, v.id))
    w.acts[act.id] = act
    return act


def arrive(w, act: Act) -> None:
    v = w.vits[act.vits[0]]
    body.settle(v, w.time, w.p)
    del w.acts[act.id]
    v.act = None
    v.stats["min"]["caminho"] = v.stats["min"].get("caminho", 0) + act.nominal
    w.move(v, act.place)
    a = w.content.actions[act.key]
    info = act.info
    if a.social:
        from ..society.encounters import meet
        meet(w, v, a, info)
        return
    minutes, tid = info.pop("minutes"), info.pop("thing")
    arrive_at(w, v, a, act.place, minutes, info, tid)


def arrive_at(w, v, a, place: str, minutes: float, info: dict, tid=None) -> None:
    """Start the activity proper, unless the situation changed on the way."""
    if not schedule.is_open(w, place, w.time) and a.id != "trabalhar" and "ref" not in info:
        retry(w, v)
        return
    house, thing = None, None
    if place == v.home and a.id != "consertar" and (tid is not None or a.service in ("toilet", "shower", "cook", "tv", "music", "read", "nap")):
        house = w.houses[v.home]
        if a.id == "dormir":
            thing = household.bed_for(w, house, v)
        else:
            thing, _ = household.find_thing(w, house, a.service, v)
        if thing is None and a.id != "dormir":  # somebody else took it meanwhile; one can always sleep on the floor
            retry(w, v)
            return
    refused = START[a.id](w, v, a, info) if a.id in START else None
    if refused:
        retry(w, v)
        return
    if a.cost:
        pay = min(a.cost, w.ledger.balance(v.id))
        if pay < a.cost:
            retry(w, v)
            return
        market_part = round(pay * 0.3)
        if place == "lugar.feira" and market_part:
            w.ledger.post(w.time, v.id, "inst.feira", market_part, "alimentação", a.past.format(prato="", lugar=""))
            pay -= market_part
        w.ledger.post(w.time, v.id, "ext.fornecedores", pay, "alimentação", a.label)
    perform(w, [v], a, place, duration(w, v, a, minutes), info, thing, house.id if house and thing else "",
            w.content.objects[thing.type]["quality"] if thing else 1.0)


def perform(w, people, a, place: str, minutes: int, info: dict, thing=None, house: str = "", quality: float = 1.0) -> Act:
    """Occupy people (and an object) until the earliest of: natural end, a critical need, the diary."""
    t, p = w.time, w.p
    nominal = max(1, minutes)
    act = Act(w.new_id(), a.id, [v.id for v in people], place, t, t + nominal, nominal, info, "act", thing.id if thing else None, house)
    end = t + nominal
    for v in people:
        body.settle(v, t, p)
        v.act = act.id
        gain = [0.0] * 6
        span = max(1.0, a.minutes if a.id not in FIXED else nominal)
        full = 1.0 if a.id not in FIXED else min(1.0, nominal / max(1, a.minutes))
        for i, g in a.needs:
            gain[i] = (g * quality if g > 0 else g) * full / span
        if a.id in ("comer_em_casa", "comer_fora", "refeicao_comunitaria", "refeicao_em_familia", "almoco_no_trabalho"):
            gain[HUNGER] *= 0.84 + 0.32 * v.body[3]  # satiety: the same plate lasts longer for some people
        if info.get("mesa"):  # scenes around a table also feed people
            gain[HUNGER] += 58 / nominal
        v.gain, v.effort, v.asleep = gain, a.effort, False
        if a.id in ("dormir", "cochilar"):
            _fall_asleep(w, v, act, thing, house)
            end = min(end, act.end) if a.id == "cochilar" else act.end
            for need, level in ((BLADDER, 5.0), (HUNGER, 3.0)):
                end = min(end, t + max(15, math.floor(min(9999.0, body.time_until(v, need, level, p)))))
        elif a.id not in SURVIVAL:
            for need, level in ALARM.items():
                end = min(end, t + max(4, math.floor(min(9999.0, body.time_until(v, need, level, p, gain, a.effort, False)))))
        if "ref" not in info and a.id not in ("usar_banheiro", "esperar"):
            h = schedule.horizon(w, v, t, include_shift=a.id not in ("trabalhar", "escola"))
            if h is not None:  # the alarm clock leaves time for the morning routine
                end = min(end, max(t + 4, h) if a.id != "dormir" else max(t + 20, h - MORNING))
        if thing is not None:
            thing.users.append(v.id)
        w.move(v, place)
    act.end = max(t + 1, end)
    act.event = w.agenda.at(act.end, "act_end", {"a": act.id}, P_END, w.rng.tiebreak(act.end, act.vits[0]))
    w.acts[act.id] = act
    return act


def _fall_asleep(w, v, act, thing, house: str) -> None:
    o = w.content.objects[thing.type] if thing else {"quality": 0.55, "insulation": 0.0}
    noise = 0.35 * w.content.places[act.place].get("noise", 0.5)
    if house and any(w.vits[x].act is not None and w.acts[w.vits[x].act].key in ("ver_tv", "musica", "discutir", "brincar") for x in w.at[act.place] if x != v.id):
        noise += 0.35
    stress = emotions.at(v, w.time)[3] if w.on["emotions"] else 0.2
    f = sleep.quality(w.p, v.body, stress, o["quality"], o.get("insulation", 0.0), min(1.0, noise), w.on["sleep_noise"])
    v.asleep, v.gain, v.effort = True, None, 0.0
    v.sleep_tau = w.p.sleep_tau_h * 60 / f["total"]
    act.info["sono"] = {k: round(x, 3) for k, x in f.items()}
    if act.key == "dormir":
        act.end = w.time + sleep.wake_time(v.needs[ENERGY], v.sleep_tau, w.time, v._cache.shift, v.age)
        act.nominal = act.end - w.time


def finish(w, act: Act, cut: str = "", keep: tuple = ()) -> None:
    """Close an activity for everyone in it. ``keep``: people who go straight into something else."""
    w.agenda.cancel(act.event)
    del w.acts[act.id]
    a = w.content.actions[act.key]
    people = [w.vits[x] for x in act.vits]
    elapsed = w.time - act.start
    for v in people:
        body.settle(v, w.time, w.p)
        v.gain, v.effort, v.act = None, 0.0, None
        slept, v.asleep = v.asleep, False
        if slept:
            v.stats["sleep"] += elapsed
            v.awake_since = w.time
    if act.phase == "act":
        if act.thing is not None and act.house:
            house = w.houses[act.house]
            thing = household.thing(house, act.thing)
            if thing is not None:
                thing.users = [x for x in thing.users if x not in act.vits]
                if act.key != "consertar":
                    household.use_thing(w, house, thing, elapsed / 60)
        done = min(1.0, elapsed / act.nominal)
        if a.social or a.id == "refeicao_em_familia":
            from ..society import encounters
            (encounters.conclude if a.social else encounters.conclude_meal)(w, act, a, people, done)
        else:
            for v in people:
                outcome(w, v, act, a, done, elapsed, cut)
    for v in people:
        if v.id not in keep:
            free(w, v)


def interrupt(w, v, reason: str) -> None:
    """Pull one person out of whatever they are doing. Joint activities end for everyone else too."""
    if v.act is not None:
        finish(w, w.acts[v.act], reason, keep=(v.id,))


# -- consequences of individual activities --------------------------------------------------
def account(v, a, elapsed: int) -> None:
    n, m = v.stats["n"], v.stats["min"]
    n[a.id] = n.get(a.id, 0) + 1
    m[a.group] = m.get(a.group, 0) + elapsed


def taste(w, v, a) -> float:
    """Idiosyncratic liking that no trait explains. Discovered by living, not visible beforehand."""
    return 0.9 * (w.rng.fixed("gosto", v.id, a.id) - 0.5)


def learn_from(w, v, a, reward: float) -> None:
    """Rescorla-Wagner style update of the expected result of an action."""
    if not w.on["habits"]:
        return
    h = v.habits.get(a.id)
    if h is None:
        h = v.habits[a.id] = [0.0, 0]
    h[0] += w.p.habit_rate * (reward - h[0])
    h[1] += 1


def enjoyment(w, v, a, done: float) -> float:
    noise = w.content.registry.draw("social.qualidade", w.rng, v.id, "prazer")
    if not w.on["variability"]:
        noise *= 0.35
    return clamp(0.12 + taste(w, v, a) + 0.22 * v._cache.affinity[a.ix] + 0.7 * noise - (0.15 if done < 0.5 else 0.0), -1.0, 1.0)


def witnesses(w, v, place: str) -> list:
    return [w.vits[x] for x in w.at[place] if x != v.id and not w.vits[x].asleep] if place else []


def note(w, v, key: str, value: float, importance: float, tags=(), about=(), **fill) -> None:
    """Write a memory from the authored templates, at most once a day per theme."""
    today = day_of(w.time)
    if any(m["act"] == key and day_of(m["t"]) == today for m in v.memories[-6:]):
        return
    pool = w.content.templates["memory"][key]
    lines = pool.get("good" if value >= 0 else "bad")
    if not lines:
        return
    text = lines[int(w.rng.uniform("frase", v.id) * len(lines))]
    fill.setdefault("lugar", w.loc(v.place, v))
    text = text.format(**fill)
    remember(w, v, text[0].upper() + text[1:], value, importance, about, tags, key)


def outcome(w, v, act: Act, a, done: float, elapsed: int, cut: str) -> None:
    account(v, a, elapsed)
    v.last[a.id] = w.time
    if a.id == "dormir":
        _wake(w, v, act, elapsed, cut)
        return
    if a.id in ("esperar", "insone"):
        return
    p = w.p
    loads = utility.drive_loadings(v, _Bare(a, act))
    drives.satisfy(v, w.time, p, loads, done * (0.5 if a.group == "rotina" else 1.0))
    if a.emotions:
        emotions.feel(w, v, a.emotions, done)
    if a.group in ("lazer", "criação"):
        emotions.feel(w, v, {"boredom": -0.35, "satisfaction": 0.12, "stress": -0.10}, done)
    elif a.id == "a_toa":
        emotions.feel(w, v, {"boredom": 0.10}, done)
    elif a.group == "trabalho":
        emotions.feel(w, v, {"boredom": 0.10, "stress": 0.05}, done)
    if a.impulse and w.on["impulses"]:
        v.urges.pop(a.impulse, None)
    reward = enjoyment(w, v, a, done) if a.group not in ("rotina",) else 0.1
    if a.id in DONE:
        changed = DONE[a.id](w, v, act, a, done, reward)
        if changed is not None:
            reward = changed
    if w.story is not None:
        from ..story.moves import finished_alone
        finished_alone(w, v, act, a, done)
    from ..narrative.life import fulfil
    fulfil(w, v, a.id, place=act.place, quality=done - 0.3)
    if a.group != "rotina":
        learn_from(w, v, a, reward)
        emotions.feel(w, v, {"satisfaction": 0.10 * reward} if reward > 0 else {"frustration": -0.10 * reward})
    selfimage.observe(w, v, a.image, witnesses(w, v, v.place), done)


class _Bare:
    """Minimal stand-in so finished activities reuse the drive loadings of the option that started them."""
    __slots__ = ("a", "appt")

    def __init__(self, a, act):
        self.a = a
        self.appt = {"drives": act.info["drives"]} if "drives" in act.info else None


def _wake(w, v, act, elapsed: int, cut: str) -> None:
    v.stats["nights"].append([day_of(w.time), elapsed, round(v.needs[ENERGY], 1), act.info["sono"]["total"]])
    del v.stats["nights"][:-40]
    if elapsed < 180 or cut == "barulho":
        return
    rested = (v.needs[ENERGY] - 80) / 20
    emotions.feel(w, v, {"satisfaction": 0.10 * rested, "stress": -0.12} if rested > 0 else {"stress": -0.10 * rested, "frustration": -0.12 * rested})


def _ate(w, v, act, a, done, reward):
    dish = act.info.get("prato_id")
    if dish:
        joy = (w.content.dishes[dish]["joy"] - 6) / 10
        v.needs[FUN] = clamp(v.needs[FUN] + 4 * joy * done, 0, 100)


def _cooked(w, v, act, a, done, reward):
    if done < 0.5:
        return -0.2
    dish = household.cook(w, v)
    act.info["prato"] = w.content.dishes[dish]["name"]
    from ..society.encounters import serve
    serve(w, v)
    return None


def _worked(w, v, act, a, done, reward):
    s = schedule.shift_on(v, act.start)
    if s is None:
        return None
    worked = max(0, min(w.time, s[1]) - max(act.start, s[0]))
    v.stats["work"] += worked
    amount = round(v.job["wage"] * worked / (s[1] - s[0]) * w.p.wage_scale)
    source = v.job["employer"]
    if v.job.get("stall"):
        source = "ext.clientes"
        skill = 0.7 + 0.35 * v.traits[2] + 0.25 * v.drives[9]
        buyers = w.content.registry.draw("feira.movimento", w.rng, v.id)
        amount = round(amount * (0.45 + 0.11 * buyers * skill))
        rent = cents(w.politics["stall_rent"])
        if rent and w.time >= s[1] - 30:
            due = min(rent, amount)
            household.earn(w, v, source, amount, "vendas", "vendas na feira")
            if due and w.ledger.balance(v.id) >= due:
                w.ledger.post(w.time, v.id, "inst.varela", due, "aluguel da banca", "aluguel da banca")
            amount = 0
    if amount:
        household.earn(w, v, source, amount, "vendas" if v.job.get("stall") else "salário", v.job["title"])
    drives.satisfy(v, w.time, w.p, a.drives, 0.4 * done)
    if abs(reward) > 0.42:
        note(w, v, "trabalho", reward, 0.28 + 0.25 * abs(reward), ("trabalho",))
    return reward


def _studied(w, v, act, a, done, reward):
    v.stats["school"] = v.stats.get("school", 0) + 1
    present = [x for x in witnesses(w, v, v.place) if x.act is None or w.acts[x.act].key == "escola"]
    from ..society.relations import change
    for x in present:  # classmates get to know each other
        change(w, v, x.id, ((6, 0.5), (0, 0.15)), w.p.relation_step)
    return reward


def _odd_job(w, v, act, a, done, reward):
    household.earn(w, v, "ext.visitantes", round(a.wage * done * w.p.wage_scale), "bico", "bico")
    return reward


def _shopped(w, v, act, a, done, reward):
    act.info["porcoes"] = household.shop(w, v)


def _bought(w, v, act, a, done, reward):
    plan = act.info["plano"]
    if household.buy(w, v, plan) is None:
        return -0.3
    name = w.content.objects[plan["type"]]["name"].lower()
    for x in w.houses[v.home].residents:
        other = w.vits[x]
        emotions.feel(w, other, {"satisfaction": 0.12})
        note(w, other, "objeto", 0.5, 0.42, ("casa",), objeto=name)
    return 0.5


def _repaired(w, v, act, a, done, reward):
    house = w.houses[v.home]
    t = household.thing(house, act.info.get("alvo_id"))
    if t is None or not t.broken or done < 0.6:
        return -0.1
    name = w.content.objects[t.type]["name"]
    if household.repair(w, v, house, t):
        w.tell("conserto", w.content.templates["news"]["conserto"].format(nome=v.name, objeto=name, casa=w.content.houses[house.id]["name"] if house.id in w.content.houses else house.id),
               [v.id], house.id, 0.35, "house", ["casa"])
        return 0.5
    return -0.45


def _traded(w, v, act, a, done, reward):
    order = market.plan(w, v)
    if order is None:
        return 0.0
    result = market.execute(w, v, order)
    if abs(result) > 0.2:
        note(w, v, "vitcoin", result if order["side"] == "vender" or result < 0 else -abs(result), 0.4, ("vitcoin", "aposta"))
    return result


def _paid(w, v, act, a, done, reward):
    """Personal debts from the purse, household debts from the cash box first."""
    left = 0
    for d in sorted((d for d in w.debts if d["debtor"] in (v.id, v.home)), key=lambda d: (d["due"], d["id"])):
        if d["debtor"] == v.home and v.home != v.house:
            continue
        payer = d["debtor"]
        reserve = w.houses[v.home].expected_cost if payer == v.home else 200
        left += household.pay_debt(w, d, payer, max(0, w.ledger.balance(payer) - reserve))
        if payer == v.home and d in w.debts and d["due"] < w.time + DAY:  # out of the own pocket, if family matters
            own = round((w.ledger.balance(v.id) - 200) * (0.2 + 0.6 * v.drives[10]))
            left += household.pay_debt(w, d, v.id, max(0, own))
    if left:
        emotions.feel(w, v, {"stress": -0.18, "safety": 0.12, "confidence": 0.05})
        return 0.45
    return -0.2


def _tidied(w, v, act, a, done, reward):
    house = w.houses[v.home]
    house.tidy, house.tidy_t = min(100.0, household.tidiness(house, w.time) + 48 * done), w.time


def _progressed(w, v, act, a, done, reward):
    pr = v.project
    if done < 0.35 or pr["progress"] >= 1:
        return reward
    before = pr["progress"]
    pr["progress"] = round(min(1.0, pr["progress"] + 0.055 * done * (0.6 + 0.5 * v.traits[1] + 0.3 * reward)), 4)
    pr["sessions"] += 1
    if w.story is not None and w.p.carry_layer >= 0.5:
        from ..story import carry
        carry.progressed(w, v, before, pr["progress"])
    if pr["progress"] >= 1:
        note(w, v, "projeto_pronto", 0.9, 0.82, ("orgulho",), projeto=pr["name"])
        emotions.feel(w, v, {"satisfaction": 0.5, "confidence": 0.35, "hope": 0.2})
        from ..psychology.development import shift_traits
        shift_traits(w, v, {"conscientiousness": 1.0, "assertiveness": 0.6}, 0.9)
        w.tell("projeto", w.content.templates["news"]["projeto"].format(nome=v.name, projeto=pr["name"]), [v.id], v.place, 0.72, "city", ["orgulho"])
        return 1.0
    if abs(reward) > 0.45:
        note(w, v, "projeto", reward, 0.34, ("orgulho",) if reward > 0 else (), projeto=pr["name"])
    return reward


def _explored(w, v, act, a, done, reward):
    if abs(reward) > 0.35:
        note(w, v, "explorar", reward, 0.4, ("descoberta",))
    hidden = [f for f in sorted(w.content.facts) if f not in v.knows and v.place == "lugar.estacao" and f in ("fato.passagem", "fato.trem_noturno")]
    if hidden and w.rng.uniform("descoberta", v.id) < 0.12 * v.traits[0] * done:
        learn(w, v, hidden[0], 0.8, "descoberta própria")
        w.tell("descoberta", f"{v.name} reparou em algo estranho na estação.", [v.id], v.place, 0.5, "private", ["segredo"])
        return 0.8
    return reward


def _joint_effort(w, v, act, a, done, reward):
    from ..society.cooperation import contribute
    contribute(w, v, (w.time - act.start) / 60)
    if a.id == "mutirao" and v.adult and w.city["repair"] < 1:  # the hat goes round: material is not free
        gift = min(cents(w.p.mutirao_gift * (0.4 + 1.2 * v.drives[6])), w.ledger.balance(v.id) // 15)
        if gift > 0:
            w.ledger.post(w.time, v.id, "inst.fundo", gift, "doações", "vaquinha do mutirão")
    if abs(reward) > 0.3:
        note(w, v, "mutirao", reward, 0.38, ("comunidade", "estacao"))
    return reward


def _campaigned(w, v, act, a, done, reward):
    from ..society.politics import campaign
    campaign(w, v, done)
    if abs(reward) > 0.3:
        note(w, v, "campanha", reward, 0.4, ("campanha",))
    return reward


def _protested(w, v, act, a, done, reward):
    from ..society.politics import protest
    protest(w, v, done)
    note(w, v, "protestar", reward, 0.45, ("protesto",))
    return reward


def _voted(w, v, act, a, done, reward):
    from ..society.politics import cast
    cast(w, v)
    return 0.3


def _attended(w, v, act, a, done, reward):
    """Shared effects of a gathering are applied once, when it closes (society/institutions.py)."""
    return reward


def _lone_retreat(w, v, act, a, done, reward):
    emotions.feel(w, v, {"stress": -0.10, "hope": 0.05 * v.faith["conviction"]}, done)
    return reward


DONE = {
    "comer_em_casa": _ate, "cozinhar": _cooked, "trabalhar": _worked, "escola": _studied, "bico": _odd_job, "fazer_compras": _shopped,
    "comprar_objeto": _bought, "consertar": _repaired, "vitcoin": _traded, "pagar_contas": _paid, "cuidar_da_casa": _tidied,
    "projeto": _progressed, "explorar": _explored, "mutirao": _joint_effort, "campanha": _campaigned, "protestar": _protested,
    "votar": _voted, "assembleia": _attended, "ritual": _attended, "recolher_se": _lone_retreat, "turno_estacao": _joint_effort,
}


# -- things that happen at the start ----------------------------------------------------------
def _take_portion(w, v, a, info):
    house = w.houses[v.home]
    if house.portions < 1 or not household.edible(w.content, v, house.dish):
        return "acabou"
    house.portions -= 1
    info["prato"], info["prato_id"] = w.content.dishes[house.dish]["name"], house.dish


def _nibble(w, v, a, info):
    house = w.houses[v.home]
    if house.pantry < 0.3:
        return "acabou"
    house.pantry = max(0.0, house.pantry - 0.35)


def _check_pantry(w, v, a, info):
    house = w.houses[v.home]
    if house.pantry < 1 or house.portions >= max(1, len(house.residents) // 2):
        return "alguém já cozinhou"
    if any(w.acts[w.vits[x].act].key == "cozinhar" for x in w.at[house.id] if x != v.id and w.vits[x].act is not None):
        return "a cozinha está ocupada"
    return None


def _public_meal(w, v, a, info):
    if w.ledger.balance("inst.cozinha") >= 80:
        w.ledger.post(w.time, "inst.cozinha", "ext.fornecedores", 80, "refeições", "refeição comunitária")


def _join_gathering(w, v, a, info):
    from ..society.institutions import join
    schedule.drop(v, info.get("appt"))
    no = join(w, v, info["ref"], info)
    if no:
        return no
    g = w.gatherings[info["ref"]]
    if g["kind"] == "cena" and w.content.seeds[g["ref"]].get("meal"):
        info["mesa"] = True
        if g["place"] in w.houses:
            host = w.houses[g["place"]]
            host.pantry = max(0.0, host.pantry - 1.0)
    return None


def _pick_repair(w, v, a, info):
    house = w.houses[v.home]
    broken = [t for t in house.things if t.broken and not t.users]
    if not broken:
        return "já consertado"
    info["alvo_id"] = max(broken, key=lambda t: (w.content.objects[t.type]["price"], -t.id)).id


def _enter_booth(w, v, a, info):
    schedule.drop(v, info.get("appt"))
    return None if w.politics["state"] == "votacao" else "urna fechada"


START = {"comer_em_casa": _take_portion, "lanchar": _nibble, "cozinhar": _check_pantry, "refeicao_comunitaria": _public_meal,
         "ritual": _join_gathering, "assembleia": _join_gathering, "cena": _join_gathering, "encontro": _join_gathering, "convivio": _join_gathering, "consertar": _pick_repair,
         "votar": _enter_booth, "turno_estacao": lambda w, v, a, info: schedule.drop(v, info.get("appt"))}


# -- accidents of the body: no invisible rescue ------------------------------------------------
def accident(w, v) -> None:
    """The bladder reached zero away from (or in the queue for) a toilet."""
    v.needs[BLADDER], v.needs[HYGIENE] = 92.0, max(0.0, v.needs[HYGIENE] - 45)
    seen = witnesses(w, v, v.place)
    emotions.feel(w, v, {"stress": 0.25, "confidence": -0.15, "rejection": 0.05 * min(8, len(seen))})
    v.stats["accidents"] += 1
    note(w, v, "acidente", -0.6, 0.45, ("vergonha",))
    w.tell("acidente", w.content.templates["news"]["acidente"].format(nome=v.name, lugar=w.loc(v.place, v)), [v.id], v.place, 0.35, "house")


def collapse(w, v) -> None:
    """Energy reached zero: the person falls asleep where they are."""
    v.stats["collapses"] += 1
    place = v.place or v.home
    note(w, v, "colapso", -0.7, 0.6, ("medo",))
    w.tell("colapso", w.content.templates["news"]["colapso"].format(nome=v.name, lugar=w.loc(place, v)), [v.id], place, 0.6, "city")
    emotions.feel(w, v, {"stress": 0.2, "confidence": -0.1})
    perform(w, [v], w.content.actions["dormir"], place, 240, {"colapso": True})
