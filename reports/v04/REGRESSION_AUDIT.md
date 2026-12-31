# Regressão da branch de auditoria

31 de dezembro de 2026. Branch `audit/v04-eva-storyline-reachability`, sobre `c739bf2`. Python 3.12.12, Windows. Os testes rodaram com os arquivos deste commit, antes de ele ser criado. Depois deles só mudaram documentos.

## Testes

**713 testes: 713 aprovados, 0 falhas, 0 pulados.** Quatro arquivos por vez, cerca de quatro minutos.

Em uma cópia sem `.cache/`, um teste de `tests/test_v04_reach.py` é pulado, porque precisa das vidas da confirmação.

| Arquivo | Testes | Falhas | Pulados | Segundos |
|---|---:|---:|---:|---:|
| `tests/test_api.py` | 39 | 0 | 0 | 24 |
| `tests/test_behavior.py` | 24 | 0 | 0 | 28 |
| `tests/test_body_economy.py` | 24 | 0 | 0 | 15 |
| `tests/test_compute.py` | 15 | 0 | 0 | 3 |
| `tests/test_content.py` | 16 | 0 | 0 | 0 |
| `tests/test_engine.py` | 13 | 0 | 0 | 68 |
| `tests/test_experiments.py` | 32 | 0 | 0 | 47 |
| `tests/test_iris.py` | 33 | 0 | 0 | 180 |
| `tests/test_kernel_distributions.py` | 21 | 0 | 0 | 4 |
| `tests/test_kernel_hazard.py` | 8 | 0 | 0 | 4 |
| `tests/test_kernel_rng.py` | 8 | 0 | 0 | 4 |
| `tests/test_mind_society.py` | 38 | 0 | 0 | 64 |
| `tests/test_modes_snapshot.py` | 16 | 0 | 0 | 23 |
| `tests/test_narrative.py` | 91 | 0 | 0 | 45 |
| `tests/test_regression_v01.py` | 5 | 0 | 0 | 3 |
| `tests/test_story_agreements.py` | 10 | 0 | 0 | 19 |
| `tests/test_story_patch.py` | 8 | 0 | 0 | 1 |
| `tests/test_story_rules.py` | 38 | 0 | 0 | 64 |
| `tests/test_story_scenes.py` | 103 | 0 | 0 | 58 |
| `tests/test_story_whatif.py` | 23 | 0 | 0 | 10 |
| `tests/test_v031.py` | 29 | 0 | 0 | 29 |
| `tests/test_v04.py` | 39 | 0 | 0 | 131 |
| `tests/test_v04_eva.py` | 29 | 0 | 0 | 17 |
| `tests/test_v04_pending.py` | 1 | 0 | 0 | 0 |
| `tests/test_v04_reach.py` | 50 | 0 | 0 | 28 |

Reproduzir: `python -m pytest`.

## Os sete patches

Nenhum está no motor. Uma semente (208), vidas de 60 dias, 28 vidas, 0 problemas de integridade.

| Patch | Já está no motor? | Ainda aplica? | Ligado, igual ao laboratório? | Desligado, igual ao motor? | Igual depois de salvar e reabrir? |
|---|---|---|---|---|---|
| `1-laco.patch` | não | sim | sim | sim | sim |
| `2-limiar.patch` | não | sim | sim | sim | sim |
| `3-porta.patch` | não | sim | sim | sim | sim |
| `4-admira.patch` | não | sim | sim | sim | sim |
| `5-pergunta.patch` | não | sim | sim | não se aplica | sim |
| `6-procura.patch` | não | sim | sim | sim | sim |
| `7-juntos.patch` | não | sim | sim | não se aplica | sim |

A pergunta pessoal (5) não tem chave, e o pacote (7) a inclui. Por isso não existe versão desligada desses dois.

Reproduzir: `python -m vits.experiments.reach_checks --days 60 --seeds 208 --jobs 4`. Dados: `REACH_CHECKS.json`.

O motor (`vits/` fora de `vits/experiments/`, e `data/`) é idêntico ao do commit `d786de2`, da V0.4. A V0.4 altera o motor da `main` atrás de chaves desligadas. A auditoria não altera nada.
