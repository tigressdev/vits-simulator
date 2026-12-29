"""Counter-based random streams.

Every random decision belongs to a stream identified by (seed, subsystem, entity). A stream
has no history: value ``n`` of day ``d`` is a pure function of (key, d, n). Consequences:

* consuming numbers in one stream never shifts another one (no accidental coupling);
* counters restart every simulated day, so two paired runs that diverge on day 2 read the
  same numbers again on day 3 (common random numbers stay useful);
* a snapshot stores two integers per stream instead of a 2.5 KB Mersenne Twister state.

The mixing function is SplitMix64 (Steele, Lea & Flood, 2014). Keys are derived with BLAKE2b.
"""
from __future__ import annotations

from hashlib import blake2b

MASK = (1 << 64) - 1
GAMMA = 0x9E3779B97F4A7C15
DAY_GAMMA = 0xD1B54A32D192ED03
_INV = 2.0 ** -52


def mix64(z: int) -> int:
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK
    return z ^ (z >> 31)


def splitmix64(seed: int, count: int) -> list[int]:
    """Plain SplitMix64 sequence; used to check the published reference vector."""
    return [mix64((seed + (i + 1) * GAMMA) & MASK) for i in range(count)]


def derive_key(*parts) -> int:
    text = "\x1f".join(str(p) for p in parts)
    return int.from_bytes(blake2b(text.encode("utf8"), digest_size=8).digest(), "big")


def to_unit(value: int) -> float:
    """Map 64 random bits to the OPEN interval (0, 1): safe for log() and inverse CDFs."""
    return ((value >> 12) + 0.5) * _INV


class RngHub:
    """All random streams of one simulation."""

    __slots__ = ("seed", "day", "_streams")

    def __init__(self, seed: int):
        self.seed = seed
        self.day = 0
        self._streams: dict[tuple[str, str], list[int]] = {}  # -> [key, day, n, day_base]

    def uniform(self, subsystem: str, entity: str = "") -> float:
        s = self._streams.get((subsystem, entity))
        if s is None:
            s = self._streams[(subsystem, entity)] = [derive_key(self.seed, subsystem, entity), -1, 0, 0]
        if s[1] != self.day:
            s[1], s[2] = self.day, 0
            s[3] = mix64((s[0] ^ (self.day * DAY_GAMMA)) & MASK)
        s[2] += 1
        return to_unit(mix64((s[3] + s[2] * GAMMA) & MASK))

    def fixed(self, *parts) -> float:
        """Stateless draw tied to a semantic key (e.g. chemistry between two people)."""
        return to_unit(mix64(derive_key(self.seed, "fixed", *parts)))

    def tiebreak(self, time: int, entity: str) -> int:
        """Fair, reproducible order for simultaneous events (no alphabetical privilege)."""
        return mix64(derive_key(self.seed, "tie", time, entity)) >> 16

    # -- persistence -------------------------------------------------------------------
    def to_dict(self) -> dict:
        return {"seed": self.seed, "day": self.day,
                "streams": {f"{a}\x1f{b}".replace("\x1f", "|"): [s[1], s[2]]
                            for (a, b), s in sorted(self._streams.items())}}

    @classmethod
    def from_dict(cls, data: dict) -> "RngHub":
        hub = cls(data["seed"])
        hub.day = data["day"]
        for name, (day, n) in data["streams"].items():
            sub, _, ent = name.partition("|")
            key = derive_key(hub.seed, sub, ent)
            hub._streams[(sub, ent)] = [key, day, n, mix64((key ^ (day * DAY_GAMMA)) & MASK) if day >= 0 else 0]
        return hub
