"""Views, service and HTTP server: the interface reads the simulation and never invents it."""
import csv
import io
import json
import threading
import urllib.error
import urllib.request

import pytest
from conftest import DAY, simulate

from vits import vocab as V
from vits.api import views
from vits.api.server import serve
from vits.api.service import AUTO, Missing, Refused, Service, guard, peek, slug
from vits.simulation import clock, control, engine, snapshot


@pytest.fixture
def service(tmp_path):
    return Service(tmp_path, seed=3)


def everything(w):
    out = [views.overview(w), views.station(w), views.seeds(w), views.laboratory(w), views.places(w), views.timeline(w, limit=200), views.threads(w)]
    out += [views.vit(w, k) for k in w.vits] + [views.house(w, k) for k in w.houses]
    for v in w.vits.values():
        out += [views.relations_view(w, v), views.memories_view(w, v), views.knowledge_view(w, v), views.impulses_view(w, v), views.decisions(w, v.id)]
    return out


# -- views ------------------------------------------------------------------------------------------
@pytest.mark.parametrize("mode", ["deep", "lite"])
def test_reading_everything_changes_nothing(mode):
    a, b = simulate(1, mode, 2.4), simulate(1, mode, 2.4)
    before = snapshot.digest(a)
    data = everything(a)
    assert snapshot.digest(a) == before
    json.dumps(data, allow_nan=False)  # serialisable, without NaN or infinity
    engine.run_days(a, 1), engine.run_days(b, 1)
    assert snapshot.digest(a) == snapshot.digest(b)


def test_every_profile_is_complete(deep):
    for k in deep.vits:
        p = views.vit(deep, k)
        for field in ("name", "role", "bio", "contradiction", "aspiration", "hook", "look", "mood", "voice"):
            assert p[field], (k, field)
        assert len(p["needs"]) == 6 and len(p["drives"]) == 17 and len(p["traits"]) == 9 and p["fears"] and p["wants"]
        assert (p["politics"] is None) == (p["age"] < 18)
        assert p["behind"]["secret"], "o segredo existe, mas só dentro de 'behind'"
        public = json.dumps({a: b for a, b in p.items() if a != "behind"}, ensure_ascii=False)
        assert p["behind"]["secret"] not in public


def test_a_night_interrupted_by_noise_is_one_night():
    records = [(1, 90, 60.0, 0.9), (3, 240, 70.0, 0.8), (3, 180, 95.0, 0.6), (5, 480, 98.0, 0.9)]  # day, minutes, energy at waking, quality
    nights = views.nights_view(records)
    assert [n["day"] for n in nights] == [3, 4, 5], "o primeiro dia começa no meio da noite e não conta"
    assert [n["hours"] for n in nights] == [7.0, 0.0, 8.0] and nights[0]["energy"] == 95.0
    assert nights[0]["quality"] == pytest.approx((240 * 0.8 + 180 * 0.6) / 420, abs=1e-3)
    assert views.nights_view([]) == []


def test_answers_to_invitations_are_explained_in_words(deep):
    found = [d for k in deep.vits for d in views.decisions(deep, k) if d["kind"] == "resposta"]
    assert found
    for d in found:
        assert d["label"][0].isupper() and d["who"] in deep.vits and 0 <= d["p"] <= 1 and d["why"]
        labels = {r["label"] for r in d["why"]}
        assert not labels & {*V.RELATION, *V.TRAITS, *V.DRIVES, "base", "mood", "memory", "fatigue", "habit"} and not any("_" in x for x in labels), labels


def test_political_axes_say_what_each_end_means(deep):
    poles = {a["id"]: a["poles"] for a in views.vit(deep, "vit.davi")["politics"]["axes"]}
    assert poles["property"] == ["privada", "coletiva"] and poles["regime"] == ["monarquia", "república"]
    at = {k: {a["id"]: a["value"] for a in views.vit(deep, k)["politics"]["axes"]} for k in ("vit.davi", "vit.raul", "vit.otavio", "vit.celia")}
    assert at["vit.davi"]["property"] > 0.5 > -0.5 > at["vit.raul"]["property"], "o sindicalista defende o coletivo; o empresário, o privado"
    assert at["vit.otavio"]["regime"] < -0.5 < 0.5 < at["vit.celia"]["regime"], "o monarquista e a jornalista republicana ficam em pontas opostas"


def test_station_says_when_people_vote(deep):
    a, b = views.station(deep)["vote_hours"]
    assert 0 <= a < b <= 24


def test_kin_words_agree_with_the_family_tree(deep):
    w = deep
    assert views.kin_word(w, "vit.lia", "vit.beatriz") == "mãe" and views.kin_word(w, "vit.beatriz", "vit.lia") == "filha"
    assert views.kin_word(w, "vit.ines", "vit.tomas") == "irmão" and views.kin_word(w, "vit.ines", "vit.amalia") == "avó"
    assert views.kin_word(w, "vit.lia", "vit.otavio") == "tio" and views.kin_word(w, "vit.lia", "vit.ines") == "prima"
    assert views.kin_word(w, "vit.ines", "vit.davi") == ""


def test_relations_are_shown_in_both_directions(deep):
    v = deep.vits["vit.ines"]
    for r in views.relations_view(deep, v):
        assert r["to"] == {k: round(x, 3) for k, x in zip(r["to"], v.rel_to(r["id"]))}
        assert r["back"] == {k: round(x, 3) for k, x in zip(r["back"], deep.vits[r["id"]].rel_to("vit.ines"))}


def test_news_never_carries_private_matters(deep):
    assert all(e["scope"] == "city" for e in views.timeline(deep, limit=200, public=True)["entries"])
    assert not [e["text"] for e in deep.chronicle if ".." in e["text"].replace("...", "")]


def test_timeline_filters_and_pages(deep):
    first = views.timeline(deep, limit=10)
    second = views.timeline(deep, limit=10, before=first["entries"][-1]["id"])
    ids = [e["id"] for e in first["entries"] + second["entries"]]
    assert first["more"] and ids == sorted(ids, reverse=True) and len(set(ids)) == 20
    assert all("vit.davi" in e["vits"] for e in views.timeline(deep, vit="vit.davi")["entries"])
    members = set(deep.houses["casa.prado"].members)
    assert all(members & set(e["vits"]) for e in views.timeline(deep, house="casa.prado")["entries"])


def test_moods_are_varied(deep):
    seen = {views.mood(deep, v) for v in deep.vits.values()}
    assert len(seen) >= 5


# -- service ------------------------------------------------------------------------------------------
def test_advance_reports_time_and_news(service):
    before = service.world.time
    out = service.advance(600)
    assert out["advanced"] == 600 and service.world.time == before + 600 and out["news"]
    assert [e["id"] for e in out["news"]] == sorted(e["id"] for e in out["news"])
    for bad in (0, -5, 15 * DAY, "60", None, 1.5):
        with pytest.raises(Refused):
            service.advance(bad)


def test_speed_does_not_matter(tmp_path):
    a, b = Service(tmp_path / "a", seed=5, autosave=False), Service(tmp_path / "b", seed=5, autosave=False)
    a.advance(1440)
    for _ in range(360):
        b.advance(4)
    assert snapshot.digest(a.world) == snapshot.digest(b.world)


def test_until_news_stops_at_something_important(service):
    out = service.advance(until="novidade")
    assert 0 < out["advanced"] <= 3 * DAY
    assert any(e["weight"] >= 0.7 for e in out["news"]) or out["advanced"] == 3 * DAY or out["pending"]
    with pytest.raises(Refused):
        service.advance(until="amanhã")


def test_refused_commands_leave_the_world_as_it_was(service):
    before = snapshot.digest(service.world)
    for op, args in (("voar", {}), ("mode", {"mode": "turbo"}), ("mode", {}), ("traits", {"vit": "vit.ninguem", "values": {}}), ("drives", {"vit": "vit.ines", "drives": {"inveja": 0.5}}), ("order", {"vit": "vit.ines", "act": "voar"}), (None, {}), ("mode", [])):
        with pytest.raises(Refused):
            service.command(op, args)
    assert snapshot.digest(service.world) == before


def test_menu_only_offers_what_can_be_done(service):
    service.advance(180)
    offered = 0
    for vid, v in service.world.vits.items():
        m = service.vit(vid, "menu")["data"]
        if not m["options"]:
            continue
        offered += 1
        ghost = snapshot.clone(service.world)
        pick = m["options"][0]
        control.command(ghost, "autonomy", autonomy="directed", vit=vid)
        control.command(ghost, "order", vit=vid, act=pick["act"], target=pick["target"], place=pick["place"], now=True)
    assert offered >= 20


def test_player_decision_blocks_the_clock_until_answered(tmp_path):
    s = Service(tmp_path, seed=0, autosave=False)
    s.command("autonomy", {"autonomy": "hybrid", "vit": "vit.beatriz"})
    for _ in range(40):
        out = s.advance(until="novidade")
        if out["pending"]:
            break
        if s.world.time > 12 * DAY:
            pytest.fail("nenhuma decisão chegou ao jogador")
    p = out["pending"]
    assert p["vit"] == "vit.beatriz" and p["options"] and p["title"]
    with pytest.raises(Refused, match="Beatriz"):
        s.advance(60)
    out = s.command("answer", {"option": p["options"][0]["id"]})
    assert out["pending"] is None and s.advance(60)["advanced"] == 60


def test_save_list_load_delete(service):
    service.advance(500)
    digest = snapshot.digest(service.world)
    saves = service.save("  Férias: em ../Porto  ")["saves"]
    assert [s["file"] for s in saves] == ["ferias-em-porto.json"] and saves[0]["name"] == "Férias: em ../Porto" and saves[0]["seed"] == 3
    service.advance(500)
    assert service.load("ferias-em-porto.json")["clock"]["t"] == 360 + 500 and snapshot.digest(service.world) == digest
    for bad in ("../pyproject.toml", "..\\x.json", "nada.json", "", None, "C:/x.json", "FERIAS-EM-PORTO.json/.."):
        with pytest.raises(Missing):
            service.load(bad)
    assert service.delete_save("ferias-em-porto.json")["saves"] == []


def test_saves_can_live_in_another_folder(tmp_path):
    s = Service(tmp_path / "projeto", seed=1, saves=tmp_path / "partidas")
    s.save("Prova")
    assert (tmp_path / "partidas" / "prova.json").is_file() and not (tmp_path / "projeto").exists()


def test_autosave_once_per_day(service):
    service.advance(DAY)
    head = peek(service.saves / AUTO)
    assert head["seed"] == 3 and "state" not in head and service.list_saves()["saves"][0]["auto"]
    size = (service.saves / AUTO).stat().st_mtime_ns
    service.advance(30)
    assert (service.saves / AUTO).stat().st_mtime_ns == size


def test_broken_files_are_refused_and_the_game_goes_on(service):
    service.advance(100)
    good = json.loads(snapshot.to_json(service.world))
    before = snapshot.digest(service.world)
    tampered = json.loads(json.dumps(good))
    tampered["state"]["vits"][0]["traits"][0] = 0.123
    lost = json.loads(json.dumps(good))
    del lost["state"]["vits"]
    for bad in ("isto não é json", "[]", "{}", tampered, lost, {**good, "schema": 99}, {**good, "format": "outro"}):
        with pytest.raises(Refused):
            service.restore(bad)
    assert snapshot.digest(service.world) == before


def test_exports_open_as_tables(service):
    service.advance(2 * DAY)
    for what in ("pessoas.csv", "lacos.csv", "cronica.csv", "decisoes.csv", "livro-caixa.csv", "dias.csv"):
        name, kind, text = service.export(what)
        rows = list(csv.reader(io.StringIO(text.lstrip("\ufeff")), delimiter=";"))
        assert kind == "text/csv" and name.endswith(what) and len(rows) > 1 and len({len(r) for r in rows}) == 1, what
    assert len(list(csv.reader(io.StringIO(service.export("pessoas.csv")[2]), delimiter=";"))) == 31
    with pytest.raises(Missing):
        service.export("senhas.csv")


def test_exported_session_replays_to_the_same_state(service):
    service.command("autonomy", {"autonomy": "hybrid", "vit": "vit.nilo"})
    service.advance(700)
    service.command("drives", {"vit": "vit.nilo", "drives": {"power": 0.9}})
    service.command("mode", {"mode": "lite"})
    service.advance(700)
    data = json.loads(service.export("sessao.json")[2])
    assert snapshot.digest(control.replay(data["origin"], data["commands"], data["until"])) == data["digest"]


def test_reset_keeps_the_recipe_and_repeats_the_story(service):
    service.advance(900)
    digest = snapshot.digest(service.world)
    service.command("mode", {"mode": "lite"})
    service.reset()
    service.advance(900)
    assert snapshot.digest(service.world) == digest
    assert service.reset(seed=9, mode="lite")["seed"] == 9 and service.world.mode == "lite"
    for bad in ({"seed": "x"}, {"mode": "turbo"}, {"scenario": "marte"}, {"overrides": {"nada": 1}}):
        with pytest.raises(Refused):
            service.reset(**bad)


def test_small_helpers():
    assert slug("Ação & Reação!") == "acao-reacao" and slug("///") == "partida"
    assert guard("=1+1") == "'=1+1" and guard("casa") == "casa" and guard(3) == 3


# -- HTTP ----------------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def site(tmp_path_factory):
    root = tmp_path_factory.mktemp("site")
    (root / "dist" / "assets").mkdir(parents=True)
    (root / "dist" / "index.html").write_text("<!doctype html><title>x</title>", encoding="utf8")
    (root / "dist" / "assets" / "a.js").write_text("1", encoding="utf8")
    (root / "segredo.txt").write_text("fora do site", encoding="utf8")
    server = serve(Service(root, seed=2), port=0, dist=root / "dist")
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()


def call(url, body=None, headers=None, raw=None):
    data = raw if raw is not None else json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data, {**({"Content-Type": "application/json"} if data is not None else {}), **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            text = r.read()
            return r.status, json.loads(text) if "json" in r.headers["Content-Type"] else text, r.headers
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read()), e.headers


def test_every_read_route_answers(site):
    for path in ("state", "catalogue", "vit/vit.ines", "vit/vit.ines/menu", "vit/vit.ines/decisoes", "vit/vit.ines/lacos", "vit/vit.ines/lembrancas", "vit/vit.ines/segredos", "vit/vit.ines/impulsos", "house/casa.salles",
                 "timeline?limit=5&section=lacos", "station", "seeds", "laboratory", "saves", "experiments"):
        status, data, headers = call(f"{site}/api/{path}")
        assert status == 200 and data, path
        assert headers["Cache-Control"] == "no-store" and "default-src 'self'" in headers["Content-Security-Policy"]
    assert len(call(f"{site}/api/state")[1]["vits"]) == 30


def test_time_moves_through_http(site):
    t = call(f"{site}/api/state")[1]["clock"]["t"]
    status, data, _ = call(f"{site}/api/advance", {"minutes": 30})
    assert status == 200 and data["clock"]["t"] == t + 30
    status, data, _ = call(f"{site}/api/command", {"op": "mode", "args": {"mode": "lite"}})
    assert status == 200 and data["mode"] == "lite"


def test_errors_are_sentences(site):
    for path, body in (("vit/vit.ninguem", None), ("house/x", None), ("nada", None), ("export/x.csv", None), ("jobs/99", None), ("vit", None)):
        status, data, _ = call(f"{site}/api/{path}", body)
        assert status == 404 and data["error"].endswith("."), path
    for path, body in (("advance", {"minutes": -1}), ("command", {}), ("reset", {"mode": "x"}), ("command", {"op": "mode", "args": 3}), ("experiment", {"id": "EXP-01", "seeds": "x"})):
        status, data, _ = call(f"{site}/api/{path}", body)
        assert status in (400, 500) and data["error"], path


@pytest.mark.parametrize("path", ["timeline?limit=muitos", "timeline?floor=alto", "timeline?before=ontem", "jobs/primeiro"])
def test_numbers_that_are_not_numbers_get_a_sentence(site, path):
    status, body, _ = call(f"{site}/api/{path}")
    assert status == 400 and body["error"].endswith("."), body


def test_other_sites_cannot_reach_the_simulation(site):
    port = site.rsplit(":", 1)[1]
    assert call(f"{site}/api/state", headers={"Host": "exemplo.com"})[0] == 403
    assert call(f"{site}/api/state", headers={"Host": f"192.168.0.10:{port}"})[0] == 403
    assert call(f"{site}/api/state", headers={"Host": f"localhost:{port}"})[0] == 200
    assert call(f"{site}/api/advance", {"minutes": 1}, {"Origin": "https://exemplo.com"})[0] == 403
    assert call(f"{site}/api/advance", {"minutes": 1}, {"Origin": site})[0] == 200
    assert call(f"{site}/api/advance", raw=b'{"minutes":1}', headers={"Content-Type": "text/plain"})[0] == 400


def test_bad_bodies(site):
    assert call(f"{site}/api/advance", raw=b"{")[0] == 400
    assert call(f"{site}/api/advance", raw=b"[1]")[0] == 400
    assert call(f"{site}/api/command", raw=b"x" * (300 * 1024))[0] == 400
    assert call(f"{site}/api/state")[0] == 200  # still serving


def test_static_files_stay_inside_the_folder(site):
    assert b"<title>x" in call(f"{site}/")[1] and b"<title>x" in call(f"{site}/qualquer")[1]
    status, body, headers = call(f"{site}/assets/a.js")
    assert body == b"1" and "immutable" in headers["Cache-Control"] and headers["Content-Type"].startswith("text/javascript")
    for path in ("../segredo.txt", "%2e%2e/segredo.txt", "..%2fsegredo.txt", "assets/../../segredo.txt", "..%5csegredo.txt"):
        assert call(f"{site}/{path}")[0] in (403, 404), path


def test_export_and_import_through_http(site):
    status, text, headers = call(f"{site}/api/export/estado.json")
    assert status == 200 and "attachment" in headers["Content-Disposition"]
    data = text if isinstance(text, dict) else json.loads(text)
    call(f"{site}/api/advance", {"minutes": 45})
    status, back, _ = call(f"{site}/api/import", data)
    assert status == 200 and back["clock"]["t"] == data["state"]["time"]
    assert call(f"{site}/api/import", {"format": "x"})[0] == 400


def test_opening_day_is_a_monday(service):
    assert views.clock_view(service.world)["weekday"] == clock.WEEKDAYS[0] == "segunda"


def test_two_lives_are_asked_checked_and_answered(service):
    import time
    before = snapshot.digest(service.world)
    assert {"lines", "branches", "people", "facts", "limit"} <= set(service.lives())
    for bad in ({}, {"line": "B"}, {"line": "B", "a": 3}, {"line": "B", "b": {"branches": 5}}, {"line": "B", "b": {"bond": [1]}}):
        with pytest.raises(Refused):
            service.whatif(bad)
    job = service.whatif({"line": "C", "seed": 3, "days": 2, "b": {"branches": ["IR-B"]}, "extra": 1})
    for _ in range(300):
        got = service.jobs.view(job["id"])
        if got["status"] != "rodando":
            break
        time.sleep(0.2)
    assert got["status"] == "pronto" and len(got["result"]["worlds"]) == 2 and snapshot.digest(service.world) == before
