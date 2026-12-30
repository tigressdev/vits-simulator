# Reprodução da linha de base

Tudo nesta página foi rodado no commit `8361f46` da `main`, antes de qualquer mudança da V0.4, ou no código da V0.4 com todas as chaves desligadas.

## Testes e assinaturas

| Verificação | Resultado |
|---|---|
| Suíte completa na `main` | 573 testes passaram, em 240 s, com 4 processos |
| 8 vidas da V0.3 e da V0.3.1 (sementes 0 a 4, de 9 a 30 dias) | assinaturas gravadas em `tests/data/story_digests.json`; o código da V0.4 desligado dá as mesmas 8 |
| 10 vidas da V0.2 | iguais antes e depois, nesta máquina |

As assinaturas da V0.2 que estão no repositório foram gravadas em outra versão do Python e não se comparam aqui. Por isso regravei as 10 em arquivo temporário, a partir do código intocado, e comparei com elas.

## Números do kit contra os meus

12 vidas de 60 dias, sementes 0 a 11.

| Medida | Kit | V0.3 aqui | V0.3.1 aqui |
|---|---|---|---|
| Vidas em que Íris e Ada se beijam | 100 de 100 | 12 de 12 | 12 de 12 |
| Atração de Íris por Raul | 0,22 na V0.3; 0,18 na V0.3.1 | 0,22 | 0,18 |
| Atração de Raul por Íris | 0,85 | 0,87 | 0,83 |
| Atração de Noa por Tomás | 0,54 | 0,56 | 0,26 |
| Separações de Raul e Yara | 0 de 100 | 0 de 12 | 0 de 12 |
| Interesses percebidos por vida | cerca de 57 em 90 dias | não existe | 40 em 60 dias |
| Obrigações por vida | cerca de 43 em 90 dias | não existe | 37 em 60 dias |
| Vidas em que Nina e Luca se beijam | 40% | 42% (5 de 12) | 33% (4 de 12) |

Com 12 vidas, uma proporção de 40% tem intervalo de 95% perto de 17% a 69%. A tabela confirma a ordem de grandeza, não o número exato.

## Observado de novo nesta base

- **Os pares novos são quase sempre os mesmos dois.** Nas 12 vidas da V0.3 só surgiram Eva e Nilo (10 vezes) e Cauê e Nina (8). Na V0.3.1, os mesmos dois.
- **Na V0.3.1, há insistência depois de três recusas:** 3,2 avanços por vida, com muita variação de uma vida para outra.
- `pull_shock` é usado, cerca de 10 vezes por vida. `pull_reversal` quase não é: 0,08 virada por vida.

## Como repetir

```
python -m pytest -n 4
python -m vits.experiments.v04 --jobs 4 --seeds 12 --days 60 V03 V031
```
