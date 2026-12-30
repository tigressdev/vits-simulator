# Registro de implementação da V0.3.1

Branch local `experiment/v031-human-relationships`, criada a partir de `39c7b1a`. Não foi enviada nem integrada.

## O que foi acrescentado

| Arquivo | O que faz | Chave |
|---|---|---|
| `vits/story/plastic.py` | Atração em três camadas | `plastic_attraction` |
| `vits/psychology/drives.py` | Divisor da ficha aprovada | `drive_independence` |
| `vits/story/roles.py` | Papel de cada pessoa na lembrança | `memory_roles` |
| `vits/story/standing.py` | Prestígio, segurança, ambição, obrigação, agência | `status_layer` |
| `vits/story/acts.py` | Classes de ação, só leitura | nenhuma |
| `data/story_v03/scenarios/v031.toml` | Condições experimentais, inclusive as de Eva | por nome |
| `data/story_v03/narrative_templates/scenes_v031.toml` | Cinco formas de financiar os estudos | por cenário |

Todas as chaves começam em 0. Com elas em 0, dez assinaturas da V0.2 e quatro vidas de noventa dias da V0.3 saem idênticas.

## Ordem do trabalho

1. Auditoria no código e reprodução dos cinco problemas.
2. Implementação de cada peça em separado, com teste.
3. Laboratório com roteiro imposto. Dele saíram três correções.
4. Primeira rodada da cidade. Mostrou mágoa antiga contando como novidade.
5. Revisão do próprio teste. Mostrou que presente e dinheiro ensinavam atração. A rodada foi interrompida, a peça corrigida e tudo recomeçou.
6. Vinte versões, dez sementes pareadas, sessenta dias. Nenhum problema de integridade.
7. Sensibilidade, suíte completa e confirmação com trinta sementes e noventa dias. Ver `REGRESSION_RESULTS.txt`, `SENSITIVITY_ANALYSIS.json` e `CONFIRMATION.json`.

## Um teste que afrouxei

O teste de persistência pedia, para um único par, que um quarto do ganho de um mês sobrevivesse a sessenta dias sem contato. Passou a comparar a mediana de vários pares, porque quanto fica depende da química do par. O tempo de esquecimento também subiu de 180 para 300 dias.
