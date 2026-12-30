# Diferenças entre os estudos locais e a `main`

Comparação feita com `git diff` a partir do ancestral comum `73ff987`. Nada foi copiado, fundido ou apagado.

| Branch local | Commits fora da `main` | Mexe no motor? | Conflito com a `main` |
|---|---|---|---|
| `research/v03-bridge` | 13 | Não. Só pastas `research/`, `docs/`, `tests/` próprias | Só `BRANCH_REGISTRY.md` |
| `research/v031-human-relationships` | 12 | Não na branch. O motor alternativo está em `research/v031/engine.patch` | 13 relatórios de `reports/v031/` têm o mesmo nome nos dois lados, com conteúdo diferente |
| `research/behavioral-validation` | 4 | Não. Auditoria científica da V0.2, 78 arquivos próprios | Só `BRANCH_REGISTRY.md` |

## Duas V0.3.1

Existem duas versões independentes da mesma revisão. A que está na `main` foi escrita no motor. A local foi aplicada como patch em uma cópia isolada, e o próprio estudo local concluiu que não convinha integrá-la inteira.

| Assunto | `main` | Estudo local | Usado na V0.4 |
|---|---|---|---|
| Atração aprendida | `plastic.py`, com causas somadas | `learning.py`, com regra de amizade a refazer | `main` |
| Prestígio | `standing.py` | `standing.py` diferente | `main`, com pisos novos |
| Papéis na lembrança | `roles.py` | `registry.py` | `main`, estendido |
| Apoio financeiro | dentro de `standing.py` | `support.py` | `main` |

Escolha técnica, não autoral: a V0.4 parte da `main` porque o kit pede e porque duplicar os sistemas quebraria a regra de não ter subsistema repetido. O estudo local continua guardado, inteiro.

## Aproveitado dos estudos locais

Só achados, nenhum código: a necessidade de um caminho claro de desgaste do desejo e a separação entre avanço romântico e contato comum. Nas rodadas da ponte, 56% dos atos marcados como românticos não eram avanços.

## Riscos ao integrar a V0.4

- `moves.py`, `plastic.py` e `clocks.py` mudaram em pontos próximos de regras antigas. As assinaturas em `tests/data/story_digests.json` acusam qualquer desvio com as chaves desligadas.
- Vidas salvas antes da V0.4 abrem com o aviso de que o conteúdo mudou, porque há parâmetros e arquivos novos. A simulação delas segue igual.
- Ligar uma chave no meio de uma vida salva vale dali em diante. O passado não é recalculado.
- Se a branch `research/v031-human-relationships` for integrada um dia, os 13 relatórios de mesmo nome precisam ir para outra pasta.

## Como voltar atrás

Tudo da V0.4 nasce desligado, então há três níveis, do mais leve ao mais completo:

1. **Desligar uma peça:** tirar o código dela da lista de cenários, por exemplo `V4-E`. As outras continuam.
2. **Desligar a V0.4:** usar a cidade sem nenhum `V4-` nem `P4-`. As vidas da V0.2, da V0.3 e da V0.3.1 saem iguais às de antes. `tests/test_v04.py` confere a V0.3 e a V0.3.1 a cada rodada; a V0.2 foi conferida à parte, nesta máquina.
3. **Desfazer a integração:** se a branch já tiver entrado, `git revert` do commit de integração. Nenhum arquivo de dados antigo foi removido ou renomeado, então não há migração para desfazer.

Vidas salvas com a V0.4 ligada guardam a lista de cenários. Elas não abrem em uma versão sem esses cenários. Exporte antes o que quiser guardar.
