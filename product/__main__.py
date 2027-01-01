"""Play on this computer: python -m product. The hosted edition uses gunicorn instead (see docs/v05)."""
import os
import secrets
from socketserver import ThreadingMixIn
from wsgiref.simple_server import WSGIRequestHandler, WSGIServer, make_server

from .api.server import create


class Server(ThreadingMixIn, WSGIServer):
    daemon_threads = True


class Quiet(WSGIRequestHandler):
    def log_message(self, *_):
        pass


def main() -> None:
    if not os.environ.get("GAME_KEY"):
        os.environ["GAME_KEY"] = secrets.token_urlsafe(12)
        print(f"Key for this session: {os.environ['GAME_KEY']}", flush=True)
    port = int(os.environ.get("PORT", "8780"))
    with make_server("127.0.0.1", port, create(), Server, Quiet) as s:
        print(f"Port-Lune is open at http://127.0.0.1:{port}", flush=True)
        s.serve_forever()


if __name__ == "__main__":
    main()
