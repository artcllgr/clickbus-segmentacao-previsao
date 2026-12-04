# Passo 3: grupos de clientes

Gerado por `src/03_criar_grupos.py`. Cada cliente cai em **um único grupo**, avaliado na ordem da tabela de regras. Os grupos são uma **foto em 02/04/2024**: descrevem o cliente hoje, a partir de todo o seu histórico.

## Regras

| Ordem | Grupo | Regra | Ação sugerida de Growth |
|---|---|---|---|
| 1 | Campeões | 10 ou mais compras e última compra há até 180 dias | Programa de fidelidade, acesso antecipado e pedido de indicação |
| 2 | Fiéis | 3 a 9 compras e última compra há até 180 dias | Lembrar rotas favoritas e estimular mais uma viagem |
| 3 | Novos e promissores | 1 ou 2 compras e última compra há até 180 dias | Incentivar a próxima compra nos primeiros 30 dias |
| 4 | Em risco | 2 ou mais compras e última compra entre 181 dias e 2 anos | Reativação com cupom e e-mail de saudade |
| 5 | Compra única esfriando | 1 compra e última compra entre 181 dias e 2 anos | Lembrar o trecho comprado e dar um motivo para voltar |
| 6 | Perdidos | Última compra há mais de 2 anos | Campanha barata em massa, sem mídia paga |
| 7 | Possível revendedor | 100 compras ou mais | Tratar à parte (conta empresarial) |

Os prazos vêm do próprio dado: 180 dias cobrem cerca de 79% das recompras e 2 anos cobrem cerca de 95%. A regra de revendedor é avaliada primeiro.

## Tamanho e valor de cada grupo

| Grupo | Clientes | % clientes | Compras | % compras | Receita (R$) | % receita | Receita por cliente (R$) | Ticket médio (R$) | Compras por cliente |
|---|---|---|---|---|---|---|---|---|---|
| Campeões | 14.264 | 2,45% | 301.502 | 17,32% | 40.437.728 | 14,42% | 2.834,95 | 134,12 | 21,14 |
| Fiéis | 36.185 | 6,22% | 176.653 | 10,15% | 30.652.622 | 10,93% | 847,11 | 173,52 | 4,88 |
| Novos e promissores | 61.211 | 10,52% | 81.085 | 4,66% | 16.898.763 | 6,02% | 276,07 | 208,41 | 1,32 |
| Em risco | 92.773 | 15,95% | 460.091 | 26,42% | 72.856.719 | 25,97% | 785,32 | 158,35 | 4,96 |
| Compra única esfriando | 64.475 | 11,08% | 64.475 | 3,7% | 13.878.679 | 4,95% | 215,26 | 215,26 | 1,00 |
| Perdidos | 312.541 | 53,72% | 600.352 | 34,48% | 95.996.340 | 34,22% | 307,15 | 159,90 | 1,92 |
| Possível revendedor | 302 | 0,05% | 57.001 | 3,27% | 9.801.354 | 3,49% | 32.454,82 | 171,95 | 188,75 |

## Perfil de cada grupo

| Grupo | Recência mediana (dias) | Frequência mediana | % das compras com volta |
|---|---|---|---|
| Campeões | 54 | 16 | 8,5% |
| Fiéis | 82 | 4 | 11,4% |
| Novos e promissores | 90 | 1 | 13,7% |
| Em risco | 434 | 3 | 9,5% |
| Compra única esfriando | 510 | 1 | 15,6% |
| Perdidos | 1.555 | 1 | 10,3% |
| Possível revendedor | 25 | 133 | 8,0% |

## Conferência

- Clientes classificados: 581.751; sem grupo: 0.
- Contagens iguais às que apresentei na proposta: **sim**.

## Arquivos para o Power BI

Em `data/powerbi/`, em formato brasileiro (separador `;`, vírgula decimal, UTF-8 com BOM):

- `clientes_grupos.csv`: uma linha por cliente (581.751 linhas, 36 MB).
- `grupo_resumo.csv`: uma linha por grupo, com regra, ação sugerida e indicadores.

Relacionamento sugerido no Power BI: `clientes_grupos[grupo]` (muitos) para `grupo_resumo[grupo]` (um).
