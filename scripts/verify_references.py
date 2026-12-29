"""Verify the research matrix against public registries.

* literature with DOI  -> Crossref REST API (title similarity and year)
* literature with URL  -> HTTP status
* software             -> PyPI JSON API (version, licence, minimum Python, release date)

Nothing about the user or the project is sent: requests carry a generic client name.
Writes reports/reference_verification.json. Re-run any time; offline runs are reported
as "não verificado" instead of being assumed correct.
"""
from __future__ import annotations

import json
import re
import sys
import time
import tomllib
import unicodedata
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "reference-checker/1.0"}


def fetch(url, timeout=25):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.status, r.read()


def norm(text):
    text = unicodedata.normalize("NFKD", re.sub(r"<[^>]+>", "", text)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def fetch_politely(url, attempts=4):
    """Crossref rate-limits anonymous clients: back off instead of insisting."""
    for i in range(attempts):
        try:
            return fetch(url)
        except urllib.error.HTTPError as e:
            if e.code != 429 or i == attempts - 1:
                raise
            time.sleep(min(20, int(e.headers.get("Retry-After") or 0) or 2 * (i + 1)))


def check_doi(ref):
    try:
        _, body = fetch_politely(f"https://api.crossref.org/works/{ref['doi']}")
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return dict(id=ref["id"], status="não verificado", detail=str(e))
    m = json.loads(body)["message"]
    found = " ".join((m.get("title") or [""]) + (m.get("subtitle") or []))
    a, b = norm(ref["titulo"]), norm(found)
    score = max(SequenceMatcher(None, a, b).ratio(), 1.0 if a and (a in b or (len(b) > 12 and b in a)) else 0.0)
    years = {p["date-parts"][0][0] for k in ("published-print", "published-online", "issued", "published")
             if (p := m.get(k)) and p.get("date-parts") and p["date-parts"][0]}
    year_ok = ref["ano"] in years
    return dict(id=ref["id"], status="confirmado" if score > .82 and year_ok else "divergente",
                similarity=round(score, 3), registered_title=found[:240], registered_years=sorted(y for y in years if y),
                venue=(m.get("container-title") or [""])[0], doi=ref["doi"])


def check_url(ref):
    try:
        status, body = fetch(ref["url"])
        return dict(id=ref["id"], status="acessível", http=status, bytes=len(body), url=ref["url"])
    except urllib.error.HTTPError as e:
        return dict(id=ref["id"], status="não verificado", http=e.code, url=ref["url"])
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return dict(id=ref["id"], status="não verificado", detail=str(e), url=ref["url"])


def check_pypi(pkg):
    try:
        _, body = fetch(f"https://pypi.org/pypi/{pkg['pypi']}/json")
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return dict(id=pkg["id"], status="não verificado", detail=str(e))
    d = json.loads(body)
    info = d["info"]
    lic = info.get("license_expression") or ""
    if not lic:
        cl = [c.split(" :: ")[-1] for c in info.get("classifiers", []) if c.startswith("License ::")]
        lic = "; ".join(cl) or (info.get("license") or "").strip().splitlines()[0][:80] if (cl or info.get("license")) else "não declarada"
    files = d.get("urls") or []
    return dict(id=pkg["id"], status="confirmado", version=info["version"], license=lic,
                requires_python=info.get("requires_python") or "", released=(files[0]["upload_time"][:10] if files else ""),
                url=f"https://pypi.org/project/{pkg['pypi']}/")


def main():
    lit = tomllib.loads((ROOT / "data/research/literature.toml").read_text(encoding="utf8"))["ref"]
    soft = tomllib.loads((ROOT / "data/research/software.toml").read_text(encoding="utf8"))["pkg"]
    report = ROOT / "reports/reference_verification.json"
    known = {}
    if report.exists() and "--all" not in sys.argv:  # keep what was already confirmed, retry the rest
        known = {r["id"]: r for r in json.loads(report.read_text(encoding="utf8"))["literature"]
                 if r["status"] in ("confirmado", "acessível")}
    with ThreadPoolExecutor(2) as pool:
        lit_res = list(pool.map(lambda r: known.get(r["id"]) or (check_doi(r) if "doi" in r else check_url(r)), lit))
    with ThreadPoolExecutor(6) as pool:
        soft_res = list(pool.map(check_pypi, soft))
    out = dict(checked_on=date.today().isoformat(), literature=lit_res, software=soft_res)
    (ROOT / "reports").mkdir(exist_ok=True)
    report.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    for r in lit_res:
        if r["status"] != "confirmado":
            print(r)
    print("literatura:", {s: sum(r["status"] == s for r in lit_res) for s in {r["status"] for r in lit_res}}, "de", len(lit_res))
    for r in soft_res:
        print(f"{r['id']:12s} {r.get('version', '?'):12s} {r.get('requires_python', ''):10s} {r.get('released', ''):11s} {r.get('license', '')[:60]} [{r['status']}]")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf8")
    main()
