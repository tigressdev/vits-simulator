# Registro das rodadas

Cada linha é um arquivo de vidas simuladas. O tempo soma todas as vidas; com quatro processos, o relógio andou cerca de um quarto disso. O comando inteiro, as chaves e a soma de verificação completa estão em `RUN_LOG.json`. Os arquivos ficam em `.cache/`, fora do repositório, e podem ser refeitos com o comando no commit indicado.

A semente faz a vida: o mesmo commit, as mesmas chaves e a mesma semente dão a mesma vida.

| Fase | Versão | Commit | Sementes | Vidas | Dias | Tempo somado, em s | Vidas com problema | SHA-256, início |
|---|---|---|---|---|---|---|---|---|
| Matriz | `V03` | `68a24f0` | 0 a 11 | 12 | 60 | 536 | 0 | `33476f7cb4b1` |
| Matriz | `V031` | `68a24f0` | 0 a 11 | 12 | 60 | 622 | 0 | `265779b55f40` |
| Matriz | `so-L` | `68a24f0` | 0 a 11 | 12 | 60 | 617 | 0 | `af27aa36ed3b` |
| Matriz | `so-C` | `68a24f0` | 0 a 11 | 12 | 60 | 617 | 0 | `152c3f417209` |
| Matriz | `so-Q` | `68a24f0` | 0 a 11 | 12 | 60 | 664 | 0 | `8777f5baafc7` |
| Matriz | `so-E` | `68a24f0` | 0 a 11 | 12 | 60 | 570 | 0 | `27ed9e50c7b0` |
| Matriz | `so-I` | `68a24f0` | 0 a 11 | 12 | 60 | 620 | 0 | `a7b995dcce43` |
| Matriz | `so-M` | `68a24f0` | 0 a 11 | 12 | 60 | 620 | 0 | `9cdafc46e54b` |
| Matriz | `so-A` | `68a24f0` | 0 a 11 | 12 | 60 | 572 | 0 | `92d9017809b8` |
| Matriz | `so-O` | `68a24f0` | 0 a 11 | 12 | 60 | 566 | 0 | `938226ebf08b` |
| Matriz | `so-S` | `68a24f0` | 0 a 11 | 12 | 60 | 602 | 0 | `6c7727e474b4` |
| Matriz | `so-T` | `68a24f0` | 0 a 11 | 12 | 60 | 563 | 0 | `423025b87a3e` |
| Matriz | `so-F` | `68a24f0` | 0 a 11 | 12 | 60 | 563 | 0 | `3640eb929c12` |
| Matriz | `convivio` | `68a24f0` | 0 a 11 | 12 | 60 | 564 | 0 | `ca58ef9adb0c` |
| Matriz | `TUDO` | `68a24f0` | 0 a 11 | 12 | 60 | 660 | 0 | `5d004a561fa8` |
| Matriz | `sem-C` | `68a24f0` | 0 a 11 | 12 | 60 | 577 | 0 | `40873aa651ec` |
| Matriz | `sem-Q` | `68a24f0` | 0 a 11 | 12 | 60 | 572 | 0 | `b30b88e97f9b` |
| Matriz | `sem-E` | `68a24f0` | 0 a 11 | 12 | 60 | 574 | 0 | `5e7e1ce79d46` |
| Matriz | `sem-I` | `68a24f0` | 0 a 11 | 12 | 60 | 573 | 0 | `db1cbf9ff276` |
| Matriz | `sem-M` | `68a24f0` | 0 a 11 | 12 | 60 | 571 | 0 | `348bff2ce1e6` |
| Matriz | `sem-A` | `68a24f0` | 0 a 11 | 12 | 60 | 569 | 0 | `7d207da628cc` |
| Matriz | `sem-O` | `68a24f0` | 0 a 11 | 12 | 60 | 570 | 0 | `c3f41ad19df1` |
| Matriz | `sem-S` | `68a24f0` | 0 a 11 | 12 | 60 | 589 | 0 | `07cc6736fb39` |
| Matriz | `sem-T` | `68a24f0` | 0 a 11 | 12 | 60 | 571 | 0 | `214b5012bf26` |
| Matriz | `sem-F` | `68a24f0` | 0 a 11 | 12 | 60 | 574 | 0 | `403c0a285e49` |
| Matriz | `N5` | `68a24f0` | 0 a 11 | 12 | 60 | 580 | 0 | `bb86e776da4c` |
| Matriz | `P-JANTAR` | `68a24f0` | 0 a 11 | 12 | 60 | 571 | 0 | `66c6b2771e42` |
| Matriz | `P-LUCA` | `68a24f0` | 0 a 11 | 12 | 60 | 573 | 0 | `106d9c2a19cd` |
| Matriz | `P-EVABEA` | `68a24f0` | 0 a 11 | 12 | 60 | 577 | 0 | `74f73f894960` |
| Confirmação | `V03@confirma` | `68a24f0` | 100 a 139 | 40 | 60 | 1737 | 0 | `b3c744723697` |
| Confirmação | `V031@confirma` | `68a24f0` | 100 a 139 | 40 | 60 | 1927 | 0 | `af16552f85e1` |
| Confirmação | `TUDO@confirma` | `68a24f0` | 100 a 139 | 40 | 60 | 1982 | 0 | `7f2cf7e6db80` |
| Confirmação corrigida | `TUDO@exato` | `d786de2` | 100 a 139 | 40 | 60 | 1964 | 0 | `3e87cd071672` |
| Laboratório de Eva | `V031` | `576ee69` | 200 a 215 | 16 | 90 | 1209 | 0 | `a5ad86cc24ae` |
| Laboratório de Eva | `V04` | `d786de2` | 200 a 215 | 16 | 90 | 1252 | 0 | `260cea5dec7e` |
| Laboratório de Eva | `R` | `d786de2` | 200 a 215 | 16 | 90 | 1790 | 0 | `aa5e29fffbd5` |
| Laboratório de Eva | `TUDO` | `d786de2` | 200 a 215 | 16 | 90 | 1264 | 0 | `e35afb5a2201` |
| Laboratório de Eva | `DOSSIE` | `d786de2` | 200 a 215 | 16 | 90 | 1274 | 0 | `1cdbe3858646` |
| Laboratório de Eva | `DILEMA` | `d786de2` | 200 a 215 | 16 | 90 | 1255 | 0 | `772e3857c5ae` |
| Laboratório de Eva | `SEM-R` | `d786de2` | 200 a 215 | 16 | 90 | 1300 | 0 | `2a48c70f6da8` |
| Pendências da V0.3 | `base` | `d786de2` | 0 a 29 | 30 | 90 | 1852 | 0 | `8ff0fbe4f2c3` |
| Pendências da V0.3 | `boato_forte` | `d786de2` | 0 a 29 | 30 | 60 | 1191 | 0 | `645779aefacc` |
| Pendências da V0.3 | `forma_0.7` | `d786de2` | 0 a 29 | 30 | 60 | 1220 | 0 | `506754edfd6e` |
| Pendências da V0.3 | `forma_1.0` | `d786de2` | 0 a 29 | 30 | 60 | 1214 | 0 | `38de9fc8204e` |
| Pendências da V0.3 | `forma_2.6` | `d786de2` | 0 a 29 | 30 | 60 | 1234 | 0 | `5d824ba1b85c` |
| Pendências da V0.3 | `K1+K2+K3` | `d786de2` | 0 a 29 | 30 | 60 | 1274 | 0 | `66e040252ec8` |
| Pendências da V0.3 | `L1+O-A` | `d786de2` | 0 a 29 | 30 | 60 | 1262 | 0 | `336b38af2f62` |
| Pendências da V0.3 | `muita_distorcao` | `d786de2` | 0 a 29 | 30 | 60 | 1191 | 0 | `83de90e553ab` |
| Pendências da V0.3 | `sem_distorcao` | `d786de2` | 0 a 29 | 30 | 60 | 1193 | 0 | `55b350901b19` |
| Pendências da V0.3 | `sem_memoria` | `d786de2` | 0 a 29 | 30 | 60 | 1168 | 0 | `4c4bcb80d413` |
| Pendências da V0.3 | `tomas_drives_davi` | `d786de2` | 0 a 29 | 30 | 30 | 629 | 0 | `73b1822bc373` |
| Pendências da V0.3 | `tomas_drives_nilo` | `d786de2` | 0 a 29 | 30 | 30 | 611 | 0 | `347fd1030368` |
| Pendências da V0.3 | `tomas_fears_davi` | `d786de2` | 0 a 29 | 30 | 30 | 647 | 0 | `1e7600fa5bea` |
| Pendências da V0.3 | `tomas_fears_nilo` | `d786de2` | 0 a 29 | 30 | 30 | 575 | 0 | `2495ecc4b4b5` |
| Pendências da V0.3 | `tomas_image_davi` | `d786de2` | 0 a 29 | 30 | 30 | 676 | 0 | `9d2a14898dce` |
| Pendências da V0.3 | `tomas_image_nilo` | `d786de2` | 0 a 29 | 30 | 30 | 579 | 0 | `395db6276f02` |
| Pendências da V0.3 | `tomas_traits_davi` | `d786de2` | 0 a 29 | 30 | 30 | 571 | 0 | `ed7639454724` |
| Pendências da V0.3 | `tomas_traits_nilo` | `d786de2` | 0 a 29 | 30 | 30 | 627 | 0 | `7072fc604222` |
| Pendências da V0.3 | `tomas_tudo_davi` | `d786de2` | 0 a 29 | 30 | 30 | 635 | 0 | `d4294b4f7684` |
| Pendências da V0.3 | `tomas_tudo_nilo` | `d786de2` | 0 a 29 | 30 | 30 | 572 | 0 | `bd5d5ab7b74e` |
| Pendências da V0.3 | `YI-D` | `d786de2` | 0 a 29 | 30 | 60 | 1221 | 0 | `53dcfbeb9c41` |
| Pendências da V0.3 | `YI-E` | `d786de2` | 0 a 29 | 30 | 60 | 1338 | 0 | `395b11cc8f14` |
| Pendências da V0.3 | `YI-F` | `d786de2` | 0 a 29 | 30 | 60 | 1278 | 0 | `55c6d8b6f701` |
| Pendências da V0.3 | `YI-G` | `d786de2` | 0 a 29 | 30 | 60 | 1362 | 0 | `536375994a25` |
| Auditoria de alcançabilidade | `C0` | `3aeb831` | 200 a 223 | 24 | 60 | 1362 | 0 | `cddd6c9ecc8f` |
| Auditoria de alcançabilidade | `R02` | `3aeb831` | 1021 a 1126 | 12 | 60 | 683 | 0 | `f8df13fc3bdc` |
| Auditoria de alcançabilidade | `R03` | `3aeb831` | 200 a 211 | 12 | 60 | 670 | 0 | `27a4bf61969d` |
| Auditoria de alcançabilidade | `R04` | `3aeb831` | 200 a 211 | 12 | 60 | 659 | 0 | `93e2a6e88b4f` |
| Auditoria de alcançabilidade | `R04-sem-prudencia` | `3aeb831` | 200 a 211 | 12 | 60 | 792 | 0 | `85f73690e78d` |
| Auditoria de alcançabilidade | `R04-mais-prudencia` | `3aeb831` | 200 a 211 | 12 | 60 | 726 | 0 | `491d5ede58fa` |
| Auditoria de alcançabilidade | `R04B` | `3aeb831` | 200 a 211 | 12 | 60 | 789 | 0 | `c5c99723a8d4` |
| Auditoria de alcançabilidade | `R05` | `3aeb831` | 200 a 211 | 12 | 60 | 641 | 0 | `c338447241d5` |
| Auditoria de alcançabilidade | `R06` | `3aeb831` | 200 a 211 | 12 | 60 | 663 | 0 | `fc59b4b8a016` |
| Auditoria de alcançabilidade | `SEM-EVA` | `3aeb831` | 200 a 223 | 24 | 60 | 1604 | 0 | `1332127cdef2` |
| Auditoria de alcançabilidade | `SEM-ESCRITO` | `3aeb831` | 200 a 223 | 24 | 60 | 1632 | 0 | `3bd3ef4814eb` |
| Auditoria de alcançabilidade | `ESCRITO-SORTEADO` | `3aeb831` | 200 a 223 | 24 | 60 | 1378 | 0 | `a4d1bc358a63` |
| Auditoria de alcançabilidade | `SEM-FICHA` | `ff51a6c` | 200 a 223 | 24 | 60 | 1566 | 0 | `ae4f9c4c4fc8` |
| Auditoria de alcançabilidade | `FICHA-SORTEADA` | `ff51a6c` | 200 a 223 | 24 | 60 | 1556 | 0 | `624a6423cb88` |
| Auditoria de alcançabilidade | `I-laco` | `3aeb831` | 200 a 223 | 24 | 60 | 1585 | 0 | `bdd50f62c7fa` |
| Auditoria de alcançabilidade | `I-limiar` | `3aeb831` | 200 a 223 | 24 | 60 | 1678 | 0 | `8a9e121d4a0d` |
| Auditoria de alcançabilidade | `I-porta` | `3aeb831` | 200 a 223 | 24 | 60 | 2152 | 0 | `9a651a27f586` |
| Auditoria de alcançabilidade | `I-admira` | `3aeb831` | 200 a 223 | 24 | 60 | 2122 | 0 | `9459ae21c3a5` |
| Auditoria de alcançabilidade | `I-pergunta` | `3aeb831` | 200 a 223 | 24 | 60 | 2140 | 0 | `395fcaa8fa03` |
| Auditoria de alcançabilidade | `I-procura` | `3aeb831` | 200 a 223 | 24 | 60 | 3284 | 0 | `f84086efc50f` |
| Auditoria de alcançabilidade | `I-juntos` | `3aeb831` | 200 a 223 | 24 | 60 | 5227 | 0 | `cc2c65c34fd3` |
| Auditoria de alcançabilidade | `J0` | `3aeb831` | 200 a 211 | 12 | 60 | 1771 | 0 | `162791668c45` |
| Auditoria de alcançabilidade | `J-juntos` | `3aeb831` | 200 a 211 | 12 | 60 | 687 | 0 | `6ed04037e8eb` |

Total: 1772 vidas, 0 com problema de integridade.
