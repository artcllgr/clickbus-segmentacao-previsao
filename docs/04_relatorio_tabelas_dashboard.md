# Passo 4: tabelas extras para o dashboard

Gerado por `src/04_tabelas_dashboard.py`. Os grupos são os do passo 3 (foto em 02/04/2024).

## 1. Evolução mensal por grupo (`grupo_mes.csv`)

743 linhas: uma por grupo e mês, de 2013-09 a 2024-04. Leitura correta: _como os clientes que hoje estão no grupo compraram ao longo do tempo_. Por isso o grupo "Perdidos" não tem compras nos últimos 2 anos: é assim que ele é definido. A coluna `mes_completo` vale 0 em 2013-09 e 2024-04 (meses parciais): filtre no Power BI para não distorcer as linhas.

Compras por ano (todas as compras dos clientes de cada grupo):

| Grupo | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Campeões | 19 | 314 | 784 | 2.047 | 4.089 | 7.063 | 15.793 | 14.177 | 34.647 | 74.498 | 117.932 | 30.139 |
| Fiéis | 5 | 244 | 483 | 1.192 | 2.052 | 2.773 | 6.239 | 6.154 | 13.686 | 28.297 | 77.779 | 37.749 |
| Novos e promissores | 1 | 41 | 60 | 125 | 234 | 294 | 639 | 640 | 1.265 | 2.469 | 38.322 | 36.995 |
| Em risco | 47 | 967 | 2.248 | 5.271 | 9.461 | 14.832 | 31.032 | 29.411 | 71.802 | 181.731 | 113.289 | 0 |
| Compra única esfriando | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 42.709 | 21.766 | 0 |
| Perdidos | 268 | 13.553 | 25.672 | 44.810 | 63.351 | 71.654 | 121.444 | 91.529 | 131.789 | 36.282 | 0 | 0 |
| Possível revendedor | 1 | 55 | 324 | 1.096 | 2.154 | 3.661 | 5.788 | 3.758 | 9.460 | 14.087 | 14.075 | 2.542 |

_2013 e 2024 são anos parciais._

Conferência: soma de compras e receita de `grupo_mes` por grupo igual a `grupo_resumo`: **sim**.

## 2. Rotas por grupo (`grupo_rota.csv`)

As 20 rotas (trecho de ida) mais compradas de cada grupo: 140 linhas. `indice_vs_geral` = participação da rota nas compras do grupo ÷ participação da rota nas compras de todos os clientes. Acima de 1, o grupo compra a rota mais que a média; abaixo de 1, menos.

| Grupo | Rotas distintas | % das compras nas 10 maiores rotas | Rota nº 1 | % das compras do grupo | Índice vs geral |
|---|---|---|---|---|---|
| Campeões | 12.511 | 12,1% | Local 0001 → Local 0002 | 2,3% | 1,04 |
| Fiéis | 13.985 | 11,4% | Local 0001 → Local 0002 | 2,6% | 1,19 |
| Novos e promissores | 12.381 | 10,0% | Local 0001 → Local 0002 | 2,2% | 0,99 |
| Em risco | 20.839 | 10,1% | Local 0001 → Local 0002 | 2,2% | 0,99 |
| Compra única esfriando | 11.481 | 8,6% | Local 0001 → Local 0002 | 2,0% | 0,90 |
| Perdidos | 22.851 | 11,8% | Local 0001 → Local 0002 | 2,1% | 0,98 |
| Possível revendedor | 4.933 | 11,7% | Local 0051 → Local 0001 | 1,5% | 4,96 |

Compras fora da tabela de rotas (origem igual ao destino, código de local desconhecido):

| Grupo | Compras excluídas | % das compras do grupo |
|---|---|---|
| Campeões | 782 | 0,26% |
| Fiéis | 1.007 | 0,57% |
| Novos e promissores | 880 | 1,09% |
| Em risco | 1.690 | 0,37% |
| Compra única esfriando | 282 | 0,44% |
| Perdidos | 9.802 | 1,63% |
| Possível revendedor | 299 | 0,52% |

## Arquivos novos em `data/powerbi/`

- `grupo_mes.csv`: relacione `grupo_mes[grupo]` com `grupo_resumo[grupo]` e use `mes` (data) no eixo de tempo.
- `grupo_rota.csv`: relacione `grupo_rota[grupo]` com `grupo_resumo[grupo]`.
