# Registro de branches

Atualize ao abrir, pausar ou encerrar uma frente. Situação em 30 de dezembro de 2026.

| Branch | Papel | Estado |
|---|---|---|
| `main` | Linha de base estável, igual a `v0.2.0` | Congelada |
| `develop` | Integração | Aberta para novas frentes |
| `feature/v03-romance-story-lab` | Romance, relações, memória e histórias | Ativa |
| `experiment/v031-human-relationships` | Revisão V0.3.1: atração, dinheiro, prestígio e memória. Contém a branch acima | Em revisão, sem integrar |

## Reservado por `feature/v03-romance-story-lab`

Assuntos: comportamento romântico, novas dimensões de relação, camadas e ramos de história, passado das relações, experimentos EXP-R01 a EXP-R15, cenas românticas e seus relatórios.

Pastas e arquivos exclusivos:

- `vits/story/`, `data/story_v03/`, `reports/v03/`, `docs/v03/`, `stories/v03/`
- `vits/experiments/romance.py`
- `VITS_CRONICAS_*.html`, `VITS_ROMANCE_*.html`, `VITS_STORY_*.html`

Arquivos compartilhados que esta branch já alterou. Mexer neles em outra frente tende a gerar conflito:

- `vits/content.py`
- `vits/simulation/`: `control.py`, `engine.py`, `scenario.py`, `world.py`
- `vits/behavior/`: `activities.py`, `options.py`, `utility.py`
- `vits/society/`: `encounters.py`, `institutions.py`, `relations.py`
- `vits/narrative/director.py`, `vits/compute/profiles.py`
- `data/families/families.toml`
- `tests/golden.py`, `tests/data/engine_digests.json`, `tests/test_narrative.py`

Ainda serão alterados por ela: `vits/__main__.py`, `vits/api/` e o laboratório em `frontend/src/pages/`.

## Modelo para uma frente nova

Informe branch, objetivo, pastas reservadas, arquivos compartilhados que pretende tocar e estado.
