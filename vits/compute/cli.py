"""``python -m vits compute``: what the machine has, where time goes, and whether the card agrees with the reference."""
from __future__ import annotations

import datetime
import json
from pathlib import Path

from . import profiles

NEEDS = {"gpu", "benchmark", "equivalence"}


def _write(folder: Path, name: str, data: dict) -> None:
    from ..experiments.report import rounded
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(json.dumps(rounded(data), ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
    print(f"Gravado em {folder / name}")


def equivalence_text(d: dict) -> str:
    """The Portuguese report of one equivalence run. Every number comes from ``d``."""
    sci = lambda x: "0" if x == 0 else f"{x:.1e}".replace(".", ",")  # noqa: E731
    rows = "\n".join(f"| {r['title']} | {r['device']} | {r['precision']} | {r['worlds']} | {r['discrete_different']} de {r['discrete_values']} | {sci(r['largest_difference'])} |" for r in d["rows"])
    verdict = "Em FP64, todos os cálculos coincidem com a referência." if d["all_equal_fp64"] else "**Há cálculo em FP64 fora da tolerância. Não use os lotes até corrigir.**"
    return f"""# Os cálculos em lote dizem o mesmo que a referência?

{verdict} Tolerância: {sci(d['tolerance'])}. Placa: {d['card']}. Data: {d['date']}.

A referência é o código do motor, em Python puro, uma vida por vez. NumPy e CuPy recebem os mesmos números aleatórios, então qualquer diferença é de arredondamento, não de sorte.

**Valores discretos** (quem venceu, em que dia, quantas vezes) precisam ser iguais em todos os casos. **Valores contínuos** são comparados pela maior diferença encontrada.

| Cálculo | Onde | Precisão | Vidas | Discretos diferentes | Maior diferença contínua |
|---|---|---|---|---|---|
{rows}

## Leitura

- FP32 aparece só para medir o erro. O laboratório calcula sempre em FP64.
- Coincidir com a referência não valida o modelo. Só diz que as contas são as mesmas.
- O motor de eventos não tem versão em lote. Ele roda sempre no processador.

Repetir: `python -m vits compute equivalence`.
"""


def run(a) -> int:
    p = profiles.active()
    folder = Path(a.out)
    if a.what in NEEDS:
        profiles.settle_main()
        try:
            import numpy  # noqa: F401
        except ImportError:
            print("Este comando precisa do NumPy: pip install -e .[cpu]  (ou .[gpu], para usar a placa NVIDIA). O jogo e a simulação não precisam.")
            return 1
    if a.what == "audit":
        from . import hardware
        d = hardware.audit(p)
        if a.json:
            print(json.dumps(d, ensure_ascii=False, indent=1))
            return 0
        print(f"{d['cpu']['name']}: {d['cpu'].get('physical')} núcleos, {d['cpu'].get('logical')} processadores lógicos. Memória: {d['memory_gb']['total']} GB, {d['memory_gb']['available']} GB livres.")
        print("\n".join(f"{g['name']}: {g['vram_total_gb']} GB, {g['vram_free_gb']} GB livres." for g in d["gpu"]) or "Nenhuma placa NVIDIA encontrada. Tudo roda no processador.")
        print(f"Perfil {p.label}: {d['parallelism']['workers']} processos. Placa utilizável: {'sim' if d['trial']['usable'] else 'não, ' + d['trial']['reason']}.")
        return 0
    if a.what == "profile":
        from . import profiling
        d = profiling.run(seeds=(0,) if a.quick else (0, 1, 2, 3), days=2 if a.quick else 4)
        for c in d["components"][:10]:
            print(f"{c['id']:<14}{100 * c['share']:5.1f}%")
        print(f"Se a conta de utilidade custasse zero, o motor ficaria no máximo {d['amdahl']['most_if_component_were_free']:.2f} vezes mais rápido.")
        if not a.quick:
            _write(folder, "cpu_profile.json", stamped(d))
        return 0
    if a.what == "gpu":
        from .backend import trial
        d = trial(p)
        print(json.dumps(d, ensure_ascii=False, indent=1))
        return 0
    if a.what == "equivalence":
        from . import equivalence
        d = stamped(equivalence.run(4 if a.quick else 24, gpu=p.gpu))
        if not a.quick:
            _write(folder, "gpu_equivalence.json", d)
            (folder / "statistical_equivalence.md").write_text(equivalence_text(d), encoding="utf8", newline="\n")
        return 0 if d["all_equal_fp64"] else 1
    from . import bench
    sizes = (32, 128) if a.quick else bench.SIZES
    d, m = bench.run(sizes=sizes, engine_sizes=sizes, profile=p)
    if not a.quick:
        _write(folder, "cpu_gpu_benchmark.json", stamped(d))
        m.write(folder / "resource_usage.csv")
    return 0


def stamped(d: dict) -> dict:
    from ..experiments.catalogue import stamp
    return {"made_with": stamp(), "date": datetime.date.today().isoformat(), **d}


def add(sub, out: str) -> None:
    q = sub.add_parser("compute", help="mede o computador, o motor e os cálculos em lote (uso do laboratório)")
    q.add_argument("what", choices=("audit", "profile", "gpu", "benchmark", "equivalence"))
    q.add_argument("--quick", action="store_true", help="versão curta, sem gravar")
    q.add_argument("--json", action="store_true", help="só em audit: imprime tudo")
    q.add_argument("--out", default=out, metavar="PASTA")
    q.set_defaults(run=run)
