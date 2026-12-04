# Segmentação de clientes: ClickBus

Separei 581 mil clientes de uma plataforma de venda de passagens de ônibus em **7 grupos de comportamento** e montei um dashboard em Power BI que mostra quanto cada grupo vale, como comprou ao longo do tempo e quais rotas prefere. Tudo para o time de Growth decidir onde agir.

> **Projeto de portfólio.** Usa a base de compras do desafio ClickBus (FIAP). Não é material oficial da ClickBus. O dashboard foi desenhado como se fosse uma entrega interna, mas as análises e decisões são minhas. A base é anonimizada na origem: clientes, locais e viações vêm como códigos.

**Ferramentas:** Python (csv, sqlite3), SQL (SQLite), Power BI (modelo, DAX e visual), Pillow (fundos do dashboard).

## Dashboard

Três páginas: visão geral dos grupos, comportamento ao longo do tempo e rotas por grupo.

📄 [Dashboard completo em PDF](dashboard/dashboard_segmentacao_clientes.pdf)

![Página 1: visão geral dos grupos](docs/img/pagina1_ckb.png)
![Página 2: comportamento ao longo do tempo](docs/img/pagina2_ckb.png)
![Página 3: rotas por grupo](docs/img/pagina3_ckb.png)

## Principais achados

- **Mais da metade dos clientes sumiu.** 54% não compram há mais de 2 anos (os *Perdidos*), mas eles respondem por só 34% da receita histórica.
- **O grupo *Em risco* é a maior oportunidade.** São 16% dos clientes e 26% da receita: R$ 72,9 milhões em compras de quem já voltou pelo menos uma vez e parou há 6 meses a 2 anos. São clientes que já conhecem o serviço e ainda estão ao alcance de uma campanha.
- **Poucos clientes valem muito.** Os *Campeões* (2,5% dos clientes) trazem 14% da receita, com 21 compras e R$ 2.835 por cliente.
- **302 clientes parecem revendedores ou agências.** Com 100 compras ou mais, cada um vale em média R$ 32 mil. Eles compram a rota "Local 0051 → Local 0001" quase 5 vezes mais que a média dos clientes (índice 4,96). Pedem atendimento à parte, como conta empresarial.
- **Comprar uma vez só é o padrão.** 53% dos clientes fizeram uma única compra, então o primeiro retorno é o ponto crítico da jornada.

## Os 7 grupos

Cada cliente cai em um único grupo, avaliado na ordem da tabela. Os prazos vêm do próprio dado: 180 dias cobrem cerca de 79% das recompras, e 2 anos cobrem cerca de 95%. A foto é de 02/04/2024, dia seguinte ao fim da base.

| Grupo | Regra | Clientes | % clientes | % receita | Ação sugerida |
|---|---|---|---|---|---|
| Possível revendedor | 100 compras ou mais | 302 | 0,05% | 3,49% | Tratar à parte (conta empresarial) |
| Campeões | 10+ compras, última há até 180 dias | 14.264 | 2,45% | 14,42% | Fidelidade, acesso antecipado e indicação |
| Fiéis | 3 a 9 compras, última há até 180 dias | 36.185 | 6,22% | 10,93% | Lembrar rotas favoritas, estimular mais uma viagem |
| Novos e promissores | 1 ou 2 compras, última há até 180 dias | 61.211 | 10,52% | 6,02% | Incentivar a próxima compra nos primeiros 30 dias |
| Perdidos | Última compra há mais de 2 anos | 312.541 | 53,72% | 34,22% | Campanha barata em massa, sem mídia paga |
| Em risco | 2+ compras, última entre 181 dias e 2 anos | 92.773 | 15,95% | 25,97% | Reativação com cupom e e-mail de saudade |
| Compra única esfriando | 1 compra, última entre 181 dias e 2 anos | 64.475 | 11,08% | 4,95% | Lembrar o trecho comprado e dar um motivo para voltar |

## Como foi feito

| Passo | Script | O que faz | Relatório |
|---|---|---|---|
| 1 | `src/01_carregar_e_limpar.py` | Lê 1,74 milhão de compras, troca os códigos longos por números curtos e marca problemas de qualidade sem apagar nenhuma linha. Grava em SQLite. | [limpeza](docs/01_relatorio_limpeza.md) |
| 2 | `src/02_metricas_por_cliente.py` | Calcula recência, frequência e valor (RFM) de cada cliente em SQL. | [métricas](docs/02_relatorio_metricas.md) |
| 3 | `src/03_criar_grupos.py` | Aplica as regras dos 7 grupos e confere as contagens. | [grupos](docs/03_relatorio_grupos.md) |
| 4 | `src/04_tabelas_dashboard.py` | Gera as tabelas por mês e por rota para o Power BI. | [tabelas](docs/04_relatorio_tabelas_dashboard.md) |
| 5 | Power BI | Modelo estrela com 4 tabelas, 14 medidas DAX e 3 páginas. | [guia do dashboard](docs/05_guia_power_bi.md) |

Os fundos das páginas são gerados por código (`dashboard/gerar_fundos.py`), com a posição exata de cada visual.

**Qualidade dos dados.** Das 1.741.344 compras, 185 têm valor zero ou negativo e ficaram de fora das métricas. Nenhuma linha foi apagada: os problemas foram marcados numa coluna `qualidade`. Restaram 581.751 clientes com pelo menos uma compra válida.

## Limitações

- **Locais anonimizados.** As rotas aparecem como "Local 0001 → Local 0002", sem o nome da cidade. Num caso real, uma tabela de locais da empresa traria os nomes.
- **Os grupos são uma foto.** O gráfico mensal mostra como os clientes que *hoje* estão em cada grupo compraram no passado. Por isso os *Perdidos* não têm compras nos últimos 2 anos: é a própria regra do grupo.
- **Passagem de volta.** Antes de 2020, quase nenhuma compra tem volta registrada, o que parece mudança no registro, e não no comportamento.
- **Receita histórica.** A receita por grupo soma todo o período (set/2013 a abr/2024), não um ano específico.

## Como reproduzir

A base não está no repositório (630 MB, e é material do desafio). Com o CSV em mãos:

```bash
python src/01_carregar_e_limpar.py data/bruto/df_t.csv
python src/02_metricas_por_cliente.py
python src/03_criar_grupos.py
python src/04_tabelas_dashboard.py
```

Os scripts usam só a biblioteca padrão do Python (testados no 3.13). Os CSVs para o Power BI saem em `data/powerbi/`. Para gerar os fundos do dashboard: `pip install -r requirements.txt` e `python dashboard/gerar_fundos.py`.

## Estrutura

```
src/          scripts dos passos 1 a 4
docs/         relatórios de cada passo e guia do Power BI
dashboard/    PDF do dashboard, fundos das páginas e posições dos visuais
data/         banco SQLite e CSVs (fora do GitHub)
```

## Próximos passos

O desafio original tem mais duas partes, de previsão: estimar se um cliente vai comprar de novo e qual trecho ele deve comprar. Elas entram como uma segunda fase deste projeto.
