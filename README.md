# Segmentação de clientes: ClickBus

Separei 581 mil clientes de uma plataforma de venda de passagens de ônibus em **7 grupos de comportamento** e montei um dashboard em Power BI que mostra quanto cada grupo vale, como comprou ao longo do tempo e quais rotas prefere. Depois, criei modelos que preveem **quem vai comprar nos próximos 7 e 30 dias** e **qual trecho cada cliente deve comprar**, testados mês a mês no futuro, como seriam usados na empresa. Tudo para o time de Growth decidir onde agir.

> **Projeto de portfólio.** Usa a base de compras do desafio ClickBus (FIAP). Não é material oficial da ClickBus. O dashboard foi desenhado como se fosse uma entrega interna, mas as análises e decisões são minhas. A base é anonimizada na origem: clientes, locais e viações vêm como códigos.

**Ferramentas:** Python (csv, sqlite3, pandas, scikit-learn), SQL (SQLite), Power BI (modelo, DAX e visual), Pillow (fundos do dashboard).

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

## Previsão: quem vai comprar e para onde

Para cada 1º de mês, montei uma "foto" de cada cliente usando só o passado e conferi o que ele fez depois. Os modelos foram testados em 12 meses seguidos (abr/2023 a mar/2024), sempre treinados só com dados anteriores ao mês de teste, e comparados com regras simples que a empresa usaria sem modelo.

| Pergunta | Resultado do modelo | Melhor regra simples |
|---|---|---|
| Quem compra nos próximos 30 dias? | Os 10% com maior nota concentram **61%** dos compradores do mês | 57% |
| Quem compra nos próximos 7 dias? | Os 10% com maior nota concentram **69%** dos compradores da semana | 65% |
| Qual o próximo trecho? | Acerta na 1ª tentativa em **36%** e entre as 3 primeiras em **60%** | 30% e 58% |

- **As chances são confiáveis:** quando o modelo diz 18%, cerca de 17% compram. Isso permite estimar quantas vendas uma campanha vai gerar. Para abril/2024, o modelo espera cerca de **16 mil clientes da base comprando**.
- **Campeões e Fiéis** são 8,7% dos clientes, mas devem gerar 53% das compras do mês seguinte.
- **O que não funcionou:** prever o dia exato da próxima compra. O erro ficou quase igual ao de chutar a mediana, então o "quando" é dado em janelas de 7, 30 e 90 dias.

Detalhes, tabelas e limitações no [relatório de previsão](docs/06_relatorio_previsao.md). O arquivo com a previsão dos 50 mil clientes com maior chance de compra fica fora do GitHub.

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
| 6 | `src/05_previsao_recompra.py` | Fotos mensais dos clientes, teste em 12 meses e modelos de compra em 7, 30 e 90 dias. | [previsão](docs/06_relatorio_previsao.md) |
| 7 | `src/06_previsao_trecho.py` | Rotas candidatas de cada cliente e modelo que escolhe a mais provável. | [previsão](docs/06_relatorio_previsao.md) |
| 8 | `src/07_gerar_previsoes.py` | Aplica os modelos em 02/04/2024 e gera o arquivo de previsões. | [previsão](docs/06_relatorio_previsao.md) |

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

pip install -r requirements.txt
python src/05_previsao_recompra.py   # cerca de 30 min
python src/06_previsao_trecho.py     # cerca de 20 min
python src/07_gerar_previsoes.py
```

Os passos 1 a 4 usam só a biblioteca padrão do Python (testados no 3.13). Os CSVs para o Power BI saem em `data/powerbi/` e as previsões em `data/previsao/`. Os passos de previsão usam pandas, pyarrow e scikit-learn. Para gerar os fundos do dashboard: `python dashboard/gerar_fundos.py`.

## Estrutura

```
src/          scripts da segmentação (01 a 04) e da previsão (05 a 07, prev_comum.py)
docs/         relatórios de cada passo, guia do Power BI e resultados dos testes (docs/resultados)
dashboard/    PDF do dashboard, fundos das páginas e posições dos visuais
data/         banco SQLite e CSVs (fora do GitHub)
```

## Próximos passos

- Levar as previsões para o Power BI (página com a lista de prioridade e as rotas mais prováveis).
- Com os nomes reais dos locais, usar distância, região e eventos locais na previsão do trecho.
