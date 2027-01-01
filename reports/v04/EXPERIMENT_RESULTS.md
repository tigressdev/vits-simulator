# Resultados dos experimentos da V0.4

Números **observados** em vidas simuladas. O motor é o do commit `68a24f0` (ver `ENGINE_STATE.json`). Entre parênteses, o intervalo de 95% por reamostragem de vidas inteiras, com as mesmas sementes em cada versão. Nenhum número foi meta.

- **Confirmação:** 40 vidas novas de 60 dias por versão, sementes 100 a 139, rodadas depois de fechar a calibração. É daqui que saem as conclusões.
- **Matriz:** 29 condições, 12 vidas de 60 dias cada, sementes 0 a 11. Serve para ver o que cada peça faz. Com 12 vidas e cerca de 200 comparações, alguns intervalos fora do zero aparecem por acaso.

Nenhuma das vidas teve problema de integridade, segredo vazado ou contato barrado por idade ou parentesco.

## O que mudou, com confiança

- **As pessoas convivem com mais gente.** São cerca de 51 pares a mais conversando por vida, e os dez pares mais frequentes ocupam menos espaço.
- **Procurar alguém tem fim.** Na V0.3 e na V0.3.1 ninguém desistia. Na V0.4 há perto de 2,8 desistências por vida, e em 0,75 caso por vida quem era procurado voltou por vontade própria. A volta não é garantida.
- **Prestígio deixou de dominar.** Os interesses percebidos caíram de 41 para 7 por vida e as dívidas de favor de 35 para 16.
- **Mais atrações novas aparecem.** São 4,9 direções por vida que passam de 0,30, contra 1,7. A maior parte vem de retirar o teto de idade entre adultos.

## O que não mudou, ou não dá para afirmar

- **Casais novos por vida:** a diferença é 0,12 (-0,17 a 0,42). O intervalo passa pelo zero.
- **Íris e Ada** se beijam em 37 de 40 vidas. O kit pede que o par não seja certo. Deixou de ser 100%, mas segue muito provável.
- **Íris e Raul** não se beijam em nenhuma das 40 vidas, nem nas 12 com o jantar proposto. Raul se sente atraído, e Íris fica perto de 0,20. **O critério 8 do kit não está cumprido neste ponto.** Não aumentei a chance para cumprir.
- **Casamentos em crise:** zero em todas as versões.
- **Entendimento tácito:** a peça existe e tem teste, mas nunca ocorreu em 60 dias. Ligada ou desligada, as vidas são iguais nas medidas.
- **Orientação em descoberta:** só Beatriz passou por isso, em 6 de 40 vidas. As outras medidas não mudam de forma clara.
- **Cauê por Rosa:** sem o teto de idade, a atração dele por ela chega em média a 0,52. A orientação de Rosa está em aberto, então ela não corresponde e nada acontece. Vale a sua revisão.

## Depois da correção de salvar e reabrir

A correção descrita em [INTEGRATION_DIFF_AND_RISKS.md](INTEGRATION_DIFF_AND_RISKS.md) entrou depois desta matriz e desta confirmação. Rodei de novo as 40 vidas da V0.4 com ela, no commit `d786de2`, com as mesmas sementes. As vidas individuais mudam, e as conclusões ficam iguais.

| Medida | V0.4 corrigida | Menos V0.3.1 | Menos a V0.4 de antes |
|---|---|---|---|
| Pares de casas diferentes que conversaram, por vida | 231,93 | 50,90 (48,62 a 53,30) | -0,38 (-1,18 a 0,28) |
| Pares que chegaram ao beijo e não existiam no começo, por vida | 1,65 | 0,15 (-0,15 a 0,45) | 0,03 (0,00 a 0,07) |
| Vezes em que alguém parou de procurar, por vida | 2,65 | 2,65 (2,27 a 3,02) | -0,10 (-0,25 a 0,00) |
| Vezes em que quem era procurado veio por vontade própria | 0,68 | 0,68 (0,47 a 0,90) | -0,07 (-0,17 a 0,03) |
| Vezes em que alguém percebeu interesse por dinheiro ou nome | 6,30 | -34,88 (-37,25 a -32,52) | -0,25 (-0,55 a 0,07) |
| Dívidas de favor acima de 0,10 no último dia | 16,00 | -19,38 (-20,75 a -18,05) | 0,25 (-0,12 a 0,70) |
| Direções que passaram de 0,30 sem ter começado lá | 4,90 | 3,25 (2,70 a 3,83) | 0,05 (-0,10 a 0,23) |
| Quedas bruscas de atração por mágoa grave | 11,95 | 1,40 (0,03 a 2,77) | -0,23 (-0,65 a 0,07) |
| Casamentos que passaram por separação, por vida | 0,00 | 0,00 (0,00 a 0,00) | 0,00 (0,00 a 0,00) |

Íris e Ada se beijam em 37 de 40 vidas, como antes, e Íris e Raul em nenhuma. Das medidas comparadas, fora o tempo de execução, só uma tem intervalo fora do zero: os dez pares que mais conversam ocupam 0,4 ponto percentual a mais. Uma em cerca de vinte é o que o acaso produz. Os números estão em `EXPERIMENT_RESULTS_CORRIGIDA.json`.

A matriz de 29 condições não foi rodada de novo. Ela compara versões entre si no mesmo motor, então continua valendo no commit `68a24f0`.

## Confirmação: medidas por vida

| Medida | V0.3 | V0.3.1 | V0.4 | V0.4 menos V0.3.1 |
|---|---|---|---|---|
| Pares que chegaram ao beijo e não existiam no começo, por vida | 1,45 (1,27 a 1,62) | 1,50 (1,32 a 1,68) | 1,62 (1,38 a 1,88) | 0,12 (-0,17 a 0,42) |
| Pares de casas diferentes que conversaram, por vida | 169,68 (167,93 a 171,43) | 181,03 (179,25 a 182,78) | 232,30 (230,82 a 233,78) | 51,27 (49,08 a 53,65) |
| Parte das conversas que fica com os 10 pares mais frequentes | 0,51 (0,50 a 0,52) | 0,49 (0,48 a 0,49) | 0,41 (0,40 a 0,42) | -0,08 (-0,09 a -0,06) |
| Avanços depois de três recusas, entre pessoas que não são um casal, por vida | 0,00 (0,00 a 0,00) | 0,00 (0,00 a 0,00) | 0,00 (0,00 a 0,00) | 0,00 (0,00 a 0,00) |
| Maior número de avanços sem um sim na mesma direção | 0,60 (0,40 a 0,82) | 0,95 (0,55 a 1,38) | 0,68 (0,40 a 0,97) | -0,28 (-0,80 a 0,23) |
| Vezes em que alguém parou de procurar, por vida | 0,00 (0,00 a 0,00) | 0,00 (0,00 a 0,00) | 2,75 (2,38 a 3,10) | 2,75 (2,38 a 3,10) |
| Vezes em que quem era procurado veio por vontade própria | 0,00 (0,00 a 0,00) | 0,00 (0,00 a 0,00) | 0,75 (0,50 a 1,00) | 0,75 (0,50 a 1,00) |
| Vezes em que alguém percebeu interesse por dinheiro ou nome | 0,00 (0,00 a 0,00) | 41,17 (38,77 a 43,62) | 6,55 (6,03 a 7,05) | -34,62 (-36,90 a -32,33) |
| Dívidas de favor acima de 0,10 no último dia | 0,00 (0,00 a 0,00) | 35,38 (34,42 a 36,30) | 15,75 (14,75 a 16,70) | -19,62 (-21,02 a -18,23) |
| Mudanças de sentido na atração aprendida | 0,00 (0,00 a 0,00) | 0,07 (0,00 a 0,20) | 0,05 (0,00 a 0,15) | -0,03 (-0,17 a 0,10) |
| Quedas bruscas de atração por mágoa grave | 11,43 (10,53 a 12,32) | 10,55 (9,55 a 11,50) | 12,18 (11,05 a 13,30) | 1,62 (0,25 a 2,98) |
| Direções que passaram de 0,30 sem ter começado lá | 1,27 (1,15 a 1,43) | 1,65 (1,45 a 1,88) | 4,85 (4,40 a 5,35) | 3,20 (2,67 a 3,77) |
| Direções que começaram acima de 0,30 e terminaram abaixo | 0,03 (0,00 a 0,07) | 1,43 (1,07 a 1,77) | 1,25 (0,90 a 1,62) | -0,17 (-0,72 a 0,40) |
| Parte dos fatos lembrados por duas pessoas ou mais em que as leituras diferem | – | – | 0,50 (0,47 a 0,53) | – |
| Casamentos que passaram por separação, por vida | 0,00 (0,00 a 0,00) | 0,00 (0,00 a 0,00) | 0,00 (0,00 a 0,00) | 0,00 (0,00 a 0,00) |
| Menor satisfação entre os dois, média dos casamentos | 0,58 (0,56 a 0,60) | 0,56 (0,54 a 0,58) | 0,57 (0,55 a 0,60) | 0,01 (-0,01 a 0,03) |
| Adultos que fizeram ao menos um avanço romântico, por vida | 13,95 (13,62 a 14,25) | 13,90 (13,62 a 14,15) | 13,68 (13,43 a 13,90) | -0,23 (-0,57 a 0,15) |
| Tempo de cálculo por vida | 43,43 (43,15 a 43,72) | 48,17 (47,88 a 48,47) | 49,56 (49,29 a 49,83) | 1,39 (1,02 a 1,78) |

## Confirmação: vidas em que o par chegou ao beijo

| Par | V0.3 | V0.3.1 | V0.4 |
|---|---|---|---|
| Ada e Íris | 39 de 40 | 40 de 40 | 37 de 40 |
| Íris e Raul | 0 de 40 | 0 de 40 | 0 de 40 |
| Raul e Yara | 40 de 40 | 40 de 40 | 40 de 40 |
| Eva e Nilo | 37 de 40 | 36 de 40 | 33 de 40 |
| Noa e Tomás | 40 de 40 | 40 de 40 | 40 de 40 |
| Eva e Tomás | 0 de 40 | 0 de 40 | 0 de 40 |
| Luca e Nina | 15 de 40 | 8 de 40 | 9 de 40 |
| Cauê e Nina | 21 de 40 | 24 de 40 | 24 de 40 |
| Gael e Nina | 0 de 40 | 0 de 40 | 0 de 40 |
| Eva e Otávio | 0 de 40 | 0 de 40 | 0 de 40 |
| Beatriz e Raul | 0 de 40 | 0 de 40 | 0 de 40 |
| Beatriz e Eva | 0 de 40 | 0 de 40 | 0 de 40 |
| Cauê e Rosa | 0 de 40 | 0 de 40 | 0 de 40 |
| Nina e Tomás | 0 de 40 | 0 de 40 | 0 de 40 |

Com 0 de 40, o intervalo ainda admite até 9%.

## Matriz: cada peça sozinha

Em negrito, intervalos que não passam pelo zero. Química acompanha as peças de orientação e de fichas, porque as duas dependem dela.

| Só esta peça, sobre a V0.3.1 | Casais novos | Pares que conversam | Concentração | Desistências | Interesses percebidos | Obrigações | Atrações que cruzam 0,30 | Atrações que somem |
|---|---|---|---|---|---|---|---|---|
| causas específicas | 0,00 (0,00 a 0,00) | 0,17 (-2,42 a 2,50) | 0,00 (-0,01 a 0,01) | 0,00 (0,00 a 0,00) | 0,42 (-1,17 a 2,08) | **-1,42 (-2,92 a -0,17)** | 0,00 (0,00 a 0,00) | 0,00 (-0,33 a 0,33) |
| consolidação | 0,08 (-0,17 a 0,33) | -1,58 (-5,42 a 2,25) | -0,00 (-0,02 a 0,01) | 0,00 (0,00 a 0,00) | -1,50 (-4,42 a 1,42) | -1,92 (-4,25 a 0,33) | 0,00 (-0,33 a 0,33) | 0,58 (-0,08 a 1,25) |
| química física | 0,08 (-0,17 a 0,33) | 2,00 (-2,67 a 7,00) | **-0,02 (-0,05 a -0,00)** | 0,00 (0,00 a 0,00) | 1,92 (-1,58 a 5,17) | -1,50 (-3,92 a 1,08) | 0,00 (-0,50 a 0,67) | 0,17 (-0,58 a 0,83) |
| ocasiões | 0,08 (-0,17 a 0,42) | **53,42 (51,42 a 55,33)** | **-0,08 (-0,09 a -0,06)** | 0,00 (0,00 a 0,00) | **-6,92 (-10,33 a -3,33)** | **-4,75 (-6,67 a -2,67)** | -0,08 (-0,42 a 0,25) | 0,83 (0,00 a 1,67) |
| iniciativa e cansaço | 0,08 (-0,17 a 0,33) | -0,42 (-3,92 a 2,67) | **-0,03 (-0,05 a -0,01)** | **2,58 (2,17 a 3,00)** | -0,17 (-3,58 a 3,00) | **-2,08 (-3,92 a -0,08)** | -0,17 (-0,50 a 0,17) | -0,33 (-1,08 a 0,33) |
| memória subjetiva | -0,25 (-0,75 a 0,17) | **3,75 (0,08 a 7,50)** | -0,02 (-0,03 a 0,00) | 0,00 (0,00 a 0,00) | 0,42 (-2,92 a 3,67) | **-2,33 (-4,50 a -0,25)** | -0,17 (-0,50 a 0,17) | 0,50 (-0,08 a 1,08) |
| sem teto de idade | 0,17 (-0,17 a 0,50) | -0,75 (-3,92 a 2,50) | 0,00 (-0,02 a 0,02) | 0,00 (0,00 a 0,00) | -0,42 (-3,75 a 3,08) | -1,33 (-3,25 a 0,58) | **1,83 (1,17 a 2,50)** | 0,00 (-0,58 a 0,67) |
| orientação em descoberta | 0,08 (-0,17 a 0,33) | 1,67 (-2,75 a 6,42) | **-0,02 (-0,05 a -0,00)** | 0,00 (0,00 a 0,00) | 1,67 (-1,83 a 5,00) | -1,67 (-4,17 a 1,00) | 0,08 (-0,33 a 0,75) | 0,17 (-0,58 a 0,83) |
| status com limiares | 0,17 (-0,17 a 0,50) | -3,25 (-7,33 a 0,75) | 0,00 (-0,01 a 0,02) | 0,00 (0,00 a 0,00) | **-33,42 (-35,67 a -31,17)** | **-19,83 (-22,00 a -17,58)** | 0,17 (-0,17 a 0,50) | -0,08 (-0,58 a 0,50) |
| entendimento tácito | 0,00 (0,00 a 0,00) | 0,00 (0,00 a 0,00) | 0,00 (0,00 a 0,00) | 0,00 (0,00 a 0,00) | 0,00 (0,00 a 0,00) | 0,00 (0,00 a 0,00) | 0,00 (0,00 a 0,00) | 0,00 (0,00 a 0,00) |
| fichas aprovadas | 0,00 (-0,25 a 0,25) | -2,58 (-5,17 a 0,00) | -0,01 (-0,04 a 0,01) | 0,00 (0,00 a 0,00) | -0,33 (-3,50 a 2,33) | **-2,67 (-4,75 a -0,58)** | 0,08 (-0,42 a 0,75) | 0,00 (-0,75 a 0,83) |

## Matriz: tirar uma peça da V0.4

| Sem esta peça, sobre a V0.4 | Casais novos | Pares que conversam | Concentração | Desistências | Interesses percebidos | Obrigações | Atrações que cruzam 0,30 | Atrações que somem |
|---|---|---|---|---|---|---|---|---|
| consolidação | -0,25 (-0,67 a 0,17) | -1,75 (-4,00 a 0,50) | 0,00 (-0,01 a 0,02) | -0,08 (-0,92 a 0,67) | -0,42 (-1,42 a 0,58) | 1,42 (-0,50 a 3,58) | **-1,33 (-2,08 a -0,58)** | 0,00 (-0,33 a 0,33) |
| química física | 0,08 (-0,42 a 0,58) | -0,67 (-3,83 a 2,50) | 0,00 (-0,01 a 0,02) | 0,08 (-0,58 a 0,75) | -0,67 (-2,00 a 0,58) | **2,50 (0,67 a 4,25)** | **-1,75 (-2,75 a -0,75)** | 0,00 (-0,42 a 0,42) |
| ocasiões | -0,25 (-0,67 a 0,08) | **-56,25 (-60,25 a -52,42)** | **0,07 (0,06 a 0,09)** | -0,25 (-0,83 a 0,42) | 0,42 (-0,67 a 1,67) | **3,33 (1,92 a 4,67)** | -0,83 (-1,58 a 0,00) | 0,17 (-0,25 a 0,67) |
| iniciativa e cansaço | 0,08 (-0,25 a 0,42) | -1,75 (-4,75 a 1,50) | 0,01 (-0,00 a 0,03) | **-2,67 (-3,25 a -2,00)** | -0,33 (-1,25 a 0,67) | 0,92 (-0,92 a 3,00) | -0,83 (-1,92 a 0,25) | 0,33 (-0,17 a 0,83) |
| memória subjetiva | 0,08 (-0,33 a 0,58) | -0,25 (-2,83 a 2,42) | 0,00 (-0,01 a 0,02) | 0,33 (-0,42 a 1,00) | -0,08 (-1,25 a 1,00) | 1,08 (-0,83 a 3,08) | **-0,75 (-1,25 a -0,08)** | -0,42 (-0,92 a 0,08) |
| sem teto de idade | **-0,50 (-0,92 a -0,08)** | -1,92 (-5,25 a 1,42) | -0,01 (-0,03 a 0,02) | 0,75 (0,00 a 1,42) | -0,67 (-1,58 a 0,33) | 0,92 (-0,50 a 2,33) | **-3,67 (-4,67 a -2,75)** | -0,25 (-0,67 a 0,17) |
| orientação em descoberta | 0,00 (0,00 a 0,00) | 0,00 (0,00 a 0,00) | 0,00 (0,00 a 0,00) | 0,00 (0,00 a 0,00) | 0,00 (0,00 a 0,00) | -0,25 (-0,75 a 0,00) | -0,17 (-0,42 a 0,00) | 0,00 (0,00 a 0,00) |
| status com limiares | -0,42 (-0,92 a 0,08) | 1,75 (-1,17 a 4,58) | -0,01 (-0,03 a 0,01) | -0,33 (-1,00 a 0,25) | **33,17 (30,50 a 35,92)** | **16,42 (14,83 a 18,00)** | -0,25 (-1,08 a 0,67) | -0,17 (-0,67 a 0,42) |
| entendimento tácito | 0,00 (0,00 a 0,00) | 0,00 (0,00 a 0,00) | 0,00 (0,00 a 0,00) | 0,00 (0,00 a 0,00) | 0,00 (0,00 a 0,00) | 0,00 (0,00 a 0,00) | 0,00 (0,00 a 0,00) | 0,00 (0,00 a 0,00) |
| fichas aprovadas | -0,17 (-0,67 a 0,25) | -0,67 (-4,75 a 3,42) | -0,00 (-0,02 a 0,02) | 0,17 (-0,25 a 0,58) | -0,33 (-1,58 a 0,83) | **1,50 (0,25 a 2,83)** | **-1,17 (-2,00 a -0,33)** | **0,58 (0,17 a 1,08)** |

## Matriz: condições propostas, fora do cânone

| Condição, sobre a V0.4 | Casais novos | Pares que conversam | Concentração | Desistências | Interesses percebidos | Obrigações | Atrações que cruzam 0,30 | Atrações que somem |
|---|---|---|---|---|---|---|---|---|
| drive_independence em 0,5 | 0,00 (-0,50 a 0,50) | **-2,17 (-4,00 a -0,17)** | 0,01 (-0,01 a 0,02) | 0,00 (-0,83 a 0,67) | -0,42 (-1,75 a 0,75) | **2,33 (0,67 a 4,17)** | -0,33 (-1,08 a 0,58) | 0,42 (-0,17 a 1,08) |
| Jantar de Íris e Raul | -0,08 (-0,50 a 0,33) | -0,83 (-3,17 a 1,25) | 0,00 (-0,00 a 0,01) | 0,17 (-0,58 a 0,83) | -0,25 (-1,08 a 0,67) | **1,17 (0,08 a 2,33)** | **-0,92 (-1,50 a -0,33)** | **0,50 (0,08 a 1,08)** |
| Luca em descoberta | -0,08 (-0,25 a 0,00) | -0,58 (-2,25 a 0,50) | 0,00 (-0,00 a 0,00) | -0,08 (-0,50 a 0,25) | -0,50 (-1,33 a 0,00) | 0,58 (0,00 a 1,25) | -0,08 (-0,50 a 0,25) | 0,00 (0,00 a 0,00) |
| Eva e Beatriz no leilão | 0,08 (-0,33 a 0,50) | 0,00 (-2,75 a 2,67) | 0,00 (-0,01 a 0,01) | 0,00 (-0,58 a 0,58) | -0,92 (-2,17 a 0,58) | 1,25 (-0,83 a 3,25) | -0,58 (-1,25 a 0,08) | 0,08 (-0,33 a 0,50) |

## Como repetir

```
python -m vits.experiments.v04 --jobs 4 --seeds 12 --days 60
python -m vits.experiments.v04 --jobs 4 --seeds 40 --first 100 --days 60 --tag confirma V03 V031 TUDO
python -m vits.experiments.v04_report reports/v04
python -m vits.experiments.v04_report reports/v04 --tag confirma
```
