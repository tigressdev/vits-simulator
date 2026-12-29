"""Proposed calibrations from outside this branch: read, checked and compared, never merged.

A research session hands over one TOML file in the grammar of the experimental branches:

    [proposal]
    id = "iris-ritmo-01"
    source = "who measured it, and how"
    evidence = "seeds, days, effect and interval"
    [branch]
    question = "..."
    changes = "..."
    rhythm = [ { who = "vit.iris", stay_days = 5.0 } ]

    python -m vits.story.patch file.toml              what would change, value by value
    python -m vits.story.patch file.toml --days 7     the same, plus paired lives with and without it

Nothing here writes to the story. Integrating is an edit made by a person, after reading this report.
"""
from __future__ import annotations

import sys
import tomllib
from contextlib import contextmanager
from pathlib import Path

from ..content import ContentError
from . import overlay

CALIBRATION = frozenset(("person", "rhythm", "drop_rhythm", "awakening", "drop_awakening", "phase", "params"))   # numbers the team may tune
CANON = frozenset(overlay.PATCHES) - CALIBRATION    # history, people's knowledge, couples, orientation: only the author
TEXT = frozenset(("question", "changes", "title", "excludes", "requires"))
PERSON = frozenset(("who", "traits", "drives", "why", "basis"))


def read(path) -> dict:
    data = tomllib.loads(Path(path).read_text(encoding="utf8"))
    head, body = data.get("proposal", {}), data.get("branch", {})
    bad = [f"falta proposal.{k}" for k in ("id", "source", "evidence") if not head.get(k)]
    bad += [f"falta branch.{k}" for k in ("question", "changes") if not body.get(k)]
    bad += [f"campo desconhecido: {k}" for k in {*data} - {"proposal", "branch"}] + [f"campo desconhecido: branch.{k}" for k in body if k not in overlay.PATCHES and k not in TEXT]
    if head.get("id") in overlay.catalogue():
        bad.append(f"já existe um ramo chamado {head['id']}")
    if set("+:") & set(str(head.get("id", ""))):
        bad.append("o id não pode ter '+' nem ':'")
    if bad:
        raise ContentError(bad)
    return data


def asks_author(data: dict) -> list[str]:
    """Parts of the proposal that are not calibration. They may be tried, never integrated without Helen."""
    b = data["branch"]
    out = sorted(CANON & set(b))
    out += [f"person.{k}" for x in b.get("person", ()) for k in sorted(set(x) - PERSON)]
    return out


@contextmanager
def tried(data: dict):
    """Inside this block, and only in this process, the proposal exists as one more branch."""
    raw, stamp = overlay.sources()
    head = data["proposal"]
    extra = {"kind": "ramo", "line": "D", "title": head["id"], **data["branch"], "id": head["id"]}
    kept = overlay.sources
    overlay.sources = lambda: ({**raw, "scenarios/~proposal.toml": {"branch": [extra]}}, f"{stamp}~{head['id']}")
    overlay.compose.cache_clear()
    try:
        yield f"{overlay.NAME}:{head['id']}"
    finally:
        overlay.sources = kept
        overlay.compose.cache_clear()


def _flat(x, at="") -> dict:
    if isinstance(x, dict):
        return {k: z for a, b in x.items() if not str(a).startswith("_") for k, z in _flat(b, f"{at}.{a}" if at else str(a)).items()}
    return {at: tuple(map(str, x)) if isinstance(x, list) else x}


def _state(c) -> dict:
    s = c.story
    whole = {"pessoa": {k: {g: v[g] for g in ("traits", "drives", "self_image")} for k, v in c.vits.items()}, "ritmo": s.rhythms, "atracao": s.awakenings, "estado": s.phases,
             "parametro": {k: p["value"] for k, p in c.param_meta.items()}, "vinculo": s.bonds, "laco": s.ties, "orientacao": s.drawn, "fato": s.facts,
             "lembranca": {str(m.get("id") or m["text"][:30]) + m["who"]: m for m in s.memories}}
    return _flat(whole)


def compare(data: dict) -> list[tuple[str, object, object]]:
    """Every value that would differ: (where, before, after). None means it did not exist."""
    before = _state(overlay.compose())
    with tried(data) as name:
        after = _state(overlay.compose(overlay.parse(name)))
    return [(k, before.get(k), after.get(k)) for k in sorted({*before, *after}) if before.get(k) != after.get(k) and not k.endswith((".basis", ".why", ".branch", ".status"))]


def lives(data: dict, days: int, seeds: int) -> list[dict]:
    """Paired lives, one after the other. For a decision, use thirty seeds or more in the experiment runner."""
    from ..experiments import romance
    out = [{"seed": k, "sem": romance.run({"seed": k, "scenario": overlay.NAME, "days": days})} for k in range(seeds)]
    with tried(data) as name:
        for r in out:
            r["com"] = romance.run({"seed": r["seed"], "scenario": name, "days": days})
    return out


def report(data: dict, runs=()) -> str:
    from ..story import measures
    from . import terms as T
    head = data["proposal"]
    out = [f"# Proposta {head['id']}", "", f"Fonte: {head['source']}", f"Evidência informada por quem propôs: {head['evidence']}", f"O que muda: {data['branch']['changes']}", "", "| Onde | Antes | Depois |", "|---|---|---|"]
    out += [f"| {k} | {'—' if a is None else a} | {'—' if b is None else b} |" for k, a, b in compare(data)]
    ask = asks_author(data)
    out += ["", f"Precisa de decisão de Helen: {', '.join(ask)}." if ask else "Só calibração. Mesmo assim, a integração é uma edição feita por uma pessoa."]
    if runs:
        i = measures.DIMS
        out += ["", f"## {len(runs)} vidas pareadas, {runs[0]['com']['marks'][-1]['day']:.0f} dias", "", "| Par | Medida | Sem | Com |", "|---|---|---|---|"]
        for a, b in (("vit.iris", "vit.raul"), ("vit.ada", "vit.iris"), ("vit.raul", "vit.yara")):
            for n, k in (("atração", 2), ("apego", 6), ("esperança", 10)):
                z = [sum(r[w]["marks"][-1]["pairs"][T.pair(a, b)][d][k] for r in runs) / len(runs) for w in ("sem", "com") for d in ("ab", "ba")]
                assert len(i) > k
                out.append(f"| {a[4:]} / {b[4:]} | {n} | {z[0]:.3f} / {z[1]:.3f} | {z[2]:.3f} / {z[3]:.3f} |")
        out += ["", f"Problemas de integridade: {sum(len(r[w]['problems']) for r in runs for w in ('sem', 'com'))}. Poucas sementes: serve para achar erro, não para decidir."]
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="python -m vits.story.patch", description="Lê uma proposta de calibração, confere e compara. Não altera o projeto.")
    ap.add_argument("file")
    ap.add_argument("--days", type=int, default=0, help="também roda vidas pareadas com esta duração")
    ap.add_argument("--seeds", type=int, default=5)
    a = ap.parse_args(argv)
    try:
        data = read(a.file)
        sys.stdout.write(report(data, lives(data, min(a.days, 90), min(a.seeds, 30)) if a.days > 0 else ()))
    except (ContentError, tomllib.TOMLDecodeError, OSError, ValueError) as x:
        sys.stderr.write(f"Proposta recusada: {x}\n")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
