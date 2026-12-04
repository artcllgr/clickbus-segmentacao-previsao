# Página 2: posição e tamanho dos visuais

Gerado por `dashboard/gerar_fundos.py`. A página deve ser **16:9 (1280×720)**. Em cada visual: **Formatar visual → Geral → Propriedades → Tamanho e posição**. Cada visual fica 8 px para dentro do painel branco.

| Visual | Posição horizontal | Posição vertical | Largura | Altura |
|---|---|---|---|---|
| Cartão: Compras no período | 32 | 120 | 280 | 72 |
| Cartão: Receita no período | 344 | 120 | 280 | 72 |
| Cartão: Clientes ativos (média por mês) | 656 | 120 | 280 | 72 |
| Segmentação: grupo | 968 | 120 | 136 | 72 |
| Segmentação: ano | 1112 | 120 | 136 | 72 |
| Linhas: Compras no período por mês e grupo | 32 | 224 | 800 | 248 |
| Colunas empilhadas: compras por ano e grupo | 864 | 224 | 384 | 248 |
| Linhas: Ticket médio no período por mês | 32 | 504 | 592 | 164 |
| Linhas: % compras com volta por mês | 656 | 504 | 592 | 164 |

## Ajustes nos visuais
- **Plano de fundo do visual desligado** (Formatar visual → Geral → Efeitos → Plano de fundo), para o painel branco aparecer.
- **Filtro da página:** `grupo_mes[mes_completo]` = 1 (tira set/2013 e abr/2024, meses parciais). Arraste o campo para **Filtros nesta página** no painel Filtros.
- **Segmentações:** estilo **Lista suspensa** (Formatar visual → Visual → Configurações da segmentação → Estilo). Use `grupo_resumo[grupo]` e `grupo_mes[ano]`.
- **Linhas por mês:** com 7 grupos fica poluído; selecione 3 ou 4 grupos na segmentação para comparar.
- **Colunas por ano:** 2013 e 2024 são anos parciais; diga isso no título ou no subtítulo do visual.
- **Cores dos grupos:** use a mesma cor para cada grupo nos dois gráficos; Perdidos em cinza.
- **Imagem de fundo da página:** Formatar página → Tela de fundo (plano de fundo da tela) → Imagem → `fundo_pagina2.png`, ajuste "Ajustar", transparência 0%.
- **Logo:** o canto direito da faixa roxa (a partir de x = 1060) está livre.
