# Calibração de prestígio e favores

## O problema

Na V0.3.1, quase toda aproximação entre pessoas de posições diferentes virava interesse percebido, e quase todo favor pequeno deixava dívida. Em 40 vidas de 60 dias: 41,2 (38,8 a 43,6) interesses percebidos e 35,4 (34,4 a 36,3) dívidas por vida.

## O que mudou **[programado]**

Dois limiares, ligados só por `status_calibration`:

- `favour_floor` 0,02: abaixo disso, um favor não deixa ninguém devendo.
- `interest_floor` 0,30: abaixo disso, ninguém se aproxima por interesse nem é visto assim.

São hipóteses de desenho. Nenhum valor veio de dados de pessoas.

## O efeito **[observado]**

| Comparação | Interesses percebidos | Dívidas |
|---|---|---|
| V0.4 inteira menos V0.3.1, 40 vidas | -34,6 (-36,9 a -32,3) | -19,6 (-21,0 a -18,2) |
| Só esta peça menos V0.3.1, 12 vidas | -33,4 (-35,7 a -31,2) | -19,8 (-22,0 a -17,6) |
| V0.4 sem esta peça menos V0.4, 12 vidas | 33,2 (30,5 a 35,9) | 16,4 (14,8 a 18,0) |

A queda dos interesses vem quase toda desta peça. Nas dívidas ela responde pela maior parte, e as ocasiões de convívio também reduzem um pouco.

## Dinheiro, presente e atração

- Presente e dinheiro não aumentam atração em nenhuma camada. Há teste para isso em `tests/test_v031.py` e `tests/test_v04.py`.
- **Prestígio ainda pesa na atração de algumas pessoas.** `standing.glamour` já existia na V0.3.1 e usa reconhecimento, tradição e poder. É um efeito pequeno e pessoal, não uma regra geral. No perfil experimental da Eva ele está em zero.
- Se prestígio deve ou não pesar na atração é pergunta para Helen, em `AUTHOR_APPROVAL_QUEUE.md`.

## Limites

Os limiares foram escolhidos em vidas de teste diferentes das da confirmação. Só testei estes dois valores finais em larga escala, então não sei dizer quão sensível o resultado é a eles.
