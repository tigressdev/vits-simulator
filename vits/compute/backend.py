"""Array backends: NumPy on the processor, CuPy on an NVIDIA card, one interface for both.

The kernels are written once against ``b.xp``. This module owns everything that is specific to
the card: finding it, limiting its memory, keeping a single VITS process on it, synchronising
before a clock is read, counting transfers, and giving up gracefully. No failure here stops a
calculation; it only moves it back to the processor, with the reason recorded.
"""
from __future__ import annotations

import importlib.util
import os
import time
from pathlib import Path

from .profiles import Profile, active

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / ".cache"
GB = 2 ** 30


class Unavailable(RuntimeError):
    """The requested backend cannot run here. The message is meant for the user."""


class Backend:
    """NumPy. Also the base class: everything a kernel may ask of a backend."""

    name, label, device = "numpy", "NumPy, processador", False

    def __init__(self):
        if importlib.util.find_spec("numpy") is None:
            raise Unavailable("O NumPy não está instalado. Os cálculos em lote ficam na implementação de referência.")
        import numpy
        self.xp = numpy
        self.budget = 2 * GB  # working memory for one call
        self.sent = self.received = 0
        self.transfer_s = 0.0
        self._special = None

    @property
    def special(self):
        """scipy.special or its equivalent on the card (ndtri, ndtr, betaincinv)."""
        if self._special is None:
            try:
                import scipy.special
            except ImportError as e:
                raise Unavailable("Este cálculo em lote precisa do SciPy.") from e
            self._special = scipy.special
        return self._special

    def put(self, x, dtype=None):
        return self.xp.asarray(x, dtype=dtype)

    def get(self, x):
        return x

    def sync(self) -> None:
        pass

    def used(self) -> int:
        return 0

    def release(self) -> None:
        pass

    def exhausted(self, error: BaseException) -> bool:
        return isinstance(error, MemoryError)

    def close(self) -> None:
        pass


class Cuda(Backend):
    """CuPy with a hard memory limit and an exclusive lock between VITS processes."""

    name, label, device = "cupy", "CuPy, placa NVIDIA", True

    def __init__(self, profile: Profile):
        super().__init__()
        if importlib.util.find_spec("cupy") is None:
            raise Unavailable("O CuPy não está instalado (extra opcional gpu).")
        os.environ.setdefault("CUPY_CACHE_DIR", str(CACHE / "cupy"))  # compiled kernels stay inside the project
        t = time.perf_counter()
        try:
            import cupy
            import cupyx.scipy.special
            if cupy.cuda.runtime.getDeviceCount() < 1:
                raise Unavailable("Nenhuma placa NVIDIA encontrada.")
            free, total = cupy.cuda.Device(0).mem_info
            room = free / GB - profile.gpu_reserve_gb
            limit = min(profile.gpu_memory_gb, room)
            if limit < 0.5:
                raise Unavailable(f"A placa tem só {free / GB:.1f} GB livres e a reserva dos outros programas é de {profile.gpu_reserve_gb:g} GB.".replace(".", ","))
            self._lock = _lock()
            if self._lock is None:
                raise Unavailable("Outro processo do VITS já está usando a placa.")
            self.xp, self._special = cupy, cupyx.scipy.special
            self.pool = cupy.get_default_memory_pool()
            self.pool.set_limit(size=int(limit * GB))
            cupy.arange(8, dtype=cupy.float64).sum().item()  # the first call creates the context
        except Unavailable:
            raise
        except Exception as e:  # missing DLL, old driver, no context: the processor does the job
            raise Unavailable(f"A placa não respondeu: {type(e).__name__}: {str(e).splitlines()[0][:160]}") from e
        self.limit = limit * GB
        self.budget = int(0.6 * limit * GB)  # inputs and temporaries of one call; the rest is for what persists
        self.opening_s = time.perf_counter() - t

    def put(self, x, dtype=None):
        import numpy
        if isinstance(x, self.xp.ndarray):
            return x if dtype is None else x.astype(dtype, copy=False)
        host = numpy.ascontiguousarray(numpy.asarray(x, dtype=dtype))
        self.sync()
        t = time.perf_counter()
        out = self.xp.asarray(host)
        self.sync()
        self.transfer_s += time.perf_counter() - t
        self.sent += host.nbytes
        return out

    def get(self, x):
        if not isinstance(x, self.xp.ndarray):
            return x
        self.sync()  # what is still being computed is not transfer time
        t = time.perf_counter()
        out = x.get()
        self.transfer_s += time.perf_counter() - t
        self.received += out.nbytes
        return out

    def sync(self) -> None:
        self.xp.cuda.get_current_stream().synchronize()

    def used(self) -> int:
        return self.pool.total_bytes()

    def release(self) -> None:
        self.pool.free_all_blocks()

    def exhausted(self, error: BaseException) -> bool:
        return isinstance(error, self.xp.cuda.memory.OutOfMemoryError)

    def close(self) -> None:
        self.release()
        if self._lock:
            self._lock.close()
            self._lock = None


def _lock():
    """An advisory lock on one byte. The system releases it if the process dies."""
    CACHE.mkdir(exist_ok=True)
    f = (CACHE / "gpu.lock").open("a+b")
    try:
        f.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return f
    except OSError:
        f.close()
        return None


def pick(kind: str = "auto", profile: Profile | None = None) -> tuple[Backend, str]:
    """A backend and the reason for it. ``auto`` and ``gpu`` fall back to the processor."""
    if kind not in ("auto", "cpu", "gpu"):
        raise ValueError(f"dispositivo desconhecido: {kind}. Use auto, cpu ou gpu.")
    p = profile or active()
    if kind == "cpu":
        return Backend(), "pedido"
    if not p.gpu and kind == "auto":
        return Backend(), f"o perfil {p.label.lower()} não usa a placa"
    try:
        return Cuda(p if p.gpu else active("balanced")), "placa disponível"
    except Unavailable as e:
        return Backend(), str(e)


# -- adaptive batches ------------------------------------------------------------------------------------
class Batches:
    """Runs ``fn(start, stop)`` over ``n`` items in chunks that respect memory and time.

    The chunk starts small, then follows the measured speed so that one call takes about
    ``burst_ms``. On a card this keeps the screen responsive (Windows resets a card that is busy
    for two seconds). When memory runs out, the chunk is halved and the same items are repeated.
    """

    def __init__(self, backend: Backend, bytes_per_item: float, burst_ms: float = 0, first: int | None = None):
        self.b, self.each = backend, max(1.0, bytes_per_item)
        self.most = max(1, int(backend.budget / self.each))
        self.size = min(self.most, first or max(1, self.most // 16))
        self.burst = burst_ms / 1000 or None
        self.calls: list[tuple[int, float]] = []  # (items, seconds) of each call
        self.halvings = 0

    def run(self, n: int, fn) -> list:
        out, i = [], 0
        while i < n:
            j = min(n, i + self.size)
            t = time.perf_counter()
            try:
                got = fn(i, j)
                self.b.sync()
            except Exception as e:
                if not self.b.exhausted(e) or j - i <= 1:
                    raise
                e = None
                self.b.release()
                self.size = self.most = max(1, (j - i) // 2)
                self.halvings += 1
                continue
            spent = time.perf_counter() - t
            out.append(got)
            self.calls.append((j - i, spent))
            if self.burst and j - i == self.size and len(self.calls) > 1:  # the first call may include compilation
                self.size = max(1, min(self.most, int(self.size * min(4.0, max(0.25, self.burst / max(spent, 1e-6))))))
            i = j
        return out


# -- a short trial --------------------------------------------------------------------------------------------
def trial(profile: Profile | None = None) -> dict:
    """Can this machine really use the card? A small calculation is repeated on both and compared."""
    from statistics import NormalDist

    b, why = pick("auto", profile)
    if not b.device:
        return {"usable": False, "reason": why}
    try:
        import numpy as np
        u = np.linspace(0.001, 0.999, 4001)
        t = time.perf_counter()
        z = b.special.ndtri(b.put(u))
        b.sync()
        first = time.perf_counter() - t
        t = time.perf_counter()
        z = b.special.ndtri(b.put(u))
        b.sync()
        again = time.perf_counter() - t
        worst = max(abs(a - NormalDist().inv_cdf(x)) for a, x in zip(b.get(z).tolist(), u.tolist()))
        block = np.ones(2 ** 23)  # 64 MB
        speeds = {}
        for way in ("send", "receive"):
            best = 0.0
            for _ in range(3):
                b.transfer_s = 0.0
                y = b.put(block) if way == "send" else b.get(y)  # noqa: F821  (y comes from the send pass)
                best = max(best, block.nbytes / GB / b.transfer_s)
                if way == "receive":
                    y = b.xp.asarray(block)
            speeds[way] = round(best, 1)
        return {"usable": True, "reason": why, "opening_s": round(b.opening_s, 2), "first_call_ms": round(1000 * first, 1), "next_call_ms": round(1000 * again, 2), "worst_error": worst,
                "gb_per_s": speeds, "memory_limit_gb": round(b.limit / GB, 1), "libraries": "cuBLAS, NVRTC e runtime da CUDA dentro do ambiente do projeto"}
    except Exception as e:
        return {"usable": False, "reason": f"{type(e).__name__}: {str(e).splitlines()[0][:160]}"}
    finally:
        b.close()


# -- one entrance for the experiments -------------------------------------------------------------------------
WORTH = 4.0  # seconds of processor work from which opening the card (about two seconds, plus compilation) pays


def execute(n: int, bytes_per_item: float, make, kind: str = "auto", profile: Profile | None = None) -> tuple[list, dict]:
    """Run ``make(b)(start, stop)`` over ``n`` items on whichever device finishes first.

    With ``auto`` a small pilot on the processor measures the speed. Only when the projection
    exceeds ``WORTH`` is the card opened, and then everything runs there: one result never mixes
    two devices. Arrays come back to the host. The second value tells what was done and why.
    """
    p = profile or active()
    t0 = time.perf_counter()

    def on(b: Backend, stop: int) -> tuple[list, Batches]:
        fn = make(b)
        plan = Batches(b, bytes_per_item, p.burst_ms if b.device else 0, first=max(1, min(stop, 64)))
        return plan.run(stop, lambda i, j: {k: b.get(v) for k, v in fn(i, j).items()}), plan
    b, why = pick("cpu", p)
    if kind == "auto" and p.gpu:
        pilot = max(1, min(n, int(min(b.budget, 2 ** 26) / max(1.0, bytes_per_item))))
        t = time.perf_counter()
        first, _ = on(b, pilot)
        projected = (time.perf_counter() - t) * n / pilot
        if pilot == n:
            return first, {"backend": b.name, "reason": "coube em uma chamada só", "seconds": time.perf_counter() - t0}
        if projected > WORTH:
            b, why = pick("auto", p)
            why = f"{projected:.0f} s previstos no processador" if b.device else why
        else:
            why = "rápido demais para valer a ida à placa"
    elif kind == "gpu":
        b, why = pick("gpu", p)
    try:
        out, plan = on(b, n)
        return out, {"backend": b.name, "reason": why, "seconds": time.perf_counter() - t0, "calls": len(plan.calls), "largest_batch": max(c for c, _ in plan.calls), "halvings": plan.halvings}
    finally:
        b.close()


def joined(parts: list[dict]) -> dict:
    """Chunks of ``execute`` as one dictionary, for outputs whose first axis is the item."""
    import numpy
    return {k: numpy.concatenate([p[k] for p in parts]) for k in parts[0]}
