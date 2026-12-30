"""Writes the parts of docs/v03 that are lists: story lines, history, branches and coefficients.

    python -m vits.experiments.story_docs

They come from data/story_v03, so a document cannot say one thing and the game another.
"""
from __future__ import annotations

from ..compute.backend import ROOT
from ..story import overlay

HOME = ROOT / "docs" / "v03"
STATUS = {"original": "original", "approved": "aprovado", "provisional": "**provisório**", "unresolved": "em aberto", "author_decision": "decisão da autora"}
KIND = {"ramo": "ramo", "contrafactual": "contrafactual", "controle": "controle"}
NOTE = "Lista gerada de `data/story_v03` por `python -m vits.experiments.story_docs`. Para mudar o texto, mude os dados.\n"


def number(x) -> str:
    return f"{x:g}".replace(".", ",")


def bible(c) -> str:
    s, names = c.story, {k: v["name"] for k, v in c.vits.items()}
    out = ["# 01. Bíblia das histórias", "", "Porto da Lua tem 30 moradores em cinco casas. A 0.3 acompanha treze histórias entre eles. O tom é o de uma comédia inteligente, às vezes escura, sobre o que as pessoas fazem para não parecerem o que sentem.", "",
           "Em cada história, **o que está decidido** vem da autora. **O que está em aberto** ninguém decidiu, e a simulação não decide por ela: mostra caminhos possíveis.", "", NOTE]
    for x in s.lines.values():
        people = ", ".join(names.get(p, p.split(".")[-1].capitalize()) for p in x.get("people", ()))
        out += [f"## {x['id']}. {x['title']}", "", x["premise"], "", f"- **Pessoas:** {people}", f"- **Objeto que volta:** {x['motif']}", f"- **Decidido:** {x['approved']}", f"- **Em aberto:** {x['open']}",
                f"- **Ramos:** {', '.join(b['id'] for b in s.catalogue.values() if b['line'] == x['id']) or 'nenhum'}", ""]
    return "\n".join(out)


def history(c) -> str:
    s, names = c.story, {k: v["name"] for k, v in c.vits.items()}
    out = ["# 07. O que aconteceu antes do primeiro dia", "", "Este documento cita uma violência sexual, sem descrevê-la, na história de Íris.", "", NOTE, "## Linha do tempo", "", "| Anos atrás | O que houve | Quem | Situação | A cidade sabe |", "|---|---|---|---|---|"]
    for x in s.events:
        who = ", ".join(names.get(p, p.split(".")[-1].capitalize()) for p in x.get("who", ()))
        out.append(f"| {number(round(x['years'], 1))} | **{x['title']}.** {x['text']} | {who} | {STATUS.get(x.get('status', ''), x.get('status', ''))} | {'sim' if x.get('public') else 'não'} |")
    out += ["", "## Fatos e quem os conhece", "", "Um fato tem uma verdade que nenhuma fofoca muda. Saber dele pertence a cada pessoa.", "", "| Fato | Situação | Quem sabe no início | Quem suspeita ou acredita | Fonte |", "|---|---|---|---|---|"]
    for f in s.facts.values():
        who = lambda k: ", ".join(names.get(x["vit"], x["vit"]) for x in f.get(k, ()))  # noqa: E731
        out.append(f"| {f['title']} | {STATUS.get(f['canon_status'], f['canon_status'])} | {'todos' if f.get('publicly_known') else who('known_by') or 'ninguém'} | {', '.join(x for x in (who('suspected_by'), who('believed_by')) if x) or 'ninguém'} | {f.get('authorial_source', '')} |")
    return "\n".join(out) + "\n"


def branches(c) -> str:
    s = c.story
    out = ["# 08. Ramos experimentais", "", "Um ramo é um \"e se\". Nenhum deles é cânone, e o programa nunca promove um ramo sozinho: isso depende da decisão de Helen, na página de revisão.", "",
           "**Ramo** é uma alternativa de história. **Contrafactual** contraria algo já decidido, para medir quanto aquilo pesa. **Controle** desliga ou volta uma coisa, para comparar.", "", "Rodar um deles: `python -m vits story comparar --line A --days 30 --b CT-A2`. Eles se combinam com `+`, quando não se contradizem.", "", NOTE]
    for x in s.lines.values():
        mine = [b for b in s.catalogue.values() if b["line"] == x["id"]]
        if mine:
            out += [f"## {x['id']}. {x['title']}", "", "| Código | Tipo | Pergunta | O que muda | Não combina com |", "|---|---|---|---|---|"]
            out += [f"| `{b['id']}` {b['title']} | {KIND[b.get('kind', 'ramo')]} | {b['question']} | {b['changes']} | {', '.join(b.get('excludes', ())) or '—'} |" for b in mine] + [""]
    return "\n".join(out)


def coefficients(c) -> str:
    out = ["| Coeficiente | Valor | Faixa explorada | Unidade | O que faz |", "|---|---|---|---|---|"]
    out += [f"| `{p['id']}` | {number(p['value'])} | {number(p['range'][0])} a {number(p['range'][1])} | {p['unit']} | {p['meaning']} |" for p in c.param_meta.values() if p.get("layer") == "historia"]
    return "\n".join(out)


def write() -> list[str]:
    c = overlay.compose()
    HOME.mkdir(parents=True, exist_ok=True)
    for name, text in (("01_story_bible.md", bible(c)), ("07_canonical_history.md", history(c)), ("08_experimental_branches.md", branches(c))):
        (HOME / name).write_text(text.rstrip() + "\n", encoding="utf8", newline="\n")
    p = HOME / "05_romance_mathematics.md"
    if p.exists():
        text, start, end = p.read_text(encoding="utf8"), "<!-- coeficientes -->", "<!-- fim dos coeficientes -->"
        a, _, rest = text.partition(start)
        p.write_text(f"{a}{start}\n{coefficients(c)}\n{end}{rest.partition(end)[2]}", encoding="utf8", newline="\n")
    return [x.name for x in sorted(HOME.glob("*.md"))]


if __name__ == "__main__":
    print("\n".join(write()))
