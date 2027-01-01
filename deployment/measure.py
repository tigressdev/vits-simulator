"""Measures the game on this machine, one process, about half a minute: python deployment/measure.py"""
import gzip
import json
import platform
import statistics
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path
from wsgiref.simple_server import make_server

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from product.__main__ import Quiet, Server  # noqa: E402
from product.api import game as G  # noqa: E402
from product.api.server import App  # noqa: E402
from product.persistence import Store  # noqa: E402
from vits.simulation import snapshot  # noqa: E402


def timed(f, n=1):
    out = []
    for _ in range(n):
        t = time.perf_counter()
        f()
        out.append(time.perf_counter() - t)
    return statistics.median(out)


def peak():
    try:
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    except ImportError:
        import ctypes
        from ctypes import wintypes as T

        class C(ctypes.Structure):
            _fields_ = [("cb", T.DWORD), ("faults", T.DWORD)] + [(x, ctypes.c_size_t) for x in ("peak", "ws", "a", "b", "c", "d", "page", "peakpage")]
        c, k = C(), ctypes.windll.kernel32
        c.cb = ctypes.sizeof(c)
        k.GetCurrentProcess.restype = T.HANDLE
        k.K32GetProcessMemoryInfo.argtypes = [T.HANDLE, ctypes.POINTER(C), T.DWORD]
        k.K32GetProcessMemoryInfo(k.GetCurrentProcess(), ctypes.byref(c), c.cb)
        return c.peak / 2**20


def main():
    r = {"machine": f"{platform.system()} {platform.machine()}, Python {platform.python_version()}"}
    new = lambda: G.begin("vit.eva", "autonomous", 42, "council", True, "reference")  # noqa: E731
    r["first_world_s"] = timed(new)
    r["next_world_s"] = timed(new, 3)
    w, meta = new()
    step = lambda m: G.command(w, meta, {"type": "advance", "minutes": m})  # noqa: E731
    r["hour_s"] = timed(lambda: step(60), 18)
    r["day_s"] = timed(lambda: step(1440), 3)
    w, meta = new()
    r["week_s"] = timed(lambda: [step(1440) for _ in range(7)])
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        store = Store(tmp)
        store.write(1, None, w, meta, G.card(w, meta))
        r["save_s"] = timed(lambda: store.write(2, None, w, meta, G.card(w, meta)), 5)
        r["restore_s"] = timed(lambda: store.read(1), 5)
        r["snapshot_kb"] = len(snapshot.to_json(w).encode()) / 1024
        r["save_file_kb"] = len(json.dumps(store.export(1))) / 1024
        app = App("measure-measure", tmp)
        server = make_server("127.0.0.1", 0, app, Server, Quiet)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base, cookie = f"http://127.0.0.1:{server.server_port}", [""]

        def call(path, body=None):
            q = urllib.request.Request(base + path, None if body is None else json.dumps(body).encode(), {"Content-Type": "application/json", "Cookie": cookie[0]})
            with urllib.request.urlopen(q) as a:
                cookie[0] = (a.headers.get("Set-Cookie") or cookie[0]).split(";")[0]
                return json.loads(a.read())
        call("/api/session", {"key": "measure-measure"})
        g = [call("/api/saves", {"slot": 3, "character": "vit.eva", "autonomy": "autonomous", "seed": 7, "scenario": "base", "auction": False, "model": "reference"})]

        def go(minutes):
            g[0] = call("/api/saves/3/commands", {"rev": g[0]["rev"], "type": "advance", "minutes": minutes})
        r["api_ms"] = {"advance 30 min, saved": timed(lambda: go(30), 15) * 1000} | {p: timed(lambda: call("/api/saves/1/" + p), 7) * 1000 for p in ("relationships", "gazette", "republic", "memories", "houses", "summary")} | {"author person": timed(lambda: call("/api/author/1/person/vit.eva"), 5) * 1000}
        server.shutdown()
    front = [p for p in (ROOT / "product/frontend").rglob("*") if p.is_file()]
    r["interface_kb"] = sum(p.stat().st_size for p in front) / 1024
    r["interface_gzip_kb"] = sum(len(gzip.compress(p.read_bytes(), 9)) for p in front) / 1024
    r["fonts_kb"] = sum(p.stat().st_size for p in (ROOT / "product/assets").rglob("*.woff2")) / 1024
    r["harbour_kb"] = (ROOT / "product/assets/harbour.webp").stat().st_size / 1024
    one = list((ROOT / "product/assets/portraits").glob("*.svg"))
    r["portrait_gzip_kb"] = statistics.mean(len(gzip.compress(p.read_bytes(), 9)) for p in one) / 1024
    r["peak_memory_mb"] = peak()
    print(json.dumps(r, indent=1, default=str))


if __name__ == "__main__":
    main()
