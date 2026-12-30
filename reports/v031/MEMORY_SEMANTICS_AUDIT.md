# Auditoria das lembranças (P4)

## O defeito

**[lido]** Uma lembrança tem uma lista de pessoas, e todas recebem o peso inteiro dela. Ser citado vale tanto quanto ter agido.

**[medido]** Há 14 lembranças de abertura com mais de uma pessoa, além de cerca de 60 dentro de cenas. Com papéis, 19 opiniões mudam ao menos 0,02, e várias trocam de sinal:

| Quem lembra | De quem | Antes | Com papéis |
|---|---|---|---|
| Cauê | Raul | +0,10 | −0,19 |
| Eva (cenário EVA-I) | Raul | +0,06 | −0,18 |
| Lia | Amália | −0,09 | +0,12 |
| Bia | Luca | −0,10 | +0,05 |

O caso de Cauê é cânone, não experimento: "Rosa levou sopa ao hospital quando meu pai esqueceu meu aniversário" melhorava o que ele pensa do pai.

**Conclusão: P4 confirmado.** Vale para a cidade toda, não só para Eva.

## O desenho [proposto]

Chave `memory_roles`. O papel diz quanto da lembrança fala daquela pessoa.

| Papel | Peso |
|---|---|
| agiu, responsável, aconselhou, alvo do sentimento | 1,0 |
| recebeu | 0,5 |
| se beneficiou | 0,4 |
| presenciou | 0,15 |
| foi só citado | 0 |

Uma mesma lembrança pode ser boa sobre uma pessoa e ruim sobre outra. Os papéis ficam em `data/story_v03/memories/v031_papeis.toml`, fora do estado do jogo: jogos salvos continuam abrindo.

Ser usado por alguém pesa sobre aquela pessoa. O assunto "dinheiro" com outra pessoa recebe só 35% desse peso.

## Quatro coisas que já eram separadas, e continuam

- O fato, que ninguém consulta sem caminho.
- O testemunho de cada pessoa sobre o fato.
- A lembrança vivida, com lado bom e lado ruim.
- O boato, com fonte e grau de certeza, que pode ser falso.

## Limites

- Os papéis foram escritos por mim, lendo cada lembrança. São **propostos** e pedem leitura da autora.
- Lembranças criadas durante o jogo pelo motor ainda não têm papel: valem inteiras para quem está nelas.
