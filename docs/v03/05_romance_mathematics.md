# 05. A matemática do romance

As fórmulas abaixo são as do código. As formas vêm de modelos conhecidos (risco proporcional, modelo de investimento, erro de previsão). Os valores são hipóteses de desenho: nenhum foi medido em pessoas.

## Quando alguém procura alguém

Seis relógios, cada um com seu risco de tocar no instante *t*:

$$h(t\mid x) = \frac{k}{L}\left(\frac{t}{L}\right)^{k-1} e^{\sum_i x_i}$$

| Relógio | k | Comportamento |
|---|---|---|
| Procurar novidade | 1,7 | cresce com o tempo sem novidade |
| Cuidar de quem já está | 1,2 | quase constante |
| Saudade | 0,7 | mais forte logo depois da separação |
| Verificar uma dúvida | 1,0 | constante enquanto a dúvida dura |
| Contar um segredo | 0,8 | pressiona mais no começo |
| Decidir | 2,2 | a indefinição fica insuportável com o tempo |

Os termos *x* têm nome (tédio, atração disponível, compromisso, recusa recente, autocontrole…) e mudam a cada seis horas, sem alterar o que já passou.

## Compromisso

Aproxima-se, à razão `commitment_rate` por dia, de:

$$C^* = b + 0{,}26\,S + 0{,}22\,I + 0{,}24\,A - 0{,}30\,O$$

*b* depende do laço, *S* é satisfação, *I* a história em comum e os filhos, *A* o apego, *O* a melhor alternativa que a pessoa acredita ter.

## Esperança

Move-se pela diferença entre o sinal recebido e o esperado: $H \leftarrow H + \eta\,(s - H)$. É por isso que atenção irregular mantém a esperança viva. Sem sinais, ela volta ao nível que os fatos sustentam.

## Desejo

Todo dia perde uma parte e ganha outra, proporcional à atração, à novidade e à motivação romântica. A mágoa reduz o ganho. Um encontro marcante traz alguns dias de sossego.

## Cicatriz

Uma quebra de confiança de profundidade *d* sobe a cicatriz: $c \leftarrow c + d'(1-c)$, com $d' = d\,(1 + \text{scar\_echo}\cdot c)$. A segunda vez dói mais. Um pedido de desculpas ouvido diminui a cicatriz até um piso, que é parte do pior momento. Por isso a volta não percorre o mesmo caminho da ida.

## Costume

Afeto, confiança, atração, admiração e respeito voltam a um nível de costume em cerca de `adapt_days`. O próprio nível acompanha a relação, bem mais devagar.

## A escolha

Uma iniciativa entra na mesma conta de utilidade de comer, trabalhar ou dormir. Somam-se motivações, traços, emoções, o que se sente pela pessoa, os dois lados das lembranças, medo, acordos e custo. O sorteio favorece as notas mais altas. Quem responde faz a própria conta.

## Certeza de um boato

Cada relato fecha uma parte do que falta para o teto `rumour_ceiling`. Repetir uma história não a transforma em conhecimento. Passar do teto exige prova, testemunho ou confissão.

## Como os resultados são lidos

A unidade é a vida inteira, uma por semente. Comparações usam as mesmas sementes nos dois lados. Intervalos vêm de reamostragem das sementes; proporções usam Wilson. São 95%, sem correção para muitas comparações, então um resultado isolado perto do limite é indício fraco.

## Todos os coeficientes

<!-- coeficientes -->
| Coeficiente | Valor | Faixa explorada | Unidade | O que faz |
|---|---|---|---|---|
| `tie_step` | 0,055 | 0,02 a 0,1 | fração por encontro marcante | Quanto um único encontro move apego, compromisso, esperança e intimidade. |
| `attachment_days` | 420 | 120 a 900 | dias | Tempo para o apego perder cerca de dois terços quando duas pessoas deixam de se ver. |
| `attachment_weight` | 1 | 0 a 2 | multiplicador | Quanto o apego pesa em ficar, voltar e temer a perda. Zero desliga o mecanismo. |
| `commitment_rate` | 0,045 | 0,01 a 0,12 | fração por dia | Velocidade com que o compromisso se aproxima do que a relação sustenta (satisfação, história e alternativas). |
| `novelty_loss` | 0,1 | 0,03 a 0,25 | fração por encontro | Quanto da novidade se gasta em cada encontro a dois. |
| `novelty_return` | 0,01 | 0 a 0,03 | fração por dia sem se ver | Quanto da novidade volta em cada dia de ausência. Nunca volta por inteiro para quem já é conhecido. |
| `desire_rate` | 0,2 | 0,08 a 0,4 | fração por dia | Velocidade com que o desejo se acumula quando há atração e novidade. |
| `desire_days` | 5 | 2 a 14 | dias | Tempo em que o desejo sem alimento se desfaz. |
| `hope_rate` | 0,24 | 0,05 a 0,5 | fração do erro de previsão | Quanto um sinal melhor (ou pior) que o esperado move a esperança de futuro. É daqui que sai o efeito de atenção intermitente. |
| `hope_days` | 24 | 7 a 60 | dias | Tempo em que a esperança volta ao nível que os fatos sustentam. |
| `jealousy_days` | 4 | 1 a 12 | dias | Tempo em que o ciúme cede quando nada o alimenta. |
| `promise_days` | 21 | 7 a 90 | dias | Tempo até que uma promessa sobre o futuro dos dois, não cumprida, passe a contar como quebrada. |
| `letter_days` | 12 | 2 a 60 | dias | Menor intervalo entre duas cartas da mesma pessoa para a mesma pessoa. |
| `thaw_rate` | 0,03 | 0,01 a 0,2 | fração por contato bom | Quanto cada bom contato diminui a estranheza entre duas pessoas que já tinham terminado. |
| `adapt_days` | 14 | 8 a 90 | dias | Tempo em que afeto, confiança, atração, admiração e respeito voltam ao nível de costume depois de uma fase melhor ou pior. |
| `level_days` | 150 | 40 a 400 | dias | Tempo em que o próprio nível de costume acompanha o que a relação virou. |
| `habit` | 0,45 | 0 a 1 | fração por gesto recente | Quanto cada gesto bom dos últimos dias diminui o efeito do próximo. Zero faz o décimo valer o mesmo que o primeiro. |
| `scar_days` | 900 | 200 a 3000 | dias | Tempo em que a marca de uma quebra de confiança perde cerca de dois terços sozinha. |
| `scar_ceiling` | 0,65 | 0 a 1 | fração | Quanto a cicatriz abaixa o máximo de confiança que ainda cabe. Zero desliga a histerese da confiança. |
| `scar_echo` | 0,9 | 0 a 2 | multiplicador | Quanto uma ofensa nova dói a mais em quem já foi ferido pela mesma pessoa. |
| `repair_floor` | 0,45 | 0 a 0,9 | fração do pior momento | Parte da maior cicatriz que nenhum pedido de desculpas remove. |
| `climate_gap` | 0,09 | 0 a 0,2 | tensão | Diferença entre a tensão que inicia uma fase do casal e a que a encerra. |
| `tie_weight` | 1,7 | 0,8 a 3 | utils | Escala com que apego, desejo, esperança, ciúme e cicatriz entram na utilidade de uma iniciativa e na resposta do outro. |
| `echo_weight` | 1,5 | 0 a 3 | utils | Escala com que lembranças boas e ruins, em canais separados, puxam e seguram uma iniciativa amorosa. |
| `loss_weight` | 2,4 | 0 a 5 | utils | Quanto a ideia de perder alguém segura a decisão de ir embora. |
| `fidelity_weight` | 1,6 | 0 a 4 | utils | Quanto o compromisso já assumido segura uma iniciativa com terceiros. Soma-se à regra de acordos da 0.2. |
| `gift_suspicion` | 1,4 | 0 a 3 | utils | Quanto um presente ou dinheiro pode ser lido como cobrança por quem teme depender. |
| `court_scale` | 1 | 0,4 a 2,5 | multiplicador da escala | Multiplica a escala de tempo dos relógios de iniciativa. Menor que 1 acelera, maior que 1 desacelera. |
| `court_shape` | 1,7 | 0,7 a 3 | k de Weibull | Acima de 1, a chance de procurar alguém novo cresce quanto mais tempo passa sem novidade. Igual a 1, é constante. |
| `relapse_shape` | 0,7 | 0,4 a 1,5 | k de Weibull | Abaixo de 1, a vontade de voltar é mais provável logo depois da separação e vai rareando. |
| `pace_weight` | 2,2 | 0 a 5 | utils | Quanto um passo novo de intimidade parece cedo logo depois do anterior, e quanto custa voltar a se aproximar de alguém do passado. Zero tira o freio. |
| `satisfied_days` | 3,5 | 0,5 a 10 | dias | Tempo em que um encontro marcante reduz a busca por novidade (período refratário). |
| `author_preserves` | 0 | 0 a 1 | 0 ou 1 | Com 1, os casais marcados pela autora não encerram a união: a separação definitiva fica fora do alcance. Com 0, só os mecanismos decidem. |
| `friction` | 1 | 0,4 a 2 | multiplicador | Velocidade com que assuntos não resolvidos desgastam um casal. |
| `rumour_ceiling` | 0,62 | 0,3 a 0,9 | probabilidade | Certeza máxima que só ouvir dizer pode dar. Acima disso é preciso prova, testemunho ou confissão. |
| `distortion` | 0,22 | 0 a 0,6 | probabilidade | Chance de a história mudar de detalhe a cada pessoa que a repete. |
| `trace_rate` | 0,16 | 0 a 0,5 | probabilidade por encontro | Chance de um encontro escondido deixar um rastro que alguém possa achar. |
| `attention_rate` | 0,09 | 0 a 0,3 | probabilidade por dia | Chance diária de quem mora junto reparar num rastro que está à vista. |
| `evening_weight` | 0,8 | 0 a 2,4 | utilidade | Quanto um encontro que correu bem anima cada pessoa a dar o passo seguinte. Hipótese de desenho. |
<!-- fim dos coeficientes -->
