"""Inventory of the 0.2 baseline, taken before the relationship layer exists.

``python scripts/baseline_v03.py`` reads the authored data and the opening minute of a world with
the story layer off, checks the counts of the independent audit and writes five files to
``reports/v03/baseline_*.json``. It never changes the data it describes.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from vits import vocab as V  # noqa: E402
from vits.content import load  # noqa: E402
from vits.psychology.traits import facets  # noqa: E402
from vits.simulation.clock import DAY, START  # noqa: E402
from vits.simulation.scenario import build  # noqa: E402

OUT = ROOT / "reports" / "v03"
BASELINE = "0b55082df7fb86a8"  # content hash of the tag v0.2-baseline
AUDIT = {"personagens": 30, "casas": 5, "memorias_iniciais": 114, "sementes": 26, "sementes_implementadas": 14, "alternativas_narrativas": 58,
         "acoes_registradas": 58, "tipos_de_objeto": 15, "fatos_do_mundo": 23}


def git(*args) -> str:
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def fingerprints(folder: str, pattern: str) -> dict[str, str]:
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:16]
            for p in sorted((ROOT / folder).rglob(pattern)) if "__pycache__" not in p.parts}


def named(names, values) -> dict:
    return {n: round(float(x), 4) for n, x in zip(names, values)}


def inventory(c) -> dict:
    done = [s for s in c.seeds.values() if s["status"] == "implementada"]
    counted = {"personagens": len(c.vits), "casas": len(c.houses), "memorias_iniciais": sum(len(v["memory"]) for v in c.vits.values()), "sementes": len(c.seeds),
               "sementes_implementadas": len(done), "alternativas_narrativas": sum(len(st["choice"]) for s in done for st in s["stage"]),
               "acoes_registradas": len(c.action_list), "tipos_de_objeto": len(c.objects), "fatos_do_mundo": len(c.facts)}
    return {
        "o_que_e": "Inventário da versão 0.2 antes da camada de relações e histórias da 0.3.",
        "marco": {"etiqueta": "v0.2-baseline", "commit": git("rev-list", "-n", "1", "v0.2-baseline"), "conteudo": c.hash},
        "contagens": [{"item": k, "auditoria": AUDIT[k], "conferido": n, "confere": AUDIT[k] == n} for k, n in counted.items()],
        "outras_contagens": {"vinculos_escritos": sum(len(v["bonds"]) for v in c.vits.values()), "lugares": len(c.places), "instituicoes": len(c.institutions),
                             "parametros": len(c.param_meta), "acoes_individuais": len(c.solo), "interacoes": len(c.social),
                             "adultos": sum(v["age"] >= 18 for v in c.vits.values()), "criancas_e_adolescentes": sum(v["age"] < 18 for v in c.vits.values())},
        "impressoes_digitais": {"dados": fingerprints("data", "*.toml"), "motor": fingerprints("vits", "*.py")},
    }


def relationships(c, w) -> dict:
    rows = []
    for v in c.vits.values():
        for other, b in v["bonds"].items():
            rows.append({"de": v["id"], "para": other, "nota": b.get("note", ""), **{k: b[k] for k in V.RELATION if k in b}})
    return {
        "o_que_e": "Vínculos dirigidos da 0.2. 'escritos' vêm dos arquivos de personagem; 'abertura' é a matriz completa do primeiro minuto, já com os padrões de parentesco.",
        "dimensoes": list(V.RELATION), "escritos": rows,
        "abertura": {v.id: {o: named(V.RELATION, r) for o, r in sorted(v.rel.items())} for v in w.vits.values()},
        "acordos": [{**g, "anos_de_acordo": round((START - g["since"]) / DAY / 365, 2)} for g in w.agreements],
        "parentesco_publico": {v["id"]: {"pais": v["parents"], "ausente": v.get("absent_parent", "")} for v in c.vits.values()},
    }


def personalities(c, w) -> dict:
    text = ("name", "age", "gender", "role", "education", "voice", "bio", "public", "secret", "contradiction", "hook", "humor", "aspiration")
    return {"o_que_e": "Personalidades da 0.2: traços, motivações, corpo, autoimagem, medos, desejos e textos.",
            "pessoas": {v["id"]: {**{k: v[k] for k in text}, "casa": v["house"], "tracos": named(V.TRAITS, w.vits[v["id"]].traits),
                                  "facetas": {k: round(x, 4) for k, x in facets(w.vits[v["id"]].traits).items()},
                                  "motivacoes": named(V.DRIVES, w.vits[v["id"]].drives), "corpo": v["body"], "autoimagem": v["self_image"], "medos": v["fear"],
                                  "desejos": v["want"], "marcos": [m["text"] for m in v["milestone"]], "politica": v.get("politics", {}), "fe": v["faith"],
                                  "projeto": v["project"], "trabalho": v.get("job")} for v in c.vits.values()}}


def memories(c) -> dict:
    rows = [{"de": v["id"], "texto": m["text"], "sobre": m["about"], "valencia": m["valence"], "importancia": m["importance"], "temas": m["tags"],
             "dias_atras": m["days_ago"], "idade_na_epoca": round(v["age"] - m["days_ago"] / 365.25, 1)} for v in c.vits.values() for m in v["memory"]]
    return {"o_que_e": "As lembranças iniciais da 0.2, como foram escritas.", "total": len(rows), "por_pessoa": {v["id"]: len(v["memory"]) for v in c.vits.values()}, "lembrancas": rows}


def narrative(c, w) -> dict:
    return {
        "o_que_e": "Estado narrativo da 0.2 no primeiro minuto: fatos, quem sabe de quê, cenas escritas e cenas implementadas.",
        "fatos": [{"id": f["id"], "titulo": f["title"], "texto": f["text"], "segredo": f["secrecy"], "sabem": f["known_by"], "prejudica": f["harm"], "sobre": f["about"],
                   "publico": f["id"] in w.public} for f in c.facts.values()],
        "sementes": [{"id": s["id"], "titulo": s["title"], "situacao": s["status"], "casas": s["houses"],
                      **({"lugar": s["place"], "presentes": s["required"], "convidados": s["guests"], "dias": s["days"], "condicoes": s["when"],
                          "momentos": [{"id": st["id"], "decide": st["actor"], "alternativas": [{"id": ch["id"], "texto": ch["label"]} for ch in st["choice"]]} for st in s["stage"]]}
                         if s["status"] == "implementada" else {})} for s in c.seeds.values()],
        "dividas_pessoais": c.personal_debts,
    }


def main() -> int:
    c = load()
    if c.hash != BASELINE:
        print(f"Os dados atuais ({c.hash}) já não são os da 0.2 ({BASELINE}). Para refazer o inventário, rode este arquivo numa cópia da etiqueta v0.2-baseline.")
        return 2
    w = build(0, "deep", trace=0)
    OUT.mkdir(parents=True, exist_ok=True)
    found = inventory(c)
    for name, data in {"inventory": found, "relationships": relationships(c, w), "personalities": personalities(c, w), "memories": memories(c), "narrative_state": narrative(c, w)}.items():
        (OUT / f"baseline_{name}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
    for row in found["contagens"]:
        print(f"{'confere ' if row['confere'] else 'DIFERENTE'} {row['item']}: {row['conferido']} (auditoria: {row['auditoria']})")
    return 0 if all(r["confere"] for r in found["contagens"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
