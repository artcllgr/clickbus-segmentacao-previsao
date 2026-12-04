#!/usr/bin/env python3
"""
Passo 3 - Criar os grupos de clientes (segmentação por regras RFM).

Cada cliente cai em um único grupo, avaliado na ordem abaixo. Os prazos vêm do próprio dado:
180 dias cobrem cerca de 79% das recompras e 2 anos (730 dias) cobrem cerca de 95%.

  1. Possível revendedor      100 compras ou mais
  2. Campeões                 10+ compras e última compra há até 180 dias
  3. Fiéis                    3 a 9 compras e última compra há até 180 dias
  4. Novos e promissores      1 ou 2 compras e última compra há até 180 dias
  5. Perdidos                 última compra há mais de 730 dias
  6. Em risco                 2+ compras e última compra entre 181 e 730 dias
  7. Compra única esfriando   1 compra e última compra entre 181 e 730 dias

Saídas:
  - coluna `grupo` na tabela cliente_metricas e tabela grupo_resumo (no banco)
  - data/powerbi/clientes_grupos.csv e data/powerbi/grupo_resumo.csv  (formato brasileiro: ; e vírgula decimal)
  - docs/03_relatorio_grupos.md

Uso:  python src/03_criar_grupos.py
"""
import csv
import sqlite3
import statistics
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DB = RAIZ / "data" / "clickbus.db"
PASTA_PBI = RAIZ / "data" / "powerbi"
RELATORIO = RAIZ / "docs" / "03_relatorio_grupos.md"

DIAS_ATIVO = 180
DIAS_PERDIDO = 730

# ordem, nome, regra (texto), ação sugerida
GRUPOS = [
    (1, "Campeões", "10 ou mais compras e última compra há até 180 dias",
     "Programa de fidelidade, acesso antecipado e pedido de indicação"),
    (2, "Fiéis", "3 a 9 compras e última compra há até 180 dias",
     "Lembrar rotas favoritas e estimular mais uma viagem"),
    (3, "Novos e promissores", "1 ou 2 compras e última compra há até 180 dias",
     "Incentivar a próxima compra nos primeiros 30 dias"),
    (4, "Em risco", "2 ou mais compras e última compra entre 181 dias e 2 anos",
     "Reativação com cupom e e-mail de saudade"),
    (5, "Compra única esfriando", "1 compra e última compra entre 181 dias e 2 anos",
     "Lembrar o trecho comprado e dar um motivo para voltar"),
    (6, "Perdidos", "Última compra há mais de 2 anos",
     "Campanha barata em massa, sem mídia paga"),
    (7, "Possível revendedor", "100 compras ou mais",
     "Tratar à parte (conta empresarial)"),
]

# Contagens que eu apresentei na proposta; o script confere se o resultado bate
ESPERADO = {"Campeões": 14264, "Fiéis": 36185, "Novos e promissores": 61211, "Em risco": 92773,
            "Compra única esfriando": 64475, "Perdidos": 312541, "Possível revendedor": 302}

CASE_GRUPO = f"""
CASE
    WHEN possivel_revendedor = 1                                   THEN 'Possível revendedor'
    WHEN frequencia >= 10 AND recencia_dias <= {DIAS_ATIVO}         THEN 'Campeões'
    WHEN frequencia BETWEEN 3 AND 9 AND recencia_dias <= {DIAS_ATIVO} THEN 'Fiéis'
    WHEN frequencia <= 2 AND recencia_dias <= {DIAS_ATIVO}          THEN 'Novos e promissores'
    WHEN recencia_dias > {DIAS_PERDIDO}                             THEN 'Perdidos'
    WHEN frequencia >= 2                                           THEN 'Em risco'
    ELSE 'Compra única esfriando'
END
"""


def n(x):
    return f"{x:_}".replace("_", ".")


def br(x, casas=2):
    """Número no formato brasileiro (vírgula decimal), sem separador de milhar."""
    return f"{x:.{casas}f}".replace(".", ",")


def reais(x, casas=0):
    return f"{x:_.{casas}f}".replace(".", ",").replace("_", ".")


def pct(a, b, casas=1):
    return f"{100 * a / b:.{casas}f}%".replace(".", ",")


def main():
    con = sqlite3.connect(DB)
    q = lambda sql, *p: con.execute(sql, p).fetchall()

    colunas = [r[1] for r in q("PRAGMA table_info(cliente_metricas)")]
    if "grupo" not in colunas:
        con.execute("ALTER TABLE cliente_metricas ADD COLUMN grupo TEXT")
    con.execute(f"UPDATE cliente_metricas SET grupo = {CASE_GRUPO}")
    con.execute("CREATE INDEX IF NOT EXISTS idx_metricas_grupo ON cliente_metricas (grupo)")
    con.commit()

    # ---------------------------------------------------------------- conferência com a proposta
    reais_n = dict(q("SELECT grupo, COUNT(*) FROM cliente_metricas GROUP BY grupo"))
    confere = reais_n == ESPERADO
    sem_grupo = q("SELECT COUNT(*) FROM cliente_metricas WHERE grupo IS NULL")[0][0]
    total = sum(reais_n.values())

    # ---------------------------------------------------------------- resumo por grupo
    linhas = q("""SELECT grupo, recencia_dias, frequencia, valor_total FROM cliente_metricas""")
    por_grupo = {}
    for g, r, f, v in linhas:
        d = por_grupo.setdefault(g, {"rec": [], "fre": [], "val": []})
        d["rec"].append(r)
        d["fre"].append(f)
        d["val"].append(v)
    volta = {g: (a, b) for g, a, b in q("""
        SELECT m.grupo, SUM(f.tem_volta), COUNT(*) FROM fato_compra f
        JOIN cliente_metricas m ON m.cliente_id = f.cliente_id
        WHERE f.qualidade = 'ok' GROUP BY m.grupo""")}
    compras_total = sum(sum(d["fre"]) for d in por_grupo.values())
    receita_total = sum(sum(d["val"]) for d in por_grupo.values())

    resumo = []
    for ordem, nome, regra, acao in GRUPOS:
        d = por_grupo[nome]
        cli, comp, rec = len(d["val"]), sum(d["fre"]), sum(d["val"])
        resumo.append({
            "ordem": ordem, "grupo": nome, "regra": regra, "acao_sugerida": acao,
            "clientes": cli, "pct_clientes": round(100 * cli / total, 2),
            "compras": comp, "pct_compras": round(100 * comp / compras_total, 2),
            "receita": round(rec, 2), "pct_receita": round(100 * rec / receita_total, 2),
            "receita_por_cliente": round(rec / cli, 2), "ticket_medio": round(rec / comp, 2),
            "compras_por_cliente": round(comp / cli, 2),
            "recencia_mediana_dias": int(statistics.median(d["rec"])),
            "frequencia_mediana": int(statistics.median(d["fre"])),
            "pct_compras_com_volta": round(100 * volta[nome][0] / volta[nome][1], 1),
        })

    con.execute("DROP TABLE IF EXISTS grupo_resumo")
    cols = list(resumo[0].keys())
    tipos = {"grupo": "TEXT", "regra": "TEXT", "acao_sugerida": "TEXT"}
    con.execute("CREATE TABLE grupo_resumo (" + ", ".join(f"{c} {tipos.get(c, 'REAL')}" for c in cols) + ")")
    con.executemany(f"INSERT INTO grupo_resumo VALUES ({','.join('?' * len(cols))})",
                    [tuple(r[c] for c in cols) for r in resumo])
    con.commit()

    # ---------------------------------------------------------------- CSVs para o Power BI (formato brasileiro)
    PASTA_PBI.mkdir(parents=True, exist_ok=True)
    inteiras = {"ordem", "clientes", "compras", "recencia_mediana_dias", "frequencia_mediana"}
    with open(PASTA_PBI / "grupo_resumo.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(cols)
        for r in resumo:
            w.writerow([r[c] if (c in inteiras or isinstance(r[c], str)) else br(r[c]) for c in cols])

    cabecalho = ["cliente_id", "grupo", "recencia_dias", "frequencia", "valor_total", "ticket_medio",
                 "primeira_compra", "ultima_compra", "pct_compras_com_volta"]
    with open(PASTA_PBI / "clientes_grupos.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(cabecalho)
        cur = con.execute(f"SELECT {','.join(cabecalho)} FROM cliente_metricas ORDER BY cliente_id")
        for lin in cur:
            cid, g, rec, fre, val, tic, pc, uc, pv = lin
            w.writerow([cid, g, rec, fre, br(val), br(tic), pc, uc, br(pv, 1)])
    tamanho = (PASTA_PBI / "clientes_grupos.csv").stat().st_size / 1024 / 1024

    # ---------------------------------------------------------------- relatório
    L = []
    add = L.append
    add("# Passo 3: grupos de clientes\n")
    add("Gerado por `src/03_criar_grupos.py`. Cada cliente cai em **um único grupo**, avaliado na ordem da tabela de regras. "
        "Os grupos são uma **foto em 02/04/2024**: descrevem o cliente hoje, a partir de todo o seu histórico.\n")
    add("## Regras\n")
    add("| Ordem | Grupo | Regra | Ação sugerida de Growth |\n|---|---|---|---|")
    for ordem, nome, regra, acao in GRUPOS:
        add(f"| {ordem} | {nome} | {regra} | {acao} |")
    add("\nOs prazos vêm do próprio dado: 180 dias cobrem cerca de 79% das recompras e 2 anos cobrem cerca de 95%. "
        "A regra de revendedor é avaliada primeiro.\n")
    add("## Tamanho e valor de cada grupo\n")
    add("| Grupo | Clientes | % clientes | Compras | % compras | Receita (R$) | % receita | Receita por cliente (R$) | Ticket médio (R$) | Compras por cliente |\n"
        "|---|---|---|---|---|---|---|---|---|---|")
    for r in resumo:
        add(f"| {r['grupo']} | {n(r['clientes'])} | {str(r['pct_clientes']).replace('.', ',')}% | {n(r['compras'])} | "
            f"{str(r['pct_compras']).replace('.', ',')}% | {reais(r['receita'])} | {str(r['pct_receita']).replace('.', ',')}% | "
            f"{reais(r['receita_por_cliente'], 2)} | {reais(r['ticket_medio'], 2)} | {br(r['compras_por_cliente'])} |")
    add("\n## Perfil de cada grupo\n")
    add("| Grupo | Recência mediana (dias) | Frequência mediana | % das compras com volta |\n|---|---|---|---|")
    for r in resumo:
        add(f"| {r['grupo']} | {n(r['recencia_mediana_dias'])} | {r['frequencia_mediana']} | "
            f"{str(r['pct_compras_com_volta']).replace('.', ',')}% |")
    add("\n## Conferência\n")
    add(f"- Clientes classificados: {n(total)}; sem grupo: {sem_grupo}.")
    add("- Contagens iguais às que apresentei na proposta: " + ("**sim**." if confere else "**não**, veja a diferença no terminal."))
    add("\n## Arquivos para o Power BI\n")
    add("Em `data/powerbi/`, em formato brasileiro (separador `;`, vírgula decimal, UTF-8 com BOM):\n")
    add(f"- `clientes_grupos.csv`: uma linha por cliente ({n(total)} linhas, {tamanho:.0f} MB).")
    add("- `grupo_resumo.csv`: uma linha por grupo, com regra, ação sugerida e indicadores.\n")
    add("Relacionamento sugerido no Power BI: `clientes_grupos[grupo]` (muitos) para `grupo_resumo[grupo]` (um).")

    RELATORIO.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    if not confere:
        print("\nDIFERENÇA em relação à proposta:")
        for k in ESPERADO:
            print(f"  {k}: esperado {ESPERADO[k]}  obtido {reais_n.get(k)}")
    con.close()


if __name__ == "__main__":
    main()
