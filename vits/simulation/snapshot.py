"""Versioned snapshots: save, verify, load, compare and migrate.

A snapshot is the whole state of a world plus enough identity to know what it belongs to:
format, schema, engine version and the fingerprint of the content it was created with. The
random streams, the agenda and pending decisions are part of the state, so continuing from a
snapshot gives the same future, bit for bit, as never having stopped.
"""
from __future__ import annotations

import hashlib
import json

from .. import __version__
from . import clock
from .world import SCHEMA, World

FORMAT = "vits.snapshot"


class SnapshotError(ValueError):
    """The file is not a usable snapshot. The message is written for the person who chose it."""


def _compact(data) -> str:
    # insertion order is kept on purpose: the order of some mappings is part of the state
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def checksum(state_text: str) -> str:
    return hashlib.sha256(state_text.encode("utf8")).hexdigest()


def digest(w: World, ignore=("commands",)) -> str:
    """Short fingerprint of the state, independent of key order. Equal digests mean equal worlds."""
    state = {k: v for k, v in w.to_dict().items() if k not in ignore}
    text = json.dumps(state, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(text.encode("utf8")).hexdigest()[:16]


def dump(w: World, name: str = "") -> dict:
    state = json.loads(_compact(w.to_dict()))  # detached copy, exactly as a file would store it
    return {"format": FORMAT, "schema": SCHEMA, "engine": __version__, "content": w.content.hash, "scenario": w.scenario, "seed": w.seed, "mode": w.mode,
            "time": w.time, "label": clock.label(w.time), "name": name, "checksum": checksum(_compact(state)), "state": state}


def to_json(w: World, name: str = "") -> str:
    return _compact(dump(w, name))


def load(data) -> tuple[World, list[str]]:
    """Rebuild a world from a dict or JSON text. Returns it with warnings worth showing."""
    if isinstance(data, (str, bytes)):
        try:
            data = json.loads(data)
        except ValueError as e:
            raise SnapshotError(f"O arquivo não é um JSON válido: {e}") from None
    if isinstance(data, dict) and data.get("version") == 1 and "pessoas" in data:
        return from_v01(data)
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        raise SnapshotError("Este arquivo não é um estado salvo do VITS.")
    if data.get("schema") != SCHEMA:
        raise SnapshotError(f"Estado na versão {data.get('schema')}; este programa lê a versão {SCHEMA}.")
    state = data.get("state")
    if not isinstance(state, dict) or data.get("checksum") != checksum(_compact(state)):
        raise SnapshotError("O conteúdo não confere com a soma de verificação. O arquivo foi alterado ou está incompleto.")
    from .scenario import content_for
    warnings = []
    content = content_for(state["scenario"])
    if data["content"] != content.hash:
        warnings.append("Este estado foi salvo com outra versão das histórias ou dos parâmetros. Ele continua, mas o futuro pode ser diferente do original.")
    if data["engine"] != __version__:
        warnings.append(f"Estado salvo pelo motor {data['engine']}; o atual é {__version__}.")
    return World.from_dict(state, content), warnings


def clone(w: World) -> World:
    """An independent copy, made through the same path as saving and loading."""
    return World.from_dict(json.loads(_compact(w.to_dict())), w.content)


# -- version 0.1 -----------------------------------------------------------------------------------------
def from_v01(old: dict) -> tuple[World, list[str]]:
    """Import a state exported by ``lab.py`` 0.1 as the opening of a new season.

    What has an equivalent is carried over: household cash, sleep sensitivity, energy, trust
    and memory towards the person's target, and the result of the vote. Version 0.1 had no
    minutes, needs, objects or knowledge, so everything else starts from the 0.2 story data.
    """
    from ..content import cents
    from ..psychology.memory import remember
    from ..society import politics
    from ..vocab import AFFECTION, ENERGY, TRUST, clamp
    from .scenario import build

    try:
        people, cash, seed, day = old["pessoas"], old["caixa"], int(old["seed"]), int(old["dia"])
    except (KeyError, TypeError, ValueError):
        raise SnapshotError("O estado da versão 0.1 está incompleto.") from None

    def tweak(w):
        ids = {v.name: v for v in w.vits.values()}
        houses = {h["name"]: k for k, h in w.content.houses.items()}
        for name, value in cash.items():
            account = houses.get(name) or next((k for n, k in houses.items() if n.endswith(name)), None)
            if account is None:
                continue
            change = cents(value) - w.ledger.balance(account)
            if change > 0:
                w.ledger.post(w.time, "ext.abertura", account, change, "saldo inicial", "caixa da versão 0.1")
            elif change < 0:
                w.ledger.post(w.time, account, "ext.abertura", -change, "saldo inicial", "caixa da versão 0.1")
        for name, p in people.items():
            v, target = ids.get(name), ids.get(p["alvo"])
            if v is None:
                continue
            v.body[0] = clamp(float(p["sono"]))
            v.needs[ENERGY] = clamp(float(p["energia"]), 20.0, 95.0)
            if target is None or target.id == v.id:
                continue
            r = v.bond(target.id)
            r[TRUST] = clamp(r[TRUST] + 0.06 * (float(p["confiança"]) - 3), -1.0, 1.0)
            r[AFFECTION] = clamp(r[AFFECTION] + 0.03 * (float(p["confiança"]) - 3), -1.0, 1.0)
            m = float(p["memória"])
            if abs(m) >= 0.5:
                warm = m > 0
                remember(w, v, f"{target.name} me acolheu na temporada passada." if warm else f"{target.name} me disse não na temporada passada.",
                         0.35 * m, 0.6, [target.id], ("temporada",), "historia")

    w = build(seed, "deep", tweak=tweak)
    result = {"cooperativa": "cooperativa", "concessão": "concessao"}.get(old.get("resultado"))
    if result:
        w.politics.update(result=result, state="decidida")
        politics.enact(w, result)
    w.tell("importacao", f"Nova temporada a partir de um estado da versão 0.1, dia {day}.", [], "", 0.9, "city")
    return w, ["Estado da versão 0.1 importado como início de uma nova temporada. Caixa, sono, energia, confiança e lembrança do alvo foram mantidos."]
