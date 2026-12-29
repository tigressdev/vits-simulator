"""The future of Moon Station: preferences, influence, assemblies, turnout, vote, consequences.

A preference adds four separate terms per proposal: material impact on the own household and
work, principles and motivations, facts the person actually knows, and influence from people
they trust. Participation is a separate decision with its own costs (Riker & Ordeshook, 1968),
because the audit of version 0.1 showed that its landslide came from who turned up, not from
what the city wanted. Nothing in this file refers to a person, a party or a preferred result.
"""
from __future__ import annotations

import math

from ..biology.body import read
from ..content import cents
from ..psychology import emotions
from ..psychology.memory import learn, remember
from ..simulation import clock
from ..vocab import AFFECTION, DRIVE_IX, ENERGY, RESPECT, TRUST, clamp
from . import schedule

OPTIONS = ("cooperativa", "concessao", "adiamento")
PART_PT = {"material": "O que muda no bolso", "values": "No que acredita", "information": "O que sabe", "social": "O que ouviu dos outros"}
VOTE_NOISE = 0.30
JOB_STAKE = 0.6      # crowns a day at stake for whoever works near the station (same size for every proposal)
HOURS_PER_STEP = 4.0     # volunteer hours that complete one ordinary day of repairs
MAX_STOCK_HOURS = 24.0   # unused effort that can wait for material
CROWN_SCALE = 0.7    # crowns a day that already feel like a lot


def start(w) -> None:
    cal, st = w.content.politics["calendar"], w.content.politics["station"]
    w.politics = {"state": "campanha", "fee": w.p.station_fee, "stall_rent": 0.0, "regime": "atual", "result": "", "votes": {}, "turnout": 0.0,
                  "round": 1, "vote_day": cal["vote_day"], "polls": [], "assemblies": [], "eligible": 0, "campaign": {}}
    w.city.update(crack=st["crack_mm"], repair=0.0, hours=0.0, week_hours=0.0, contributions={}, closed=False)
    for vid in sorted(w.vits):
        w.vits[vid].stance = [0.0, 0.0, 0.0] if w.vits[vid].politics else []
    call(w, cal["vote_day"], cal["assembly_days"])


def call(w, vote_day: int, assembly_days: list[int]) -> None:
    """Put assemblies and the ballot in the city calendar."""
    cal = w.content.politics["calendar"]
    w.politics.update(state="campanha", vote_day=vote_day)
    for d in assembly_days:
        at = clock.at(d, cal["assembly_hour"])
        if at > w.time:
            w.agenda.at(max(w.time, at - 20 * 60), "assembly_call", {"t": at})
    w.agenda.at(clock.at(vote_day, 6), "vote_intent", {})
    w.agenda.at(clock.at(vote_day, cal["vote_open"]), "vote_open", {})
    w.agenda.at(clock.at(vote_day, cal["vote_close"]), "vote_close", {})


# -- preference -------------------------------------------------------------------------------
def material(w, v) -> dict[str, list[tuple[str, float]]]:
    """Expected change per day, in crowns, that falls on this person.

    Household effects are divided among the adults of the house (counting them once per adult
    would multiply the same two crowns by six), and each adult answers for their own hours.
    """
    p = w.p
    fee = w.p.station_fee
    house = [w.vits[x] for x in w.houses[v.home].residents]
    adults = max(1, sum(x.adult for x in house))
    hour = (v.job["wage"] / 100 / max(1.0, v.job["end"] - v.job["start"])) if v.job and v.job["active"] else 0.7
    out = {"cooperativa": [("taxa menor", min(p.coop_fee_cut, fee) / adults), ("horas de turno", -p.coop_hours / 7 * hour)],
           "concessao": [], "adiamento": []}
    stall_days = sum(len(x.job["days"]) for x in house if x.job and x.job.get("stall"))
    if stall_days:
        out["concessao"].append(("aluguel da banca", -p.concession_stall_rent * stall_days / 7 / adults))
    job = v.job or {}
    employer, place = job.get("employer", ""), job.get("place", "")
    if employer in ("inst.varela", "inst.campanha"):
        out["concessao"].append(("contratos para a empresa", JOB_STAKE))
    if employer in ("inst.estacao", "inst.sindicato"):
        out["cooperativa"].append(("emprego mais seguro na estação", 0.5 * JOB_STAKE))
        out["concessao"].append(("risco ao emprego", -0.5 * JOB_STAKE))
    if v.adult and not job and not v.pension:
        out["concessao"].append(("vagas prometidas", 0.5 * JOB_STAKE))
    if place in ("lugar.laboratorio", "lugar.ambulatorio"):
        out["concessao"].append(("obra mais rápida onde trabalha", 0.25 * JOB_STAKE * (p.concession_repair_speed - 1)))
        out["adiamento"].append(("obra parada onde trabalha", -0.5 * JOB_STAKE))
    out["adiamento"].append(("mais duas semanas de incerteza", -0.15))
    return out


def preference(w, v) -> dict[str, dict]:
    """Utility of each proposal with its four parts. Pure."""
    p, money = w.p, material(w, v)
    care = 0.55 + 0.6 * v.drives[DRIVE_IX["security"]] + 0.5 * v.drives[DRIVE_IX["wealth"]]
    out = {}
    for k, name in enumerate(OPTIONS):
        o = w.content.options[name]
        crowns = sum(x for _, x in money[name])
        values = sum(x * v.politics[axis] for axis, x in o["values"].items())
        values += sum(x * (v.drives[DRIVE_IX[d]] - 0.35) for d, x in o["drives"].items())
        info, known = 0.0, []
        for fid, what in v.knows.items():
            for pol in w.fact(fid).get("policy", ()):
                if pol["option"] == name:
                    x = pol["amount"] * what["conf"] * 2.0 * v.drives[DRIVE_IX[pol["via"]]]
                    info += x
                    known.append((fid, round(x, 3)))
        parts = {"material": p.vote_material * care * math.tanh(crowns / CROWN_SCALE), "values": p.vote_values * values,
                 "information": p.vote_information * info, "social": p.vote_social * v.stance[k]}
        out[name] = {"u": sum(parts.values()), "parts": parts, "facts": known, "money": money[name]}
    return out


def favourite(w, v) -> tuple[str, float]:
    """Preferred proposal and its margin over the runner-up."""
    pref = preference(w, v)
    ranked = sorted(OPTIONS, key=lambda o: (-pref[o]["u"], o))
    return ranked[0], pref[ranked[0]]["u"] - pref[ranked[1]]["u"]


def poll(w) -> dict[str, int]:
    """How the adults would split today if everybody voted for their favourite (a laboratory reading)."""
    out = dict.fromkeys(OPTIONS, 0)
    for vid in sorted(w.vits):
        v = w.vits[vid]
        if v.politics:
            out[favourite(w, v)[0]] += 1
    return out


# -- influence ----------------------------------------------------------------------------------
def persuade(w, speaker, listener, quality: float, done: float, rate: float = 0.22) -> None:
    """Bounded, trust-weighted pull towards the speaker (after Friedkin & Johnsen, 1990)."""
    if not w.on["influence"] or not speaker.politics or not listener.politics:
        return
    r = listener.rel_to(speaker.id)
    weight = clamp(0.25 + 0.5 * r[TRUST] + 0.35 * r[RESPECT] + 0.2 * r[AFFECTION] - 0.5 * r[5], -0.15, 1.0)
    step = rate * done * weight * (0.35 + 0.8 * listener.politics["openness"]) * (1.0 if quality >= 0 else -0.35)
    a, b = preference(w, speaker), preference(w, listener)
    for k, o in enumerate(OPTIONS):
        listener.stance[k] = clamp(listener.stance[k] + step * clamp(a[o]["u"] - b[o]["u"], -1.5, 1.5), -1.2, 1.2)


def campaign(w, v, done: float) -> None:
    """Public campaigning reaches whoever is at the market."""
    here = [w.vits[x] for x in w.at[v.place] if x != v.id and w.vits[x].politics]
    for x in here:
        persuade(w, v, x, 0.5, done, 0.12)
    w.politics["campaign"][v.id] = w.politics["campaign"].get(v.id, 0) + 1
    if here:
        w.tell("campanha", f"{v.name} fez campanha {w.loc(v.place)} para {len(here)} pessoas.", [v.id], v.place, 0.32, "city", ["campanha"])


def protest(w, v, done: float) -> None:
    here = [w.vits[x] for x in w.at[v.place] if x != v.id and w.vits[x].politics]
    for x in here:
        persuade(w, v, x, 0.3, done, 0.10)
    w.tell("protesto", f"{v.name} protestou {w.loc(v.place)}.", [v.id], v.place, 0.45, "city", ["protesto"])


# -- assemblies ------------------------------------------------------------------------------------
def announce(w, at: int) -> None:
    """The day before: every adult hears about it and decides whether they mean to go.

    Intention is one explicit draw from named terms; going is still a decision of the evening.
    """
    cal = w.content.politics["calendar"]
    invited = {}
    for vid in sorted(w.vits):
        v = w.vits[vid]
        if not v.politics:
            continue
        odds = sum(x for _, x in assembly_terms(w, v))
        if w.rng.uniform("assembleia", vid) < 1 / (1 + math.exp(-odds)):
            invited[vid] = 4.6 + 1.4 * v.politics["engagement"]
    schedule.gather(w, "assembleia", cal["assembly_place"], at, at + cal["assembly_minutes"], "Assembleia da estação", invited)
    w.tell("assembleia", "A Câmara chamou assembleia sobre a estação.", [], cal["assembly_place"], 0.4, "city", ["estacao"])


def assembly(w, g: dict, here: list) -> None:
    """Speeches: the most assertive and engaged talk, the rest listen and update through trust."""
    if len(here) < 2:
        w.tell("assembleia", "A assembleia não teve gente para abrir.", [v.id for v in here], g["place"], 0.5, "city", ["estacao"])
        return
    floor = sorted(here, key=lambda v: (-(v.traits[8] + v.politics["engagement"] + 0.6 * v.traits[2] + 0.5 * w.rng.uniform("palavra", v.id)), v.id))
    speakers = floor[:min(5, max(2, len(here) // 3))]
    revealed = []
    for s in speakers:
        side = favourite(w, s)[0]
        for fid in list(s.knows):
            f = w.fact(fid)
            if fid in w.public or not f.get("policy"):
                continue
            helps = sum(x["amount"] * (1 if x["option"] == side else -1) for x in f["policy"])
            # people bring up what helps their side; only honesty makes them bring up the rest
            chance = (0.9 if helps > 0 else 0.5 * s.traits[5]) * (1 - f["secrecy"]) * (1 - f["harm"].get(s.id, 0.0))
            if w.rng.uniform("revela", s.id) < chance:
                publish(w, fid, here, s.id)
                revealed.append(fid)
        for x in here:
            if x is not s:
                persuade(w, s, x, 0.5, 1.0, 0.11)
        s.stats["speeches"] = s.stats.get("speeches", 0) + 1
        emotions.feel(w, s, {"confidence": 0.08, "satisfaction": 0.10})
    split = {o: 0 for o in OPTIONS}
    for v in here:
        split[favourite(w, v)[0]] += 1
    w.politics["assemblies"].append({"t": w.time, "present": len(here), "speakers": [s.id for s in speakers], "split": split, "revealed": revealed})
    names = ", ".join(s.name for s in speakers[:3])
    w.tell("assembleia", f"Assembleia com {len(here)} pessoas. Falaram {names}.", [v.id for v in here], g["place"], 0.7, "city", ["estacao"], {"divisao": split})
    from ..behavior.activities import note
    for v in here:
        heard = v in speakers
        note(w, v, "assembleia", 0.5 if heard else -0.25 if v.politics["engagement"] > 0.7 else 0.1, 0.46 if heard else 0.34, ("estacao",))


def publish(w, fid: str, witnesses=(), source: str = "") -> None:
    """A fact becomes public. Those present know now; the rest will hear about it over the next days."""
    if fid in w.public:
        return
    w.public[fid] = w.time
    f = w.fact(fid)
    from .encounters import react
    for v in witnesses:
        if learn(w, v, fid, 0.97, "testemunha", source):
            react(w, v, fid, source)
    w.tell("revelacao", f"Agora é público: {f['text']}", f["about"], "", 0.85, "city", ["segredo"], {"fato": fid})


def spread_public(w) -> None:
    """Daily: news reaches people with a delay, never instantly."""
    from .encounters import react
    fresh = [f for f, t in w.public.items() if w.time - t < 12 * clock.DAY]
    for vid in sorted(w.vits):
        v = w.vits[vid]
        for fid in fresh:
            if fid not in v.knows and v.age >= 9 and w.rng.uniform("noticia", vid) < 0.55 + 0.25 * v.traits[2]:
                learn(w, v, fid, 0.85, "público")
                react(w, v, fid)


def assembly_terms(w, v) -> list[tuple[str, float]]:
    """Log-odds of meaning to attend. An evening among neighbours costs more than ten minutes at the ballot box."""
    margin = favourite(w, v)[1]
    fear = v._cache.fear.get("palco", 0.0)
    return [("base", -2.5), ("engajamento", 3.9 * v.politics["engagement"]), ("quanto está em jogo", 0.8 * min(1.6, margin)),
            ("gosta de gente", 0.8 * (v.traits[2] - 0.5)), ("distância", -0.02 * w.content.travel(v.home, w.content.politics["calendar"]["assembly_place"])),
            ("medo de se expor", -0.5 * fear), ("idade", -0.4 if v.age > 72 else 0.0)]


# -- the ballot --------------------------------------------------------------------------------------
def turnout_terms(w, v) -> list[tuple[str, float]]:
    """Log-odds of taking part. Stake, duty, social norm and costs are kept apart."""
    _, margin = favourite(w, v)
    close = [w.vits[o] for o, r in v.rel.items() if r[TRUST] > 0.45 and w.vits[o].politics]
    norm = sum(o.politics["engagement"] for o in close) / len(close) if close else 0.45
    travel = w.content.travel(v.home, w.content.politics["calendar"]["assembly_place"])
    s = schedule.shift_on(v, w.time)
    e = emotions.at(v, w.time)
    return [("base", -1.35), ("engajamento", 2.8 * v.politics["engagement"]), ("quanto está em jogo", 1.1 * min(1.6, margin)),
            ("senso de dever", 1.0 * (v.traits[1] - 0.5)), ("exemplo dos próximos", 1.6 * (norm - 0.5)),
            ("distância", -0.025 * travel), ("trabalha no dia", -0.6 if s else 0.0), ("cansaço", -0.012 * max(0.0, 60 - read(v, w.time, w.p)[ENERGY])),
            ("ânimo", 0.5 * (e[6] - 0.4) - 0.5 * (e[3] - 0.3))]


def intend(w) -> None:
    """Morning of the ballot: each adult decides once whether to go, and roughly when."""
    cal = w.content.politics["calendar"]
    base = w.time - w.time % clock.DAY
    w.politics["eligible"] = 0
    for vid in sorted(w.vits):
        v = w.vits[vid]
        v.voted = ""
        if not v.politics:
            continue
        w.politics["eligible"] += 1
        odds = sum(x for _, x in turnout_terms(w, v))
        prob = 1 / (1 + math.exp(-odds))
        if w.rng.uniform("comparecer", vid) < prob:
            hour = cal["vote_open"] + 0.3 + (cal["vote_close"] - cal["vote_open"] - 2.0) * w.rng.uniform("comparecer", vid)
            schedule.appoint(w, v, "votar", cal["assembly_place"], base + round(hour * 60), base + round(cal["vote_close"] * 60),
                             "Votação da estação", 4.4 + 1.2 * v.politics["engagement"], "", base + round(cal["vote_close"] * 60) - 25)


def open_vote(w) -> None:
    w.politics.update(state="votacao", votes=dict.fromkeys(OPTIONS, 0))
    w.tell("votacao", "As urnas abriram na estação.", [], "lugar.estacao", 0.6, "city", ["estacao"])


def cast(w, v, alone: bool = False) -> None:
    """In the booth. A person under control waits for the player, unless told to decide ``alone``."""
    if w.politics["state"] != "votacao" or v.voted:
        return
    pref = preference(w, v)
    if v.id == w.focus and w.autonomy != "autonomous" and not alone:
        order = sorted(OPTIONS, key=lambda o: (-pref[o]["u"], o))
        w.pending = {"kind": "voto", "vit": v.id, "t": w.time, "title": "Na cabine", "text": f"{v.name} está com a cédula na mão. O futuro da estação cabe num X.",
                     "options": [{"id": o, "label": w.content.options[o]["name"], "cost": w.content.options[o]["text"], "score": round(pref[o]["u"], 3), "blocked": "",
                                  "why": [{"k": k, "label": PART_PT[k], "v": round(x, 3)} for k, x in pref[o]["parts"].items() if abs(x) >= 0.005]} for o in order]}
        return
    best = max(x["u"] for x in pref.values())
    from ..simulation.distributions import categorical
    o = OPTIONS[categorical(w.rng.uniform("voto", v.id), [math.exp((pref[k]["u"] - best) / VOTE_NOISE) for k in OPTIONS])]
    settle_vote(w, v, o)


def settle_vote(w, v, option: str) -> None:
    v.voted = option
    w.politics["votes"][option] += 1


def close_vote(w) -> None:
    votes = w.politics["votes"]
    total = sum(votes.values())
    top = max(votes.values()) if total else 0
    leaders = [o for o in OPTIONS if votes.get(o, 0) == top]
    result = leaders[0] if total and len(leaders) == 1 else "adiamento"
    turnout = total / max(1, w.politics["eligible"])
    w.politics.update(result=result, turnout=round(turnout, 4), state="decidida")
    if turnout >= 0.7:
        w.flags.setdefault("quorum_alto", w.time)
    count = ", ".join(f"{w.content.options[o]['name'].lower()} {votes.get(o, 0)}" for o in OPTIONS)
    tie = " Houve empate no topo." if total and len(leaders) > 1 else ""
    w.result_history.append({"t": w.time, "result": result, "votes": dict(votes), "turnout": round(turnout, 4), "round": w.politics["round"]})
    w.tell("resultado", f"Resultado: {w.content.options[result]['name']}. Votos: {count}. Comparecimento de {turnout:.0%}.{tie}", [], "lugar.estacao", 1.0, "city", ["estacao"])
    enact(w, result)
    for vid in sorted(w.vits):
        v = w.vits[vid]
        if v.politics:
            _feel_result(w, v, result)


def _feel_result(w, v, result: str) -> None:
    best, margin = favourite(w, v)
    stake = min(1.0, margin) * (0.3 + 0.7 * v.politics["engagement"])
    won = best == result
    emotions.feel(w, v, {"satisfaction": 0.35 * stake, "hope": 0.3 * stake} if won else {"frustration": 0.35 * stake, "hope": -0.25 * stake})
    if stake > 0.35:
        name = w.content.options[result]["name"].lower()
        remember(w, v, f"A cidade escolheu: {name}. {'Eu também.' if won else 'Eu, não.'}", 0.6 * stake if won else -0.6 * stake, 0.4 + 0.4 * stake,
                 tags=("estacao",), act="resultado")


def enact(w, result: str) -> None:
    """Persistent consequences of each result."""
    pol = w.politics
    if result == "cooperativa":
        pol.update(regime="cooperativa", fee=max(0.0, w.p.station_fee - w.p.coop_fee_cut), stall_rent=0.0)
    elif result == "concessao":
        pol.update(regime="concessao", fee=w.p.station_fee, stall_rent=w.p.concession_stall_rent)
    else:
        cal = w.content.politics["calendar"]
        pol["round"] += 1
        again = clock.day_of(w.time) + cal["retry_days"]
        call(w, again, [again - 4, again - 2])
        return
    w.flags.setdefault("estacao_decidida", w.time)


def roster(w) -> None:
    """Mondays under the cooperative: willing adults receive a two-hour shift this week."""
    if w.politics["regime"] != "cooperativa":
        return
    base = w.time - w.time % clock.DAY
    for vid in sorted(w.vits):
        v = w.vits[vid]
        if not v.politics or v.age > 72:
            continue
        slots = [(d, h) for d in range(7) for h in (9.0, 18.0) if not _clashes(v, base + d * clock.DAY, h)]
        if not slots:
            continue
        d, h = slots[int(w.rng.uniform("escala", vid) * len(slots))]
        start = base + d * clock.DAY + round(h * 60)
        agree = favourite(w, v)[0] == "cooperativa"
        odds = -0.3 + 1.8 * (v.traits[1] - 0.5) + (1.0 if agree else -1.0) + 1.6 * (v.drives[DRIVE_IX["belonging"]] - 0.4) + 1.0 * (v.politics["engagement"] - 0.5)
        if w.rng.uniform("escala.aceite", vid) >= 1 / (1 + math.exp(-odds)):
            continue
        schedule.appoint(w, v, "turno_estacao", "lugar.estacao", start, start + round(w.p.coop_hours * 60), "Turno da cooperativa", 3.6 + 1.4 * v.traits[1], "",
                         start + round(w.p.coop_hours * 30))


def _clashes(v, day_start: int, hour: float) -> bool:
    s = schedule.shift_on(v, day_start)
    return bool(s and s[0] - 90 < day_start + hour * 60 < s[1] + 30)


def daily(w) -> None:
    """The building ages, repairs advance, and the consequences reach people's work."""
    st, city = w.content.politics["station"], w.city
    regime = w.politics["regime"]
    if city["repair"] < 1.0:
        works(w, st, city, regime)
        city["crack"] = round(city["crack"] + st["growth_mm_day"] * (1.0 - city["repair"]), 4)
    if not city["closed"] and city["crack"] >= st["closing_mm"] and city["repair"] < 0.6:
        city["closed"] = True
        w.tell("interdicao", "A ala norte foi interditada: a rachadura passou do limite.", [], "lugar.laboratorio", 0.95, "city", ["laudo"])
        _lab_jobs(w, False)
    elif city["closed"] and city["repair"] >= 0.6:
        city["closed"] = False
        w.tell("interdicao", "A ala norte reabriu.", [], "lugar.laboratorio", 0.8, "city", ["laudo"])
        _lab_jobs(w, True)
    if regime == "concessao":  # the operator pays the station for the right to run it
        due = min(cents(6), w.ledger.balance("inst.varela"))
        if due:
            w.ledger.post(w.time, "inst.varela", "inst.estacao", due, "outorga", "outorga da concessão")
    w.politics["polls"].append([clock.day_of(w.time), *poll(w).values()])
    del w.politics["polls"][:-60]


def works(w, st: dict, city: dict, regime: str) -> None:
    """One day of repairs. Material costs money and hands cost hours: whichever is short sets the pace.

    Under the concession the operator pays and hires. Otherwise volunteers do the work with material
    bought by the joint fund and, after it, by the station; hours without material wait for the next day.
    """
    if regime == "concessao":
        want, payers = st["base_repair"] * w.p.concession_repair_speed, ("inst.varela",)
    else:
        want, payers = st["base_repair"] * min(2.0, city["hours"] / HOURS_PER_STEP), ("inst.fundo", "inst.estacao")
    want = min(want, 1.0 - city["repair"])
    price = cents(st["repair_cost"])
    cost, paid = round(want * price), 0
    for payer in payers:
        part = min(cost - paid, w.ledger.balance(payer))
        if part > 0:
            w.ledger.post(w.time, payer, "ext.fornecedores", part, "obra da ala norte", "material da ala norte")
            paid += part
    if regime != "concessao":
        used = HOURS_PER_STEP * paid / price / st["base_repair"]
        city["hours"] = round(min(MAX_STOCK_HOURS, max(0.0, city["hours"] - used)), 3)
    if not paid:
        return
    done = city["repair"] + paid / price
    city["repair"] = 1.0 if done > 1.0 - 1e-6 else round(done, 6)
    if city["repair"] == 1.0:
        w.tell("obra", "A ala norte ficou pronta. A rachadura virou cicatriz.", [], "lugar.laboratorio", 0.9, "city", ["estacao", "laudo"])


def operator(w) -> str:
    """Who receives the station fee: the city, or the company that won the concession."""
    return "inst.varela" if w.politics["regime"] == "concessao" else "inst.estacao"


def _lab_jobs(w, active: bool) -> None:
    for vid in sorted(w.vits):
        v = w.vits[vid]
        if v.job and v.job["place"] == "lugar.laboratorio":
            v.job["active"] = active
            emotions.feel(w, v, {"stress": 0.3, "safety": -0.3} if not active else {"hope": 0.2, "safety": 0.2})
