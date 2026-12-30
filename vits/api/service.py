"""One running world plus everything around it: saves, exports, comparisons and experiments.

Independent of HTTP. The server, the command line and the tests all talk to this class, and it
is the only place that owns a mutable world. Requests are serialised by one lock; heavy work
happens in other processes and never blocks the city.
"""
from __future__ import annotations

import csv
import io
import json
import re
import threading
import time
import unicodedata
from pathlib import Path

from .. import __version__, vocab as V
from ..behavior.deciding import menu
from ..content import ContentError
from ..compute.backend import Unavailable
from ..simulation import clock, control, engine, snapshot
from ..simulation.scenario import build
from . import views

ROOT = Path(__file__).resolve().parents[2]
AUTO = "automatico.json"
MAX_STEP = 14 * clock.DAY
NEWSWORTHY = 0.7


class Refused(ValueError):
    """The request makes no sense. The message is shown to the player as written."""


class Missing(Refused):
    """Something that was asked for does not exist."""


class Jobs:
    """Background work with progress. One heavy task at a time keeps the computer usable."""

    def __init__(self):
        self._items: dict[int, dict] = {}
        self._next = 1
        self._lock = threading.Lock()

    def start(self, kind: str, title: str, work) -> dict:
        with self._lock:
            if any(j["status"] == "rodando" for j in self._items.values()):
                raise Refused("Já existe um cálculo em andamento. Espere terminar ou cancele.")
            job = {"id": self._next, "kind": kind, "title": title, "status": "rodando", "done": 0, "total": 0, "seconds": 0.0, "result": None, "error": ""}
            self._items[job["id"]] = job
            self._next += 1
            for old in sorted(self._items)[:-8]:
                del self._items[old]
        threading.Thread(target=self._run, args=(job, work), daemon=True).start()
        return self.view(job["id"])

    def _run(self, job, work) -> None:
        t0 = time.perf_counter()

        def progress(done: int, total: int) -> None:
            if job["status"] == "cancelado":
                raise InterruptedError
            job.update(done=done, total=total, seconds=round(time.perf_counter() - t0, 1))
        try:
            result = work(progress)
            if job["status"] != "cancelado":
                job.update(result=result, status="pronto")
        except InterruptedError:
            pass
        except Exception as e:  # the message goes to the interface, the task never takes the server down
            job.update(status="erro", error=str(e) if isinstance(e, Unavailable) else f"{type(e).__name__}: {e}")
        job["seconds"] = round(time.perf_counter() - t0, 1)

    def view(self, jid: int) -> dict:
        job = self._items.get(jid)
        if job is None:
            raise Missing("Esse cálculo não existe mais.")
        return dict(job)

    def cancel(self, jid: int) -> dict:
        job = self._items.get(jid)
        if job is None:
            raise Missing("Esse cálculo não existe mais.")
        if job["status"] == "rodando":
            job["status"] = "cancelado"
        return dict(job)


class Service:
    def __init__(self, root: Path = ROOT, seed: int = 0, mode: str = "deep", scenario: str = "porto_da_lua", autosave: bool = True, saves: Path | None = None):
        self.root, self.saves, self.autosave = root, Path(saves) if saves else root / "saves", autosave
        self.lock = threading.RLock()
        self.jobs = Jobs()
        self.rev, self.warnings = 1, []
        self.world = build(seed, mode, scenario)
        self._saved_day = 1

    # -- reading -------------------------------------------------------------------------------
    def state(self) -> dict:
        with self.lock:
            out = views.overview(self.world)
            out["rev"], out["warnings"] = self.rev, self.warnings
            return out

    def catalogue(self) -> dict:
        """What never changes during a session: places, names of things, versions."""
        with self.lock:
            c = self.world.content
            return {"version": __version__, "content": c.hash, "places": views.places(self.world),
                    "actions": [{"id": a.id, "label": a.label, "group": a.group, "social": a.social, "major": a.major} for a in c.action_list],
                    "names": dict(V.PT), "autonomy": list(V.AUTONOMY), "modes": list(V.MODES), "crown": "coroa",
                    "options": {k: o["name"] for k, o in c.options.items()}}

    def read(self, view: str, *args, **kw) -> dict:
        """Run one of the pure views under the lock."""
        with self.lock:
            return {"rev": self.rev, "data": getattr(views, view)(self.world, *args, **kw)}

    def vit(self, vid: str, part: str = "") -> dict:
        with self.lock:
            v = self.world.vits.get(vid)
            if v is None:
                raise Missing("Pessoa desconhecida.")
            if not part:
                return {"rev": self.rev, "data": views.vit(self.world, vid)}
            if part == "menu":
                return {"rev": self.rev, "data": menu(self.world, v) if self._can_choose(v) else {"options": [], "blocked": [], "busy": views.doing(self.world, v)["text"]}}
            if part == "decisoes":
                return {"rev": self.rev, "data": views.decisions(self.world, vid)}
            by_part = {"lacos": views.relations_view, "lembrancas": views.memories_view, "segredos": views.knowledge_view, "impulsos": views.impulses_view}
            if part not in by_part:
                raise Missing("Essa página não existe.")
            return {"rev": self.rev, "data": by_part[part](self.world, v)}

    def _can_choose(self, v) -> bool:
        if v.asleep or not v.place:
            return False
        return v.act is None or self.world.acts[v.act].phase == "act"

    def house(self, hid: str) -> dict:
        if hid not in self.world.houses:
            raise Missing("Casa desconhecida.")
        return self.read("house", hid)

    # -- time ----------------------------------------------------------------------------------
    def advance(self, minutes: int = 0, until: str = "") -> dict:
        """Move the clock. Stops early when the player has a decision to make.

        ``until="novidade"`` runs to the next important piece of news, three days at most.
        """
        with self.lock:
            w = self.world
            if w.pending:
                raise Refused(f"{w.vits[w.pending['vit']].name} está esperando a sua decisão.")
            start, mark = w.time, w.chronicle[-1]["id"] if w.chronicle else 0
            if until == "novidade":
                limit = w.time + 3 * clock.DAY
                while w.time < limit and engine.advance(w, min(limit, w.time + 5)):
                    if any(e["id"] > mark and e["weight"] >= NEWSWORTHY and e["scope"] == "city" for e in w.chronicle[-6:]):
                        break
            elif until:
                raise Refused("Não sei avançar até isso.")
            else:
                if not isinstance(minutes, int) or not 1 <= minutes <= MAX_STEP:
                    raise Refused(f"Avance entre 1 minuto e {MAX_STEP // clock.DAY} dias por vez.")
                engine.advance(w, w.time + minutes)
            self.rev += 1
            self._keep()
            out = self.state()
            fresh = [e for e in w.chronicle if e["id"] > mark and e["scope"] != "private"]
            out["advanced"] = w.time - start
            out["news"] = [views.entry(w, e) for e in sorted(sorted(fresh, key=lambda e: -e["weight"])[:12], key=lambda e: e["id"])]
            return out

    def command(self, op: str, args: dict | None = None) -> dict:
        with self.lock:
            if not isinstance(op, str) or args is not None and not isinstance(args, dict):
                raise Refused("Comando malformado.")
            try:
                control.command(self.world, op, **(args or {}))
            except control.CommandError as e:
                raise Refused(str(e)) from None
            except (TypeError, AttributeError):
                raise Refused("Faltou informação nesse comando.") from None
            self.rev += 1
            return self.state()

    # -- whole worlds --------------------------------------------------------------------------
    def reset(self, seed: int | None = None, mode: str | None = None, scenario: str | None = None, overrides: dict | None = None, switches: dict | None = None) -> dict:
        """Start again. What is not given keeps the current recipe, so the same seed repeats the same story."""
        with self.lock:
            o = self.world.origin
            try:
                w = build(int(o["seed"] if seed is None else seed), mode or o["mode"], scenario or o["scenario"], o["overrides"] if overrides is None else overrides, o["switches"] if switches is None else switches)
            except (ValueError, TypeError, ContentError) as e:
                raise Refused(f"Não consegui montar esse cenário: {e}") from None
            self._adopt(w, [])
            return self.state()

    def _adopt(self, w, warnings: list[str]) -> None:
        self.world, self.warnings = w, warnings
        self._saved_day = clock.day_of(w.time)
        self.rev += 1

    # -- saves ----------------------------------------------------------------------------------
    def _keep(self) -> None:
        """Once per simulated day the session is written down, so closing the window loses little."""
        day = clock.day_of(self.world.time)
        if self.autosave and day != self._saved_day:
            self._saved_day = day
            self._write(AUTO, "Salvamento automático")

    def _write(self, file: str, name: str) -> None:
        self.saves.mkdir(parents=True, exist_ok=True)
        tmp = self.saves / f"{file}.tmp"
        tmp.write_text(snapshot.to_json(self.world, name), encoding="utf8")
        tmp.replace(self.saves / file)  # never leaves half a file behind

    def save(self, name: str = "") -> dict:
        with self.lock:
            name = " ".join(str(name).split())[:60] or f"Porto da Lua, {clock.label(self.world.time)}"
            self._write(f"{slug(name)}.json", name)
            return self.list_saves()

    def list_saves(self) -> dict:
        out = []
        for p in sorted(self.saves.glob("*.json")) if self.saves.exists() else []:
            head = peek(p)
            if head:
                out.append({"file": p.name, "name": head.get("name") or p.stem, "label": head.get("label", ""), "seed": head.get("seed"), "mode": head.get("mode"), "scenario": head.get("scenario"),
                            "engine": head.get("engine"), "bytes": p.stat().st_size, "saved": round(p.stat().st_mtime), "auto": p.name == AUTO})
        out.sort(key=lambda s: (not s["auto"], -s["saved"]))
        return {"saves": out}

    def _path(self, file: str) -> Path:
        p = self.saves / str(file)
        if not re.fullmatch(r"[a-z0-9-]{1,80}\.json", str(file)) or not p.is_file():
            raise Missing("Esse arquivo não está na pasta de partidas salvas.")
        return p

    def load(self, file: str) -> dict:
        return self.restore(self._path(file).read_text(encoding="utf8"))

    def restore(self, data) -> dict:
        """Adopt a snapshot (text or dict). The running world is only replaced after everything checks out."""
        try:
            w, warnings = snapshot.load(data)
            broken = engine.problems(w)
        except snapshot.SnapshotError as e:
            raise Refused(str(e)) from None
        except (KeyError, TypeError, ValueError, AttributeError, IndexError) as e:
            raise Refused(f"O estado está incompleto ou corrompido ({type(e).__name__}).") from None
        if broken:
            raise Refused(f"O estado foi lido, mas não é coerente: {broken[0]}.")
        with self.lock:
            self._adopt(w, warnings)
            return self.state()

    def delete_save(self, file: str) -> dict:
        self._path(file).unlink()
        return self.list_saves()

    # -- exports ----------------------------------------------------------------------------------
    def export(self, what: str) -> tuple[str, str, str]:
        """(file name, media type, text) of one export."""
        with self.lock:
            w = self.world
            stem = f"vits-{w.scenario.replace(':', '-').replace('/', '-')}-semente{w.seed}-{w.mode}-dia{clock.day_of(w.time)}"
            if what == "estado.json":
                return f"{stem}-estado.json", "application/json", snapshot.to_json(w, "Exportação")
            if what == "sessao.json":
                data = {"format": "vits.session", "engine": __version__, "content": w.content.hash, "origin": w.origin, "commands": w.commands, "until": w.time, "digest": snapshot.digest(w)}
                return f"{stem}-sessao.json", "application/json", json.dumps(data, ensure_ascii=False, indent=1)
            if what not in TABLES:
                raise Missing("Essa exportação não existe.")
            head, rows = TABLES[what](w)
            return f"{stem}-{what}", "text/csv", table(head, rows)

    # -- laboratory ----------------------------------------------------------------------------------
    def compare(self, days: float = 7, start: str = "abertura", seeds: int = 1, vit: str = "") -> dict:
        """Same seed, both modes. From the opening, or from this very minute."""
        from ..experiments.compare import compare
        if not 0 < float(days) <= 30 or not 1 <= int(seeds) <= 30 or start not in ("abertura", "agora"):
            raise Refused("Compare de 1 a 30 dias, com 1 a 30 sementes.")
        with self.lock:
            w = self.world
            if vit and vit not in w.vits:
                raise Missing("Pessoa desconhecida.")
            recipe = {k: w.origin[k] for k in ("scenario", "overrides", "switches")}
            state = snapshot.dump(w) if start == "agora" else None
            seed = w.seed
        title = f"Lite e Deep por {days:g} dias, " + ("a partir de agora" if state else f"{seeds} semente{'s' if seeds > 1 else ''}")
        return self.jobs.start("comparacao", title, lambda progress: compare(seed, float(days), int(seeds), recipe, state, vit, progress))

    def lives(self) -> dict:
        """What can be asked about two lives, for a form."""
        from ..experiments import whatif
        return whatif.options()

    def whatif(self, question: dict) -> dict:
        """Two cities from the same seed, one difference between them. The open game is not touched."""
        from ..experiments import whatif
        from ..experiments.runner import Pool
        try:
            q = whatif.check({k: v for k, v in question.items() if k in ("line", "pair", "seed", "days", "mode", "a", "b")})
        except whatif.Unclear as x:
            raise Refused(str(x)) from None
        except (TypeError, AttributeError, KeyError, ValueError):
            raise Refused("Não entendi a pergunta.") from None

        def work(progress):
            with Pool(need=1) as pool:
                return pool.map(whatif.ask, [q], progress)[0]
        return self.jobs.start("vidas", f"Duas vidas por {q['days']:g} dias, semente {q['seed']}", work)

    def experiments(self) -> dict:
        from ..experiments import catalogue
        return catalogue.listing(self.root)

    def experiment(self, eid: str, seeds: int = 0) -> dict:
        from ..experiments import catalogue
        spec = catalogue.BY_ID.get(eid)
        if spec is None:
            raise Missing("Esse experimento não existe.")
        n = max(2, min(int(seeds or spec.quick), spec.live_limit))
        return self.jobs.start("experimento", f"{spec.id}: {spec.title}", lambda progress: catalogue.run(spec, n, progress=progress))


# -- helpers -----------------------------------------------------------------------------------------
def slug(name: str) -> str:
    text = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")[:70] or "partida"


def peek(path: Path) -> dict | None:
    """Header of a saved file without reading the whole state."""
    with path.open(encoding="utf8", errors="replace") as f:
        head = f.read(4096)
    cut = head.find(',"state":')
    if cut < 0:
        return None
    try:
        data = json.loads(head[:cut] + "}")
    except ValueError:
        return None
    return data if data.get("format") == snapshot.FORMAT else None


def table(head: list[str], rows) -> str:
    """CSV that opens correctly in a Brazilian spreadsheet: ';' between columns, ',' in decimals, UTF-8 mark."""
    out = io.StringIO()
    writer = csv.writer(out, delimiter=";", lineterminator="\r\n")
    writer.writerow(head)
    for r in rows:
        writer.writerow([str(x).replace(".", ",") if isinstance(x, float) else guard(x) for x in r])
    return "\ufeff" + out.getvalue()


def guard(x):
    """A cell never starts a spreadsheet formula, whatever text a story or a file name contains."""
    return "'" + x if isinstance(x, str) and x[:1] in ("=", "+", "-", "@") else x


def _stamp(t: int) -> list:
    return [t, clock.day_of(t), clock.hhmm(t)]


def _people(w):
    from ..biology.body import read
    head = ["id", "nome", "casa", "idade", "papel", "carteira", *(f"necessidade: {V.pt(k)}" for k in V.NEEDS), *(f"traço: {V.pt(k)}" for k in V.TRAITS), *(f"motivação: {V.pt(k)}" for k in V.DRIVES), *(f"corpo: {V.pt(k)}" for k in V.BODY)]
    return head, [[v.id, v.name, v.house, v.age, v.card.get("role", ""), w.ledger.balance(v.id) / 100, *(round(x, 2) for x in read(v, w.time, w.p)), *(round(x, 4) for x in (*v.traits, *v.drives, *v.body))] for v in w.vits.values()]


def _bonds(w):
    return ["de", "para", *(V.pt(k) for k in V.RELATION)], [[v.id, o, *(round(x, 4) for x in r)] for v in w.vits.values() for o, r in sorted(v.rel.items())]


def _news(w):
    return ["minuto", "dia", "hora", "tipo", "alcance", "peso", "lugar", "pessoas", "texto"], [[*_stamp(e["t"]), e["kind"], e["scope"], e["weight"], e["place"], " ".join(e["vits"]), e["text"]] for e in w.chronicle]


def _choices(w):
    head = ["minuto", "dia", "hora", "pessoa", "ação", "alvo", "por", "utilidade", "probabilidade", "opções", "razões"]
    return head, [[*_stamp(e["t"]), v.id, e["act"], e["target"], e["by"], e["score"], e["p"], e["n"], " | ".join(f"{d['label']} {d['v']:+.2f}" for d in e["why"])] for v in w.vits.values() for e in v.log if e["kind"] == "decisao"]


def _ledger(w):
    return ["minuto", "dia", "hora", "de", "para", "coroas", "categoria", "motivo"], [[*_stamp(t), a, b, x / 100, k, memo] for t, a, b, x, k, memo in w.ledger.journal]


def _days(w):
    head = ["dia", *(V.pt(k) for k in V.NEEDS), *(w.content.houses[h]["name"] for h in w.houses), "dívidas", "rachadura (mm)", "obra", "Vitcoin"]
    return head, [[d["day"], *d["needs"], *(d["wealth"][h] for h in w.houses), d["debt"], d["crack"], d["repair"], d["vitcoin"] / 100] for d in w.stats.get("days", [])]


TABLES = {"pessoas.csv": _people, "lacos.csv": _bonds, "cronica.csv": _news, "decisoes.csv": _choices, "livro-caixa.csv": _ledger, "dias.csv": _days}
