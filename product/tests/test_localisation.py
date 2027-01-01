"""Nothing internal and nothing in Portuguese may reach the screen."""
import json

import pytest

from product.api import author as A, game as G, people as P, views as X
from product.localisation import english, words as W

from .conftest import INTERNAL, PORTUGUESE, texts
from .test_game import snapshot_of


def clean(answer, where):
    bad = [t for t in texts(answer) if PORTUGUESE.search(t) or INTERNAL.search(t)]
    assert not bad, (where, bad[:5])
    return answer


def test_thirty_people_and_five_houses_have_approved_names(week):
    w, _ = week
    assert len(W.PEOPLE) == len(w.vits) == 30 and len(W.HOUSES) == len([h for h in w.houses if h in W.HOUSES]) == 5
    assert len(set(W.PEOPLE.values())) == 30
    catalogue = clean(X.catalogue(w.content), "catalogue")
    assert len(catalogue["people"]) == 30 and len(catalogue["houses"]) == 5
    for p in catalogue["people"]:
        for field in ("name", "fullName", "role", "epithet", "voice", "dossier", "question", "bio"):
            assert p[field].strip(), (p["id"], field)


def test_no_original_name_survives(week):
    w, meta = week
    en = english(w.content)
    kept = set(W.PEOPLE.values())
    original = {v.name.split()[0] for v in w.vits.values()} - kept
    pages = [X.catalogue(w.content), X.gazette(w, en), X.republic(w, en), X.memories(w, en), X.houses(w, en), X.relationships(w, en, meta["opening"])] + [X.house(w, en, h) for h in W.HOUSES] + [A.sheet(w, en, k) for k in list(w.vits)[:6]]
    for page in pages:
        for t in texts(page):
            found = original & set(t.replace("’", " ").replace(",", " ").replace(".", " ").split())
            assert not found, (found, t)


def test_every_player_page_is_english(week):
    w, meta = week
    en = english(w.content)
    for name, page in {"life": G.view(w, meta), "gazette": X.gazette(w, en), "republic": X.republic(w, en), "memories": X.memories(w, en), "ties": X.relationships(w, en, meta["opening"]), "card": G.card(w, meta), "summary": X.summary(w, en, meta["opening"], meta["choices"], 1), "choices": meta["choices"]}.items():
        clean(page, name)
    for k in w.vits:
        clean(X.profile(w, en, k, meta["opening"]), k)
    for h in W.HOUSES:
        clean(X.house(w, en, h), h)


def test_all_memories_wants_and_events_of_everybody(week):
    w, _ = week
    en = english(w.content)
    for v in w.vits.values():
        for m in v.memories:
            clean([en.memory(m)], v.id)
    for e in w.chronicle:
        clean(X.event(w, en, e), e["kind"])


def test_author_pages_are_english(week):
    w, meta = week
    en = english(w.content)
    clean(A.overview(w, en, meta), "overview")
    for k in w.vits:
        clean(A.sheet(w, en, k), k)
    clean(A.pair(w, en, "vit.eva", "vit.beatriz"), "pair")
    clean(A.archive(), "archive")


def test_reasons_behind_decisions_have_words(week):
    from vits.behavior import deciding
    w, _ = week
    en = english(w.content)
    labels = [r["label"] for v in w.vits.values() for o in deciding.menu(w, v)["options"] for r in o["why"] if r["label"]]
    lost = {x for x in labels if en.label(x) == "Another consideration"}
    assert labels and not lost
    clean([en.label(x) for x in labels], "reasons")


def test_every_scene_and_choice_is_translated(week):
    from product.localisation import choices, scenes
    w, _ = week
    table = choices()
    assert len(table) == 48 and set(w.content.story.scenes) <= set(table) and set(scenes()) <= set(table)
    clean(table, "choices")
    clean([t.replace("{ausente}", "Somebody") for t in texts(scenes())], "scenes")        # the one blank, filled when it is shown


@pytest.mark.parametrize("command,words", [({"type": "advance", "minutes": 7}, "steps"), ({"type": "fly"}, "command"), ({"type": "act", "act": "dormir_na_lua"}, "possible"), ({"type": "onward"}, "week"), ({"type": "switch", "person": "vit.ninguem"}, "Nobody"), ({"type": "answer", "option": "x"}, "decision"), ({"type": "act", "act": 3}, "complete")])
def test_error_messages_are_english_sentences(command, words):
    w, meta = snapshot_of("vit.eva")
    with pytest.raises(G.Refused) as e:
        G.command(w, meta, command)
    assert words in str(e.value) and not PORTUGUESE.search(str(e.value)) and not INTERNAL.search(str(e.value))


def test_frontend_sources_are_english():
    from product.api.server import ROOT
    for p in [*(ROOT / "frontend").rglob("*.js"), ROOT / "frontend/index.html", ROOT / "frontend/app.webmanifest"]:
        text = p.read_text(encoding="utf8")
        found = [m for m in PORTUGUESE.finditer(text)]
        assert not found, (p.name, found[:3])


def test_portraits_exist_for_every_person_and_face():
    from product.api.server import ROOT
    for k in W.PEOPLE:
        for mood in ("calm", "glad", "troubled", "asleep"):
            assert (ROOT / f"assets/portraits/{k}.{mood}.svg").is_file()
    assert json.dumps(P.stamp(0))
