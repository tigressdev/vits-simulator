# VITS 0.1 • Porto da Lua
Primeiro pacote de Helen Borges | laboratório de simulação social

Descompacte. Abra **ABRIR.html** no navegador. Sem rede, instalação ou chave. No celular, use um navegador que execute JavaScript em arquivos locais. O arquivo abre sozinho.

1. Selecione Valença → Inês. Leia o que ela lembra de Davi. Toque em Seguir Davi. É a mesma noite? O jogador não sabe ainda.
2. Escolha Varela → Noa. Compare Lite e Deep até o dia 7. Leia “Como decidiu?”. Siga Tomás e veja a mesma dívida de outro ponto de vista.
3. Na semente 0, o placar Lite é 4 a 3 pela cooperativa. Em Deep, Davi sai do conjunto final de votantes e entram Tomás, Noa e Ivo. A concessão vence por 6 a 3. Escolhemos esta partida pela diferença. Veja resultados.txt para a série completa.

É um replay interativo de dois experimentos, sem comandos sobre os Vits. Ambos os modelos rodam localmente em Python. Online é o destino previsto do Deep. Nenhum servidor, conta, app nativo, LLM ou sincronização entregue aqui.

## Ordem de leitura
- PRODUTO.md — experiência, regras de design e critérios de avanço.
- PORTO.md — história, cenas e segredos. Contém spoilers.
- elenco.csv + perfis.csv — fichas editáveis em UTF-8, separador ponto e vírgula. Preserve a ordem do elenco, usada para casas e parentesco. Nomes únicos são chaves nesta versão.
- LAB.md — matemática, limites e protocolo.
- OPUS.md — prompt para a próxima iteração.

## Reproduzir
Python 3.10+ com biblioteca padrão. Testado com 3.12. Execute na pasta extraída.

    python lab.py lite 0 > lite.json
    python lab.py deep 0 > deep.json
    python check.py
    python build.py

Os dois primeiros comandos exportam estado final e histórico das ações. O último recompõe ABRIR.html a partir de modelo.html e dos dados. Para outra semente edite as chamadas init(0) em build.py e o rótulo em modelo.html. Não publique os JSON como saves de jogadores reais. Nenhum dado pessoal é necessário.
