# Auditoria das motivações (P3)

## O que o código faz

**[lido]** `drives.push()` reparte um empurrão total fixo de 8,0 entre as dezessete motivações. Quem ganha uma ambição nova perde, na mesma conta, força em todas as outras.

## Reprodução [medido]

Mudança na força de justiça e de autonomia de Eva, quando só a ambição sobe. As duas caem igual, e o afeto também.

| Condição | Regra atual | Independência pela metade | Independência inteira |
|---|---|---|---|
| Riqueza 0,50 | −6,9% | −3,6% | 0% |
| Riqueza 0,65 | −11,3% | −6,0% | 0% |
| Riqueza 0,80 | −16,4% | −8,9% | 0% |
| Riqueza 0,95 | −21,8% | −12,2% | 0% |
| EVA-W: riqueza 0,78, reconhecimento 0,70, segurança 0,45 | −24,9% | −14,2% | 0% |

A queda de cerca de 26% relatada no outro ambiente é compatível com a última linha. Não vi os valores usados lá, então não afirmo que seja o mesmo caso.

**Conclusão: P3 confirmado.** Riqueza sozinha não chega a 26%. Várias motivações subindo juntas chegam perto.

## Por que não basta tirar a normalização

Ela mantém as escolhas comparáveis entre pessoas. Sem ela, quem tem a ficha mais cheia teria sempre mais vontade de tudo.

## O desenho novo [proposto]

Chave `drive_independence`, de 0 a 1. O divisor passa a ser o da **ficha aprovada** daquela pessoa, e não o da ficha alterada.

- Quem não foi alterado fica idêntico, número por número.
- Quem ganha uma ambição ganha empurrão a mais: em EVA-W, o total sobe 33,2%.
- A competição legítima continua, porque o dia tem as mesmas horas.

## O que isso custa

O empurrão maior deixa a pessoa alterada com mais vontade de agir em geral. O valor do meio, 0,5, é uma saída se 33% parecer demais. É decisão da autora (ver `AUTHOR_DECISIONS.md`).
