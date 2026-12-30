# Íris Prado: atualização do cânone

Este documento trata de violência sexual, sem descrevê-la. A história é de ficção.

Origem: atualização autoral de Helen Borges, incorporada em 29/12/2026 na branch `feature/v03-romance-story-lab`.
Situação de cada item: **IMPLEMENTADO** (está no jogo), **TESTADO** (há teste automático que passou), **PROVISÓRIO** (proposta da equipe, à espera da autora), **NÃO TESTADO**.

## O que a autora corrigiu

Íris não é só prudente. É uma médica de 31 anos, disciplinada e competente, com vontade forte de escolher a própria vida. Em certos períodos quer novidade, desejo e admiração; em outros se recolhe, põe limites ou se aproxima. As duas coisas são dela ao mesmo tempo. Nenhuma cancela a outra.

## A ficha, antes e depois

| Valor (0 a 1) | Antes | Agora | Quem decidiu |
|---|---|---|---|
| Autonomia | 0,46 | 0,68 | direção: autora; número: equipe |
| Reconhecimento | 0,26 | 0,36 | direção: autora; número: equipe |
| Romance | 0,32 | 0,48 | direção: autora; número: equipe |
| Aventura | 0,12 | 0,32 | direção: autora; número: equipe |
| Afeto | 0,44 | 0,50 | direção: autora; número: equipe |
| Segurança | 0,92 | 0,84 | equipe |
| Firmeza | 0,54 | 0,64 | direção: autora; número: equipe |
| Gosto pelo risco | 0,10 | 0,26 | direção: autora; número: equipe |
| Impulsividade | 0,10 | 0,18 | equipe |
| Disciplina | 0,90 | 0,90 | mantida |
| Competência | 0,78 | 0,78 | mantida |

Reconhecimento era 0,12 na versão 0.2 e já tinha subido para 0,26 na 0.3. A orientação dela não mudou e não depende de nada desta página.
Arquivo: `data/story_v03/approved/people.toml`. **IMPLEMENTADO, TESTADO** (T06, T13, T16).

## A história reservada

O motor guarda seis respostas separadas para o mesmo acontecimento (`data/story_v03/approved/testimonies.toml`).

| Pergunta | O que está registrado | Situação |
|---|---|---|
| O que aconteceu | Ela reconheceu o pai biológico num atendimento, com outro sobrenome. Ele a convidou para jantar. Ela bebeu para tentar controlar a ansiedade. Naquela noite ele a violentou. Ela era adulta, não consentiu e não tinha como consentir. | cânone da autora |
| O que ela lembra | O convite, a bebida, acordar. Do meio, pedaços. | cânone da autora |
| O que ela conclui | Que foi violentada, e que foi ele. | **PROVISÓRIO** |
| Quem confirma | Ninguém. | **PROVISÓRIO** |
| O que ela não conta | Tudo. Nem à mãe, nem ao irmão, nem a Ada. | **PROVISÓRIO** |
| O que ela sente | Raiva, uma vergonha que sabe não ser dela, necessidade de escolher onde senta. | **PROVISÓRIO** |

As lacunas ficam lacunas. O texto da lembrança diz que há pedaços e não diz quais. O narrador não completa, nenhuma cena mostra a noite e a interface do jogo troca o texto da lembrança por uma frase curta.

A data exata também é **PROVISÓRIA**: cerca de dois anos e meio antes do início, pouco depois do atendimento.

## Regras que não dependem do que os personagens sabem

1. Parentes biológicos até três gerações nunca formam par. Vale na decisão, na história escrita e em qualquer proposta futura. **TESTADO** (T03).
2. O pai de Íris não é personagem ativo. Não há gesto, atração nem laço que o alcance. **TESTADO** (T03).
3. A história reservada não vira fofoca, pista, desabafo automático nem assunto de outro personagem. **TESTADO** (T02).
4. Orientação e história são campos separados, sem ligação no código. **TESTADO** (T04).

## Cenas revistas

- `segundo_sobrenome`: a carta que Íris escreve e não manda agora é para a mãe. Antes podia ser lida como carta ao pai.
- `voz_em_la_menor`: quando Luca pergunta da voz do pai, Íris responde "Essa eu não vou te emprestar".
- `a_parte_que_cabe` (nova, **PROVISÓRIA**): num estado de proximidade, e com alguma intimidade construída, Íris pode dizer a Ada que houve uma noite e que não vai contar qual. Ada não fica sabendo o que foi. Pode ficar em silêncio ou dizer que não sabe cuidar disso sozinha.

## O que continua em aberto

- Se Íris um dia conta, a quem e quanto. Nunca contar é um final possível.
- Se o pai volta a aparecer na história.
- Se a mãe, Bia, chega a desconfiar.
- A leitura emocional e a lista de lacunas, que a equipe propôs.
- Raul, Ada ou ninguém: nenhum desfecho foi escolhido.
- O ramo N-G, de Nina, segue provisório.
