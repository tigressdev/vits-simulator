"""What this machine has and how VITS would use it. Read only: nothing is configured here.

Each fact names where it came from, because psutil, NVML and nvidia-smi are all optional.
"""
from __future__ import annotations

import contextlib
import importlib.metadata
import importlib.util
import multiprocessing
import os
import platform
import shutil
import struct
import subprocess
import sys
import sysconfig

from . import profiles

GB = 2 ** 30
LIBRARIES = ("numpy", "scipy", "psutil", "nvidia-ml-py", "cupy-cuda13x", "cupy-cuda12x", "numba", "torch", "jax")


# -- processor and memory --------------------------------------------------------------------------
def cpu_name() -> str:
    try:
        if sys.platform == "win32":
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
                return winreg.QueryValueEx(k, "ProcessorNameString")[0].strip()
        if sys.platform == "darwin":
            return subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True, timeout=5).stdout.strip()
        with open("/proc/cpuinfo", encoding="utf8") as f:
            return next(line.split(":", 1)[1].strip() for line in f if line.startswith("model name"))
    except (OSError, StopIteration, subprocess.SubprocessError):
        return platform.processor() or "desconhecido"


def memory() -> dict:
    """Total and available RAM in bytes."""
    try:
        import psutil
        m = psutil.virtual_memory()
        return {"total": m.total, "available": m.available, "source": "psutil"}
    except ImportError:
        pass
    if sys.platform == "win32":
        import ctypes

        class Status(ctypes.Structure):
            _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(k, ctypes.c_ulonglong) for k in ("total", "available", "a", "b", "c", "d", "e")]
        s = Status()
        s.length = ctypes.sizeof(s)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s))
        return {"total": s.total, "available": s.available, "source": "GlobalMemoryStatusEx"}
    try:
        page = os.sysconf("SC_PAGE_SIZE")
        return {"total": page * os.sysconf("SC_PHYS_PAGES"), "available": page * os.sysconf("SC_AVPHYS_PAGES"), "source": "sysconf"}
    except (ValueError, OSError, AttributeError):
        return {"total": 0, "available": 0, "source": "indisponível"}


def fast_cores() -> list[int]:
    """Logical processors of the fastest kind. Hybrid chips mix two kinds, and the slow one takes almost twice as long.

    Empty when every core is alike or the system does not tell.
    """
    kinds: dict[int, int] = {}
    if sys.platform == "win32":
        import ctypes
        f = ctypes.windll.kernel32.GetSystemCpuSetInformation
        size = ctypes.c_ulong(0)
        f(None, 0, ctypes.byref(size), None, 0)
        buffer = ctypes.create_string_buffer(size.value)
        if size.value and f(buffer, size, ctypes.byref(size), None, 0):
            at = 0
            while at < size.value:  # SYSTEM_CPU_SET_INFORMATION: size, type, id, group, logical index, core, cache, node, efficiency class
                step = struct.unpack_from("<L", buffer.raw, at)[0]
                logical, efficiency = struct.unpack_from("<B", buffer.raw, at + 14)[0], struct.unpack_from("<B", buffer.raw, at + 18)[0]
                kinds[logical] = efficiency
                at += step
    elif sys.platform.startswith("linux"):
        for i in range(os.cpu_count() or 1):
            try:
                with open(f"/sys/devices/system/cpu/cpu{i}/cpu_capacity", encoding="ascii") as f:
                    kinds[i] = int(f.read())
            except (OSError, ValueError):
                return []
    top = max(kinds.values(), default=0)
    fast = sorted(i for i, k in kinds.items() if k == top)
    return fast if 0 < len(fast) < len(kinds) else []


@contextlib.contextmanager
def steady():
    """Keep this process on the fast cores during a measurement, then give the choice back to the system.

    Without this, the same calculation varies by a factor of 1.8 depending on where it lands.
    """
    fast, before, me = fast_cores(), None, None
    if fast:
        try:
            import psutil
            me = psutil.Process()
            before = me.cpu_affinity()
            me.cpu_affinity(fast)
        except Exception:  # not allowed or not installed: measure anyway, the best of several rounds is used
            before = None
    try:
        yield bool(before)
    finally:
        if before:
            me.cpu_affinity(before)


def cores() -> dict:
    fast = fast_cores()
    out = {"logical": os.cpu_count() or 1, "physical": None, "fast_logical": len(fast) or None}
    try:
        import psutil
        out["physical"] = psutil.cpu_count(logical=False)
        f = psutil.cpu_freq()
        out["base_mhz"] = round(f.max or f.current) if f else None
    except ImportError:
        pass
    return out


# -- graphics card ------------------------------------------------------------------------------------
class Card:
    """A thin, read-only NVML handle. ``Card.open()`` returns None when there is nothing to read."""

    def __init__(self, nv, handle):
        self.nv, self.handle = nv, handle

    @classmethod
    def open(cls, index: int = 0) -> "Card | None":
        try:
            import pynvml as nv
            nv.nvmlInit()
            return cls(nv, nv.nvmlDeviceGetHandleByIndex(index))
        except Exception:  # no library, no driver or no card: all mean the same here
            return None

    def _read(self, f, *args):
        try:
            return f(self.handle, *args)
        except Exception:
            return None

    def facts(self) -> dict:
        nv, m = self.nv, self._read(self.nv.nvmlDeviceGetMemoryInfo)
        limit, version = self._read(nv.nvmlDeviceGetEnforcedPowerLimit), nv.nvmlSystemGetCudaDriverVersion()
        cc = self._read(nv.nvmlDeviceGetCudaComputeCapability)
        return {"name": self._read(nv.nvmlDeviceGetName), "driver": nv.nvmlSystemGetDriverVersion(), "cuda_of_driver": f"{version // 1000}.{version % 1000 // 10}",
                "compute_capability": ".".join(map(str, cc)) if cc else None, "vram_total": m.total if m else None, "vram_free": m.free if m else None,
                "power_limit_w": limit / 1000 if limit else None, "pcie_generation": self._read(nv.nvmlDeviceGetMaxPcieLinkGeneration), "pcie_lanes": self._read(nv.nvmlDeviceGetMaxPcieLinkWidth),
                "cuda_cores": self._read(nv.nvmlDeviceGetNumGpuCores), "source": "NVML"}

    def sample(self) -> dict:
        """The numbers that change: load (%), memory in use (MB), power (W), temperature (C)."""
        nv = self.nv
        u, m, w = self._read(nv.nvmlDeviceGetUtilizationRates), self._read(nv.nvmlDeviceGetMemoryInfo), self._read(nv.nvmlDeviceGetPowerUsage)
        return {"gpu": u.gpu if u else None, "vram_mb": round(m.used / 2 ** 20) if m else None, "gpu_w": round(w / 1000, 1) if w is not None else None,
                "gpu_c": self._read(nv.nvmlDeviceGetTemperature, nv.NVML_TEMPERATURE_GPU)}

    def close(self) -> None:
        try:
            self.nv.nvmlShutdown()
        except Exception:
            pass


def cards() -> list[dict]:
    c = Card.open()
    if c:
        out = c.facts() | {"now": c.sample()}
        c.close()
        return [out]
    tool = shutil.which("nvidia-smi")
    if not tool:
        return []
    fields = "name,driver_version,memory.total,memory.free,power.limit,utilization.gpu"
    try:
        got = subprocess.run([tool, f"--query-gpu={fields}", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=10)
        rows = [[x.strip() for x in line.split(",")] for line in got.stdout.strip().splitlines()]
        return [{"name": r[0], "driver": r[1], "vram_total": int(r[2]) * 2 ** 20, "vram_free": int(r[3]) * 2 ** 20, "power_limit_w": float(r[4]), "now": {"gpu": int(r[5])}, "source": "nvidia-smi"} for r in rows]
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return []


# -- software --------------------------------------------------------------------------------------------
def libraries() -> dict:
    out = {}
    for k in LIBRARIES:
        try:
            out[k] = importlib.metadata.version(k)
        except importlib.metadata.PackageNotFoundError:
            out[k] = None
    return out


def interpreter() -> dict:
    jit = getattr(sys, "_jit", None)
    return {"version": platform.python_version(), "implementation": platform.python_implementation(), "bits": struct.calcsize("P") * 8, "compiler": platform.python_compiler(),
            "gil": getattr(sys, "_is_gil_enabled", lambda: True)(), "free_threading_build": bool(sysconfig.get_config_var("Py_GIL_DISABLED")),
            "jit_available": bool(jit and jit.is_available()), "jit_enabled": bool(jit and jit.is_enabled()), "virtual_environment": sys.prefix != sys.base_prefix}


def blas() -> dict:
    """Which BLAS NumPy uses and the thread variables that rule it."""
    out = {"variables": {k: os.environ.get(k) for k in profiles.THREAD_VARIABLES}, "library": None}
    if importlib.util.find_spec("numpy"):
        import numpy
        d = numpy.show_config(mode="dicts").get("Build Dependencies", {}).get("blas", {})
        out.update(library=f"{d.get('name', '')} {d.get('version', '')}".strip(), detail=d.get("openblas configuration", ""), numpy=numpy.__version__)
    return out


def _inside(_: int) -> dict:
    """Runs in a worker: how many threads does it really have after a day of simulation?"""
    import time

    from ..simulation import engine
    from ..simulation.scenario import build
    engine.run_days(build(0, "lite", trace=0), 0.25)
    out = {"pid": os.getpid(), "numpy_loaded": "numpy" in sys.modules, "variables": {k: os.environ.get(k) for k in profiles.THREAD_VARIABLES}, "threads": None, "children": None}
    try:
        import psutil
        me = psutil.Process()
        out.update(threads=me.num_threads(), children=len(me.children()), rss_mb=round(me.memory_info().rss / 2 ** 20, 1))
    except ImportError:
        pass
    time.sleep(0.2)  # let every worker of the pool take one job
    return out


def parallelism(profile) -> dict:
    """The pool as it would run now, checked from the inside for nested processes and threads."""
    from ..experiments.runner import Pool
    with Pool(profile=profile) as pool:
        seen = pool.map(_inside, range(pool.size))
    cpus = os.cpu_count() or 2
    return {"start_method": multiprocessing.get_start_method(allow_none=True) or multiprocessing.get_all_start_methods()[0], "profile": profile.name, "workers": pool.size,
            "previous_default": max(1, min(16, cpus - 4)), "distinct_processes": len({s["pid"] for s in seen}), "nested_processes": sum(s["children"] or 0 for s in seen),
            "threads_per_worker": sorted({s["threads"] for s in seen if s["threads"]}), "rss_mb_per_worker": max((s.get("rss_mb") or 0 for s in seen), default=0) or None,
            "numerical_library_loaded_in_workers": any(s["numpy_loaded"] for s in seen), "thread_variables_in_workers": seen[0]["variables"]}


def audit(profile=None) -> dict:
    """Everything above plus a short trial of the card, ready for reports/hardware_audit.json."""
    from . import backend
    p = profile or profiles.active()
    m = memory()
    return {"cpu": {"name": cpu_name(), "architecture": platform.machine(), **cores()}, "memory_gb": {"total": round(m["total"] / GB, 1), "available": round(m["available"] / GB, 1), "source": m["source"]},
            "gpu": [{**{k: v for k, v in c.items() if not k.startswith("vram")}, "vram_total_gb": round((c["vram_total"] or 0) / GB, 1), "vram_free_gb": round((c["vram_free"] or 0) / GB, 1)} for c in cards()],
            "system": f"{platform.system()} {platform.release()}", "python": interpreter(), "libraries": libraries(), "blas": blas(), "parallelism": parallelism(p),
            "profiles": {k: {"workers": profiles.workers(profile=x), "ceiling_percent": x.ceiling, "priority": x.priority, "gpu": x.gpu, "gpu_memory_gb": x.gpu_memory_gb} for k, x in profiles.PROFILES.items()},
            "active_profile": p.name, "trial": backend.trial(p)}
