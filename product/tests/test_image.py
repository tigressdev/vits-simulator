"""The container holds everything the game reads, and nothing it should not hold."""
import re
import shutil
import subprocess
import sys

from product.api.server import ROOT

TOP = ROOT.parent


def test_a_bare_python_can_play_with_only_the_files_of_the_image(tmp_path):
    wanted = [m.split()[0] for m in re.findall(r"^COPY (.+)$", (TOP / "Dockerfile").read_text(encoding="utf8"), re.M)]
    allowed = {x[1:] for x in (TOP / ".dockerignore").read_text(encoding="utf8").split() if x.startswith("!")}
    assert set(wanted) == allowed
    for name in wanted:
        source, target = TOP / name, tmp_path / "app" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir():
            shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__", "tests"))
        else:
            shutil.copy(source, target)
    code = ("import sys; sys.path.insert(0, '.')\nfrom product.api.server import create\nfrom product.api import game as G\n"
            "create()\nw, m = G.begin('vit.eva', 'autonomous', 42, 'court', True, 'balanced')\nG.command(w, m, {'type': 'advance', 'minutes': 60})\nprint('played', w.time)")
    done = subprocess.run([sys.executable, "-I", "-S", "-X", "utf8", "-c", code], cwd=tmp_path / "app", env={"SAVE_DIR": str(tmp_path / "saves"), "GAME_KEY": "a-key-for-the-image", "SYSTEMROOT": "C:\\Windows"}, capture_output=True, text=True)
    assert done.returncode == 0 and "played 420" in done.stdout, done.stderr[-800:]


def test_no_secret_in_the_deployment_files():
    for name in ("Dockerfile", "railway.toml", ".railway/railway.ts", "render.yaml", ".env.example", "deployment/start.sh"):
        text = (TOP / name).read_text(encoding="utf8")
        assert not re.search(r"GAME_KEY\s*[=:]\s*[\"']?[A-Za-z0-9_-]{6,}", text.replace("preserve()", "")), name
