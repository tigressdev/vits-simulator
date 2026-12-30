"""How much of this computer a batch of simulations may take.

A profile is chosen by ``--profile``, then by VITS_PROFILE, then the default (balanced). Results
never depend on it: jobs are independent and carry their own seed. Only time and noise change.
"""
from __future__ import annotations

import contextlib
import os
import sys
import time
from dataclasses import dataclass, replace

VARIABLE = "VITS_PROFILE"
DEFAULT = "balanced"
THREAD_VARIABLES = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "BLIS_NUM_THREADS")


@dataclass(frozen=True)
class Profile:
    name: str
    label: str
    text: str
    max_workers: int        # simulation processes, before looking at the size of the machine
    spare: int              # logical processors that are never taken
    ceiling: float          # whole-machine CPU load (percent) above which no new job starts
    priority: str           # idle, below or normal
    gpu: bool
    gpu_memory_gb: float    # hard limit of the memory pool on the card
    gpu_reserve_gb: float   # memory that must stay free for the other programs
    burst_ms: float         # target duration of one call on the card, so the screen keeps moving


PROFILES = {p.name: p for p in (
    Profile("eco", "Econômico", "Dois processos em prioridade mínima e nada na placa de vídeo. Para deixar rodando enquanto se trabalha.", 2, 2, 45, "idle", False, 0, 0, 0),
    Profile("balanced", "Equilibrado", "Até quatro processos, sem começar trabalho novo acima de 65% de uso da máquina. A placa entra só quando compensa, com até 8 GB.", 4, 2, 65, "below", True, 8, 2, 120),
    Profile("performance", "Desempenho", "Todos os processadores menos quatro, até dezesseis processos. Para quando o computador pode ficar por conta do laboratório.", 16, 4, 95, "below", True, 10, 1, 250),
    Profile("cpu_only", "Só processador", "Os limites do equilibrado, sem usar a placa de vídeo em nenhum cálculo.", 4, 2, 65, "below", False, 0, 0, 0),
    Profile("gpu_batch", "Lotes na placa", "Dois processos alimentam a placa de vídeo, que faz os cálculos em lote com até 8 GB.", 2, 2, 65, "below", True, 8, 2, 250),
)}


def active(name: str | None = None) -> Profile:
    """The profile in force. An unknown name is an error when typed and a warning when inherited."""
    chosen = name or os.environ.get(VARIABLE, "").strip().lower() or DEFAULT
    if chosen not in PROFILES:
        raise ValueError(f"perfil desconhecido: {chosen}. Use um destes: {', '.join(PROFILES)}")
    return PROFILES[chosen]


def workers(limit: int | None = None, profile: Profile | None = None, cpus: int | None = None) -> int:
    """Processes for a batch. ``limit`` is an explicit request and may exceed the profile, never the machine."""
    p = profile or active()
    cpus = cpus or os.cpu_count() or 2
    room = max(1, cpus - p.spare)
    return max(1, min(limit or p.max_workers, room))


def adjusted(profile: Profile, **changes) -> Profile:
    return replace(profile, **changes)


# -- inside a worker -----------------------------------------------------------------------------
def lower_priority(level: str) -> bool:
    """Give way to the programs in use. Touches this process only, never the system."""
    if level == "normal":
        return True
    try:
        if sys.platform == "win32":
            import ctypes
            kernel = ctypes.windll.kernel32
            kernel.GetCurrentProcess.restype = ctypes.c_void_p
            kernel.SetPriorityClass.argtypes = (ctypes.c_void_p, ctypes.c_uint32)
            return bool(kernel.SetPriorityClass(kernel.GetCurrentProcess(), 0x40 if level == "idle" else 0x4000))
        os.nice(19 if level == "idle" else 10)
        return True
    except (OSError, AttributeError):
        return False


def full_speed() -> bool:
    """Tell Windows that this process is not background work to be parked on the slow cores.

    A program without a window is throttled by default there, and on a processor with two kinds
    of core that doubles the time of a simulation (measured: 388 against 214 ms per city-day on
    the reference machine). The hint is about this process only. With the priority below normal,
    every program in use still goes first.
    """
    if sys.platform != "win32":
        return False
    try:
        import ctypes

        class State(ctypes.Structure):
            _fields_ = [("version", ctypes.c_uint32), ("control", ctypes.c_uint32), ("state", ctypes.c_uint32)]
        kernel, s = ctypes.windll.kernel32, State(1, 1, 0)
        kernel.GetCurrentProcess.restype = ctypes.c_void_p
        kernel.SetProcessInformation.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32)
        return bool(kernel.SetProcessInformation(kernel.GetCurrentProcess(), 4, ctypes.byref(s), ctypes.sizeof(s)))
    except (OSError, AttributeError):
        return False


def settle(priority: str = "below", threads: int = 1) -> None:
    """First thing a worker does: one thread per numerical library, no graphics card, polite priority.

    One process per core already fills the cores. A BLAS that opens its own threads inside each
    process would only make them fight, and only the parent process may own the card.
    """
    for k in THREAD_VARIABLES:
        os.environ[k] = str(threads)
    os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
    lower_priority(priority)
    if priority != "idle":
        full_speed()


def settle_main(threads: int = 4) -> None:
    """The parent process keeps its priority and the card, but its numerical libraries stay small.

    Only works before NumPy is imported, and never overrides what the user already chose.
    """
    for k in THREAD_VARIABLES:
        os.environ.setdefault(k, str(threads))


@contextlib.contextmanager
def environment(profile: str | None):
    """Set VITS_PROFILE for a block, so processes started inside it inherit the same choice."""
    old = os.environ.get(VARIABLE)
    if profile:
        os.environ[VARIABLE] = active(profile).name
    try:
        yield active()
    finally:
        if old is None:
            os.environ.pop(VARIABLE, None)
        else:
            os.environ[VARIABLE] = old


# -- how busy the machine is -----------------------------------------------------------------------
def _ticks() -> tuple[float, float]:
    """(idle, total) processor time since boot, in any unit. Raises OSError where it cannot be read."""
    if sys.platform == "win32":
        import ctypes
        idle, kernel, user = (ctypes.c_ulonglong() for _ in range(3))
        if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):
            raise OSError("GetSystemTimes")
        return float(idle.value), float(kernel.value + user.value)  # kernel time already includes idle time
    with open("/proc/stat", encoding="ascii") as f:
        x = [float(n) for n in f.readline().split()[1:]]
    return x[3] + (x[4] if len(x) > 4 else 0.0), sum(x[:8])


class Load:
    """Whole-machine CPU load in percent between two looks. None when the system does not tell."""

    def __init__(self):
        try:
            self._last = _ticks()
        except (OSError, AttributeError, ValueError):
            self._last = None

    def look(self) -> float | None:
        if self._last is None:
            return None
        idle, total = _ticks()
        before, self._last = self._last, (idle, total)
        span = total - before[1]
        return 100.0 * (1.0 - (idle - before[0]) / span) if span > 0 else None


class Governor:
    """Decides how many jobs may run at once, looking at the whole machine and not only at us.

    Above the ceiling one slot closes, well below it one slot opens. The average of the last few
    looks is used, so a passing peak changes nothing.
    """

    def __init__(self, size: int, ceiling: float, every: float = 1.0, load=None, clock=time.monotonic):
        self.size, self.ceiling, self.every = size, ceiling, every
        self.allowed = size
        self._load, self._clock, self._next, self._seen = load or Load().look, clock, clock() + every, []
        self.held = 0  # times a slot was closed, reported with the results

    def slots(self) -> int:
        now = self._clock()
        if now >= self._next:
            self._next = now + self.every
            x = self._load()
            if x is not None:
                self._seen = (self._seen + [x])[-4:]
                mean = sum(self._seen) / len(self._seen)
                if mean > self.ceiling and self.allowed > 1:
                    self.allowed -= 1
                    self.held += 1
                    self._seen = []
                elif mean < self.ceiling - 8 and self.allowed < self.size:
                    self.allowed += 1
                    self._seen = []
        return self.allowed
