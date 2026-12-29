"""People who are not in the city: visitors before their arrival, and those who left for good.

Someone who is away takes no decision, appears in no room and cannot be called, met or told
anything. Their memories, bonds and secrets stay exactly where they were.
"""
from __future__ import annotations

from ..behavior import activities
from ..psychology import emotions
from ..simulation.clock import DAY, at
from ..vocab import AFFECTION, NEEDS
from . import echo, terms as T
from .state import feel, log

FOREVER = 10 ** 7
FRESH = {"hunger": 62.0, "energy": 82.0, "hygiene": 60.0, "bladder": 70.0, "social": 45.0, "fun": 50.0}


def hide(w) -> None:
    """On the opening night: whoever has not arrived yet is somewhere else."""
    s = w.content.story
    for vid in sorted(s.externals):
        day = s.externals[vid].get("arrives", 1)
        if day > 1 and vid in w.vits:
            leave(w, vid, at(day, 9.5) - w.time)
            w.agenda.at(at(day, 9.5), "story_visitor", {"v": vid})
    for x in s.departures:
        w.agenda.at(at(x["day"], x.get("hour", 5.5)), "story_departure", {"v": x["who"], "why": x["text"]})


def leave(w, vid: str, minutes: int) -> None:
    v = w.vits[vid]
    activities.interrupt(w, v, "partiu")
    w.story["away"][vid] = w.time + minutes
    house = w.houses[v.home]
    if vid in house.residents:
        house.residents.remove(vid)
        house.beds.pop(vid, None)
    v.appointments = []
    activities.depart(w, v, "a_toa", v.home, minutes, {"minutes": 30, "thing": None})


def arrive(w, data: dict) -> None:
    """The train stops and somebody gets off."""
    from ..economy import household
    v = w.vits[data["v"]]
    w.story["away"].pop(v.id, None)
    house = w.houses[v.home]
    if v.id not in house.residents:
        house.residents.append(v.id)
        household.assign_beds(w, house)
    v.needs, v.needs_t = [FRESH[k] for k in NEEDS], w.time
    v.emo_t = w.time
    x = w.content.story.externals.get(v.id, {})
    log(w, "chegada", [v.id], x.get("arrival", "desceu do trem"))
    w.tell("chegada", x.get("arrival_news", f"{v.name} desceu do trem das nove com uma mala."), [v.id], "lugar.estacao", 0.66, "city", ["viagem"])


def depart(w, data: dict) -> None:
    """Somebody is gone. The people who loved them keep going, with one absence more."""
    v = w.vits[data["v"]]
    if v.id in w.story["away"]:
        return
    leave(w, v.id, FOREVER)
    log(w, "partida", [v.id], data["why"])
    w.tell("partida", data["why"], [v.id], "", 0.95, "city", ["luto"])
    for o in sorted(w.vits):
        x = w.vits[o]
        near = max(max(0.0, x.rel_to(v.id)[AFFECTION]), feel(w, o, v.id, T.ATTACHMENT))
        if o != v.id and near > 0.25:
            emotions.feel(w, x, {"loneliness": 0.5 * near, "satisfaction": -0.4 * near, "stress": 0.2 * near})
            lines = w.content.templates["memory"]["luto"]["bad"]
            echo.keep(w, x, lines[int(w.rng.uniform("frase", o) * len(lines))].format(alvo=v.name, lugar=""), 0.30 * near, 0.4 + 0.5 * near, 0.55 + 0.4 * near, [v.id], ["familia", "luto"], "perda", "", "luto")


def here(w, vid: str) -> bool:
    return vid not in w.story["away"]


__all__ = ["hide", "leave", "arrive", "depart", "here", "DAY"]
