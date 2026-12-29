"""Everything a player or a researcher can do to a running world, as recorded commands.

A command is data: name, arguments and the exact point of the simulation where it happened
(minute and number of events processed). Scenario + seed + commands reproduce a session, so a
surprising afternoon can be replayed, tested or attached to a bug report.
"""
from __future__ import annotations

from ..behavior import activities, deciding
from ..narrative import director
from ..psychology import impulses, traits
from ..society import encounters, politics
from ..vocab import AUTONOMY, DRIVE_IX, MODES, TRAIT_IX
from .world import FEATURES, Params, World

MAX_ORDERS = 6


class CommandError(ValueError):
    """A request that makes no sense now. The message is shown to the player."""


def _vit(w: World, vid: str):
    v = w.vits.get(vid)
    if v is None:
        raise CommandError("Pessoa desconhecida.")
    return v


# -- commands ----------------------------------------------------------------------------------------------
def set_mode(w: World, mode: str) -> None:
    """Lite <-> Deep. Deep attributes stay stored and untouched while Lite runs."""
    if mode not in MODES:
        raise CommandError("Modo desconhecido.")
    if mode == w.mode:
        return
    w.mode = mode
    w.set_switches(w.switches)
    _sync_impulses(w)


def _sync_impulses(w: World) -> None:
    (impulses.resume_all if w.on["impulses"] else impulses.pause_all)(w)
    if w.story is not None:
        from ..story import clocks
        (clocks.refresh if w.on["impulses"] else clocks.pause_all)(w)


def set_switches(w: World, switches: dict) -> None:
    try:
        w.set_switches({k: bool(x) for k, x in switches.items()})
    except ValueError:
        raise CommandError("Efeito desconhecido.") from None
    _sync_impulses(w)


def set_strategy(w: World, strategy: str) -> None:
    from ..behavior.choice import STRATEGIES
    if strategy not in STRATEGIES:
        raise CommandError("Estratégia de escolha desconhecida.")
    w.strategy = strategy


def set_params(w: World, params: dict) -> None:
    """Change model coefficients. Values outside the documented range are refused."""
    merged = {**w.p.overrides}
    for k, x in params.items():
        meta = w.content.param_meta.get(k)
        if meta is None:
            raise CommandError(f"Parâmetro desconhecido: {k}.")
        lo, hi = meta["range"]
        if not lo <= float(x) <= hi:
            raise CommandError(f"{k} precisa ficar entre {lo} e {hi}.")
        if float(x) == float(meta["value"]):
            merged.pop(k, None)
        else:
            merged[k] = float(x)
    from ..biology.body import settle
    for v in w.vits.values():  # close the books at the old rates before the new ones apply
        settle(v, w.time, w.p)
    w.p = Params(w.content, merged)
    for v in w.vits.values():
        traits.refresh(w, v)


def set_autonomy(w: World, autonomy: str, vit: str = "") -> None:
    if autonomy not in AUTONOMY:
        raise CommandError("Autonomia desconhecida.")
    if vit:
        _vit(w, vit)
    if autonomy != "autonomous" and not (vit or w.focus):
        raise CommandError("Escolha quem você quer acompanhar antes de assumir o controle.")
    before = w.focus
    w.focus = vit or w.focus
    if before and before != w.focus:
        w.vits[before].queue.clear()
    w.autonomy = autonomy
    if autonomy == "autonomous":
        w.vits[w.focus].queue.clear() if w.focus else None
    if w.focus:
        _wake_up(w, w.vits[w.focus])


def _wake_up(w: World, v) -> None:
    """Someone who was only waiting for orders thinks again right away."""
    if v.act is not None and w.acts[v.act].info.get("ordem"):
        activities.interrupt(w, v, "novo comando")
        activities.free(w, v)


def set_drives(w: World, vit: str, drives: dict) -> None:
    """Laboratory: rewrite motivations. Minors keep romance at zero, whatever is asked."""
    v = _vit(w, vit)
    for k, x in drives.items():
        if k not in DRIVE_IX:
            raise CommandError(f"Motivação desconhecida: {k}.")
        if not 0 <= float(x) <= 1:
            raise CommandError("Motivações vão de 0 a 1.")
        if k == "romance" and not v.adult and float(x) > 0:
            raise CommandError("Menores de idade não têm motivação romântica.")
    for k, x in drives.items():
        v.drives[DRIVE_IX[k]] = float(x)
    traits.refresh(w, v)


def set_traits(w: World, vit: str, values: dict) -> None:
    v = _vit(w, vit)
    for k, x in values.items():
        if k not in TRAIT_IX or not 0 <= float(x) <= 1:
            raise CommandError(f"Traço inválido: {k}.")
    from ..biology.body import settle
    settle(v, w.time, w.p)
    for k, x in values.items():
        i = TRAIT_IX[k]
        v.traits[i] = v.traits0[i] = float(x)  # the new temperament is also the new reference for drift
    traits.refresh(w, v)


def order(w: World, vit: str, act: str, target: str = "", place: str = "", now: bool = False) -> None:
    """Queue an action for the person being controlled."""
    v = _vit(w, vit)
    if w.autonomy == "autonomous" or w.focus != v.id:
        raise CommandError(f"{v.name} está no modo autônomo. Assuma o controle para dar ordens.")
    a = w.content.actions.get(act)
    if a is None or target and target not in w.vits:
        raise CommandError("Ação desconhecida.")
    if len(v.queue) >= MAX_ORDERS:
        raise CommandError(f"A fila de {v.name} já tem {MAX_ORDERS} ações.")
    item = {"act": act, "target": target}
    if place:
        item["place"] = place
    if now:
        v.queue.insert(0, item)
        if _can_stop(w, v):
            _drop(w, v)
    else:
        v.queue.append(item)
        _wake_up(w, v)


def _can_stop(w: World, v) -> bool:
    """A walk, a scene or a vote in course runs to its end."""
    if v.act is None or w.pending:
        return False
    act = w.acts[v.act]
    return act.phase == "act" and act.key not in ("cena", "votar")


def _drop(w: World, v) -> None:
    activities.interrupt(w, v, "comando")
    activities.free(w, v)


def stop(w: World, vit: str) -> None:
    """Drop the current activity and think again."""
    v = _vit(w, vit)
    if w.autonomy == "autonomous" or w.focus != v.id:
        raise CommandError(f"{v.name} está no modo autônomo.")
    if not _can_stop(w, v):
        raise CommandError("Não dá para interromper agora.")
    _drop(w, v)


def clear_orders(w: World, vit: str) -> None:
    _vit(w, vit).queue.clear()


def answer(w: World, option: str = "") -> None:
    """Settle the decision the simulation is waiting for. Without an option, the person decides alone."""
    p = w.pending
    if p is None:
        raise CommandError("Nenhuma decisão está esperando resposta.")
    if not option:
        w.pending = None
        v = w.vits[p["vit"]]
        if p["kind"] == "resposta":
            encounters.reply(w, p, None)
        elif p["kind"] == "cena":
            director.run_stage(w, p["seed"], p["stage"], alone=True)
        elif p["kind"] == "voto":
            politics.cast(w, v, alone=True)
        else:
            deciding.settle_major(w, v, p["options"][0]["id"], p, "vit")
        return
    chosen = next((o for o in p["options"] if o["id"] == option), None)
    if chosen is None:
        raise CommandError("Essa opção não existe.")
    if chosen["blocked"]:
        raise CommandError(f"Essa opção não está disponível: {chosen['blocked']}.")
    w.pending = None
    if p["kind"] == "resposta":
        encounters.reply(w, p, option == "sim")
    elif p["kind"] == "cena":
        director.resolve(w, p["seed"], p["stage"], option, "jogador")
    elif p["kind"] == "voto":
        politics.settle_vote(w, w.vits[p["vit"]], option)
    else:
        deciding.settle_major(w, w.vits[p["vit"]], option, p)


COMMANDS = {"mode": set_mode, "switches": set_switches, "strategy": set_strategy, "params": set_params, "autonomy": set_autonomy, "drives": set_drives,
            "traits": set_traits, "order": order, "stop": stop, "clear_orders": clear_orders, "answer": answer}


def command(w: World, op: str, **args) -> None:
    """Apply and record. A refused command leaves neither effect nor record."""
    if op not in COMMANDS:
        raise CommandError(f"Comando desconhecido: {op}.")
    at = {"t": w.time, "n": w.agenda.processed}
    COMMANDS[op](w, **args)
    w.commands.append({**at, "op": op, "args": args})


# -- replay ------------------------------------------------------------------------------------------------
def advance_to(w: World, t: int, processed: int) -> None:
    """Reach the exact point of a recorded command: same minute and same number of events."""
    from .engine import HANDLERS
    agenda = w.agenda
    while agenda.processed < processed:
        at, kind, data = agenda.pop()
        w.time = at
        w.rng.day = at // 1440 + 1
        HANDLERS[kind](w, data)
    w.time = max(w.time, t)


def replay(origin: dict, commands: list[dict], until: int) -> World:
    """Rebuild a session from its recipe: scenario, seed, initial mode and recorded commands."""
    from . import engine
    from .scenario import build
    w = build(**origin)
    for c in commands:
        advance_to(w, c["t"], c["n"])
        command(w, c["op"], **c["args"])
    engine.advance(w, until)
    return w
