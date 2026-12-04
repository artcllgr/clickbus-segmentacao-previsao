# Passo 2: métricas por cliente (base do RFM)

Gerado por `src/02_metricas_por_cliente.py`. Data de referência: **2024-04-02**. Só compras com qualidade `ok`. Todo o histórico (2013 a 2024).

## Resumo

| Item | Valor |
|---|---|
| Clientes na base | 581.817 |
| Clientes com métricas | 581.751 |
| Clientes sem nenhuma compra válida (ficam de fora) | 66 |
| Possíveis revendedores ou agências (100 compras ou mais) | 302 (0,05%) |
| Peso dos possíveis revendedores nas compras / no valor | 3,3% / 3,5% |

## Distribuição das três métricas

| Percentil | Recência (dias) | Frequência (compras) | Valor total (R$) | Ticket médio (R$) |
|---|---|---|---|---|
| p10 | 88 | 1 | 62 | 49 |
| p25 | 323 | 1 | 116 | 80 |
| p50 | 805 | 1 | 234 | 136 |
| p75 | 1.590 | 3 | 499 | 224 |
| p90 | 2.390 | 6 | 1.026 | 355 |
| p99 | 3.393 | 25 | 3.729 | 829 |
| máximo | 3.843 | 1.275 | 454.229 | 6.724 |

### Recência: há quanto tempo o cliente comprou pela última vez

| Faixa | Clientes | % |
|---|---|---|
| até 30 dias | 23.288 | 4,0% |
| 31 a 90 | 37.528 | 6,5% |
| 91 a 180 | 51.057 | 8,8% |
| 181 a 365 | 43.224 | 7,4% |
| 1 a 2 anos | 114.087 | 19,6% |
| mais de 2 anos | 312.567 | 53,7% |

### Frequência: quantas compras o cliente fez

| Faixa | Clientes | % |
|---|---|---|
| 1 compra | 311.002 | 53,5% |
| 2 | 110.944 | 19,1% |
| 3 a 4 | 79.343 | 13,6% |
| 5 a 9 | 51.482 | 8,8% |
| 10 a 19 | 19.841 | 3,4% |
| 20 a 49 | 7.663 | 1,3% |
| 50 a 99 | 1.174 | 0,2% |
| 100 ou mais | 302 | 0,1% |

### Valor: quanto o cliente gastou no total

| Faixa | Clientes | % |
|---|---|---|
| até R$ 100 | 120.717 | 20,8% |
| 100 a 250 | 184.984 | 31,8% |
| 250 a 500 | 130.856 | 22,5% |
| 500 a 1.000 | 84.854 | 14,6% |
| 1.000 a 5.000 | 57.245 | 9,8% |
| mais de 5.000 | 3.140 | 0,5% |

## Frequência x recência (nº de clientes)

Mostra onde os clientes se concentram. É a base para desenhar os grupos.

| Frequência \ Recência | até 30 dias | 31 a 90 | 91 a 180 | 181 a 365 | 1 a 2 anos | mais de 2 anos |
|---|---|---|---|---|---|---|
| 1 compra | 6.797 | 13.986 | 20.554 | 8.343 | 56.132 | 205.190 |
| 2 | 3.518 | 6.538 | 9.818 | 11.354 | 23.579 | 56.137 |
| 3 a 4 | 3.737 | 6.453 | 8.774 | 10.739 | 18.056 | 31.584 |
| 5 a 9 | 4.046 | 5.891 | 7.284 | 8.346 | 11.353 | 14.562 |
| 10 a 19 | 2.745 | 3.058 | 3.260 | 3.210 | 3.648 | 3.920 |
| 20 a 49 | 1.833 | 1.375 | 1.182 | 1.080 | 1.156 | 1.037 |
| 50 a 99 | 457 | 188 | 166 | 123 | 129 | 111 |
| 100 ou mais | 155 | 39 | 19 | 29 | 34 | 26 |

## Amostra da tabela `cliente_metricas`

| cliente_id | recência | frequência | valor total (R$) | ticket médio (R$) | primeira compra | última compra | % com volta | trechos | revendedor? |
|---|---|---|---|---|---|---|---|---|---|
| 100003 | 1.648 | 1 | 45,14 | 45,14 | 2019-09-28 | 2019-09-28 | 0,0 | 1 | não |
| 200006 | 121 | 1 | 56,76 | 56,76 | 2023-12-03 | 2023-12-03 | 0,0 | 1 | não |
| 300009 | 3.279 | 1 | 422,59 | 422,59 | 2015-04-11 | 2015-04-11 | 0,0 | 1 | não |
| 400012 | 1.745 | 1 | 650,91 | 650,91 | 2019-06-23 | 2019-06-23 | 0,0 | 1 | não |
| 500015 | 1.921 | 1 | 86,28 | 86,28 | 2018-12-29 | 2018-12-29 | 0,0 | 1 | não |
| 47318 | 827 | 1 | 251,51 | 251,51 | 2021-12-27 | 2021-12-27 | 0,0 | 1 | não |
| 147321 | 1.533 | 3 | 445,35 | 148,45 | 2017-12-28 | 2020-01-21 | 0,0 | 2 | não |
| 247324 | 2.233 | 1 | 188,80 | 188,80 | 2018-02-20 | 2018-02-20 | 0,0 | 1 | não |
| 82890 | 1 | 1.043 | 454.229,01 | 435,50 | 2021-08-02 | 2024-04-01 | 0,2 | 209 | sim |
| 19174 | 162 | 1.275 | 331.148,28 | 259,72 | 2019-01-29 | 2023-10-23 | 5,6 | 158 | sim |

_As 8 primeiras linhas são um sorteio fixo; as 2 últimas são os clientes que mais gastaram._
