"""A saved life continues exactly as it would have."""
import base64
import copy
import sqlite3
import threading

import pytest

from product.api import game as G
from product.persistence import Conflict, Missing, SaveError, Store, pack, parse
from vits.simulation import snapshot

from .conftest import finish
from .test_game import snapshot_of


def put(store, slot, w, meta, rev=None):
    return store.write(slot, rev, w, meta, G.card(w, meta))


def test_the_future_is_identical_after_saving(tmp_path):
    w, meta = snapshot_of("vit.eva", "hybrid", scenario="council", minutes=1440)
    while not w.pending:
        G.command(w, meta, {"type": "advance", "minutes": 60})
    store = Store(tmp_path)
    put(store, 2, w, meta)
    _, w2, meta2 = Store(tmp_path).read(2)
    assert snapshot.digest(w) == snapshot.digest(w2) and meta == meta2 and w2.pending == w.pending
    finish(w, meta, 4320), finish(w2, meta2, 4320)
    assert snapshot.digest(w) == snapshot.digest(w2) and meta == meta2
    assert w.politics["civic"] == w2.politics["civic"]


def test_revisions_never_repeat(tmp_path):
    store, (w, meta) = Store(tmp_path), snapshot_of("vit.eva")
    a = put(store, 1, w, meta)
    b = put(store, 1, w, meta, a)
    with pytest.raises(Conflict):
        put(store, 1, w, meta, a)
    store.delete(1)
    with pytest.raises(Missing):
        store.read(1)
    assert put(store, 1, w, meta) > b


def test_of_two_writers_one_wins(tmp_path):
    store, (w, meta) = Store(tmp_path), snapshot_of("vit.eva")
    rev, results = put(store, 1, w, meta), []

    def write():
        try:
            results.append(put(store, 1, w, meta, rev))
        except Conflict as e:
            results.append(e)
    threads = [threading.Thread(target=write) for _ in range(4)]
    [t.start() for t in threads], [t.join() for t in threads]
    assert sum(isinstance(r, int) for r in results) == 1


def test_damage_is_noticed_and_a_daily_copy_still_opens(tmp_path):
    store, (w, meta) = Store(tmp_path), snapshot_of("vit.eva")
    put(store, 1, w, meta)
    with sqlite3.connect(store.path) as db:
        db.execute("update save set world=?", (pack("{}"),))
    db.close()
    with pytest.raises(SaveError):
        store.read(1)
    assert store.read(1, store.days(1)[0]["day"])[1].time == w.time


def test_three_daily_copies_roll(tmp_path):
    store, (w, meta) = Store(tmp_path), snapshot_of("vit.eva", "autonomous")
    rev = put(store, 1, w, meta)
    for _ in range(5):
        G.command(w, meta, {"type": "advance", "minutes": 1440})
        rev = put(store, 1, w, meta, rev)
    assert len(store.days(1)) == 3


def test_exported_file_returns_and_hostile_files_do_not(tmp_path):
    store, (w, meta) = Store(tmp_path), snapshot_of("vit.eva")
    put(store, 1, w, meta)
    file = store.export(1)
    w2, meta2 = parse(copy.deepcopy(file))
    assert snapshot.digest(w2) == snapshot.digest(w) and meta2 == meta
    for change in ({"sum": "0"}, {"world": "!!"}, {"world": ""}, {"schema": 99}, {"format": "x"}, {"meta": base64.b64encode(b"x").decode()}, {"world": base64.b64encode(pack("a" * 50_000_000)).decode()}):
        with pytest.raises(SaveError):
            parse(file | change)
    for junk in ({}, [], None, {"format": "port-lune.save"}):
        with pytest.raises(SaveError):
            parse(junk)


def test_backup_while_open(tmp_path):
    store, (w, meta) = Store(tmp_path / "a"), snapshot_of("vit.eva")
    put(store, 1, w, meta)
    (tmp_path / "b").mkdir()
    store.backup(tmp_path / "b/port-lune.sqlite3")
    assert snapshot.digest(Store(tmp_path / "b").read(1)[1]) == snapshot.digest(w)


def test_saves_live_outside_the_engine(tmp_path):
    """Writing and deleting games changes no file of the engine or of its content."""
    from product.api.server import ROOT
    files = {p: p.stat().st_mtime_ns for p in (ROOT.parent / "vits").rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    store, (w, meta) = Store(tmp_path), snapshot_of("vit.eva")
    put(store, 1, w, meta)
    store.delete(1)
    assert [p.name for p in tmp_path.iterdir() if not p.name.startswith("port-lune.sqlite3")] == []
    assert files == {p: p.stat().st_mtime_ns for p in files}
