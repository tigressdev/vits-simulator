"""Joins the finished pages of the laboratory in one offline HTML with tabs.

    python -m vits.experiments.bundle        writes VITS_LABORATORIO_COMPLETO.html

Each page stays whole inside its own frame, so styles and drafts never mix. Nothing is loaded from outside.
"""
from __future__ import annotations

import json

from ..compute.backend import ROOT

OUT = ROOT / "VITS_LABORATORIO_COMPLETO.html"
#: tab id, label, file
TABS = (("revisao", "Relações V0.3.1", "VITS_V031_HUMAN_RELATIONSHIPS_LAB.html"), ("iris", "Íris", "VITS_IRIS_CHARACTER_LAB.html"),
        ("cronicas", "Crônicas", "VITS_CRONICAS_DE_PORTO_DA_LUA_V03.html"), ("relatorio", "Relatório V0.3", "VITS_ROMANCE_SIMULATION_REPORT_V03.html"),
        ("decidir", "Revisão da autora", "VITS_STORY_AUTHOR_REVIEW_V03.html"))
#: In a srcdoc frame "#x" would resolve against the outer page; this keeps inner links inside.
INNER = """<script>document.addEventListener('click',e=>{const a=e.target.closest('a[href^="#"]');if(!a)return;e.preventDefault();const t=document.getElementById(decodeURIComponent(a.getAttribute('href').slice(1)));if(t){for(let d=t.closest('details');d;d=d.parentElement.closest('details'))d.open=true;t.scrollIntoView()}});</script>"""
CSS = """*{box-sizing:border-box}html,body{height:100%;margin:0}body{display:flex;flex-direction:column;background:#fbf6ea;color:#183c39;font:600 1rem/1.3 system-ui,sans-serif}
.tabs{display:flex;overflow-x:auto;background:#183c39;padding:.4rem .5rem 0;flex:none}.tabs button{font:inherit;color:#fbf6ea;background:none;border:0;border-radius:.3rem .3rem 0 0;padding:.7rem 1rem;min-height:44px;white-space:nowrap;cursor:pointer}
.tabs button[aria-selected=true]{background:#fbf6ea;color:#183c39}.tabs button:focus-visible{outline:3px solid #cc9417;outline-offset:-3px}
.panel{flex:1;min-height:0}.panel[hidden]{display:none}iframe{display:block;width:100%;height:100%;border:0;background:#fbf6ea}noscript p{padding:1rem}"""
JS = """const D=JSON.parse(document.getElementById('d').textContent),T=[...document.querySelectorAll('[role=tab]')];
function show(id,focus){if(!D[id])id=T[0].dataset.id;for(const t of T){const on=t.dataset.id===id,p=document.getElementById('p-'+t.dataset.id);t.setAttribute('aria-selected',on);t.tabIndex=on?0:-1;p.hidden=!on;if(on){if(!p.firstChild){const f=document.createElement('iframe');f.title=t.textContent;f.srcdoc=D[id];p.append(f)}t.scrollIntoView({block:'nearest',inline:'nearest'});if(focus)t.focus()}}}
for(const t of T)t.onclick=()=>{show(t.dataset.id);try{history.replaceState(null,'','#'+t.dataset.id)}catch{}};
document.querySelector('.tabs').onkeydown=e=>{const i=T.indexOf(document.activeElement),n={ArrowRight:i+1,ArrowLeft:i-1,Home:0,End:T.length-1}[e.key];if(n===undefined||i<0)return;e.preventDefault();const t=T[(n+T.length)%T.length];show(t.dataset.id,true)};
addEventListener('hashchange',()=>show(location.hash.slice(1)));show(location.hash.slice(1));"""


def page() -> str:
    docs = {}
    for key, _, name in TABS:
        text = (ROOT / name).read_text(encoding="utf8")
        assert text.count("</body>") == 1, name
        docs[key] = text.replace("</body>", INNER + "</body>")
    data = json.dumps(docs, ensure_ascii=False).replace("<", "\\u003c")
    tabs = "".join(f'<button role="tab" id="t-{k}" data-id="{k}" aria-controls="p-{k}">{n}</button>' for k, n, _ in TABS)
    panels = "".join(f'<div class="panel" role="tabpanel" id="p-{k}" aria-labelledby="t-{k}" hidden></div>' for k, _, _ in TABS)
    policy = "default-src 'none'; style-src 'unsafe-inline'; font-src data:; img-src data:; script-src 'unsafe-inline'; connect-src 'none'; form-action 'none'"
    return (f'<!DOCTYPE html>\n<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="{policy}">'
            f'<title>VITS: laboratório completo</title><style>{CSS}</style></head><body><div class="tabs" role="tablist" aria-label="Páginas do laboratório">{tabs}</div>{panels}'
            f'<noscript><p>As abas precisam de JavaScript. As cinco páginas também existem em arquivos separados.</p></noscript><script type="application/json" id="d">{data}</script><script>{JS}</script></body></html>\n')


if __name__ == "__main__":
    OUT.write_text(page(), encoding="utf8", newline="\n")
    print(OUT.name, OUT.stat().st_size // 1024, "kB")
