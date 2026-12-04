# Guia para montar o dashboard no Power BI

Este guia leva do zero ao dashboard de **grupos de clientes**, usando os quatro CSVs de `data/powerbi/`. As cores, os títulos e o desenho final são seus. Aqui estão a importação, o modelo, as medidas, o desenho sugerido das páginas e as armadilhas.

**Pergunta que o dashboard responde:** quem são os grupos de clientes, quanto cada um vale e como cada um compra ao longo do tempo, para o time de Growth decidir onde agir.

## 1. Os quatro arquivos

| Arquivo | Linhas | Uma linha é... | Para que serve |
|---|---|---|---|
| `grupo_resumo.csv` | 7 | um grupo | Tabela de grupos: regra, ação sugerida e indicadores. É a tabela de apoio dos filtros. |
| `clientes_grupos.csv` | 581.751 | um cliente | Distribuição de recência, frequência e valor, e lista de clientes por grupo. |
| `grupo_mes.csv` | 743 | um grupo em um mês | Comportamento de compra ao longo do tempo. |
| `grupo_rota.csv` | 140 | uma rota de um grupo | As 20 rotas mais compradas de cada grupo. |

Todos usam `;` como separador, vírgula decimal, UTF-8 com BOM e datas no formato `AAAA-MM-DD`.

## 2. Importar

1. **Página Inicial → Obter dados → Texto/CSV**, uma vez para cada arquivo.
2. Na janela de pré-visualização, confira: **Origem do arquivo: 65001 UTF-8** e **Delimitador: Ponto e vírgula**. Os acentos (Campeões, Fiéis) devem aparecer corretos.
3. Clique em **Transformar Dados** e confira os tipos:
   - `cliente_id`, `ordem`, `ano`, `mes_numero`, `mes_completo`, `posicao`, contagens → **Número inteiro**
   - `receita`, `valor_total`, `ticket_medio`, `pct_*`, `indice_vs_geral` → **Número decimal**
   - `mes`, `primeira_compra`, `ultima_compra` → **Data**
4. **Se o seu Power BI está em inglês**, números como `2282,54` podem virar erro ou texto. Corrija em cada coluna: botão direito → **Alterar tipo → Usar localidade...** → tipo *Número decimal* e localidade *Português (Brasil)*. Em português isso não é necessário.
5. **Fechar e Aplicar.** O `clientes_grupos.csv` tem 36 MB, e o modo Importar aguenta sem problema.

## 3. Modelo (relacionamentos)

Na tela **Modelo**, deixe `grupo_resumo` no centro e ligue as outras três a ele pela coluna `grupo`:

```
                      grupo_resumo[grupo]  (1)
                     /         |         \
        (*) clientes_grupos  (*) grupo_mes  (*) grupo_rota
```

- Cardinalidade **Um para muitos**; direção do filtro **Única**, de `grupo_resumo` para as outras.
- Em `grupo_resumo`, selecione a coluna `grupo` → **Ferramentas de coluna → Classificar por coluna → `ordem`**. Assim os grupos aparecem na ordem lógica (Campeões, Fiéis, ... , Possível revendedor), e não em ordem alfabética.
- Nas outras três tabelas, **oculte a coluna `grupo`** (botão direito → Ocultar no modo de exibição de relatório). Use sempre `grupo_resumo[grupo]` nos gráficos e filtros: é o que garante a ordem e o filtro corretos.
- Para as medidas, crie uma tabela vazia: **Inserir dados**, nome `Medidas`, e coloque as medidas dela.

## 4. Medidas (DAX)

> Se o editor reclamar de sintaxe, troque as vírgulas que separam os argumentos por **ponto e vírgula**. Em Power BI com idioma português, é comum ser assim. Os nomes das funções ficam em inglês.

**Visão dos clientes hoje** (usa `clientes_grupos`; os grupos são uma foto de 02/04/2024):

```dax
Clientes = COUNTROWS(clientes_grupos)

Receita histórica = SUM(clientes_grupos[valor_total])

Compras históricas = SUM(clientes_grupos[frequencia])

Receita por cliente = DIVIDE([Receita histórica], [Clientes])

Compras por cliente = DIVIDE([Compras históricas], [Clientes])

Ticket médio = DIVIDE([Receita histórica], [Compras históricas])

% dos clientes = DIVIDE([Clientes], CALCULATE([Clientes], ALL(grupo_resumo)))

% da receita = DIVIDE([Receita histórica], CALCULATE([Receita histórica], ALL(grupo_resumo)))

Recência mediana (dias) = MEDIAN(clientes_grupos[recencia_dias])
```

**Comportamento ao longo do tempo** (usa `grupo_mes`):

```dax
Compras no período = SUM(grupo_mes[compras])

Receita no período = SUM(grupo_mes[receita])

Ticket médio no período = DIVIDE([Receita no período], [Compras no período])

% compras com volta =
DIVIDE(
    SUMX(grupo_mes, grupo_mes[pct_compras_com_volta] / 100 * grupo_mes[compras]),
    [Compras no período]
)

Clientes ativos (média por mês) =
AVERAGEX(VALUES(grupo_mes[mes]), CALCULATE(SUM(grupo_mes[clientes_ativos])))
```

Formate `% dos clientes`, `% da receita` e `% compras com volta` como **Porcentagem**; dinheiro como **Moeda (R$)**.

## 5. Desenho sugerido das páginas

Sugestão de título para cada gráfico: escreva o que o gráfico mostra, como uma frase, e não só o nome da medida.

### Página 1: Visão geral dos grupos

*Pergunta: onde estão os clientes e onde está o dinheiro?*

| Visual | Campos | Observação |
|---|---|---|
| 4 cartões | `Clientes`, `Receita histórica`, `Compras por cliente`, `Ticket médio` | Sem filtro de grupo. |
| Barras agrupadas | Eixo `grupo_resumo[grupo]`; valores `% dos clientes` e `% da receita` | As duas medidas têm a mesma unidade (%), então cabem no mesmo eixo. Mostra o contraste: Perdidos têm 54% dos clientes e 34% da receita, Em risco têm 16% e 26%. |
| Tabela | `grupo`, `regra`, `acao_sugerida`, `Clientes`, `Receita por cliente` | É o "o que fazer com cada grupo". |
| Segmentação (opcional) | `grupo_resumo[grupo]` | |

### Página 2: Comportamento ao longo do tempo

*Pergunta: como cada grupo comprou ao longo dos anos?*

- **Filtro da página:** `grupo_mes[mes_completo]` = 1 (tira 2013-09 e 2024-04, que são meses parciais).
- **Segmentações:** `grupo_resumo[grupo]` e `grupo_mes[ano]`.
- **Linhas:** eixo `grupo_mes[mes]`, valores `Compras no período`, legenda `grupo_resumo[grupo]`. Com 7 linhas fica poluído: selecione 3 ou 4 grupos na segmentação ou use **Pequenos múltiplos** por grupo.
- **Colunas empilhadas:** eixo `ano`, valores `Compras no período`, legenda `grupo`. Mostra a mudança de composição (por exemplo, o grupo Em risco encolhendo de 2022 para 2023). Marque no título que 2013 e 2024 são parciais.
- **Linhas pequenas:** `Ticket médio no período` por mês e `% compras com volta` por mês.
- **Cartões:** `Compras no período`, `Receita no período`, `Clientes ativos (média por mês)`.

### Página 3: Rotas por grupo

*Pergunta: o grupo compra rotas diferentes do resto?*

- **Segmentação** de `grupo_resumo[grupo]` com **Seleção única** ligada (Formato → Controles de seleção). Se vier mais de um grupo, o índice perde o sentido.
- **Barras:** eixo `grupo_rota[rota]`, valor `Soma de compras`, filtro do visual `posicao` ≤ 10, ordenado por compras.
- **Tabela:** `rota`, `compras`, `pct_compras_do_grupo`, `pct_compras_geral`, `indice_vs_geral` (agregação **Não resumir**).
- **Texto de apoio:** "Índice 1 = o grupo compra a rota como a média. Acima de 1 = compra mais". A rota nº 1 é a mesma para quase todos os grupos; o destaque é o **Possível revendedor**, com índice 4,96 na rota "Local 0051 → Local 0001".

### Página 4 (opcional): Lista para ação

*Pergunta: quais clientes entram numa campanha?*

- **Segmentações:** `grupo`, `recencia_dias` (faixa), `frequencia` (faixa).
- **Tabela:** `cliente_id`, `grupo`, `recencia_dias`, `frequencia`, `valor_total`, `ultima_compra`, ordenada por `valor_total`.
- Aqui o `cliente_id` é um número interno que substitui o ID original. Num caso real, essa lista iria para o time de CRM.

## 6. Armadilhas (leia antes de montar)

1. **Não some `clientes_ativos` entre meses.** O mesmo cliente aparece em vários meses e seria contado várias vezes. Entre grupos de um mesmo mês pode somar, porque cada cliente está em um único grupo. Por isso a medida `Clientes ativos (média por mês)`.
2. **Não tire média de `ticket_medio` nem de `pct_compras_com_volta`.** Use as medidas, que ponderam pelas compras.
3. **As colunas `pct_*` do CSV vêm de 0 a 100** (2,45 significa 2,45%). Se arrastar a coluna direto, não formate como %. Prefira as medidas, que são de 0 a 1.
4. **Os grupos são uma foto de 02/04/2024.** O gráfico mensal mostra como os clientes que *hoje* estão no grupo compraram. Por isso Perdidos não têm compras nos últimos 2 anos: é a regra do grupo. Escreva isso numa nota no dashboard.
5. **Receita é histórica** (2013 a 2024 acumulada), não receita do mês. Na página 1 ela se chama `Receita histórica`; na 2 é `Receita no período`. Não misture as duas no mesmo gráfico.
6. **`cliente_id`, `ano`, `mes_numero`, `mes_completo`, `posicao` e `ordem`:** em **Ferramentas de coluna → Resumo**, escolha **Não resumir**, senão o Power BI soma esses números.
7. **Os locais são anônimos** ("Local 0001"). Não dá para falar em cidades, e esse é um limite da base, não do seu trabalho.
8. **Evite pizza ou rosca com 7 grupos.** Barras ordenadas leem muito melhor.
9. **Use sempre a mesma cor para cada grupo, em todas as páginas.** Deixe os Perdidos em cinza, para não chamarem mais atenção que os grupos de ação.

## 7. Conferência: os números que devem aparecer

Depois de importar e criar as medidas, estes valores precisam bater. Se não baterem, há problema de importação (separador, localidade ou relacionamento).

| Item | Valor esperado |
|---|---|
| Clientes (total) | 581.751 |
| Compras históricas (total) | 1.741.159 |
| Receita histórica (total) | R$ 280.522.203,89 |

| Grupo | Clientes | % dos clientes | % da receita |
|---|---|---|---|
| Campeões | 14.264 | 2,45% | 14,42% |
| Fiéis | 36.185 | 6,22% | 10,93% |
| Novos e promissores | 61.211 | 10,52% | 6,02% |
| Em risco | 92.773 | 15,95% | 25,97% |
| Compra única esfriando | 64.475 | 11,08% | 4,95% |
| Perdidos | 312.541 | 53,72% | 34,22% |
| Possível revendedor | 302 | 0,05% | 3,49% |

Outra conferência: em um mês qualquer (por exemplo, junho de 2023), a soma de `Clientes ativos (média por mês)` entre os grupos deve ser 17.250.

## 8. Nota para colocar no dashboard

> Grupos de clientes classificados em 02/04/2024, a partir de todo o histórico de compras (set/2013 a abr/2024). Só compras válidas. Locais anonimizados. Dados do desafio ClickBus/FIAP.
