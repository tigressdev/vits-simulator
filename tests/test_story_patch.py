"""A proposal from another session is read and compared. It never enters the story by itself."""
import pytest

from vits.content import DATA, ContentError
from vits.story import overlay, patch

EXAMPLE = DATA / "story_v03" / "proposals" / "exemplo.toml"
HEAD = '[proposal]\nid = "x"\nsource = "s"\nevidence = "e"\n[branch]\nquestion = "q"\nchanges = "c"\n'


def write(tmp_path, text):
    p = tmp_path / "p.toml"
    p.write_text(text, encoding="utf8")
    return p


def test_the_example_reports_exactly_what_it_changes_and_leaves_no_trace():
    before = overlay.compose().hash
    data = patch.read(EXAMPLE)
    got = {k: (a, b) for k, a, b in patch.compare(data)}
    assert got == {"ritmo.vit.iris.stay_days": (6.5, 5.0), "ritmo.vit.iris.to.busca.rate": (0.14, 0.16), "estado.busca.drives.romance": (0.24, 0.20)}
    assert overlay.compose().hash == before and "exemplo-ritmo" not in overlay.catalogue() and not patch.asks_author(data)


def test_canon_changes_are_pointed_out(tmp_path):
    data = patch.read(write(tmp_path, HEAD + 'orientation = [ { who = "vit.iris", to = ["m"] } ]\nperson = [ { who = "vit.iris", wallet = 1.0 } ]\n'))
    assert patch.asks_author(data) == ["orientation", "person.wallet"] and "Precisa de decisão de Helen" in patch.report(data)


@pytest.mark.parametrize("text", ["", HEAD + "segredo = 1\n", HEAD.replace('id = "x"', 'id = "IR-H"'), HEAD.replace('evidence = "e"\n', ""), HEAD.replace('id = "x"', 'id = "a+b"')])
def test_incomplete_or_unknown_proposals_are_refused(tmp_path, text):
    with pytest.raises(ContentError):
        patch.read(write(tmp_path, text))


def test_the_checks_of_the_story_still_apply(tmp_path):
    data = patch.read(write(tmp_path, HEAD + 'phase = [ { id = "busca", warm = { base = 0.5 } } ]\n'))
    with pytest.raises(ContentError):
        patch.compare(data)
    assert overlay.compose().story.phases["busca"]["warm"].get("base") is None
