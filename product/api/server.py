"""HTTP for one household of players: a small WSGI application with a session, saved games and the static client.

Every route is listed in ``ROUTES``; there is nothing else to call. Only files read at start are served, so no address can
reach the disk. All state changes need a session, a JSON body, the same origin and the revision they start from.
"""
from __future__ import annotations

import gzip
import hashlib
import hmac
import json
import logging
import mimetypes
import os
import re
import secrets
import threading
import time
from collections import OrderedDict, deque
from http import HTTPStatus
from http.cookies import CookieError, SimpleCookie
from pathlib import Path

from .. import agency
from ..agency import catalogue
from ..localisation import english, words as W
from ..persistence import Conflict, Missing, SaveError, Store, parse
from . import author as A, game as G, views as X

ROOT = Path(__file__).parents[1]
COOKIE, DAYS = "port-lune", 14
SMALL, LARGE = 4_096, 12_000_000
MINIMUM = 12                 # characters of the access key
CSP = "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; manifest-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
log = logging.getLogger("port-lune")
mimetypes.add_type("font/woff2", ".woff2")
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("image/webp", ".webp")
mimetypes.add_type("application/manifest+json", ".webmanifest")


class Fail(Exception):
    def __init__(self, status: int, text: str, **more):
        super().__init__(text)
        self.status, self.body = status, {"error": text, **more}


class Guard:
    """Access key, signed sessions and a brake on guessing."""

    def __init__(self, key: str):
        self.ready = len(key) >= MINIMUM
        self.key = hashlib.sha256(b"port-lune key " + key.encode()).digest()
        self.sign = hashlib.sha256(b"port-lune session " + key.encode()).digest()
        self.tries: dict[str, deque] = {}
        self.lock = threading.Lock()

    def _mark(self, text: str) -> str:
        return hmac.new(self.sign, text.encode(), hashlib.sha256).hexdigest()

    def enter(self, key: str, client: str) -> str:
        now = time.time()
        with self.lock:
            for who in (client, "*"):
                q = self.tries.setdefault(who, deque())
                while q and q[0] < now - 600:
                    q.popleft()
                if len(q) >= (60 if who == "*" else 8):
                    raise Fail(429, "Too many attempts. Wait ten minutes and try again.")
            if not hmac.compare_digest(hashlib.sha256(b"port-lune key " + key.encode()).digest(), self.key):
                self.tries[client].append(now)
                self.tries["*"].append(now)
                if len(self.tries) > 2000:
                    self.tries = {"*": self.tries["*"]}
                raise Fail(401, "That is not the key to this house.")
        text = f"{int(now + DAYS * 86400)}.{secrets.token_urlsafe(12)}"
        return f"{text}.{self._mark(text)}"

    def valid(self, token: str) -> bool:
        text, _, mark = token.rpartition(".")
        return bool(text) and hmac.compare_digest(self._mark(text).encode(), mark.encode()) and text.split(".")[0].isdigit() and int(text.split(".")[0]) > time.time()


class Desk:
    """Worlds in memory, one lock for all. A world is only reused while the disk still holds its revision."""
    HELD = 2

    def __init__(self, store: Store):
        self.store, self.lock, self.open = store, threading.RLock(), OrderedDict()

    def get(self, slot: int):
        rev = self.store.revision(slot)
        held = self.open.get(slot)
        if held is None or held[0] != rev:
            held = self.store.read(slot)
            if not G.valid(held[2]):
                raise SaveError("This saved game is not complete.")
            self.keep(slot, held)
        self.open.move_to_end(slot)
        return held

    def keep(self, slot: int, held) -> None:
        self.open[slot] = held
        while len(self.open) > self.HELD:
            self.open.popitem(last=False)

    def change(self, slot: int, rev: int, work):
        """Apply ``work`` and save. Anything that fails drops the world, and the last saved state stays as it was."""
        with self.lock:
            now, w, meta = self.get(slot)
            if now != rev:
                raise Conflict(now)
            try:
                out = work(w, meta)
                new = self.store.write(slot, rev, w, meta, G.card(w, meta))
            except BaseException:
                self.open.pop(slot, None)
                raise
            self.keep(slot, (new, w, meta))
            return new, w, meta, out


class App:
    def __init__(self, key: str, folder: str | Path, author: bool = True):
        self.guard, self.desk, self.author = Guard(key), Desk(Store(folder)), author
        self.files = self._files()
        self.catalogue = None

    # -- files ---------------------------------------------------------------------------------------------------
    def _files(self) -> dict:
        out = {}
        for base, prefix in ((ROOT / "frontend", "/"), (ROOT / "assets", "/assets/")):
            for p in sorted(base.rglob("*")):
                if p.is_file() and not p.name.startswith("."):
                    data = p.read_bytes()
                    kind = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
                    text = kind.startswith("text/") or kind in ("image/svg+xml", "application/manifest+json")
                    out[prefix + p.relative_to(base).as_posix()] = (data, gzip.compress(data, 9, mtime=0) if text else None, kind + ("; charset=utf-8" if text else ""), '"' + hashlib.sha256(data).hexdigest()[:20] + '"')
        if "/index.html" in out:
            out["/"] = out["/index.html"]
        return out

    # -- routes ----------------------------------------------------------------------------------------------------
    def session(self, q):
        return {"signedIn": self.guard.valid(q.token), "authorLab": self.author, "ready": self.guard.ready}

    def enter(self, q):
        key = q.body.get("key")
        if not isinstance(key, str) or len(key) > 400:
            raise Fail(400, "Write the key to enter.")
        token = self.guard.enter(key, q.client)
        q.cookie = f"{COOKIE}={token}; Path=/; HttpOnly; SameSite=Strict; Max-Age={DAYS * 86400}" + ("; Secure" if q.secure else "")
        return {"signedIn": True, "authorLab": self.author, "ready": True}

    def leave(self, q):
        q.cookie = f"{COOKIE}=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0" + ("; Secure" if q.secure else "")
        return {"signedIn": False}

    def cast(self, q):
        if self.catalogue is None:
            self.catalogue = X.catalogue(G.content()) | {"autonomy": [{"id": k, "title": a, "text": b} for k, (a, b) in G.LEVELS.items()]}
        return self.catalogue

    def saves(self, q):
        return {"slots": self.desk.store.slots()}

    def begin(self, q):
        b = q.body
        want = {"slot": int, "character": str, "autonomy": str, "seed": int, "scenario": str, "auction": bool, "model": str, "replace": bool}
        if set(b) - set(want) or any(type(b.get(k)) is not t for k, t in want.items() if k != "replace"):
            raise Fail(400, "The new game is missing a choice.")
        with self.desk.lock:
            slots = {s["slot"]: s for s in self.desk.store.slots()}
            if b["slot"] not in slots:
                raise Fail(400, "There is no such place for a saved game.")
            if not slots[b["slot"]].get("empty") and b.get("replace") is not True:
                raise Fail(409, "There is a game here already.", occupied=True)
            w, meta = G.begin(b["character"], b["autonomy"], b["seed"], b["scenario"], b["auction"], b["model"])
            rev = self.desk.store.write(b["slot"], None, w, meta, G.card(w, meta))
            self.desk.keep(b["slot"], (rev, w, meta))
            return {"slot": b["slot"], "rev": rev, **G.view(w, meta)}

    def delete(self, q, slot):
        with self.desk.lock:
            if q.body.get("rev") != self.desk.store.revision(slot):
                raise Conflict(self.desk.store.revision(slot))
            self.desk.store.delete(slot)
            self.desk.open.pop(slot, None)
        return {"slots": self.desk.store.slots()}

    def look(self, q, slot):
        with self.desk.lock:
            rev, w, meta = self.desk.get(slot)
            return {"slot": slot, "rev": rev, **G.view(w, meta)}

    def command(self, q, slot):
        data = dict(q.body)
        rev = data.pop("rev", None)
        if type(rev) is not int:
            raise Fail(400, "The command is not complete.")
        with self.desk.lock:
            new, w, meta, out = self.desk.change(slot, rev, lambda w, m: G.command(w, m, data))
            return {"slot": slot, "rev": new, **G.view(w, meta), "outcome": out}

    def page(self, q, slot, name, sub=None):
        with self.desk.lock:
            rev, w, meta = self.desk.get(slot)
            en = english(w.content)
            if name == "people" and sub in W.PEOPLE:
                out = X.profile(w, en, sub, meta["opening"])
            elif name == "interact" and sub in W.PEOPLE and sub != w.focus:
                me = w.vits[w.focus]
                out = {"person": X.who(w, me, sub), "me": X.who(w, me, me.id), "locked": w.autonomy == "autonomous", **catalogue.page(w, meta, me, w.vits[sub])}
            elif name == "city" and not sub:
                out = {"me": X.who(w, w.vits[w.focus], w.focus), "locked": w.autonomy == "autonomous", **agency.city(w, meta)}
            elif name == "houses":
                if sub and sub not in W.HOUSES:
                    raise Fail(404, "No such house in Port-Lune.")
                out = X.house(w, en, sub) if sub else {"houses": X.houses(w, en)}
            elif name == "relationships" and not sub:
                out = X.relationships(w, en, meta["opening"])
            elif name == "gazette" and not sub:
                out = X.gazette(w, en)
            elif name == "republic" and not sub:
                out = X.republic(w, en)
            elif name == "memories" and not sub:
                out = X.memories(w, en) | {"decisions": [c for c in reversed(meta["choices"]) if c["person"] == w.focus][:60]}
            elif name == "summary" and not sub:
                week = int(q.query.get("week", meta["weeks"])) if q.query.get("week", "1").isdigit() else 1
                if not 1 <= week <= meta["weeks"] or w.time < week * X.WEEK:
                    raise Fail(404, "This week is not over yet.")
                out = X.summary(w, en, meta["opening"], [c for c in meta["choices"] if c["person"] == w.focus], week)
            else:
                raise Fail(404, "There is no such page.")
            return {"rev": rev, **out}

    def copies(self, q, slot):
        return {"days": self.desk.store.days(slot)}

    def rewind(self, q, slot):
        if type(q.body.get("day")) is not int or type(q.body.get("rev")) is not int:
            raise Fail(400, "Choose a day to go back to.")
        with self.desk.lock:
            _, w, meta = self.desk.store.read(slot, q.body["day"])
            rev = self.desk.store.write(slot, q.body["rev"], w, meta, G.card(w, meta))
            self.desk.keep(slot, (rev, w, meta))
            return {"slot": slot, "rev": rev, **G.view(w, meta)}

    def export(self, q, slot):
        q.name = f"port-lune-{slot}.json"
        return self.desk.store.export(slot)

    def restore(self, q, slot):
        b = q.body
        if not isinstance(b.get("file"), dict):
            raise Fail(400, "Choose the file of a saved game.")
        with self.desk.lock:
            here = {s["slot"]: s for s in self.desk.store.slots()}.get(slot)
            if here is None:
                raise Fail(400, "There is no such place for a saved game.")
            if not here.get("empty") and b.get("replace") is not True:
                raise Fail(409, "There is a game here already.", occupied=True)
            w, meta = parse(b["file"])
            if not G.valid(meta) or w.focus not in W.PEOPLE or w.scenario != G.scenario(meta["auction"]):
                raise SaveError("This file is not a saved game of this edition.")
            rev = self.desk.store.write(slot, None, w, meta, G.card(w, meta))
            self.desk.keep(slot, (rev, w, meta))
            return {"slot": slot, "rev": rev, **G.view(w, meta)}

    def lab(self, q, slot, name, a=None, b=None):
        if not self.author:
            raise Fail(404, "There is no such page.")
        with self.desk.lock:
            rev, w, meta = self.desk.get(slot)
            en = english(w.content)
            if name == "overview" and not a:
                out = A.overview(w, en, meta)
            elif name == "export" and not a:
                q.name = f"port-lune-{slot}-diagnostics.json"
                return A.export(w, en, meta)
            elif name == "person" and a in W.PEOPLE and not b:
                out = A.sheet(w, en, a)
            elif name == "pair" and a in W.PEOPLE and b in W.PEOPLE and a != b:
                out = A.pair(w, en, a, b)
            elif name == "ballot" and a in W.PEOPLE and not b:
                try:
                    weights = [float(x) for x in q.query.get("weights", "").split(",")]
                    assert len(weights) == 4 and all(0 <= x <= 3 for x in weights)
                except (ValueError, AssertionError):
                    raise Fail(400, "Four weights between 0 and 3 are needed.") from None
                out = A.ballot(w, a, weights) or {}
            else:
                raise Fail(404, "There is no such page.")
            return {"rev": rev, **out}

    def archive(self, q):
        return A.archive()

    def health(self, q):
        self.desk.store.slots()
        return {"status": "ok" if self.guard.ready else "no key", "edition": "First Republic"}

    ROUTES = [(m, re.compile(p), name, open_) for m, p, name, open_ in (
        ("GET", r"/health", "health", True), ("GET", r"/api/session", "session", True), ("POST", r"/api/session", "enter", True), ("DELETE", r"/api/session", "leave", False),
        ("GET", r"/api/catalogue", "cast", False), ("GET", r"/api/archive", "archive", False), ("GET", r"/api/saves", "saves", False), ("POST", r"/api/saves", "begin", False),
        ("GET", r"/api/saves/(\d)", "look", False), ("DELETE", r"/api/saves/(\d)", "delete", False), ("POST", r"/api/saves/(\d)/commands", "command", False),
        ("GET", r"/api/saves/(\d)/days", "copies", False), ("POST", r"/api/saves/(\d)/rewind", "rewind", False), ("GET", r"/api/saves/(\d)/export", "export", False), ("POST", r"/api/saves/(\d)/restore", "restore", False),
        ("GET", r"/api/saves/(\d)/(people|interact|city|houses|relationships|gazette|republic|memories|summary)(?:/([a-z.]{5,20}))?", "page", False),
        ("GET", r"/api/author/(\d)/(overview|export|person|pair|ballot)(?:/(vit\.[a-z]+))?(?:/(vit\.[a-z]+))?", "lab", False))]

    # -- WSGI --------------------------------------------------------------------------------------------------------
    def __call__(self, env, start):
        q = Request(env)
        try:
            status, body, headers = self.answer(q)
        except Fail as e:
            status, body, headers = e.status, e.body, []
        except Conflict as e:
            status, body, headers = 409, {"error": str(e), "rev": e.rev}, []
        except Missing as e:
            status, body, headers = 404, {"error": str(e)}, []
        except (SaveError, G.Refused) as e:
            status, body, headers = 422, {"error": str(e)}, []
        except Exception:
            log.exception("request failed: %s %s", q.method, q.path)
            status, body, headers = 500, {"error": "Something went wrong in the city. Your last saved moment is safe."}, []
        if isinstance(body, dict):
            body = json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode()
            headers = [("Content-Type", "application/json; charset=utf-8"), ("Cache-Control", "no-store"), *headers]
            if len(body) > 1500 and "gzip" in env.get("HTTP_ACCEPT_ENCODING", ""):
                body = gzip.compress(body, 5)
                headers.append(("Content-Encoding", "gzip"))
        headers += [("Content-Length", str(len(body))), ("X-Content-Type-Options", "nosniff"), ("Referrer-Policy", "no-referrer"), ("Content-Security-Policy", CSP), ("Permissions-Policy", "camera=(), microphone=(), geolocation=()"), ("Cross-Origin-Resource-Policy", "same-origin")]
        if q.secure:
            headers.append(("Strict-Transport-Security", "max-age=31536000"))
        if q.cookie:
            headers.append(("Set-Cookie", q.cookie))
        if q.name and status == 200:
            headers.append(("Content-Disposition", f'attachment; filename="{q.name}"'))
        start(f"{status} {HTTPStatus(status).phrase}", headers)
        return [] if q.method == "HEAD" else [body]

    def answer(self, q):
        method = "GET" if q.method == "HEAD" else q.method
        found = False
        for m, pattern, name, open_ in self.ROUTES:
            got = pattern.fullmatch(q.path)
            if not got:
                continue
            found = True
            if m != method:
                continue
            if name != "health" and name != "session" and not self.guard.ready:
                raise Fail(503, "This house has no key yet. Set GAME_KEY to at least 12 characters.")
            if method != "GET":
                q.same_origin()
            if not open_ and not self.guard.valid(q.token):
                raise Fail(401, "Enter the key to open the house.")
            if method != "GET":
                q.read(LARGE if name == "restore" else SMALL)
            args = [int(x) if x and x.isdigit() else x for x in got.groups()]
            return 200, getattr(self, name)(q, *args), []
        if found:
            raise Fail(405, "This page cannot be used that way.")
        f = self.files.get(q.path) if method == "GET" else None
        if f is None:
            raise Fail(404, "There is no such page.")
        data, small, kind, tag = f
        headers = [("Content-Type", kind), ("ETag", tag), ("Cache-Control", "public, max-age=604800" if q.path.startswith("/assets/") else "no-cache"), ("Vary", "Accept-Encoding")]
        if q.env.get("HTTP_IF_NONE_MATCH") == tag:
            return 304, b"", headers
        if small and "gzip" in q.env.get("HTTP_ACCEPT_ENCODING", ""):
            return 200, small, [*headers, ("Content-Encoding", "gzip")]
        return 200, data, headers


class Request:
    def __init__(self, env):
        self.env, self.method, self.path = env, env["REQUEST_METHOD"], env.get("PATH_INFO", "/")
        self.query = dict(p.partition("=")[::2] for p in env.get("QUERY_STRING", "")[:200].split("&") if p)
        self.query = {k: v.replace("%2C", ",") for k, v in self.query.items()}
        self.secure = env.get("HTTP_X_FORWARDED_PROTO", env.get("wsgi.url_scheme")) == "https"
        self.client = env.get("HTTP_X_FORWARDED_FOR", "").split(",")[-1].strip() or env.get("REMOTE_ADDR", "")
        self.cookie, self.name, self.body = "", "", {}
        try:
            jar = SimpleCookie(env.get("HTTP_COOKIE", "")[:4000])
        except CookieError:
            jar = {}
        self.token = jar[COOKIE].value if COOKIE in jar else ""

    def same_origin(self) -> None:
        origin = self.env.get("HTTP_ORIGIN")
        if origin is not None and origin.partition("://")[2] != self.env.get("HTTP_HOST", "") or self.env.get("HTTP_SEC_FETCH_SITE", "same-origin") not in ("same-origin", "none"):
            raise Fail(403, "This request came from another page.")

    def read(self, limit: int) -> None:
        if self.env.get("CONTENT_TYPE", "").partition(";")[0].strip() != "application/json":
            raise Fail(415, "Only JSON is accepted here.")
        try:
            size = int(self.env.get("CONTENT_LENGTH") or 0)
        except ValueError:
            raise Fail(400, "The request is not complete.") from None
        if size > limit:
            raise Fail(413, "This is more than the game can read.")
        try:
            self.body = json.loads(self.env["wsgi.input"].read(size) or b"{}")
        except (ValueError, RecursionError):
            raise Fail(400, "The request could not be read.") from None
        if not isinstance(self.body, dict):
            raise Fail(400, "The request could not be read.")


def create() -> App:
    """The application as configured by the environment. Used by gunicorn: product.api.server:create()"""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    app = App(os.environ.get("GAME_KEY", ""), os.environ.get("SAVE_DIR", ".cache/port-lune"), os.environ.get("AUTHOR_LAB", "on").lower() not in ("off", "0", "false", "no"))
    X.catalogue(G.content())     # an incomplete installation must fail here, not at somebody's first game
    if not app.guard.ready:
        log.warning("GAME_KEY is missing or shorter than %d characters: the game stays closed", MINIMUM)
    return app
