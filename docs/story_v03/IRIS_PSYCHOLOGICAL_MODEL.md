# Íris Prado: como a personagem funciona

É um modelo de personagem de ficção. Os números são escolhas de desenho, não medidas de pessoas, e nada aqui é diagnóstico.

## Oito partes, cada uma no seu lugar

| Parte | O que é | Onde fica |
|---|---|---|
| Traços | Como ela costuma ser. Não mudam com o estado. | `vit.traits` |
| Motivações | O que ela quer da vida. Também estáveis. | `vit.drives` |
| Lembranças | Texto, lado bom, lado ruim, certeza. | `vit.memories` |
| Emoção | O que sente agora; passa em horas ou dias. | `vit.emotions` |
| Ativação | O quanto cada motivação sobe ou desce nestes dias. | estado atual, `phases.toml` |
| Regulação | Firmeza, impulsividade e gosto pelo risco nestes dias. | estado atual, `phases.toml` |
| Vínculos | O que sente por cada pessoa, em cada direção. | `rel` e `bond` |
| Recuperação | Apoio recebido, descanso, arrependimento, limites cumpridos. | `phases.py` |

O estado só age na vida privada: procurar alguém, responder a alguém, aproximar-se. Trabalho, contas e deveres leem a ficha. Por isso a médica é a mesma nas oito situações (T16).

## Os oito estados

| Estado | O que muda, somado à ficha |
|---|---|
| No comando | nada |
| Inquietação | aventura +0,16; autonomia +0,08; conforto −0,06; impulsividade +0,10; risco +0,10 |
| Vontade de novidade | romance +0,24; aventura +0,24; segurança −0,14; impulsividade +0,18; risco +0,24; firmeza +0,08 |
| Vontade de ser vista | reconhecimento +0,30; romance +0,10; extroversão +0,10; firmeza +0,10; risco +0,10 |
| Recolhimento | romance −0,16; pertencimento −0,14; conforto +0,14; extroversão −0,14; risco −0,08 |
| Vulnerável e perto | afeto +0,22; romance +0,06; autonomia −0,10; emotividade +0,08 |
| Limite | autonomia +0,20; romance −0,06; firmeza +0,18; risco −0,10 |
| Amparo e descanso | afeto +0,10; conforto +0,10; impulsividade −0,06; emotividade −0,08 |

Um estado também pesa nos gestos, sempre multiplicado pelo que ela **já** sente por aquela pessoa. Com atração zero, a vontade de novidade soma zero. O programa recusa um estado que abra a porta para qualquer um.

## Como ela passa de um a outro

A cada seis horas, cada um dos outros sete estados tem uma chance de começar. A chance depende de tensão, dias iguais, solidão, um não recente, confiança, cansaço, trabalho, atenção recebida, insistência, apoio, apego, atração, arrependimento e lembranças. Quem acabou de mudar tende a ficar. Não há ordem escrita: de qualquer estado se pode ir a qualquer outro (T15).

O parâmetro de permanência é de 6,5 dias. Somadas todas as chances, ela muda na prática a cada quatro dias, em média (100 vidas de 90 dias). O parâmetro foi ajustado olhando só a duração dos estados em três vidas de 30 dias, antes de ver qualquer resultado de romance.

## O que as lembranças fazem, e o que não fazem

As lembranças difíceis aumentam a chance de recolhimento, de limite e, menos, de inquietação. **Não têm efeito nenhum sobre vontade de novidade ou vontade de ser vista.** Teste T05: apagar o peso delas não altera essas duas chances.

A outra leitura, em que lembrar aumenta a procura, existe só no ramo provisório `IR-H`. Está escrita como hipótese sobre esta personagem e fica desligada.

## Desejo alto não é problema

O modelo só aponta dificuldade quando três coisas acontecem juntas: gestos que lhe pesaram depois, com ao menos três repetições, e ao menos uma tentativa de parar entre eles. Desejo frequente sem arrependimento nunca conta (T17). É só leitura: não muda decisão nenhuma e não tem nome clínico.

## Raul

Começa com atração 0,20 da parte dela e 0,88 da parte dele. A dela pode crescer até 0,76, com atenção, admiração, posição, novidade, abertura dele, convívio, e mais nos dias em que ela quer novidade ou quer ser vista. Dinheiro não conta. Um encontro ruim não aproxima. Pode também não crescer nada. O que ele sente não entra na conta do que ela sente (T09).

## Ada

A atração entre as duas já existe no começo e não vem da história reservada: com ou sem aquelas lembranças, os valores iniciais são os mesmos (T04). Ada responde pelos próprios motivos. O estado de Íris não muda a resposta dela (T10).

## Limites

Um "não" segura quem o ouviu, desmarca o que estava combinado e não é encurtado por recado antigo nem por recusa posterior. Quem pôs o limite pode mudar de ideia e convidar (T11).

## O mecanismo serve para outros

`vits/story/phases.py` não cita Íris. Qualquer adulto da cidade pode receber um ritmo em `rhythms.toml`. Quem não tem ritmo funciona exatamente como antes. Hoje só ela tem.

## Limites do modelo

- Um estado por vez. Pessoas misturam estados; o modelo não.
- As chances e os tamanhos são calibração nossa. Nenhum estudo com pessoas os sustenta.
- O estado não muda o trabalho. É uma escolha da autora para esta personagem, não uma afirmação geral.
- Apoio reduz recolhimento e abre espaço para proximidade. O jogo não representa tratamento.
