# Auditoria de causas do motor

Base lida: `main` no commit `8361f46`, antes de qualquer linha da V0.4. Os números de linha são desse commit.
Cada item diz o que o código faz (observado), o que isso causa e o que a V0.4 mudou. Tudo o que mudou nasce desligado.

## O que travava a liberdade relacional

| # | Onde | O que o código faz | Efeito | Resposta na V0.4 |
|---|---|---|---|---|
| 1 | `society/relations.py:51-62`, `can_romance` | Proíbe romance com mais de 16 anos de diferença, ou mais de 6 se alguém tem menos de 21. Só dois pares escritos escapam | 135 dos 300 pares de adultos ficam fora só por idade, sem que nada seja avaliado | `adult_ages`: a proibição sai, a diferença pesa na decisão dos dois |
| 2 | `society/relations.py:91` e `137`, `drift` | A atração sem aprendizado volta sempre a uma química sorteada no começo | A vida não ensina atração na V0.3 | Já resolvido por `plastic_attraction` (V0.3.1), mantido |
| 3 | `story/plastic.py:65-70`, `taste` e `reach` | Um só número sorteado resume corpo, voz, conversa e afinidade | Não dá para saber de onde veio a atração | `chemistry_layer`: cinco sentidos, um sorteio por direção e gostos de cada um |
| 4 | `story/plastic.py:34` e `80` | A qualidade do contato entra como "a convivência" | A causa registrada servia para qualquer coisa | `cause_ledger`: o registro diz qual contato foi |
| 5 | `story/plastic.py:39`, `MATERIAL` | `presentear` não está na lista de coisas materiais | Um presente bem recebido ensinava atração | `cause_ledger` inclui presentes |
| 6 | `story/moves.py:505-506`, `declined` | Em pessoas orgulhosas, uma recusa **aumenta** o desejo | O "não" vira incentivo | `pursuit_layer` desfaz: a recusa só diminui o desejo |
| 7 | `story/moves.py:507-508`, `declined` | Ser recusado por alguém firme aumenta admiração e respeito | O mesmo | Desligado junto |
| 8 | `story/moves.py:486` e `503` | Cada recusa e cada silêncio somam novidade ao vínculo, e a novidade pesa em `clocks.py:252`, `target` | Um terceiro caminho em que o "não" incentiva | Desligado junto |
| 9 | `story/clocks.py:62-71` e `252`, `prospects` e `target` | Escolhe quem procurar sem lembrar quantas vezes a pessoa já tentou | Ninguém se cansa. A pausa depois do não tem teto de 45 dias | `pursuit_layer`: cansaço, desistência e descanso |
| 10 | `story/clocks.py:71` | Só procura quem já atrai 0,30 ou mais, ou já é próximo | Quem não se vê nunca começa | `chance_layer`: ocasiões de convivência |
| 11 | `story/moves.py:639-659`, `remember_contact` | Os dois guardam a mesma frase, com a mesma cor de fundo | Não existem versões diferentes de um fato | `private_memory` |
| 12 | `story/roles.py:33` | Só lembranças escritas pela autora têm papéis. As geradas não têm | Uma pessoa citada pode levar crédito pelo que outra fez | As lembranças da V0.4 nascem com papéis |
| 13 | `story/standing.py:122` | Um favor sem dinheiro vale 0,05 de dívida, e a dívida dura 45 dias | Dezenas de obrigações por vida | `status_calibration`: piso para virar dívida |
| 14 | `story/standing.py:137` | Qualquer interesse acima de 0,05 aproxima alguém por portas abertas | Dezenas de interesses percebidos por vida | `status_calibration`: piso 0,30 (era 0,22 antes da calibração) e um aviso a cada 60 dias por par |

## Onde o código contradiz os documentos

- O registro de branches dizia que `main` estava congelada em `v0.2.0`. Ela já contém a V0.3 e a V0.3.1.
- O kit pede que o "não" não vire incentivo. Nas linhas do item 6 isso só atinge pessoas orgulhosas; pelo item 8, atinge todas.
- As figuras de prestígio só cobrem as chaves da V0.3.1. Com tudo desligado não há dívida nem interesse percebido.

## O que não foi mexido

O ritmo por fases de Íris e de Raul, o fato reservado de Íris e os papéis escritos pela autora continuam como estavam.
