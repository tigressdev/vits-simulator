"""Discrete-event agenda with cancellation, rescheduling and exact persistence.

Order for simultaneous events: priority, then a seeded tie-break, then creation order. The
tie-break prevents systematic advantages (for instance, one person always reaching the
shower first because of alphabetical order).
"""
from __future__ import annotations

import heapq

# Lower runs first inside the same minute.
P_WORLD, P_END, P_ALERT, P_IMPULSE, P_DECIDE = 0, 1, 2, 3, 4


class Agenda:
    __slots__ = ("_heap", "_live", "_seq", "processed", "cancelled")

    def __init__(self):
        self._heap: list[tuple[int, int, int, int]] = []
        self._live: dict[int, tuple[int, int, int, str, dict]] = {}
        self._seq = 0
        self.processed = 0
        self.cancelled = 0

    def __len__(self) -> int:
        return len(self._live)

    def at(self, time: int, kind: str, data: dict | None = None, priority: int = P_WORLD, tiebreak: int = 0) -> int:
        if not isinstance(time, int):
            raise TypeError("event times are whole minutes")
        self._seq += 1
        self._live[self._seq] = (time, priority, tiebreak, kind, data or {})
        heapq.heappush(self._heap, (time, priority, tiebreak, self._seq))
        return self._seq

    def cancel(self, event_id: int | None) -> bool:
        if event_id is not None and self._live.pop(event_id, None) is not None:
            self.cancelled += 1
            return True
        return False

    def peek_time(self) -> int | None:
        while self._heap and self._heap[0][3] not in self._live:
            heapq.heappop(self._heap)
        return self._heap[0][0] if self._heap else None

    def pop(self) -> tuple[int, str, dict]:
        while True:
            time, _, _, eid = heapq.heappop(self._heap)
            entry = self._live.pop(eid, None)
            if entry is not None:
                self.processed += 1
                return time, entry[3], entry[4]

    def to_dict(self) -> dict:
        return {"seq": self._seq, "processed": self.processed, "cancelled": self.cancelled,
                "events": [[eid, *self._live[eid]] for eid in sorted(self._live)]}

    @classmethod
    def from_dict(cls, data: dict) -> "Agenda":
        a = cls()
        a._seq, a.processed, a.cancelled = data["seq"], data["processed"], data["cancelled"]
        for eid, time, pr, tie, kind, payload in data["events"]:
            a._live[eid] = (time, pr, tie, kind, payload)
            a._heap.append((time, pr, tie, eid))
        heapq.heapify(a._heap)
        return a
