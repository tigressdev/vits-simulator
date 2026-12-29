"""A light sampler of processor, memory and graphics card, for the duration of a measurement.

It runs in a thread, costs well under one percent of one core at two samples per second, and
labels every sample with the current phase. Memory and load of the whole machine are kept apart
from ours, because other programs are usually open.
"""
from __future__ import annotations

import csv
import os
import threading
import time
from pathlib import Path

from .hardware import Card, memory
from .profiles import Load

FIELDS = ("t", "phase", "cpu", "cpu_vits", "ram_vits_mb", "ram_free_mb", "gpu", "vram_mb", "gpu_w", "gpu_c")
MEANING = {"t": "segundos desde o início", "phase": "o que estava sendo medido", "cpu": "uso do processador pela máquina inteira (%)", "cpu_vits": "parte desse uso que é do VITS (%)",
           "ram_vits_mb": "memória dos processos do VITS (MB)", "ram_free_mb": "memória livre na máquina (MB)", "gpu": "uso da placa pela máquina inteira (%)",
           "vram_mb": "memória da placa em uso por todos os programas (MB)", "gpu_w": "potência da placa (W)", "gpu_c": "temperatura da placa (°C)"}


class Monitor:
    """``with Monitor() as m: m.phase("name") ...`` then ``m.summary()`` or ``m.write(path)``."""

    def __init__(self, every: float = 0.5):
        self.every, self.rows, self.name = every, [], ""
        self._stop, self._thread, self._t0 = threading.Event(), None, 0.0
        self._load, self._card = Load(), None
        self._mine: dict[int, float] = {}
        try:
            import psutil
            self._ps = psutil
        except ImportError:
            self._ps = None

    def phase(self, name: str) -> None:
        self.name = name

    # -- samples ----------------------------------------------------------------------------------
    def _family(self) -> tuple[float | None, float | None]:
        """Processor seconds and resident memory of this process and everything it started."""
        if not self._ps:
            return None, None
        me, seconds, rss = self._ps.Process(), 0.0, 0
        for p in [me, *me.children(recursive=True)]:
            try:
                c = p.cpu_times()
                now = c.user + c.system
                seconds += now - self._mine.get(p.pid, 0.0 if self.rows else now)
                self._mine[p.pid] = now
                rss += p.memory_info().rss
            except self._ps.Error:
                pass
        return seconds, rss / 2 ** 20

    def _sample(self, span: float) -> dict:
        used, rss = self._family()
        card = self._card.sample() if self._card else {}
        cpu = self._load.look()
        return {"t": round(time.perf_counter() - self._t0, 2), "phase": self.name, "cpu": None if cpu is None else round(cpu, 1),
                "cpu_vits": None if used is None else round(100 * used / span / (os.cpu_count() or 1), 1), "ram_vits_mb": None if rss is None else round(rss),
                "ram_free_mb": round(memory()["available"] / 2 ** 20), **{k: card.get(k) for k in ("gpu", "vram_mb", "gpu_w", "gpu_c")}}

    def _loop(self) -> None:
        last = time.perf_counter()
        while not self._stop.wait(self.every):
            now = time.perf_counter()
            self.rows.append(self._sample(now - last))
            last = now

    def __enter__(self) -> "Monitor":
        self._t0, self._card = time.perf_counter(), Card.open()
        self._family()
        self._load.look()
        self._thread = threading.Thread(target=self._loop, name="vits-monitor", daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *_) -> None:
        self._stop.set()
        self._thread.join()
        if self._card:
            self._card.close()

    # -- results --------------------------------------------------------------------------------------
    def summary(self, phase: str | None = None) -> dict:
        """Mean and peak of every column, for one phase or for everything."""
        rows = [r for r in self.rows if phase is None or r["phase"] == phase]
        out: dict = {"samples": len(rows)}
        for k in FIELDS[2:]:
            xs = [r[k] for r in rows if r[k] is not None]
            if xs:
                out[k] = {"mean": round(sum(xs) / len(xs), 1), "max": max(xs), "min": min(xs)}
        return out

    def write(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="", encoding="utf8") as f:
            w = csv.DictWriter(f, FIELDS, lineterminator="\n")
            w.writeheader()
            w.writerows(self.rows)


def read(path: Path) -> list[dict]:
    """The rows of a resource_usage.csv, with numbers back as numbers."""
    with path.open(encoding="utf8", newline="") as f:
        return [{k: (v if k == "phase" else float(v) if v else None) for k, v in r.items()} for r in csv.DictReader(f)]


def charts(rows: list[dict]) -> list[dict]:
    """Use over time, one unit per chart: percent, watts and megabytes are never mixed."""
    from ..experiments.charts import HUES, chart
    keep = [r for r in rows if r["cpu"] is not None]
    if len(keep) < 2:
        return []
    keep = keep[::max(1, len(keep) // 240)]
    x = [r["t"] for r in keep]

    def line(key: str, label: str, hue: str) -> dict | None:
        ys = [r[key] for r in keep]
        return {"label": label, "y": [y or 0.0 for y in ys], "hue": hue} if any(y is not None for y in ys) else None
    out = []
    for title, unit, top, digits, parts in (
            ("Processador ao longo da medição", "% de todos os núcleos", 100, 0, (("cpu", "Máquina", HUES[2]), ("cpu_vits", "VITS", HUES[0]))),
            ("Placa de vídeo ao longo da medição", "% de uso", 100, 0, (("gpu", "Uso", HUES[1]),)),
            ("Potência da placa", "watts", None, 0, (("gpu_w", "Potência", HUES[3]),)),
            ("Memória", "MB", None, 0, (("ram_vits_mb", "RAM do VITS", HUES[0]), ("vram_mb", "Placa, todos os programas", HUES[1])))):
        series = [s for s in (line(*p) for p in parts) if s]
        if series:
            out.append(chart("lines", title=title, x=x, series=series, unit=unit, x_name="Segundos", digits=digits, floor=0, ceiling=top))
    return out
