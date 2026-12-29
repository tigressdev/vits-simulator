"""Simulated calendar. Time is a whole number of minutes; minute 0 is day 1, 00:00.

Day 1 is a Monday, so day 7 (the station vote) falls on a Sunday as in the original story.
"""
from __future__ import annotations

HOUR = 60
DAY = 1440
START = 6 * HOUR  # scenarios open on day 1 at 06:00
WEEKDAYS = ("segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo")


def day_of(t: int) -> int:
    return t // DAY + 1


def minute_of_day(t: int) -> int:
    return t % DAY


def weekday(t: int) -> int:
    return (t // DAY) % 7


def at(day: int, hour: float) -> int:
    return (day - 1) * DAY + round(hour * HOUR)


def hhmm(t: int) -> str:
    m = t % DAY
    return f"{m // 60:02d}:{m % 60:02d}"


def label(t: int) -> str:
    return f"Dia {day_of(t)}, {WEEKDAYS[weekday(t)]}, {hhmm(t)}"


def daylight(t: int) -> float:
    """0 at night, 1 during the day, linear dawn (05:30-07:30) and dusk (18:30-20:30)."""
    h = (t % DAY) / 60
    if h < 5.5 or h >= 20.5:
        return 0.0
    if h < 7.5:
        return (h - 5.5) / 2
    if h < 18.5:
        return 1.0
    return (20.5 - h) / 2
