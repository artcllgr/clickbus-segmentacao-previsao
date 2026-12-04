# Página 3: posição e tamanho dos visuais

Gerado por `dashboard/gerar_fundos.py`. A página deve ser **16:9 (1280×720)**. Em cada visual: **Formatar visual → Geral → Propriedades → Tamanho e posição**. Cada visual fica 8 px para dentro do painel branco.

| Visual | Posição horizontal | Posição vertical | Largura | Altura |
|---|---|---|---|---|
| Segmentação: grupo (seleção única) | 32 | 120 | 280 | 72 |
| Barras: 10 rotas mais compradas do grupo | 32 | 224 | 504 | 444 |
| Tabela: rotas do grupo e índice | 568 | 224 | 680 | 444 |

## Ajustes nos visuais
- **Plano de fundo do visual desligado** (Formatar visual → Geral → Efeitos → Plano de fundo), para o painel branco aparecer.
- **Segmentação:** `grupo_resumo[grupo]`, estilo **Lista suspensa**, com **Seleção única** ligada (Formatar visual → Visual → Configurações da segmentação → Seleção). Com mais de um grupo, o índice perde o sentido. Deixe um grupo escolhido (ex.: Campeões) antes de salvar.
- **Barras:** eixo Y `grupo_rota[rota]`, eixo X `compras` (soma). Filtro do visual: `posicao` **é menor ou igual a** 10 (Filtragem avançada). Ordene por compras, maior para menor.
- **Tabela:** `rota`, `compras`, `pct_compras_do_grupo`, `pct_compras_geral`, `indice_vs_geral`, todas com **Não resumir**. As colunas `pct_*` vêm de 0 a 100: não formate como porcentagem.
- **Índice em destaque:** na coluna `indice_vs_geral`, **Formatação condicional → Barras de dados**, cor `#D6B1FF`. Ordene a tabela por compras.
- **Cor das barras:** `#5D1499`, a mesma do Ticket médio na Página 2.
- **Imagem de fundo da página:** Formatar página → Tela de fundo (plano de fundo da tela) → Imagem → `fundo_pagina3.png`, ajuste "Ajustar", transparência 0%.
- **Logo:** o canto direito da faixa roxa (a partir de x = 1060) está livre.
