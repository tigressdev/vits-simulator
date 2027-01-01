import io
import json
import re

import pytest

from product.api import game as G
from product.api.server import App

KEY = "a-key-for-tests-only"
LINKS = {"tree", "couples", "parents", "members", "ties", "people", "about", "of", "a", "b", "close", "near", "kin", "children", "suggested", "houses", "portrait", "partners"}     # lists of ids the client resolves to names
# Words that exist in Portuguese and not in English, French or Italian names used here.
PORTUGUESE = re.compile(r"\b(não|você|vocês|uma|umas|uns|com|para|está|estão|isso|isto|também|porque|quando|ontem|hoje|amanhã|ela|ele|eles|elas|seu|sua|meu|minha|mãe|pai|irmã|irmão|estação|dinheiro|trabalho|conversar|comer|dormir|feliz|triste|coroas|cidade|votação|assembleia|sem nome)\b|ção\b|ções\b|[ãõ]", re.I)
INTERNAL = re.compile(r"\b(vit|casa|lugar|fato|inst|ext)\.[a-z_]+|\{[a-z]+\}|\bNone\b|\bnan\b|Traceback")
CODES = {"id", "act", "target", "place", "about", "people", "house", "houses", "family", "couples", "parents", "section", "kind", "tone", "group", "key", "portrait", "person", "scenario", "route", "model", "autonomy", "first", "face", "digest", "suggested", "with", "from", "to_id", "type", "step_id", "town", "mood_id", "character", "via", "known"}


IDENTIFIER = re.compile(r"(vit|casa|lugar|fato|inst|ext)\.[a-z_]+$")


def texts(x, key=""):
    """Every string a reader could see in an answer, without identifiers."""
    if isinstance(x, dict):
        for k, v in x.items():
            if k not in CODES or isinstance(v, (dict, list)) and not all(isinstance(i, str) for i in v):
                yield from texts(v, k)
    elif isinstance(x, list):
        for v in x:
            yield from texts(v, key)
    elif isinstance(x, str) and not (key in LINKS and IDENTIFIER.match(x)):
        yield x


class Client:
    """Calls the WSGI application directly."""

    def __init__(self, app):
        self.app, self.cookie, self.headers, self.status = app, "", {}, 0

    def __call__(self, method, path, body=None, raw=None, **env):
        path, _, query = path.partition("?")
        data = raw if raw is not None else json.dumps(body).encode() if body is not None else b""
        e = {"REQUEST_METHOD": method, "PATH_INFO": path, "QUERY_STRING": query, "REMOTE_ADDR": "10.0.0.1", "HTTP_HOST": "game.test", "wsgi.url_scheme": "http", "wsgi.input": io.BytesIO(data), "CONTENT_LENGTH": str(len(data)), "HTTP_COOKIE": self.cookie, "CONTENT_TYPE": "application/json"} | env

        def start(status, headers):
            self.status, self.headers = int(status.split()[0]), dict(headers)
        out = b"".join(self.app(e, start))
        if "Set-Cookie" in self.headers:
            self.cookie = self.headers["Set-Cookie"].split(";")[0]
        return json.loads(out) if self.headers.get("Content-Type", "").startswith("application/json") else out

    def enter(self):
        self("POST", "/api/session", {"key": KEY})
        assert self.status == 200
        return self

    def begin(self, slot=1, character="vit.eva", autonomy="hybrid", seed=42, scenario="base", auction=False, model="reference", **more):
        return self("POST", "/api/saves", {"slot": slot, "character": character, "autonomy": autonomy, "seed": seed, "scenario": scenario, "auction": auction, "model": model, **more})

    def do(self, game, kind, **args):
        return self("POST", f"/api/saves/{game['slot']}/commands", {"rev": game["rev"], "type": kind, **args})


@pytest.fixture
def app(tmp_path):
    return App(KEY, tmp_path)


@pytest.fixture
def client(app):
    return Client(app).enter()


def finish(w, meta, until=None):
    """Live to the end of the week (or ``until``), taking the first possible answer each time."""
    from product.api import views as X
    from product.localisation import english
    until = until or G.end(meta)
    while w.time < until:
        if w.pending:
            G.command(w, meta, {"type": "answer", "option": next(o["id"] for o in X.question(w, english(w.content))["options"] if o["available"])})
        else:
            G.command(w, meta, {"type": "advance", "minutes": next(s for s in reversed(G.STEPS) if s <= max(15, until - w.time))})
    return w, meta


@pytest.fixture(scope="session")
def week():
    return finish(*G.begin("vit.eva", "hybrid", 42, "council", True, "reference"))
