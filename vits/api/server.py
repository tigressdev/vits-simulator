"""Local HTTP server made only with the standard library: nothing to install, nothing published.

It listens on this computer by default. Requests from other web pages are refused (checks of
Host, Origin and content type), so a site open in another tab cannot touch the simulation.
"""
from __future__ import annotations

import ipaddress
import json
import mimetypes
import sys
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from .service import ROOT, Missing, Refused, Service

DIST = ROOT / "frontend" / "dist"
SMALL, LARGE = 256 * 1024, 64 * 1024 * 1024
DRAIN = 4 * 1024 * 1024   # most that is read and thrown away from a refused body
HEADERS = {
    "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Cross-Origin-Resource-Policy": "same-origin", "X-Frame-Options": "DENY",
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; font-src 'self'; "
                               "object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
}
TYPES = {".js": "text/javascript", ".css": "text/css", ".html": "text/html", ".svg": "image/svg+xml", ".woff2": "font/woff2", ".json": "application/json", ".webmanifest": "application/manifest+json"}


def whole(q: dict, key: str, default: int = 0) -> int:
    try:
        return int(q.get(key, default))
    except (TypeError, ValueError):
        raise Refused(f"'{key}' precisa ser um número inteiro.") from None


def real(q: dict, key: str, default: float = 0.0) -> float:
    try:
        return float(q.get(key, default) or 0)
    except (TypeError, ValueError):
        raise Refused(f"'{key}' precisa ser um número.") from None


# -- routes: (service, path parts after the first, query or body) -> dictionary ----------------------------
GET = {
    "state": lambda s, p, q: s.state(),
    "catalogue": lambda s, p, q: s.catalogue(),
    "vit": lambda s, p, q: s.vit(p[0], p[1] if len(p) > 1 else ""),
    "house": lambda s, p, q: s.house(p[0]),
    "timeline": lambda s, p, q: s.read("timeline", section=q.get("section", ""), vit=q.get("vit", ""), house=q.get("house", ""), before=whole(q, "before"),
                                       limit=max(1, min(200, whole(q, "limit", 60))), floor=real(q, "floor"), public=q.get("public") == "1"),
    "station": lambda s, p, q: s.read("station"),
    "seeds": lambda s, p, q: s.read("seeds"),
    "laboratory": lambda s, p, q: s.read("laboratory"),
    "saves": lambda s, p, q: s.list_saves(),
    "jobs": lambda s, p, q: s.jobs.view(whole({"id": p[0]}, "id")),
    "experiments": lambda s, p, q: s.experiments(),
    "lives": lambda s, p, q: s.lives(),
}
POST = {
    "advance": lambda s, p, b: s.advance(b.get("minutes", 0), b.get("until", "")),
    "command": lambda s, p, b: s.command(b.get("op"), b.get("args")),
    "reset": lambda s, p, b: s.reset(**{k: b[k] for k in ("seed", "mode", "scenario", "overrides", "switches") if k in b}),
    "save": lambda s, p, b: s.save(b.get("name", "")),
    "load": lambda s, p, b: s.load(b.get("file", "")),
    "delete-save": lambda s, p, b: s.delete_save(b.get("file", "")),
    "import": lambda s, p, b: s.restore(b),
    "compare": lambda s, p, b: s.compare(real(b, "days", 7), b.get("start", "abertura"), whole(b, "seeds", 1), b.get("vit", "")),
    "experiment": lambda s, p, b: s.experiment(b.get("id", ""), whole(b, "seeds")),
    "whatif": lambda s, p, b: s.whatif(b),
    "cancel": lambda s, p, b: s.jobs.cancel(whole(b, "id")),
}


class Handler(BaseHTTPRequestHandler):
    server_version, sys_version = "VITS", ""
    protocol_version = "HTTP/1.1"
    service: Service
    dist: Path = DIST
    local_only = True

    # -- who is asking ---------------------------------------------------------------------------
    def _host_ok(self) -> bool:
        """Accept only names that mean this machine, which defeats DNS rebinding."""
        name = urlsplit("//" + self.headers.get("Host", "")).hostname or ""
        if name == "localhost":
            return True
        try:
            ip = ipaddress.ip_address(name)
        except ValueError:
            return False
        return ip.is_loopback or not self.local_only and ip.is_private

    def _origin_ok(self) -> bool:
        origin = self.headers.get("Origin")
        return origin is None or urlsplit(origin).netloc == self.headers.get("Host")

    # -- answers -----------------------------------------------------------------------------------
    def _send(self, status: int, body: bytes, kind: str, extra: dict | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind + ("; charset=utf-8" if kind.startswith("text/") or kind.endswith(("json", "javascript")) else ""))
        self.send_header("Content-Length", str(len(body)))
        for k, v in {"Cache-Control": "no-store", **HEADERS, **(extra or {})}.items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, data, status: int = 200) -> None:
        self._send(status, json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf8"), "application/json")

    def _run(self, work) -> None:
        """One place turns exceptions into answers. A refused request never changes the world."""
        try:
            if not self._host_ok() or not self._origin_ok():
                self.close_connection = True
                self._json({"error": "Este endereço não tem permissão para usar a simulação."}, 403)
                return
            work()
        except Missing as e:
            self._json({"error": str(e)}, 404)
        except Refused as e:
            self._json({"error": str(e)}, 400)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            traceback.print_exc()
            self._json({"error": "Algo quebrou aqui dentro. O detalhe está no terminal."}, 500)

    # -- verbs ---------------------------------------------------------------------------------------
    def do_GET(self) -> None:
        self._run(self._get)

    do_HEAD = do_GET

    def _get(self) -> None:
        url = urlsplit(self.path)
        parts = [unquote(x) for x in url.path.split("/") if x]
        if not parts or parts[0] != "api":
            self._static(parts)
            return
        q = {k: v[-1] for k, v in parse_qs(url.query).items()}
        name, rest = (parts[1] if len(parts) > 1 else ""), parts[2:]
        if name == "export" and rest:
            file, kind, text = self.service.export(rest[0])
            self._send(200, text.encode("utf8"), kind, {"Content-Disposition": f'attachment; filename="{file}"'})
            return
        route = GET.get(name)
        if route is None or name in ("vit", "house", "jobs") and not rest:
            raise Missing("Essa página não existe.")
        self._json(route(self.service, rest, q))

    def do_POST(self) -> None:
        self._run(self._post)

    def _post(self) -> None:
        parts = [x for x in urlsplit(self.path).path.split("/") if x]
        route = POST.get(parts[1]) if len(parts) == 2 and parts[0] == "api" else None
        try:
            size = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            size = -1
        if route is None or size < 0 or size > (LARGE if route is POST["import"] else SMALL):
            self.close_connection = True
            left = min(max(size, 0), DRAIN)  # closing over unread bytes would make Windows drop the answer before it is read
            while left > 0 and (chunk := self.rfile.read(min(left, 65536))):
                left -= len(chunk)
            raise Missing("Essa página não existe.") if route is None else Refused("O arquivo é grande demais.")
        body = self.rfile.read(size)
        if (self.headers.get("Content-Type") or "").split(";")[0].strip().lower() != "application/json":
            raise Refused("Envie os dados em JSON.")
        try:
            data = json.loads(body or b"{}")
        except ValueError:
            raise Refused("O arquivo não é um JSON válido.") from None
        if not isinstance(data, dict):
            raise Refused("Envie um objeto JSON.")
        self._json(route(self.service, [], data))

    # -- the interface ----------------------------------------------------------------------------------
    def _static(self, parts: list[str]) -> None:
        root = self.dist.resolve()
        path = (root / Path(*parts)).resolve() if parts else root / "index.html"
        if not path.is_file() or root not in path.parents:
            if parts and "." in parts[-1]:
                raise Missing("Arquivo não encontrado.")
            path = root / "index.html"  # routes live after the '#', any other address opens the front page
        if not path.is_file():
            self._send(200, NO_FRONT.encode("utf8"), "text/html")
            return
        kind = TYPES.get(path.suffix) or mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        fresh = "no-cache" if path.name == "index.html" else "public, max-age=31536000, immutable" if "assets" in path.parts else "no-cache"
        self._send(200, path.read_bytes(), kind, {"Cache-Control": fresh})

    def log_message(self, fmt: str, *args) -> None:
        if self.server.verbose:
            sys.stderr.write(f"{self.log_date_time_string()} {fmt % args}\n")


NO_FRONT = """<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>VITS</title><body style="font:16px/1.5 system-ui;max-width:42rem;margin:3rem auto;padding:0 1rem">
<h1>A interface não foi compilada</h1><p>A API está no ar, mas falta a pasta <code>frontend/dist</code>. Na pasta <code>frontend</code>, rode <code>npm install</code> e <code>npm run build</code>.</p></body></html>"""


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False  # on Windows, reuse would let two servers share a port silently
    verbose = False


def serve(service: Service, host: str = "127.0.0.1", port: int = 8350, dist: Path = DIST, verbose: bool = False, tries: int = 12) -> Server:
    """Bind the first free port starting at ``port``. The caller runs ``serve_forever``."""
    local = ipaddress.ip_address(host).is_loopback if host != "localhost" else True
    handler = type("BoundHandler", (Handler,), {"service": service, "dist": dist, "local_only": local})
    for k in range(tries):
        try:
            server = Server((host, port + k if port else 0), handler)
            server.verbose = verbose
            return server
        except OSError:
            if k == tries - 1:
                raise
    raise OSError("no free port")
