"""Saved games in one SQLite file. Each write is a single transaction that checks the revision it replaces.

A save keeps the complete engine snapshot (random streams, agenda, pending decision, memories, politics) compressed and
with its checksum, plus what belongs to the game rather than to the world: how relationships stood at the start and the
choices made. Three rolling daily copies allow going back. Nothing here knows about HTTP.
"""
from __future__ import annotations

import base64
import hashlib
import json
import sqlite3
import time
import zlib
from contextlib import closing
from pathlib import Path

from vits.simulation import engine, snapshot

SCHEMA = 1
SLOTS = 5
KEEP = 3
LIMIT = 40_000_000           # bytes of an unpacked snapshot; an ordinary week has 1.3 million
TABLES = """
create table if not exists save(slot integer primary key, rev integer not null, schema integer not null, saved real not null, card text not null, meta blob not null, world blob not null, sum text not null);
create table if not exists day(slot integer, day integer, saved real not null, card text not null, meta blob not null, world blob not null, sum text not null, primary key(slot, day));
create table if not exists seq(slot integer primary key, rev integer not null);
"""


class SaveError(Exception):
    """Something the player can understand went wrong with a saved game."""


class Missing(SaveError):
    pass


class Conflict(SaveError):
    """Another window moved this game on. ``rev`` is where it stands now."""

    def __init__(self, rev: int):
        super().__init__("This game moved on in another window. It has been brought up to date.")
        self.rev = rev


def pack(data) -> bytes:
    return zlib.compress((data if isinstance(data, str) else json.dumps(data, ensure_ascii=False, separators=(",", ":"))).encode(), 6)


def unpack(blob: bytes) -> str:
    d = zlib.decompressobj()
    out = d.decompress(blob, LIMIT)
    if d.unconsumed_tail or not d.eof:
        raise SaveError("This file is damaged or far too large.")
    return out.decode()


def revive(text: str):
    """A world from snapshot text, accepted only if the engine finds it whole."""
    try:
        w, _ = snapshot.load(text)
        bad = engine.problems(w)
    except Exception:
        raise SaveError("This file is not a complete saved game of this edition.") from None
    if bad:
        raise SaveError("This saved game does not add up and was not opened.")
    return w


class Store:
    def __init__(self, folder: str | Path):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.path = self.folder / "port-lune.sqlite3"
        with closing(self._open()) as db, db:
            db.executescript(TABLES)

    def _open(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=20)
        db.execute("pragma journal_mode=wal")
        db.execute("pragma synchronous=full")
        return db

    def slots(self) -> list[dict]:
        with closing(self._open()) as db:
            rows = {s: {"slot": s, "rev": r, "saved": t, **json.loads(c)} for s, r, t, c in db.execute("select slot, rev, saved, card from save")}
        return [rows.get(i, {"slot": i, "empty": True}) for i in range(1, SLOTS + 1)]

    def revision(self, slot: int) -> int:
        with closing(self._open()) as db:
            row = db.execute("select rev from save where slot=?", (slot,)).fetchone()
        if row is None:
            raise Missing("There is no game in this place.")
        return row[0]

    def write(self, slot: int, rev: int | None, w, meta: dict, card: dict) -> int:
        """Save. ``rev`` is the revision being replaced, or None for a new game that may take the place of an old one."""
        if not 1 <= slot <= SLOTS:
            raise SaveError("There is no such place for a saved game.")
        text = snapshot.to_json(w)
        row = (time.time(), json.dumps(card, ensure_ascii=False), pack(meta), pack(text), hashlib.sha256(text.encode()).hexdigest())
        with closing(self._open()) as db, db:
            db.execute("begin immediate")
            now = db.execute("select rev from save where slot=?", (slot,)).fetchone()
            if rev is not None and (now is None or now[0] != rev):
                raise Conflict(now[0]) if now else Missing("This game was deleted in another window.")
            new = (db.execute("select rev from seq where slot=?", (slot,)).fetchone() or (0,))[0] + 1
            db.execute("insert or replace into seq values(?,?)", (slot, new))
            db.execute("insert or replace into save values(?,?,?,?,?,?,?,?)", (slot, new, SCHEMA, *row))
            if rev is None:
                db.execute("delete from day where slot=?", (slot,))
            day = card["day"]
            if db.execute("select 1 from day where slot=? and day=?", (slot, day)).fetchone() is None:
                db.execute("insert into day values(?,?,?,?,?,?,?)", (slot, day, *row))
                db.execute("delete from day where slot=? and day not in (select day from day where slot=? order by day desc limit ?)", (slot, slot, KEEP))
        return new

    def _raw(self, slot: int, day: int | None = None):
        with closing(self._open()) as db:
            if day is None:
                row = db.execute("select rev, schema, meta, world, sum, card from save where slot=?", (slot,)).fetchone()
            else:
                row = db.execute("select 0, ?, meta, world, sum, card from day where slot=? and day=?", (SCHEMA, slot, day)).fetchone()
        if row is None:
            raise Missing("There is no game in this place.")
        if row[1] != SCHEMA:
            raise SaveError("This game was saved by another version of the edition.")
        text = unpack(row[3])
        if hashlib.sha256(text.encode()).hexdigest() != row[4]:
            raise SaveError("This saved game is damaged. A daily copy may still be good.")
        return row[0], text, json.loads(unpack(row[2])), json.loads(row[5])

    def read(self, slot: int, day: int | None = None):
        """(revision, world, meta)"""
        rev, text, meta, _ = self._raw(slot, day)
        return rev, revive(text), meta

    def days(self, slot: int) -> list[dict]:
        with closing(self._open()) as db:
            return [{"day": d, "saved": t, **json.loads(c)} for d, t, c in db.execute("select day, saved, card from day where slot=? order by day desc", (slot,))]

    def delete(self, slot: int) -> None:
        with closing(self._open()) as db, db:
            db.execute("delete from save where slot=?", (slot,))
            db.execute("delete from day where slot=?", (slot,))

    def export(self, slot: int) -> dict:
        _, text, meta, card = self._raw(slot)
        return {"format": "port-lune.save", "schema": SCHEMA, "card": card, "meta": base64.b64encode(pack(meta)).decode(), "world": base64.b64encode(pack(text)).decode(), "sum": hashlib.sha256(text.encode()).hexdigest()}

    def backup(self, target: str | Path) -> None:
        """A consistent copy of the whole file while the game runs."""
        with closing(self._open()) as db, closing(sqlite3.connect(target)) as out:
            db.backup(out)


def parse(data) -> tuple[object, dict]:
    """(world, meta) from an exported game. Everything in the file is treated as hostile."""
    try:
        if data["format"] != "port-lune.save" or data["schema"] != SCHEMA:
            raise KeyError
        text, meta = unpack(base64.b64decode(data["world"], validate=True)), json.loads(unpack(base64.b64decode(data["meta"], validate=True)))
        if hashlib.sha256(text.encode()).hexdigest() != data["sum"]:
            raise KeyError
    except SaveError:
        raise
    except Exception:
        raise SaveError("This file is not a saved game of Port-Lune, or it is incomplete.") from None
    return revive(text), meta
