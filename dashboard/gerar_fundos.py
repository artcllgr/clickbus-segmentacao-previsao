#!/usr/bin/env python3
"""
Fundos das páginas do dashboard (Power BI), no mesmo estilo visual.

Cada página tem 1280x720 (tamanho padrão 16:9 do Power BI) e é salva em 2x (2560x1440) para ficar nítida
em telas de alta resolução. Todas as posições abaixo estão em pixels do Power BI (1280x720).

Saídas, para cada página N:
  - fundos/fundo_paginaN.png        imagem para usar como tela de fundo da página
  - fundos/fundo_paginaN_guia.png   a mesma imagem com a posição de cada visual marcada (só para consulta)
  - paginaN_posicoes.md             posição e tamanho de cada visual, para digitar no Power BI

Cores inspiradas no site da ClickBus (roxo de marca, roxo vivo dos botões, lilás claro). O logo não é reproduzido:
o símbolo é um ônibus simples desenhado aqui; o canto direito da faixa fica livre para um logo, se quiserem.

Uso:  python dashboard/gerar_fundos.py          (todas as páginas)
      python dashboard/gerar_fundos.py 2        (só a página 2)
"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

PASTA = Path(__file__).resolve().parent
SAIDA = PASTA / "fundos"

W, H = 1280, 720
ESC = 2          # a imagem final sai em 2x
SS = 2           # desenho em 2x extra, depois reduz (bordas suaves)
K = ESC * SS

# ---------------------------------------------------------------- cores
ROXO_ESCURO = (75, 0, 85)        # #4B0055
ROXO_MARCA = (93, 20, 153)       # #5D1499
ROXO_VIVO = (165, 40, 255)       # #A528FF
LILAS_TAG = (214, 177, 255)      # #D6B1FF
LILAS_SUB = (234, 217, 255)      # #EAD9FF
FUNDO = (243, 234, 251)          # #F3EAFB
BRANCO = (255, 255, 255)
CINZA_TEXTO = (104, 88, 124)     # #68587C
SOMBRA = (60, 10, 90, 50)

FONTE = Path(r"C:\Windows\Fonts")

# ---------------------------------------------------------------- grade comum (pixels do Power BI)
ALTURA_FAIXA = 96
MARGEM = 24
VAO = 16
INSET = 8                                           # cada visual fica 8 px para dentro do painel
ALTURA_KPI = 88
LARGURA_KPI = (W - 2 * MARGEM - 3 * VAO) // 4      # 296
Y_LINHA1 = 112
Y_LINHA2 = Y_LINHA1 + ALTURA_KPI + VAO              # 216
Y_FIM = 676
X_KPI = [MARGEM + i * (LARGURA_KPI + VAO) for i in range(4)]   # 24, 336, 648, 960


def painel(nome, x, y, w, h, kpi=False):
    """Painel branco desenhado no fundo, com um visual dentro (8 px de folga em cada lado)."""
    return {"x": x, "y": y, "w": w, "h": h, "kpi": kpi,
            "visuais": [(nome, x + INSET, y + INSET, w - 2 * INSET, h - 2 * INSET)]}


# ---------------------------------------------------------------- página 1: visão geral dos grupos
P1_LARG_ESQ = 480
P1_X_DIR = MARGEM + P1_LARG_ESQ + VAO               # 520
P1_LARG_DIR = W - MARGEM - P1_X_DIR                 # 736

PAGINA1 = {
    "titulo": "Segmentação de clientes",
    "subtitulo": "Quem são os grupos de clientes e quanto cada um vale",
    "rodape": "Fonte: base de compras ClickBus, set/2013 a abr/2024  ·  Grupos classificados em 02/04/2024  ·  "
              "Considera apenas compras válidas",
    "paineis": [painel(nome, X_KPI[i], Y_LINHA1, LARGURA_KPI, ALTURA_KPI, kpi=True)
                for i, nome in enumerate(["Cartão: Clientes", "Cartão: Receita histórica",
                                          "Cartão: Compras por cliente", "Cartão: Ticket médio"])] + [
        painel("Barras agrupadas: % dos clientes e % da receita", MARGEM, Y_LINHA2, P1_LARG_ESQ, Y_FIM - Y_LINHA2),
        painel("Tabela: o que fazer com cada grupo", P1_X_DIR, Y_LINHA2, P1_LARG_DIR, Y_FIM - Y_LINHA2),
    ],
    "ajustes": ["- **Título do visual:** escreva a conclusão (ex.: \"Perdidos são 54% dos clientes e 34% da receita\")."],
}

# ---------------------------------------------------------------- página 2: comportamento ao longo do tempo
P2_ALT_MEIO = 264                                   # linha do meio: linhas por mês + colunas por ano
P2_Y_LINHA3 = Y_LINHA2 + P2_ALT_MEIO + VAO          # 496
P2_ALT_BAIXO = Y_FIM - P2_Y_LINHA3                  # 180
P2_LARG_LINHAS = 816
P2_X_COLUNAS = MARGEM + P2_LARG_LINHAS + VAO        # 856
P2_LARG_COLUNAS = W - MARGEM - P2_X_COLUNAS         # 400
P2_LARG_METADE = (W - 2 * MARGEM - VAO) // 2        # 608

# painel das segmentações: um painel só, com as duas segmentações lado a lado
_seg = {"x": X_KPI[3], "y": Y_LINHA1, "w": LARGURA_KPI, "h": ALTURA_KPI, "kpi": False}
_larg_seg = (LARGURA_KPI - 3 * INSET) // 2          # 136
_seg["visuais"] = [
    ("Segmentação: grupo", _seg["x"] + INSET, _seg["y"] + INSET, _larg_seg, ALTURA_KPI - 2 * INSET),
    ("Segmentação: ano", _seg["x"] + 2 * INSET + _larg_seg, _seg["y"] + INSET, _larg_seg,
     ALTURA_KPI - 2 * INSET),
]

PAGINA2 = {
    "titulo": "Comportamento ao longo do tempo",
    "subtitulo": "Como os clientes de cada grupo compraram mês a mês",
    "rodape": "Fonte: base de compras ClickBus  ·  Grupos de 02/04/2024: mostra como os clientes que hoje estão "
              "em cada grupo compraram no passado  ·  Sem os meses parciais (set/2013 e abr/2024)",
    "paineis": [painel(nome, X_KPI[i], Y_LINHA1, LARGURA_KPI, ALTURA_KPI, kpi=True)
                for i, nome in enumerate(["Cartão: Compras no período", "Cartão: Receita no período",
                                          "Cartão: Clientes ativos (média por mês)"])] + [
        _seg,
        painel("Linhas: Compras no período por mês e grupo", MARGEM, Y_LINHA2, P2_LARG_LINHAS, P2_ALT_MEIO),
        painel("Colunas empilhadas: compras por ano e grupo", P2_X_COLUNAS, Y_LINHA2, P2_LARG_COLUNAS, P2_ALT_MEIO),
        painel("Linhas: Ticket médio no período por mês", MARGEM, P2_Y_LINHA3, P2_LARG_METADE, P2_ALT_BAIXO),
        painel("Linhas: % compras com volta por mês", MARGEM + P2_LARG_METADE + VAO, P2_Y_LINHA3, P2_LARG_METADE,
               P2_ALT_BAIXO),
    ],
    "ajustes": [
        "- **Filtro da página:** `grupo_mes[mes_completo]` = 1 (tira set/2013 e abr/2024, meses parciais). "
        "Arraste o campo para **Filtros nesta página** no painel Filtros.",
        "- **Segmentações:** estilo **Lista suspensa** (Formatar visual → Visual → Configurações da segmentação → Estilo). "
        "Use `grupo_resumo[grupo]` e `grupo_mes[ano]`.",
        "- **Linhas por mês:** com 7 grupos fica poluído; selecione 3 ou 4 grupos na segmentação para comparar.",
        "- **Colunas por ano:** 2013 e 2024 são anos parciais; diga isso no título ou no subtítulo do visual.",
        "- **Cores dos grupos:** use a mesma cor para cada grupo nos dois gráficos; Perdidos em cinza.",
    ],
}

# ---------------------------------------------------------------- página 3: rotas por grupo
P3_LARG_BARRAS = 520
P3_X_TABELA = MARGEM + P3_LARG_BARRAS + VAO         # 560
P3_LARG_TABELA = W - MARGEM - P3_X_TABELA           # 696
P3_X_NOTA = X_KPI[1]                                # 336

# painel "Como ler o índice": texto desenhado no próprio fundo, sem visual dentro
_nota = {"x": P3_X_NOTA, "y": Y_LINHA1, "w": W - MARGEM - P3_X_NOTA, "h": ALTURA_KPI, "kpi": True, "visuais": [],
         "nota": [("Como ler o índice", True),
                  ("1,0 = o grupo compra a rota na mesma proporção que todos os clientes. "
                   "Acima de 1, compra mais; abaixo de 1, compra menos.", False),
                  ("Exemplo: o Possível revendedor tem índice 4,96 na rota Local 0051 → Local 0001, "
                   "quase 5 vezes a média.", False)]}

PAGINA3 = {
    "titulo": "Rotas por grupo",
    "subtitulo": "Quais trechos cada grupo mais compra e onde ele foge da média",
    "rodape": "Fonte: base de compras ClickBus, set/2013 a abr/2024  ·  As 20 rotas mais compradas de cada grupo "
              "(trecho de ida)  ·  Dados anonimizados para divulgação: os locais aparecem como códigos, "
              "sem o nome da cidade",
    "paineis": [
        painel("Segmentação: grupo (seleção única)", MARGEM, Y_LINHA1, LARGURA_KPI, ALTURA_KPI),
        _nota,
        painel("Barras: 10 rotas mais compradas do grupo", MARGEM, Y_LINHA2, P3_LARG_BARRAS, Y_FIM - Y_LINHA2),
        painel("Tabela: rotas do grupo e índice", P3_X_TABELA, Y_LINHA2, P3_LARG_TABELA, Y_FIM - Y_LINHA2),
    ],
    "ajustes": [
        "- **Segmentação:** `grupo_resumo[grupo]`, estilo **Lista suspensa**, com **Seleção única** ligada "
        "(Formatar visual → Visual → Configurações da segmentação → Seleção). Com mais de um grupo, o índice perde o "
        "sentido. Deixe um grupo escolhido (ex.: Campeões) antes de salvar.",
        "- **Barras:** eixo Y `grupo_rota[rota]`, eixo X `compras` (soma). Filtro do visual: `posicao` "
        "**é menor ou igual a** 10 (Filtragem avançada). Ordene por compras, maior para menor.",
        "- **Tabela:** `rota`, `compras`, `pct_compras_do_grupo`, `pct_compras_geral`, `indice_vs_geral`, todas com "
        "**Não resumir**. As colunas `pct_*` vêm de 0 a 100: não formate como porcentagem.",
        "- **Índice em destaque:** na coluna `indice_vs_geral`, **Formatação condicional → Barras de dados**, "
        "cor `#D6B1FF`. Ordene a tabela por compras.",
        "- **Cor das barras:** `#5D1499`, a mesma do Ticket médio na Página 2.",
    ],
}

PAGINAS = {1: PAGINA1, 2: PAGINA2, 3: PAGINA3}
LILAS_NOTA = (248, 240, 255)     # #F8F0FF


def k(v):
    return int(round(v * K))


def fonte(arquivo, tamanho):
    return ImageFont.truetype(str(FONTE / arquivo), k(tamanho))


def texto_espacado(d, x, y, s, f, cor, espaco):
    """Texto com espaço extra entre as letras (para a etiqueta em maiúsculas)."""
    for ch in s:
        d.text((k(x), k(y)), ch, font=f, fill=cor)
        x += d.textlength(ch, font=f) / K + espaco


def faixa_degrade(img):
    d = ImageDraw.Draw(img)
    largura = k(W)
    for px in range(largura):
        t = px / (largura - 1)
        cor = tuple(int(round(a + (b - a) * t)) for a, b in zip(ROXO_ESCURO, ROXO_MARCA))
        d.line([(px, 0), (px, k(ALTURA_FAIXA))], fill=cor)
    d.rectangle([0, k(ALTURA_FAIXA), largura, k(ALTURA_FAIXA + 3)], fill=ROXO_VIVO)


def onibus(d, cx, cy):
    d.ellipse([k(cx - 28), k(cy - 28), k(cx + 28), k(cy + 28)], fill=ROXO_VIVO)
    d.rounded_rectangle([k(cx - 13), k(cy - 16), k(cx + 13), k(cy + 11)], radius=k(5), fill=BRANCO)
    d.rounded_rectangle([k(cx - 9), k(cy - 12), k(cx + 9), k(cy - 2)], radius=k(2), fill=ROXO_VIVO)
    d.ellipse([k(cx - 9), k(cy + 2), k(cx - 5), k(cy + 6)], fill=ROXO_VIVO)
    d.ellipse([k(cx + 5), k(cy + 2), k(cx + 9), k(cy + 6)], fill=ROXO_VIVO)
    d.rounded_rectangle([k(cx - 10), k(cy + 10), k(cx - 5), k(cy + 16)], radius=k(1.5), fill=BRANCO)
    d.rounded_rectangle([k(cx + 5), k(cy + 10), k(cx + 10), k(cy + 16)], radius=k(1.5), fill=BRANCO)


def rota_decorativa(base):
    """Linha pontilhada com três paradas, bem discreta, no meio da faixa (o canto direito fica livre)."""
    camada = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(camada)
    x0, x1 = 600, 1040
    pontos = []
    x = x0
    while x <= x1:
        y = 48 + 20 * math.sin((x - x0) / (x1 - x0) * 2 * math.pi * 1.0)
        pontos.append((x, y))
        x += 11
    for x, y in pontos:
        d.ellipse([k(x - 1.6), k(y - 1.6), k(x + 1.6), k(y + 1.6)], fill=(255, 255, 255, 70))
    for fracao in (0.0, 0.5, 1.0):
        x = x0 + (x1 - x0) * fracao
        y = 48 + 20 * math.sin(fracao * 2 * math.pi)
        d.ellipse([k(x - 6), k(y - 6), k(x + 6), k(y + 6)], fill=(255, 255, 255, 30), outline=(255, 255, 255, 120), width=k(1.5))
        d.ellipse([k(x - 2.5), k(y - 2.5), k(x + 2.5), k(y + 2.5)], fill=(255, 255, 255, 170))
    base.alpha_composite(camada)


def desenha_fundo(pagina):
    base = Image.new("RGBA", (k(W), k(H)), FUNDO + (255,))
    faixa = base.convert("RGB")
    faixa_degrade(faixa)
    base = faixa.convert("RGBA")
    rota_decorativa(base)

    d = ImageDraw.Draw(base)
    onibus(d, 60, 48)
    f_tag = fonte("segoeuib.ttf", 11)
    f_titulo = fonte("segoeuib.ttf", 26)
    f_sub = fonte("segoeui.ttf", 13)
    texto_espacado(d, 100, 14, "CLICKBUS  ·  GROWTH", f_tag, LILAS_TAG, 1.6)
    d.text((k(100), k(26)), pagina["titulo"], font=f_titulo, fill=BRANCO)
    d.text((k(100), k(64)), pagina["subtitulo"], font=f_sub, fill=LILAS_SUB)

    # sombras dos painéis (uma camada só, desfocada)
    sombra = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ds = ImageDraw.Draw(sombra)
    for p in pagina["paineis"]:
        x, y, w, h = p["x"], p["y"], p["w"], p["h"]
        ds.rounded_rectangle([k(x), k(y + 3), k(x + w), k(y + h + 3)], radius=k(14), fill=SOMBRA)
    sombra = sombra.filter(ImageFilter.GaussianBlur(k(6)))
    base.alpha_composite(sombra)

    d = ImageDraw.Draw(base)
    for p in pagina["paineis"]:
        x, y, w, h = p["x"], p["y"], p["w"], p["h"]
        miolo = LILAS_NOTA if "nota" in p else BRANCO
        if p["kpi"]:   # cartões de indicador: borda roxa fina à esquerda
            d.rounded_rectangle([k(x), k(y), k(x + w), k(y + h)], radius=k(14), fill=ROXO_VIVO)
            d.rounded_rectangle([k(x + 5), k(y), k(x + w), k(y + h)], radius=k(14), fill=miolo)
        else:
            d.rounded_rectangle([k(x), k(y), k(x + w), k(y + h)], radius=k(14), fill=miolo)
        if "nota" in p:   # texto fixo desenhado no próprio fundo
            f_negrito, f_normal = fonte("segoeuib.ttf", 13), fonte("segoeui.ttf", 12)
            ty = y + 12
            for linha, negrito in p["nota"]:
                f = f_negrito if negrito else f_normal
                if d.textlength(linha, font=f) / K > w - 40:
                    print(f"  AVISO: linha da nota passa do painel: {linha[:40]}...")
                d.text((k(x + 22), k(ty)), linha, font=f, fill=ROXO_ESCURO if negrito else CINZA_TEXTO)
                ty += 22 if negrito else 19

    f_rodape = fonte("segoeui.ttf", 11)
    largura_rodape = d.textlength(pagina["rodape"], font=f_rodape) / K
    if MARGEM + largura_rodape > W - MARGEM:
        print(f"  AVISO: o rodapé passa da margem ({largura_rodape:.0f} px)")
    d.text((k(MARGEM), k(Y_FIM + 14)), pagina["rodape"], font=f_rodape, fill=CINZA_TEXTO)
    return base


def reduz(img):
    return img.resize((W * ESC, H * ESC), Image.LANCZOS)


def visuais(pagina):
    return [v for p in pagina["paineis"] for v in p["visuais"]]


def com_guia(img_final, pagina):
    """Cópia com a posição de cada visual marcada (só para consulta)."""
    g = img_final.copy()
    d = ImageDraw.Draw(g, "RGBA")
    f = ImageFont.truetype(str(FONTE / "segoeuib.ttf"), 11 * ESC)
    for nome, x, y, w, h in visuais(pagina):
        box = [x * ESC, y * ESC, (x + w) * ESC, (y + h) * ESC]
        d.rectangle(box, fill=(165, 40, 255, 22), outline=(165, 40, 255, 200), width=2)
        rotulo = f"{nome}  ({x}, {y})  {w}×{h}"
        if d.textlength(rotulo, font=f) > box[2] - box[0] - 16 * ESC:   # visual estreito: rótulo em duas linhas
            rotulo = f"{nome}\n({x}, {y})  {w}×{h}"
        d.multiline_text((box[0] + 8 * ESC, box[1] + 6 * ESC), rotulo, font=f, fill=(75, 0, 85, 255))
    return g


def escreve_posicoes(n, pagina):
    L = [f"# Página {n}: posição e tamanho dos visuais\n",
         "Gerado por `dashboard/gerar_fundos.py`. A página deve ser **16:9 (1280×720)**. "
         "Em cada visual: **Formatar visual → Geral → Propriedades → Tamanho e posição**. "
         "Cada visual fica 8 px para dentro do painel branco.\n",
         "| Visual | Posição horizontal | Posição vertical | Largura | Altura |", "|---|---|---|---|---|"]
    for nome, x, y, w, h in visuais(pagina):
        L.append(f"| {nome} | {x} | {y} | {w} | {h} |")
    L += ["",
          "## Ajustes nos visuais",
          "- **Plano de fundo do visual desligado** (Formatar visual → Geral → Efeitos → Plano de fundo), "
          "para o painel branco aparecer.",
          *pagina["ajustes"],
          "- **Imagem de fundo da página:** Formatar página → Tela de fundo (plano de fundo da tela) → Imagem → "
          f"`fundo_pagina{n}.png`, ajuste \"Ajustar\", transparência 0%.",
          "- **Logo:** o canto direito da faixa roxa (a partir de x = 1060) está livre."]
    (PASTA / f"pagina{n}_posicoes.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    SAIDA.mkdir(parents=True, exist_ok=True)
    escolhidas = [int(a) for a in sys.argv[1:]] or sorted(PAGINAS)
    for n in escolhidas:
        pagina = PAGINAS[n]
        final = reduz(desenha_fundo(pagina)).convert("RGB")
        final.save(SAIDA / f"fundo_pagina{n}.png", optimize=True)
        com_guia(final, pagina).save(SAIDA / f"fundo_pagina{n}_guia.png", optimize=True)
        escreve_posicoes(n, pagina)
        print("Gerado:", SAIDA / f"fundo_pagina{n}.png", final.size)


if __name__ == "__main__":
    main()
