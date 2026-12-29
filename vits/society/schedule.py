"""What time is it for whom: shifts, school, appointments and gatherings.

A gathering (vigil, assembly, scene, cooperative shift) is a shared place and time. Being
invited creates an *appointment* in the person's diary; attending is still their decision.
"""
from __future__ import annotations

from ..simulation import clock

SCHOOL = (7.5, 12.0)
SCHOOL_PLACE = "lugar.escola"
NOTICE = 15  # people start getting ready this many minutes before leaving


def shift_on(v, t: int):
    """(start, end, place, kind) of the shift or class on the day of ``t``, or None."""
    wd = clock.weekday(t)
    base = t - t % clock.DAY
    j = v.job
    if j and j["active"]:
        if wd in j["days"]:
            return base + round(j["start"] * 60), base + round(j["end"] * 60), j["place"], "job"
    elif v.age < 18 and v.age >= 6 and wd < 5:
        return base + round(SCHOOL[0] * 60), base + round(SCHOOL[1] * 60), SCHOOL_PLACE, "school"
    return None


def next_shift(v, t: int):
    """The current shift, or the next one within a day."""
    s = shift_on(v, t)
    if s and t < s[1] - 20:
        return s
    return shift_on(v, t - t % clock.DAY + clock.DAY)


def at_shift(v, t: int) -> bool:
    s = shift_on(v, t)
    return bool(s and s[0] <= t < s[1])


def is_open(w, place: str, t: int, minutes: int = 0) -> bool:
    hours = w.content.places[place].get("open")
    if not hours:
        return True
    m = t % clock.DAY
    return hours[0] * 60 <= m and m + minutes * 0.5 <= hours[1] * 60


def leave_by(w, v, place: str, start: int) -> int:
    origin = v.place or v.home
    return start - w.content.travel(origin, place) - NOTICE


def horizon(w, v, t: int, include_shift: bool = True) -> int | None:
    """When the diary next asks this person to move. Activities are cut short at that moment."""
    due = []
    if include_shift:
        s = next_shift(v, t)
        if s:
            x = leave_by(w, v, s[2], s[0])
            if x > t:
                due.append(x)
    for a in v.appointments:
        if not a["declined"]:
            x = leave_by(w, v, a["place"], a["start"])
            if x > t:
                due.append(x)
    return min(due) if due else None


# -- gatherings -------------------------------------------------------------------------------
def gather(w, kind: str, place: str, start: int, end: int, label: str, invited: dict[str, float], ref: str = "",
           latest: int | None = None) -> str:
    """Create a gathering and write it in every invited person's diary (value = pull in utils)."""
    gid = f"{kind}:{w.new_id()}"
    w.gatherings[gid] = {"id": gid, "kind": kind, "place": place, "start": start, "end": end, "label": label,
                         "invited": sorted(invited), "present": [], "ref": ref, "state": "marcado"}
    for vid in sorted(invited):
        appoint(w, w.vits[vid], kind, place, start, end, label, invited[vid], gid, latest)
    w.agenda.at(start, "gather_open", {"g": gid})
    w.agenda.at(end, "gather_close", {"g": gid})
    return gid


def appoint(w, v, kind: str, place: str, start: int, end: int, label: str, pull: float, ref: str = "", latest: int | None = None) -> dict:
    a = {"id": w.new_id(), "kind": kind, "place": place, "start": start, "end": end, "label": label, "pull": round(pull, 4), "ref": ref,
         "latest": latest if latest is not None else end - 20, "declined": False}
    v.appointments.append(a)
    v.appointments.sort(key=lambda x: (x["start"], x["id"]))
    return a


def drop(v, appointment_id: int) -> None:
    v.appointments = [a for a in v.appointments if a["id"] != appointment_id]


def expire(w, v) -> None:
    if v.appointments and any(a["latest"] < w.time for a in v.appointments):
        v.appointments = [a for a in v.appointments if a["latest"] >= w.time]
