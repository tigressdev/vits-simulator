# Localisation

The engine thinks and remembers in Portuguese and stays that way: changing its texts would change its content hash and its history. The edition builds English from **facts**, not by translating sentences.

| Layer | Where |
|---|---|
| Names of people, houses and places | `words.py`, `en/cast.txt`; mapping in [CAST-MAP.md](../../product/localisation/CAST-MAP.md) |
| Actions, needs, drives, feelings, ties | `words.py`, `en/say.toml` |
| Biographies and voices | `en/cards.txt`, `en/cast.txt` |
| Epithets, open questions, mottos, crests | `en/dossiers.toml`, `en/houses.toml` (from the Family Story Bible) |
| 48 situations and their choices | `en/scenes.txt`, `en/scene_choices.json` |
| Events and the Gazette | `events.py`: section, headline and text from the event's own data |
| Memories and wants | `en/remember.toml`, `en/shared_memories.txt`, `en/templates.toml`, recognised by fingerprint |

If a memory has no authored English, the reader gets a neutral sentence built from its facts, never the original text. In two test weeks this happened for 3 of 2,326 memories.

## Rules

- Internal identifiers never change (`vit.raul` is Rodolfo). They travel in the contract as keys and never appear on the screen.
- Spelling is British. The Bible mixed both; the edition uses one.
- French and Italian names keep their accents.
- `product/tests/test_localisation.py` reads every page for all 30 people, every event and memory of a full week, every error message and the sources of the page. `test_browser.py` reads what is really on the screen. Both look for Portuguese words, internal identifiers and the original names.

## Adding a language

Copy `en/`, translate, and make `english()` choose the folder. Sentence building in `events.py` and `words.py` is English grammar and needs its own version. The page's fixed labels are in `product/frontend/js/` and would have to move to a table.
