"""Command line: ``python -m vits`` opens the game. ``python -m vits --help`` lists the rest."""
from __future__ import annotations

import argparse
import json
import sys
import threading
import time
import webbrowser
from pathlib import Path

from . import __version__
from .compute.profiles import PROFILES, environment

ROOT = Path(__file__).resolve().parents[1]


def _bar(label: str):
    """Progress on one line of the terminal, silent when the output goes to a file."""
    t0 = time.perf_counter()

    def show(done: int, total: int) -> None:
        if sys.stderr.isatty():
            sys.stderr.write(f"\r{label}: {done} de {total} ({time.perf_counter() - t0:.0f} s)   " + ("\n" if done == total else ""))
            sys.stderr.flush()
    return show


def cmd_serve(a) -> int:
    from .api.server import serve
    from .api.service import Service
    service = Service(seed=a.seed, mode=a.mode, scenario=a.scenario, saves=a.saves)
    if a.resume:
        if not (service.saves / "automatico.json").is_file():
            print("Não há partida automática para retomar. Começando do zero.")
        else:
            service.load("automatico.json")
    server = serve(service, a.host, a.port, verbose=a.verbose)
    host, port = server.server_address[:2]
    url = f"http://{'localhost' if host in ('127.0.0.1', '0.0.0.0') else host}:{port}/"
    print(f"VITS {__version__} no ar em {url}\nPara encerrar, use Ctrl+C.", flush=True)
    if host not in ("127.0.0.1", "::1"):
        print("Atenção: qualquer aparelho desta rede pode abrir e controlar a simulação. Não há senha.")
    if not a.no_browser:
        threading.Timer(0.6, webbrowser.open, (url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nAté logo.")
    finally:
        server.server_close()
    return 0


def cmd_run(a) -> int:
    from .experiments import metrics
    from .simulation import engine, snapshot
    from .simulation.scenario import build
    w = build(a.seed, a.mode, a.scenario)
    t0 = time.perf_counter()
    engine.run_days(w, a.days)
    spent = time.perf_counter() - t0
    if a.out:
        out = Path(a.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(snapshot.to_json(w, f"Linha de comando, semente {a.seed}"), encoding="utf8")
    r = metrics.report(w)
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=1))
        return 0
    c = r["city"]
    print(f"{a.days:g} dias, semente {a.seed}, modo {a.mode}: {spent:.1f} s de cálculo")
    print(f"  assinatura do estado     {snapshot.digest(w)}")
    print(f"  necessidades atendidas   {c['need_mean']:.1f} de 100".replace(".", ","))
    print(f"  decisões por pessoa/dia  {c['decisions']:.1f}".replace(".", ","))
    print(f"  resultado da estação     {c['result'] or 'ainda sem votação'} {c['votes'] or ''}")
    for e in sorted(sorted((e for e in w.chronicle if e["scope"] == "city"), key=lambda e: -e["weight"])[:12], key=lambda e: e["t"]):
        from .simulation.clock import label
        print(f"  {label(e['t'])}: {e['text']}")
    broken = engine.problems(w)
    print("  integridade              " + ("ok" if not broken else f"{len(broken)} problemas: {broken[0]}"))
    return 1 if broken else 0


def cmd_experiment(a) -> int:
    from .experiments import catalogue, report
    from .experiments.runner import Pool
    ids = [s.id for s in catalogue.SPECS] if a.id.lower() in ("todos", "all") else [a.id.upper()]
    if any(i not in catalogue.BY_ID for i in ids):
        print("Experimentos disponíveis:\n" + "\n".join(f"  {s.id}  {s.title}" for s in catalogue.SPECS))
        return 2
    cache, results = {}, {}
    with Pool(a.jobs or None) as pool:
        for i in ids:
            spec = catalogue.BY_ID[i]
            r = catalogue.run(spec, a.n or (spec.quick if a.quick else spec.full), live=a.quick, progress=_bar(i), runs=cache, pool=pool)
            print(f"\n{i} {spec.title}: {r['runs']} simulações em {r['seconds']:.0f} s\n  {r['answer']}", flush=True)
            for f in r["findings"]:
                print("  - " + f, flush=True)
            results[i] = r
            if not a.quick:
                report.write(Path(a.out), results)  # after each one, so an interruption loses little
    if not a.quick:
        print(f"\nGravado em {Path(a.out) / catalogue.RESULTS} e {Path(a.out) / 'experiments.html'}")
    return 1 if any(r["integrity"] for r in results.values()) else 0


def cmd_benchmark(a) -> int:
    from .experiments import benchmark, catalogue
    from .experiments.report import rounded
    sizes = benchmark.SIZES[:2] if a.quick else benchmark.SIZES
    data = {"made_with": catalogue.stamp(), "command": "python -m vits benchmark", **rounded(benchmark.run(sizes, progress=_bar("medições")))}
    for r in data["rows"]:
        print(f"{r['label']:<26}{r['mode']:<6}{r['day_s']:>8.2f} s/dia {r['events_per_day']:>9.0f} eventos/dia {r['memory_mb']:>7.1f} MB {r['snapshot_kb'] / 1024:>6.1f} MB no arquivo")
    if not a.quick:
        Path(a.out).mkdir(parents=True, exist_ok=True)
        (Path(a.out) / "benchmark_results.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    return 0


def cmd_replay(a) -> int:
    """Repeat an exported session from its opening and compare the final state."""
    from .simulation import control, snapshot
    data = json.loads(Path(a.file).read_text(encoding="utf8"))
    if data.get("format") != "vits.session":
        print("Este arquivo não é uma sessão exportada (sessao.json).")
        return 2
    w = control.replay(data["origin"], data["commands"], data["until"])
    same = snapshot.digest(w) == data["digest"]
    print(f"{len(data['commands'])} comandos repetidos. Assinatura {snapshot.digest(w)}: " + ("idêntica à da sessão original." if same else "DIFERENTE da sessão original."))
    if not same and data.get("content") != w.content.hash:
        print("O conteúdo do jogo mudou desde a exportação, então a diferença é esperada.")
    return 0 if same else 1


def cmd_check(a) -> int:
    """Two minutes of proof that this installation works: content, determinism, both modes, save and load."""
    from .content import load
    from .psychology import traits
    from .simulation import control, engine, snapshot
    from .simulation.linalg import check_correlation
    from .simulation.scenario import build
    c, ok = load(), True

    def line(text: str, good: bool) -> None:
        nonlocal ok
        ok = ok and good
        print(("ok     " if good else "FALHOU ") + text, flush=True)
    line(f"conteúdo: {len(c.vits)} pessoas, {len(c.houses)} casas, {len(c.seeds)} sementes narrativas", len(c.vits) == 30 and len(c.houses) == 5)
    copula = traits.make_copula(c)
    line("matriz de correlação entre traços é válida, sem reparo", check_correlation(copula.matrix) == [] and not copula.repaired)
    a_, b = build(7, "deep"), build(7, "deep")
    engine.run_days(a_, 3)
    for _ in range(12):
        engine.advance(b, b.time + 360)
    line("a mesma semente repete a mesma história em qualquer velocidade", snapshot.digest(a_) == snapshot.digest(b))
    copy, _ = snapshot.load(snapshot.to_json(a_))
    engine.run_days(a_, 1), engine.run_days(copy, 1)
    line("salvar e carregar não muda o futuro", snapshot.digest(a_) == snapshot.digest(copy))
    control.command(copy, "mode", mode="lite")
    engine.run_days(copy, 1)
    line("troca para o Lite preserva as pessoas", all(copy.vits[k].traits == v.traits for k, v in a_.vits.items()))
    line("integridade do estado e do livro-caixa", not engine.problems(a_) and not engine.problems(copy))
    return 0 if ok else 1


def cmd_story(a) -> int:
    from .experiments import whatif
    from .story import overlay, trajectories
    if a.what == "ramos":
        for x in overlay.catalogue().values():
            if not a.line or x["line"] == a.line:
                print(f"{x['line']}  {x['id']:<7} {x['title']}. {x['question']}")
        return 0
    if a.what == "estudo":
        from .experiments import romance
        romance.execute(a.arm or None, jobs=a.jobs or None)
        return 0
    if a.file:
        q = json.loads(Path(a.file).read_text(encoding="utf8"))
    else:
        side = lambda x: {"branches": [b for b in x.split("+") if b]}  # noqa: E731
        q = {"line": a.line, "seed": a.seed, "days": a.days, "a": side(a.a), "b": side(a.b)}
        if a.lembrancas is not None:
            q["b"]["memory"] = a.lembrancas
    try:
        r = whatif.ask(q)
    except whatif.Unclear as x:
        print(f"{x}\nHistórias: " + "; ".join(f"{k} {trajectories.line_of(k)['title']}" for k in trajectories.LINES))
        return 2
    print(json.dumps(r, ensure_ascii=False, indent=1) if a.json else whatif.text(r))
    return 1 if any(w["problems"] for w in r["worlds"]) else 0


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):  # a Windows console may still use an old code page
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(prog="vits", description="VITS Simulation Lab: a vida em Porto da Lua, simulada no seu computador.")
    p.add_argument("--version", action="version", version=f"VITS {__version__}")
    sub = p.add_subparsers(dest="cmd", metavar="comando")

    def world(q):
        q.add_argument("--seed", type=int, default=0, metavar="N", help="semente do acaso (padrão: 0)")
        q.add_argument("--mode", choices=("deep", "lite"), default="deep", help="profundidade da simulação")
        q.add_argument("--scenario", default="porto_da_lua", metavar="NOME", help="cenário, por exemplo porto_da_lua ou sintetica:100/1")

    q = sub.add_parser("serve", help="abre o jogo no navegador (padrão)")
    world(q)
    q.add_argument("--port", type=int, default=8350)
    q.add_argument("--host", default="127.0.0.1", help="endereço de escuta; o padrão só aceita este computador")
    q.add_argument("--no-browser", action="store_true", help="não abre o navegador")
    q.add_argument("--resume", action="store_true", help="retoma a última partida automática")
    q.add_argument("--saves", type=Path, metavar="PASTA", help="onde guardar as partidas (padrão: saves, na pasta do projeto)")
    q.add_argument("--verbose", action="store_true", help="mostra cada pedido no terminal")
    q.set_defaults(run=cmd_serve)
    q = sub.add_parser("run", help="simula sem interface e resume o que aconteceu")
    world(q)
    q.add_argument("--days", type=float, default=7)
    q.add_argument("--out", metavar="ARQUIVO", help="grava o estado final")
    q.add_argument("--json", action="store_true", help="imprime todas as medidas")
    q.set_defaults(run=cmd_run)
    q = sub.add_parser("experiment", help="roda um experimento, ou todos")
    q.add_argument("id", nargs="?", default="lista", help="EXP-01 a EXP-16, EXP-S ou todos")
    q.add_argument("--n", type=int, default=0, help="tamanho da amostra (padrão: o do pacote)")
    q.add_argument("--quick", action="store_true", help="versão curta, sem gravar")
    q.add_argument("--jobs", type=int, default=0, help="processos em paralelo")
    q.add_argument("--out", default=str(ROOT / "reports"), metavar="PASTA")
    q.set_defaults(run=cmd_experiment)
    q = sub.add_parser("benchmark", help="mede tempo e memória com 30, 100, 300 e 1.000 pessoas")
    q.add_argument("--quick", action="store_true", help="só 30 e 100 pessoas, sem gravar")
    q.add_argument("--out", default=str(ROOT / "reports"), metavar="PASTA")
    q.set_defaults(run=cmd_benchmark)
    q = sub.add_parser("replay", help="repete uma sessão exportada e confere o resultado")
    q.add_argument("file", metavar="ARQUIVO")
    q.set_defaults(run=cmd_replay)
    q = sub.add_parser("story", help="compara duas vidas, lista os ramos ou roda o estudo de romance")
    q.add_argument("what", choices=("comparar", "ramos", "estudo"))
    q.add_argument("arm", nargs="*", help="só no estudo: quais condições rodar")
    q.add_argument("--line", default="", metavar="LETRA", help="história, de A a M")
    q.add_argument("--seed", type=int, default=0)
    q.add_argument("--days", type=int, default=30, help="até 60")
    q.add_argument("--a", default="", metavar="RAMOS", help="ramos da primeira vida, por exemplo YI-C+CT-A2")
    q.add_argument("--b", default="", metavar="RAMOS", help="ramos da segunda vida")
    q.add_argument("--lembrancas", type=float, metavar="PESO", help="peso das lembranças na segunda vida, de 0 a 3")
    q.add_argument("--file", metavar="ARQUIVO", help="pergunta completa em JSON; o formato está em vits/experiments/whatif.py")
    q.add_argument("--json", action="store_true")
    q.add_argument("--jobs", type=int, default=0, help="só no estudo: processos em paralelo, no máximo 4")
    q.set_defaults(run=cmd_story)
    from .compute import cli
    cli.add(sub, str(ROOT / "reports"))
    for name in ("experiment", "benchmark", "story", "compute"):
        sub.choices[name].add_argument("--profile", choices=tuple(PROFILES), help="quanto do computador usar (padrão: balanced)")

    q = sub.add_parser("check", help="confere se esta instalação funciona")
    q.set_defaults(run=cmd_check)
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0].startswith("-") and args[0] not in ("-h", "--help", "--version"):
        args.insert(0, "serve")
    a = p.parse_args(args)
    with environment(getattr(a, "profile", None)):
        return a.run(a)


if __name__ == "__main__":
    sys.exit(main())
