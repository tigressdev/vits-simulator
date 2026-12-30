# 10. Protocolo de validação

## O que dá para afirmar

Os experimentos dizem como **este modelo** se comporta. Não dizem como pessoas se comportam. Não há validação psicológica nem clínica.

## Camadas de conferência

| Camada | O que verifica | Onde |
|---|---|---|
| Conteúdo | datas, idades, parentesco, fontes, campos obrigatórios, frases sem invenção | ao montar cada cenário |
| Regras | consentimento, limites, sigilo, dinheiro, orientação | `tests/test_story_rules.py`, `tests/test_iris.py`, `tests/test_story_scenes.py` |
| Repetição | mesma semente, mesma vida; salvar no meio não muda o futuro | `tests/test_modes_snapshot.py`, `tests/golden.py` |
| 0.2 intacta | dez assinaturas do motor sem a camada de histórias | `tests/golden.py` |
| Integridade | estado e livro-caixa ao fim de cada vida | `engine.problems`, em todas as rodadas |

## Desenho dos experimentos

1. A pergunta e a medida vêm antes da rodada.
2. As condições dividem as mesmas sementes.
3. Muda uma coisa por vez, com alguns cruzamentos pequenos.
4. Piloto, depois 30 vidas pareadas ou mais, e 100 na condição de referência.
5. Cada vida fica gravada. Parar e continuar não repete nem perde.
6. No máximo quatro processos.

As quinze perguntas (R01 a R15) e as respostas estão em `VITS_ROMANCE_SIMULATION_REPORT_V03.html`.

## Regras de leitura

- Mostrar sempre número de vidas e intervalo.
- Um intervalo que inclui zero é "compatível com nenhuma diferença", não "igual".
- São muitas comparações sem correção. Vale o padrão, não o caso isolado.
- Trocar uma parte da pessoa não é trocar a pessoa. Os experimentos dizem qual parte mudou.
- A frequência de um final não o torna o certo. A escolha é da autora.

## Escolha das trajetórias contadas

Para cada história, uma regra escrita antes da leitura escolhe três vidas: a mais típica, uma incomum e coerente, e a de maior transformação. O código está em `vits/experiments/pick.py`, com a nota de cada candidata.

## Quando um defeito invalida resultados

Os resultados voltam à fila. Foi o que houve em 29/12/2026: um limite prendia a pessoa errada nas cenas, e todas as rodadas de romance foram refeitas.
