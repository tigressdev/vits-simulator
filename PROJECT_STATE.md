# PROJECT_STATE — VITS Simulation Lab 0.2

Arquivo de continuidade. Leia primeiro ao retomar o trabalho.

## Fase atual
P6 — API local e interface (P0 a P5 concluídas).

## Concluído
- P0 Auditoria: originais em `legacy/v0.1` (hashes em `legacy/SHA256SUMS_v0.1.txt`), baseline em `reports/baseline_v01.json` (`scripts/audit_v01.py`).
- Pesquisa: `data/research/*.toml`, conferida por `scripts/verify_references.py`.
- P1 Núcleo: RNG por contador, distribuições, riscos de Weibull, agenda de eventos, relógio, snapshot, comandos e replay.
- P2 Personalidade, motivações, necessidades, decisão explicável.
- P3 30 Vits, vínculos dirigidos, memórias, conhecimento, 22 sementes narrativas (14 jogáveis).
- P4 Objetos com desgaste, livro-razão de partidas dobradas, dívidas, instituições solventes.
- P5 Comunidades, política, assembleias, votação, obra da ala norte, jogo do telhado.

## Decisões de arquitetura
- D1 Núcleo só com biblioteca padrão (Python >= 3.11). numpy, scipy, hypothesis e pytest só em desenvolvimento.
- D2 Eventos discretos em minutos inteiros; estado contínuo integrado em forma fechada; ler o estado nunca avança a física.
- D3 RNG por contador (SplitMix64) com fluxo por (semente, subsistema, entidade, dia).
- D4 Conteúdo autoral em TOML (`data/`); snapshots em JSON com soma de verificação.
- D5 Lite e Deep usam o mesmo estado; cada efeito do Deep é uma chave em `FEATURES`.
- D6 Servidor local com `http.server` (sem instalação); interface React/TS/Vite com `dist` incluído.
- D7 IDs imutáveis (`vit.ines`, `casa.valenca`); nome é só rótulo.

## Defeitos encontrados e corrigidos no caminho
- Obra da ala norte custava centavos em vez de coroas; Fundo do Mutirão agora é gasto em material.
- Impulsos guardados do Deep influenciavam escolhas no Lite.
- Necessidades lidas sem atualização em quatro pontos (impulsos, comparecimento, ajuda, fome em casa).
- Quem chegava cedo à assembleia ia embora antes do fim.

## Próximos passos
API e CLI; interface; experimentos EXP-01 a EXP-10; benchmarks; documentação; validação no navegador; ZIP.
