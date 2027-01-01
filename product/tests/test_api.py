"""HTTP: entrance, limits, conflicts and the shape of every answer."""
import json

import pytest

from product.api.server import App

from .conftest import INTERNAL, KEY, PORTUGUESE, Client, texts


def test_nothing_without_the_key(app):
    c = Client(app)
    for method, path in [("GET", "/api/catalogue"), ("GET", "/api/archive"), ("GET", "/api/saves"), ("GET", "/api/saves/1"), ("GET", "/api/saves/1/export"), ("GET", "/api/saves/1/memories"), ("GET", "/api/author/1/overview"), ("POST", "/api/saves"), ("DELETE", "/api/saves/1"), ("POST", "/api/saves/1/commands"), ("POST", "/api/saves/1/restore")]:
        out = c(method, path, {} if method != "GET" else None)
        assert c.status == 401 and set(out) == {"error"}, path
    assert c("GET", "/health") == {"status": "ok", "edition": "First Republic"}


def test_a_house_without_a_key_stays_closed(tmp_path):
    c = Client(App("short", tmp_path))
    c("POST", "/api/session", {"key": "short"})
    assert c.status == 503
    assert c("GET", "/health")["status"] == "no key"


def test_wrong_keys_are_slowed_and_tokens_cannot_be_invented(app):
    c = Client(app)
    for _ in range(8):
        c("POST", "/api/session", {"key": "wrong-wrong-wrong"})
        assert c.status == 401
    c("POST", "/api/session", {"key": KEY})
    assert c.status == 429
    for token in ("", "x", "9999999999.a.b", "9999999999.abc." + "0" * 64, "é.é.é"):
        c.cookie = "port-lune=" + token
        c("GET", "/api/saves")
        assert c.status == 401


def test_cookie_and_headers(app):
    c = Client(app)
    c("POST", "/api/session", {"key": KEY}, HTTP_X_FORWARDED_PROTO="https")
    for part in ("HttpOnly", "SameSite=Strict", "Secure"):
        assert part in c.headers["Set-Cookie"]
    assert KEY not in c.headers["Set-Cookie"] and "default-src 'none'" in c.headers["Content-Security-Policy"] and c.headers["X-Content-Type-Options"] == "nosniff"


def test_other_sites_other_formats_and_large_bodies_are_refused(client):
    client("POST", "/api/saves", {}, HTTP_ORIGIN="https://elsewhere.test")
    assert client.status == 403
    client("POST", "/api/saves", {}, CONTENT_TYPE="text/plain")
    assert client.status == 415
    client("POST", "/api/saves", raw=b"{" + b" " * 5000)
    assert client.status == 413
    for raw in (b"{", b"[]", b"[" * 3000, b"\xff"):
        client("POST", "/api/saves", raw=raw)
        assert client.status == 400


def test_no_address_reaches_the_disk(client):
    for path in ("/../pyproject.toml", "/%2e%2e/pyproject.toml", "/product/api/server.py", "/assets/../api/server.py", "/.env", "/port-lune.sqlite3", "/api/debug", "/api/experiments", "/api/saves/1/people/../../x", "/assets/portraits/"):
        client("GET", path)
        assert client.status == 404, path
    client("PUT", "/api/saves")
    assert client.status == 405
    page = client("GET", "/")
    assert client.status == 200 and b"<script" in page and b"style=" not in page


def test_a_new_game_is_checked(client):
    for bad in ({"character": "vit.nobody"}, {"seed": -1}, {"seed": 10**7}, {"scenario": "junta"}, {"model": "secret"}, {"autonomy": "god"}):
        out = client.begin(**bad)
        assert client.status == 422 and out["error"].endswith("."), bad
    for bad in ({"slot": 9}, {"seed": "42"}, {"auction": 1}, {"extra": 1}):
        client.begin(**bad)
        assert client.status == 400, bad


def test_play_over_http(client):
    g = client.begin(scenario="private")
    assert client.status == 200 and g["life"]["person"]["name"] == "Eva" and len(client("GET", "/api/saves")["slots"]) == 5
    client.begin()
    assert client.status == 409
    for bad in ({"type": "advance", "minutes": 99999}, {"type": "advance", "minutes": True}, {"type": "act", "act": "x" * 200}, {"type": "__class__"}, {"type": "advance", "minutes": 15, "world": {}}):
        out = client("POST", "/api/saves/1/commands", {"rev": g["rev"], **bad})
        assert client.status == 422 and not INTERNAL.search(out["error"]), bad
    client("POST", "/api/saves/1/commands", {"type": "advance", "minutes": 15})
    assert client.status == 400
    g2 = client.do(g, "advance", minutes=60)
    assert client.status == 200 and g2["rev"] > g["rev"]
    for path in ("life", "secrets", "people/vit.nobody", "houses/casa.nobody", "gazette/x", "summary"):
        client("GET", f"/api/saves/1/{path}")
        assert client.status == 404, path
    for path in ("houses", "houses/casa.varela", "relationships", "people/vit.raul", "gazette", "republic", "memories"):
        out = client("GET", f"/api/saves/1/{path}")
        assert client.status == 200 and out["rev"] == g2["rev"]
        assert not [t for t in texts(out) if PORTUGUESE.search(t) or INTERNAL.search(t)], path


def test_two_windows(client):
    g = client.begin()
    new = client.do(g, "advance", minutes=15)
    late = client.do(g, "advance", minutes=15)
    assert client.status == 409 and late["rev"] == new["rev"]
    assert client("GET", "/api/saves/1")["time"] == new["time"]
    client("DELETE", "/api/saves/1", {"rev": g["rev"]})
    assert client.status == 409


def test_author_lab_can_be_closed(tmp_path):
    c = Client(App(KEY, tmp_path, author=False)).enter()
    c.begin()
    c("GET", "/api/author/1/overview")
    assert c.status == 404 and c("GET", "/api/session")["authorLab"] is False


def test_author_lab(client):
    client.begin()
    for path in ("overview", "export", "person/vit.eva", "pair/vit.eva/vit.beatriz", "ballot/vit.eva?weights=1,1,1,1"):
        assert client("GET", f"/api/author/1/{path}") and client.status == 200, path
    for path in ("person/vit.nobody", "pair/vit.eva/vit.eva", "pair/vit.eva"):
        client("GET", f"/api/author/1/{path}")
        assert client.status == 404, path
    for weights in ("1,1,1", "nan,1,1,1", "9,1,1,1", "a,b,c,d", ""):
        client("GET", f"/api/author/1/ballot/vit.eva?weights={weights}")
        assert client.status == 400, weights


def test_failure_leaves_the_last_saved_moment(client, monkeypatch):
    g = client.begin()
    from product.api import game
    monkeypatch.setitem(game.COMMANDS, "stop", (lambda w, m: setattr(w, "time", 99) or 1 / 0, {}))
    out = client.do(g, "stop")
    assert client.status == 500 and "safe" in out["error"] and "ZeroDivision" not in json.dumps(out)
    assert client("GET", "/api/saves/1")["rev"] == g["rev"] and client("GET", "/api/saves/1")["time"] == g["time"]


@pytest.mark.parametrize("path", ["/", "/style.css", "/js/app.js", "/js/pages.js", "/js/lab.js", "/js/doors.js", "/app.webmanifest", "/assets/harbour.webp", "/assets/portraits/vit.eva.calm.svg"])
def test_static_files(client, path):
    client("GET", path)
    assert client.status == 200
    client("GET", path, HTTP_IF_NONE_MATCH=client.headers["ETag"])
    assert client.status == 304
