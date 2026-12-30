# Riscos de integração

## Dois ambientes, duas implementações

Este trabalho partiu da linha local da V0.3. O outro laboratório trabalha no snapshot `2448610`, branch `research/v03-bridge`, com estudos de Íris e Eva.

- Essa branch não existe no repositório remoto, e não a li. **Não sei o que ela mudou.**
- Os braços de Eva daqui não são os doze de lá. Os nomes podem coincidir e as condições não.
- A queda de 26% relatada lá é compatível com a daqui (24,9%). Não é confirmação do mesmo caso.
- Enquanto Íris e Eva não forem reconciliadas entre os dois, nenhum resultado de um deve substituir o do outro.

**Proposta:** comparar primeiro parâmetros e fichas, depois rodar um cenário comum nos dois com as mesmas sementes, e só então escolher. A escolha é da autora.

## Riscos técnicos

| Risco | Tamanho | O que protege |
|---|---|---|
| Ligar uma chave muda a cidade toda já no primeiro dia, porque o sorteio depende de cada registro | certo | comparar médias de muitas vidas, nunca uma semente com a outra |
| Jogo salvo com a regra atual e aberto com a nova | médio | a atração aprendida começa do valor já salvo; falta testar em jogo longo |
| Interesse percebido em excesso, quase todo sobre Tomás | alto | manter `status_layer` desligada até calibrar |
| Obrigação aberta por favor pequeno: 37 por vida ao fim de sessenta dias | alto | idem |
| Mais tempo de cálculo: 16% no modelo completo | baixo | quase todo vem de papéis e prestígio, não da atração |
| Conflito de arquivos em `moves.py`, `echo.py`, `overlay.py` e `parameters.toml` | médio | patch separado, revisão antes de aplicar |

## Riscos de história

- Noa deixa de se atrair por Tomás em 6 de 10 vidas de sessenta dias e em 18 de 30 vidas de noventa, no modelo completo. Se o casal deve resistir na maioria, a regra está dura demais com ele.
- Papéis das lembranças são leitura da equipe.
- Os cenários de Eva não são cânone. O bloqueio por idade entre ela e Otávio continua, e Eva continua com 19 anos.
