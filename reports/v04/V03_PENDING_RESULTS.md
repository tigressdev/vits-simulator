# As condições da V0.3 que faltavam

A V0.3 planejou 23 condições que nunca rodaram. Elas rodaram agora, com o motor da V0.3 sem as chaves da V0.4, e com uma base nova de 30 vidas nas mesmas sementes. Os relatórios em `reports/v03` não foram alterados.

Cada linha compara a condição com a base, semente por semente, no último dia da condição. O intervalo é de 95%. São 184 comparações, e 32 intervalos excluem o zero. Por acaso, sem nenhum efeito real, seriam esperados cerca de 9. Por isso um resultado isolado e próximo de zero é só uma pista.

A base é a mesma para todas as condições. Se as 30 vidas da base saíram por acaso com muitos impulsos de Tomás, várias condições parecem reduzi-los ao mesmo tempo. A queda de 1,1 a 1,4 impulso que se repete em ramos que não falam de Tomás deve ser lida assim, e não como efeito desses ramos.

| Condição | O que muda | Dias | Vidas | Vidas com problema | Diferenças claras |
|---|---|---:|---:|---:|---|
| `YI-D` | Marta sabe e escolheu calar (YI-D) | 60 | 30 | 0 | Noa: confiança em Tomás: +0,10 (+0,01 a +0,19); Impulsos de Tomás: −1,27 (−2,47 a −0,10) |
| `YI-E` | Marta não faz ideia (YI-E) | 60 | 30 | 0 | Impulsos de Tomás: −1,40 (−2,57 a −0,20) |
| `YI-F` | Para Yara não terminou de todo (YI-F) | 60 | 30 | 0 | Noa: confiança em Tomás: +0,09 (+0,02 a +0,17) |
| `YI-G` | Acabou, mas serve de alavanca (YI-G) | 60 | 30 | 0 | Impulsos de Tomás: −1,13 (−2,10 a −0,13) |
| `L1+O-A` | Dois ramos juntos: L1 e O-A | 60 | 30 | 0 | nenhuma diferença clara |
| `K1+K2+K3` | Três ramos juntos: K1, K2 e K3 | 60 | 30 | 0 | Impulsos de Tomás: −1,33 (−2,67 a −0,13) |
| `forma_0.7` | Corte: chance de desistir ou agir que cai com o tempo (forma 0,7) | 60 | 30 | 0 | Impulsos de Tomás: +4,53 (+2,70 a +6,30) |
| `forma_1.0` | Corte: chance igual em qualquer dia (forma 1,0) | 60 | 30 | 0 | Impulsos de Tomás: +2,00 (+0,73 a +3,40) |
| `forma_2.6` | Corte: chance que cresce muito com o tempo (forma 2,6) | 60 | 30 | 0 | Raul e Íris: degrau: +0,40 (+0,07 a +0,70); Impulsos de Tomás: −2,13 (−3,07 a −1,23) |
| `sem_distorcao` | Boatos passam sem distorção | 60 | 30 | 0 | Raul e Yara: satisfação: −0,02 (−0,04 a 0,00); Crenças falsas: −9,63 (−12,37 a −7,00) |
| `muita_distorcao` | Boatos muito distorcidos | 60 | 30 | 0 | Ada e Íris: degrau: −0,23 (−0,47 a −0,03); Crenças falsas: +14,47 (+8,97 a +20,23) |
| `boato_forte` | Boatos convencem mais | 60 | 30 | 0 | nenhuma diferença clara |
| `sem_memoria` | Lembranças não pesam nas decisões | 60 | 30 | 0 | Ada e Íris: degrau: −0,90 (−1,43 a −0,40); Noa: confiança em Tomás: +0,15 (+0,06 a +0,24); Nina e Luca juntos: −0,40 (−0,57 a −0,23); Crenças falsas: −6,47 (−9,77 a −3,27) |
| `tomas_traits_davi` | Tomás com temperamento de Davi | 30 | 30 | 0 | Noa: confiança em Tomás: +0,11 (+0,05 a +0,17); Impulsos de Tomás: −1,97 (−2,80 a −1,13) |
| `tomas_drives_davi` | Tomás com motivações de Davi | 30 | 30 | 0 | Impulsos de Tomás: −1,57 (−2,37 a −0,77) |
| `tomas_image_davi` | Tomás com autoimagem de Davi | 30 | 30 | 0 | Noa: confiança em Tomás: −0,10 (−0,18 a −0,02) |
| `tomas_fears_davi` | Tomás com medos de Davi | 30 | 30 | 0 | nenhuma diferença clara |
| `tomas_tudo_davi` | Tomás com as quatro coisas de Davi | 30 | 30 | 0 | Raul e Yara: satisfação: −0,03 (−0,05 a −0,01); Noa: confiança em Tomás: +0,16 (+0,08 a +0,24); Impulsos de Tomás: −3,27 (−3,97 a −2,60) |
| `tomas_traits_nilo` | Tomás com temperamento de Nilo | 30 | 30 | 0 | Impulsos de Tomás: −2,60 (−3,33 a −1,93); Crenças falsas: −1,60 (−2,73 a −0,63) |
| `tomas_drives_nilo` | Tomás com motivações de Nilo | 30 | 30 | 0 | Impulsos de Tomás: −1,20 (−2,00 a −0,40) |
| `tomas_image_nilo` | Tomás com autoimagem de Nilo | 30 | 30 | 0 | nenhuma diferença clara |
| `tomas_fears_nilo` | Tomás com medos de Nilo | 30 | 30 | 0 | Impulsos de Tomás: −1,10 (−1,80 a −0,33) |
| `tomas_tudo_nilo` | Tomás com as quatro coisas de Nilo | 30 | 30 | 0 | Raul e Yara: satisfação: −0,03 (−0,06 a 0,00); Noa: confiança em Tomás: +0,13 (+0,06 a +0,20); Impulsos de Tomás: −3,40 (−4,17 a −2,70) |

Para refazer: `python -m vits.experiments.romance NOME` e depois `python -m vits.experiments.pending_v03`.
