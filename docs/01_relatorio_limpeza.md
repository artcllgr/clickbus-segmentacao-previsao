# Passo 1: relatório de limpeza e qualidade

Gerado por `src/01_carregar_e_limpar.py`. Nenhuma linha do CSV original foi apagada ou alterada; o que foi tratado está descrito abaixo.

## Resumo

| Item | Valor |
|---|---|
| Compras carregadas | 1.741.344 |
| Clientes distintos | 581.817 |
| Período | 2013-09-12 a 2024-04-01 |
| Locais distintos | 2.992 |
| Viações distintas | 299 |
| Compras com viagem de volta | 177.034 (10,17%) |

## O que foi tratado

- Códigos longos (hash) de cliente, local e viação viraram números curtos (`cliente_id`, `local_id`, `viacao_id`). O código original fica guardado nas tabelas `dim_*`. Locais e viações são numerados por popularidade (1 = mais usado).
- Viagem de volta ausente: o CSV usa `0` nos campos de origem e destino da volta e `1` na viação da volta. Isso virou `NULL` e a coluna `tem_volta` (0 ou 1).
- Compras com valor zero, valor negativo ou quantidade inválida foram **marcadas** na coluna `qualidade`, sem remover.

## Qualidade das compras

| Situação | Compras |
|---|---|
| ok | 1.741.159 |
| valor.zero | 178 |
| valor.negativo | 7 |

- Volta marcada de forma inconsistente (ex.: origem da volta preenchida e destino não): 15.635
- Origem igual ao destino na ida: 14.750
- Data ou hora fora do formato: 0
- Possíveis compras duplicadas (mesmo cliente, data, hora, trecho e valor): 3 grupos, 3 linhas a mais
- Compras com valor por passagem acima de R$ 1.000: 278
- Valor das compras válidas: mínimo R$ 1,35, média R$ 161,11, máximo R$ 6.723,93

## Compras por cliente

| Percentil | Compras |
|---|---|
| p50 | 1 |
| p75 | 3 |
| p90 | 6 |
| p99 | 25 |
| p99.9 | 74 |
| máximo | 1275 |

Clientes com uma única compra: 311.039 (53,46%)

### Clientes que compram muito (possíveis revendedores ou agências)

| Corte (nº de compras) | Clientes | % das compras | % do valor |
|---|---|---|---|
| 10 ou mais | 28.985 | 35,21% | 29,75% |
| 20 ou mais | 9.140 | 20,24% | 16,59% |
| 50 ou mais | 1.476 | 7,66% | 6,70% |
| 100 ou mais | 302 | 3,27% | 3,49% |
| 200 ou mais | 67 | 1,54% | 2,01% |
| 500 ou mais | 13 | 0,66% | 1,01% |

10 clientes com mais compras:

| cliente_id | Compras | Valor total (R$) | Dias com compra | Trechos distintos | Primeira | Última |
|---|---|---|---|---|---|---|
| 19174 | 1.275 | 331.148 | 333 | 159 | 2019-01-29 | 2023-10-23 |
| 11759 | 1.230 | 277.322 | 531 | 374 | 2015-10-06 | 2024-02-27 |
| 192152 | 1.201 | 239.454 | 607 | 76 | 2015-02-12 | 2022-03-07 |
| 82890 | 1.043 | 454.229 | 301 | 210 | 2021-08-02 | 2024-04-01 |
| 116723 | 1.022 | 280.699 | 322 | 81 | 2021-10-22 | 2023-08-28 |
| 108016 | 959 | 145.429 | 398 | 150 | 2020-11-13 | 2024-03-29 |
| 107660 | 877 | 227.623 | 563 | 136 | 2017-10-05 | 2024-03-08 |
| 241748 | 854 | 295.430 | 455 | 139 | 2013-10-24 | 2024-04-01 |
| 56472 | 721 | 92.107 | 184 | 201 | 2020-12-28 | 2022-03-17 |
| 183728 | 711 | 135.145 | 390 | 105 | 2020-12-14 | 2024-03-30 |

## Compras por ano

| Ano | Compras | Clientes ativos | Valor (R$) |
|---|---|---|---|
| 2013 | 341 | 286 | 42.240 |
| 2014 | 15.174 | 11.033 | 2.174.842 |
| 2015 | 29.571 | 19.969 | 4.479.928 |
| 2016 | 54.541 | 34.110 | 8.159.603 |
| 2017 | 81.341 | 48.524 | 12.746.279 |
| 2018 | 100.277 | 55.533 | 15.573.403 |
| 2019 | 180.935 | 95.506 | 28.893.918 |
| 2020 | 145.669 | 83.958 | 21.221.802 |
| 2021 | 262.649 | 128.997 | 39.339.359 |
| 2022 | 380.073 | 166.142 | 63.527.849 |
| 2023 | 383.163 | 149.130 | 65.351.075 |
| 2024 | 107.425 | 63.533 | 19.011.907 |

_2024 vai apenas até o fim da base (01/04/2024)._
