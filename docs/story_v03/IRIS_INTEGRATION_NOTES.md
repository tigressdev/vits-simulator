# Íris Prado: integração com a pesquisa independente

Outra sessão pesquisa a psicologia de Íris em separado. Esta branch cuida do cânone e do motor. Nenhuma das duas grava na pasta da outra.

## Fronteira

| Assunto | Quem cuida |
|---|---|
| Cânone, fatos, orientação, quem sabe o quê | só a autora, por esta branch |
| Mecanismo dos estados e testes T01 a T17 | esta branch |
| Bateria grande de experimentos e calibração | pesquisa independente |
| Aceitar uma calibração | a autora, depois de ler o relatório |

Em 29/12/2026 a branch da pesquisa não aparecia no repositório remoto. Nada dela foi lido, alterado ou integrado.

## Como entregar uma proposta

1. Copie `data/story_v03/proposals/exemplo.toml` e troque os valores. Preencha fonte e evidência.
2. Confira:

```
python -m vits.story.patch caminho/da/proposta.toml
python -m vits.story.patch caminho/da/proposta.toml --days 7
```

O primeiro comando mostra cada valor antes e depois. O segundo também roda vidas pareadas, com e sem a proposta. Nenhum dos dois grava nada. A proposta só existe dentro daquele processo.

3. A integração é uma edição feita por uma pessoa, em um commit próprio.

O programa recusa proposta sem fonte, sem evidência, com campo desconhecido ou que quebre uma regra da história. Se ela mexer em fato, orientação, laço, lembrança ou em quem sabe de um segredo, o relatório avisa que depende de Helen.

## O que uma calibração pode mudar

- `person`: traços e motivações de alguém
- `phase`: quanto um estado soma
- `rhythm`: duração, chances e o que as aumenta
- `awakening`: teto e velocidade da atração que pode crescer
- `params`: coeficientes gerais

## Ramos de comparação

| Ramo | Serve para |
|---|---|
| `CF-IR0` | Íris como era antes da correção |
| `CT-IR1` | ficha nova, sem estados |
| `CT-IR2` | tudo igual, sem o peso daquelas lembranças |
| `IR-H` | hipótese em que lembrar aumenta a procura (**PROVISÓRIO**) |
| `IR-A` a `IR-F` | cenários controlados que já existiam; continuam válidos |

Antes da correção dos limites, `CF-IR0` repetiu quatro vidas de 30 dias (sementes 0 a 3), gravadas com a versão anterior, sem diferença nos vínculos. Depois da correção ele muda, porque a correção vale para todos.

## Partidas salvas

Uma partida da 0.3 salva antes desta mudança abre e segue sem estados. A ficha antiga fica com a partida (T14). Partidas da 0.2 não mudam: as dez assinaturas do motor continuam iguais.

## Defeito encontrado pelos testes

Nas cenas, um limite prendia quem dizia não e deixava livre quem tinha ouvido. Foi corrigido no commit `bc38eb3`. Das 802 vidas já gravadas, 736 tinham ao menos uma cena dessas, então os experimentos de romance recomeçaram do zero. Os resultados antigos não são usados nos relatórios.
