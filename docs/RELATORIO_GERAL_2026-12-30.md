# VITS: o que foi feito, o que foi constatado e o que decidir

30 de dezembro de 2026. Cobre a V0.2, a V0.3 e a revisão V0.3.1.

## Resumo

- **A cidade funciona.** Trinta pessoas vivem, trabalham, se aproximam e guardam segredos, sem modelo de linguagem e com reprodução exata por semente.
- **A V0.3 quase terminou.** As treze histórias rodam. Das condições previstas, faltam 23, entre elas parte dos testes sobre Tomás e sobre boatos.
- **A V0.3.1 está pronta para revisão e desligada.** A atração nova nasce e acaba com motivo, mas guarda pouco do que aprende. Recomendo calibrar antes de ligar.
- **O que mais espera por você:** sete decisões, na última parte.

Para ver tudo em um lugar só, abra `VITS_LABORATORIO_COMPLETO.html`. Funciona sem internet e sem servidor.

Cada afirmação tem uma origem. *Observado* aconteceu em vidas simuladas. *Calculado* veio de conta ou de roteiro imposto. *Programado* é regra escrita. Os números descrevem este modelo, não pessoas. Não há validação psicológica nem clínica.

---

## 1. O que foi desenvolvido

### V0.2: a base

- Motor de eventos em minutos, com 30 pessoas, cinco famílias, economia, política, comunidades, cenas e memória.
- Dois modos, Lite e Deep. Servidor local e interface em React.
- Experimentos EXP-01 a EXP-10 e EXP-S completos.
- Cálculos em lote na CPU e na GPU. A GPU é opcional, e a CPU continua sendo a referência. Diferença máxima entre as duas: 9,6e-14 em precisão dupla e 9,5e-05 em simples.

### V0.3: romance, memória e histórias

- **Relações com dezesseis medidas**, entre elas atração, confiança, apego, compromisso, ciúme, cicatriz e medo de perder.
- **Memórias com dois lados, segredos e boatos.** Ninguém sabe de nada sem um caminho possível até a informação.
- **Treze histórias**, de A a M, com cenas, ramos e contrafactuais.
- **Íris atualizada** conforme seu pedido: oito estados passageiros, ficha nova, lembranças em pedaços e nenhum diagnóstico.
- **Proteções:** romance só entre adultos que podem recusar. Idade e parentesco verdadeiro bloqueiam, mesmo quando ninguém sabe do parentesco.
- **Comparação de duas vidas** lado a lado no laboratório, na API e no terminal.
- **Páginas:** Crônicas com treze relatos, relatório de quinze experimentos, laboratório de Íris e revisão da autora.

### V0.3.1: a revisão das relações

Tudo aqui tem chave própria e começa desligado.

| Peça | O que faz |
|---|---|
| Atração aprendida | Separa predisposição, impressão passageira e o que a convivência ensinou |
| Ambição sem supressão | Um desejo forte deixa de apagar os outros por conta de matemática |
| Papéis nas lembranças | Diz quem fez o quê, em vez de reagir ao nome de quem aparece |
| Dinheiro e prestígio | Separa segurança, prestígio, ambição, obrigação e interesse percebido |
| Classes de ação | Distingue contato, iniciativa, aceite, recusa, limite e afastamento. Só mede |

Aceitar dinheiro ou presente não ensina atração. Entre Eva e Otávio, o romance continua impossível.

---

## 2. Como foi testado

**Suíte completa: 573 testes, nenhuma falha**, na versão que reúne a V0.3 e a V0.3.1.

| Rodada | Vidas | Problemas de integridade |
|---|---|---|
| V0.3, até agora | 2.299 | 0 |
| V0.3.1, 20 versões de 60 dias | 200 | 0 |
| V0.3.1, confirmação de 90 dias | 90 | 0 |

- Com as chaves da V0.3.1 desligadas, dez assinaturas da V0.2 e quatro vidas da V0.3 saíram idênticas.
- **Limites respeitados:** em 16 vidas de 60 dias com o modelo completo, foram postos 44 limites, e nenhum foi ultrapassado.

---

## 3. O que foi constatado na V0.3

Em geral, 100 vidas no cenário neutro e 30 ou 60 em cada ramo. Intervalos de 95% entre colchetes.

### Os casais

- **Raul e Yara resistem.** Nenhuma separação em 100 vidas, e reconciliação em 6%. Quando Raul descobre o caso e o apego é fraco, eles se separam em 11 de 30.
- **Raul quer Íris, mas o apego é com Yara.** Atração de 0,85 por Íris e 0,46 por Yara; apego de 0,24 e 0,94.
- **Noa se atrai por Tomás sem confiar nele.** Atração de 0,54 e confiança de 0,09. Sem a dívida, a confiança sobe 0,27. Sem a história com Gael, sobe 0,29. Tirar as duas quase não soma.
- **Nina escolhe de verdade.** Aos 60 dias: Cauê em 39 vidas, ninguém em 21, mais de uma pessoa em 21, Luca em 19. Se ela já tivesse a loja, Luca aparece em 20 de 30.
- **Amália e Téo recomeçam em 43% das vidas.** Com cartas durante décadas, em todas. O que houve na noite da queda continua sem resposta.
- **Quem se dá bem tem pouca cena própria.** Ivo e Marta têm 0,72 de satisfação e quase nenhum acontecimento.

### Íris

- Muda de estado cerca de 21 vezes em 90 dias e passa 18% do tempo no comando.
- **Íris e Ada se beijam em 100 de 100 vidas.** Uma relação que nunca falha rende pouca história.
- A atração por Raul fica em 0,22, contra 0,21 na ficha antiga. **A possibilidade de se intensificar, que você pediu, só aparece nos ramos:** +0,31 no de apego a Raul e +0,27 no de risco e validação.
- O modelo não liga o que ela sofreu à orientação, ao desejo ou ao risco.

### A cidade

- **Boatos:** nascem 3,8 histórias falsas por vida em 60 dias, que viram 10,9 crenças falsas e 0,2 acusação injusta.
- **Orientação não muda caráter.** Trocar gênero e orientação de toda a cidade deu, em 10 de 10 casos, exatamente os mesmos dez dias.
- **O pai de Sol quase nunca é descoberto** em 60 dias. A história F anda devagar demais para esse prazo.
- **Previsibilidade:** Ivo e Yara, Gael e Noa, Ivo e Marta terminam do mesmo jeito em 90% das vidas ou mais.

---

## 4. O que foi constatado na V0.3.1

### Os cinco problemas da auditoria

| Problema | Situação |
|---|---|
| Atração presa ao valor inicial | Confirmado. O valor habitual puxava tudo de volta |
| Falta de dinheiro, prestígio e ambição | Confirmado |
| Ambição apaga outros valores | Confirmado. Eva perde 24,9% de justiça e autonomia |
| Lembranças mudam a opinião sobre a pessoa errada | Confirmado em 19 opiniões |
| Medidas de iniciativa imprecisas | Confirmado nas medidas, não no motor |

### Resultados

- **A atração agora acaba.** Em 30 vidas de 90 dias, a regra atual não encerrou nenhum interesse. O modelo completo encerrou 40, sendo 18 de Noa por Tomás.
- **E nasce.** Davi por Ada em 13 vidas, contra 2. Téo por Lídia em 16, contra 3. Ninguém foi correspondido.
- **Surgiu um par que ninguém escreveu.** Em 1 de 30 vidas, Cauê e Marta passaram de zero a pouco mais de 0,30, por convivência. Marta é casada com Ivo, e o registro não traz nenhum gesto entre os dois.
- **Íris e Raul não se aproximaram.** A dela ficou em 0,18, e a dele caiu de 0,85 para 0,76.
- **Eva ambiciosa volta a criar.** Sem a supressão, recupera cerca de 17 minutos por dia. O tempo cívico não volta.
- **Eva e o dinheiro dos estudos,** em 10 vidas cada: recusou o do pai em 7, aceitou o do edital em 7, recusou o de Otávio em 5 e pediu contrato em 4.

### O que não deu certo

1. **Persistência insuficiente.** No laboratório, um mês bom seguido de 60 dias sem contato deixa 0,02 de atração a mais. A regra atual deixa 0,06.
2. **Interesse percebido em excesso.** Cerca de 57 registros por vida em 90 dias. Em dez vidas de 60 dias, 85% eram sobre renda, e Tomás era o alvo mais comum.
3. **Obrigações em excesso.** Cerca de 43 abertas por vida, por favores pequenos.
4. **Explicações repetitivas.** Quando a atração sobe, a causa principal é quase sempre "convívio".
5. **Dois coeficientes sem teste.** Nenhum roteiro do laboratório exercita `pull_reversal` e `pull_shock`.

### A resposta à sua pergunta

As pessoas conseguem mudar de sentimento pela experiência sem perder coerência? **Em parte.** Elas mudam, com motivo registrado e sem saltos absurdos. Ainda perdem mais facilmente do que consolidam.

---

## 5. Erros encontrados no caminho

- **Limites presos à pessoa errada (V0.3).** Afetava 736 de 802 vidas já gravadas. Corrigido, e tudo rodou de novo.
- **Dinheiro ensinava atração (V0.3.1).** Contrariava sua regra. Os experimentos foram interrompidos, corrigidos e recomeçados.
- **Mágoa antiga contava como decepção nova (V0.3.1).** Zerava a atração de Noa em 45 dias. Corrigido.
- **Relatos com afirmações sem registro.** Os de C e H foram corrigidos depois de conferir a vida inteira.

---

## 6. O que falta

- 23 condições da V0.3: ramos YI-D a YI-G, combinações de L e K, impulsos, boatos, memória e a personalidade de Tomás.
- Crônicas, relatório e revisão da autora precisam ser gerados de novo quando elas terminarem.
- Trechos de exemplo por ramo na página de revisão.
- EXP-11 a EXP-16 completos. Hoje só existe a versão curta.
- Teste da interface no navegador, versão nova e pacote ZIP da V0.3.
- Testar jogos salvos ao longo de meses.
- Comparar com o outro laboratório (`research/v03-bridge`). Essa branch não está no GitHub, e não a li.

---

## 7. Próximas decisões

### Precisam de você agora

1. **Atração aprendida: calibrar antes de ligar?** Recomendo que sim. O ajuste é aumentar o que um mês bom deixa no sentimento habitual e repetir a confirmação.
2. **Papéis nas lembranças: ligar?** Recomendo que sim, depois que você ler `data/story_v03/memories/v031_papeis.toml`. Corrige um defeito que já existe.
3. **Ambição sem supressão: inteira ou pela metade?** Inteira, nada é apagado, mas o impulso total de Eva sobe 33%. Pela metade, justiça e autonomia caem 14%, e o total sobe 14%.
4. **Dinheiro e prestígio: recomendo manter desligado.** Exagera na frequência e pode virar melodrama.

### De história

5. **Noa pode desistir de Tomás na maioria das vidas?** No modelo novo, foram 18 de 30.
6. **Íris, no cenário neutro:** a atração por Raul deve poder crescer mais? Ada deve poder dar errado?
7. **Orientação de Bia, Célia, Lídia e Rosa.** Sem ela, nenhuma das quatro começa um romance.

### Podem esperar

- Malu nasceu logo depois do caso da passarela. É coincidência ou pista?
- Treze vínculos estão escritos em um sentido só. Intenção ou esquecimento?
- Os cinco financiamentos de Eva viram história ou ficam como experimento?
- Os ramos da V0.3: use a aba "Revisão da autora". Ela guarda o rascunho no navegador e exporta em Markdown ou JSON.

### Ordem que sugiro

1. Você responde às decisões 1 a 4.
2. Eu calibro a persistência e o interesse percebido e repito a confirmação.
3. Terminam as 23 condições, e as páginas são geradas de novo.
4. Você decide os ramos na revisão da autora.
5. Só então algo entra no jogo.

---

## 8. Onde está cada coisa

| Arquivo | Conteúdo |
|---|---|
| `VITS_LABORATORIO_COMPLETO.html` | As cinco páginas em abas |
| `reports/v031/` | Auditorias, resultados, riscos e decisões da V0.3.1 |
| `reports/v03/` | Dados dos experimentos da V0.3 |
| `stories/v03/` | Trajetórias, contrafactuais e relatos |
| `docs/v03/` | Documentação da camada de histórias |
| `vits/story/` | Código das relações e da V0.3.1 |

O repositório é público, e a história de Íris está nele, sem descrição da violência. O que ela conclui, sente e guarda sobre o episódio ainda é provisório.
