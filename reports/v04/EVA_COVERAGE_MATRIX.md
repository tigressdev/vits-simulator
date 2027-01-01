# Eva: o que o motor já representa

Este arquivo cobre o addendum. O dossiê dos episódios 1 a 8, mais recente, está em [EVA_DOSSIER_MATRIX.md](EVA_DOSSIER_MATRIX.md), e a numeração EVA-01 a EVA-20 é a dele.

Análise do addendum autoral, feita sobre o commit `68a24f0`. O estado do motor (commit, parâmetros e conteúdo) está em `ENGINE_STATE.json`.

**Já existe**: representável sem mudar nada. **Calibrar**: o mecanismo existe, e a força ou o ritmo é escolha. **Faltava**: exigiu código novo, atrás de uma chave desligada por padrão. **Não coberto**: continua fora.

## Requisitos

| § | Requisito | Mecanismo atual | Situação | O que falta |
|---|---|---|---|---|
| 1 | Reconhecimento e visibilidade | motivação `reconhecimento`; atenção como dimensão própria do interesse | Já existe | |
| 1 | Prazer em despertar interesse | atenção recebida; leitura "uma vitória pessoal" de uma cena | Já existe | A leitura não diz qual foi o prazer |
| 1 | Curiosidade intelectual e social | motivações `conhecimento` e `aventura`; `fascination` por casas | Já existe | O fascínio por uma casa só está escrito em cenário |
| 1 | Sensibilidade a prestígio | `status_layer`, com limiares na V0.4 | Calibrar | O peso para Eva é decisão da autora |
| 1 | Experimentar a própria influência | iniciativa, resposta do outro e lembrança do resultado | Já existe | |
| 1 | Atração física e emocional separadas | química (V4-Q) e vínculo em dimensões distintas | Já existe | |
| 1 | Validação sem dependência total | ausência sentida: saudade, falta de atenção, alívio ou nada | Já existe | |
| 1 | Competência e autonomia profissional | projeto pessoal, trabalho e estudo | Já existe | Nada ligava isso ao convívio. Ver §6 |
| 1 | Rever admiração diante de contradição ética | saber de um dano só mexia com quem era a vítima | Faltava | `carry.revise` |
| 2 | Mentoria sem romance obrigatório | conversa, admiração e confiança, com abertura a mulheres separada | Já existe | |
| 2 | Presente não é dívida afetiva | presente e dinheiro não ensinam atração; favor pequeno não deixa dívida | Já existe | |
| 2 | Memórias diferentes da mesma cena | fato imutável e uma leitura por pessoa (V4-M) | Já existe | Sete leituras gerais. "Desejada", "compreendida" e "tratada como adulta" não têm nome próprio |
| 2 | Beatriz atraída que preserva limites | sentir, querer e agir são contas separadas | Já existe | |
| 3 | Gesto não é vínculo nem consentimento futuro | cada passo pede acordo de novo; o vínculo só muda por passo aceito | Já existe | |
| 3 | Intensidade diferente de durabilidade | intensidade da lembrança, esquecimento e consolidação do interesse | Já existe | |
| 3 | Hesitar por idade, família e posição | peso da diferença de idade (V4-A) e exposição | Calibrar | O peso é escolha |
| 4 | Atrações simultâneas | cada interesse é um registro independente | Já existe | |
| 4 | Eva não é irresistível | presença muda a chance de ser notada, não a resposta | Calibrar | O laboratório mede quantos continuam indiferentes |
| 5 | Prestígio diferente de química | admiração, respeito, confiança, afeto e atração em colunas separadas | Calibrar | Admiração ainda alimenta a atração em quem já pode se atrair. Além disso, quem gosta muito de reconhecimento e tradição se atrai um pouco por prestígio. Para a Eva atual esse peso é zero |
| 5 | Reconhecimento vira autoconfiança, sem atração | a confiança era só um humor passageiro | Faltava | `carry.daily` |
| 6 | Experiência → lembrança → confiança → iniciativa → consequência | os elos existiam soltos | Faltava | `carry.py`, para qualquer adulto |
| 6 | Porto Vivo | projetos pessoais com nome e motivações | Não coberto | Só a autora cria o arco. O mecanismo funciona com o dossiê da estação, que já é cânone |
| 7 | Discordar de quem se deseja | debate, confronto e mágoa independem da atração | Já existe | |
| 7 | A admiração cai e a atração não some junto | | Faltava | `carry.revise` não toca na atração |
| 7 | Mentor paternalista; oportunidade contra valores | | Faltava | Oferta com condição, que pode ser recusada |
| 7 | Proteger terceiros e perder contatos | recusar custa admiração e confiança por quem ofereceu | Não coberto | Não existe a ação "defender alguém" com custo profissional próprio |
| 7 | A mesma informação lida de quatro jeitos | justiça, honestidade e afeto de cada um | Faltava | `carry.revise` |
| 9 | Registrar o motivo real de cada decisão | registro completo das escolhas de uma pessoa | Já existe | Ligado só para Eva no laboratório |

## O mecanismo novo, `V4-R`

1. À noite, cada adulto relê as horas do dia com quem admira e não mora com ele. Conta uma hora por pessoa e por dia, a que mais pesou. Só contam lembranças vividas. Horas românticas, presentes e dinheiro ficam de fora.
2. O que foi bom deixa confiança, e o que foi crítica tira. Sem repetição, ela some em cerca de dois meses. Uma pessoa sozinha dá no máximo um quarto da confiança possível.
3. A confiança pesa um pouco mais na vontade de trabalhar no próprio projeto, estudar ou fazer campanha.
4. Quando o projeto chega à metade ou ao fim, alguém de fora da casa que **já respeite** a pessoa, e tenha uma posição que permita abrir portas, pode oferecer uma oportunidade. Há no mínimo 25 dias entre duas ofertas para a mesma pessoa. Às vezes ela vem com condição.
5. A pessoa aceita ou recusa conforme dinheiro, reconhecimento, admiração, autonomia e valores.
6. Se ninguém aparece, isso também fica registrado.

O módulo não cita nenhum personagem e não lê nem altera atração. Os testes conferem as duas coisas.

## Divergência entre o addendum e o cânone

O addendum fala na **oficina de Vera**. No cânone, Vera é caixa e analista de crédito do Banco da Lua, e a única oficina da cidade é a de Otávio. Nada foi alterado. O cenário de dilema usa a gráfica de Célia como terceira parte, e a pergunta está na fila de aprovação.
