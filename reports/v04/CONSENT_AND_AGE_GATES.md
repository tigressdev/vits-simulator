# Consentimento, idade e parentesco

## O que nunca muda, com qualquer chave ligada

| Limite | Onde está | Teste |
|---|---|---|
| Só adultos entram em atração, procura, encontro e intimidade | `can_romance` e `clocks.may` | `test_minors_and_relatives_stay_out_whatever_is_switched_on`, `test_a_child_is_never_noticed_and_never_invited` |
| Parentes de sangue e gente da mesma casa ficam fora | `hooks.blood`, `kinship` | o mesmo |
| Um não é sempre um não, e nunca aumenta desejo, admiração, novidade ou atração | `moves.declined` | `test_a_no_never_makes_anybody_want_more` |
| Um pedido de limite encerra a procura na hora | `pursuit.limit` | `test_somebody_who_keeps_trying_alone_gives_up_and_a_limit_ends_it_at_once` |
| Dinheiro e presente não ensinam atração | `plastic.lived` com `cause_ledger` | `test_presents_and_loans_teach_no_attraction_with_the_ledger_on` |
| O que um sente não muda o que o outro sente | `chemistry.meet` | `test_nothing_is_felt_at_a_distance_and_a_look_is_not_love` |
| A história reservada de Íris não chega a ninguém | fato `plantao.iris`, reservado | `test_nobody_learns_what_iris_kept`, `test_a_private_deed_and_a_reserved_story_never_travel` |

O primeiro teste passa por todos os pares da cidade, nas duas direções, com todas as chaves ligadas.

## Diferença de idade entre adultos

Decisão da autora: sem teto entre adultos. Com `adult_ages` ligada, 135 pares que estavam proibidos passam a ser possíveis. Outros 48 continuam bloqueados por parentesco ou por morarem na mesma casa.

A diferença continua pesando, sempre contra:

- **Momentos diferentes da vida.** Vale para os dois, a partir de dez anos.
- **Medo de depender de quem tem mais poder.** Vale para a pessoa mais nova, conforme dinheiro, posição e o quanto ela preza a autonomia.

Nenhum dos dois termos pode ser positivo. O teste `test_age_between_adults_opens_the_door_and_still_weighs` confere isso em todos os pares. O peso (1,1) é hipótese de desenho, sem medida por trás.

## Situações com 16 e 17 anos

Não foram implementadas. O kit só as admite como narrativa crítica e não sexual, e escrever essa narrativa é decisão da autora. Está na [fila de aprovação](AUTHOR_APPROVAL_QUEUE.md). Na cidade atual os menores têm de 9 a 14 anos, e nenhum sistema novo os inclui.

## Entendimento tácito não é permissão

`tacit_layer` só reduz o custo que a própria pessoa sente ao cruzar a linha, em até 40%. Não muda a resposta de terceiros. Não vale em público nem com alguém querido do outro. Cada lado tem o seu número, e um lado pode acreditar em um acordo que o outro não tem.

## Conferência nas vidas simuladas

Nas 40 vidas da V0.4 corrigida (sementes 100 a 139), procurei atração acima de 0,01 entre pessoas que as regras não permitem no começo da vida. Nenhum caso envolve menor, parente ou gente da mesma casa. Só apareceram três direções, todas entre adultos sem parentesco:

- **Ada por Davi, 0,10 em 40 de 40 vidas.** Vem da ficha da V0.2, não muda e nunca vira avanço. Parece contradizer a orientação de Ada e merece uma olhada sua.
- **Beatriz por Vera (5 vidas) e por Nina (1 vida).** São a descoberta de atração por mulheres, liberada para Beatriz.
