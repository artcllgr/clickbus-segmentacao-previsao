#!/usr/bin/env python3
"""
Passo 2 - Métricas por cliente (base do RFM).

Para cada cliente calcula:
  - recência:   há quantos dias fez a última compra (até a data de referência)
  - frequência: quantas compras fez
  - valor:      quanto gastou no total
e algumas medidas extras que ajudam a descrever os grupos depois.

Decisões combinadas:
  - Só entram compras com qualidade = 'ok' (valor zero/negativo ficam de fora).
  - Data de referência ("hoje") = 02/04/2024, porque a base termina em 01/04/2024.
  - Todo o histórico (2013 a 2024) é usado.
  - Cliente com 100 compras ou mais é marcado como "possível revendedor/agência".

Uso:  python src/02_metricas_por_cliente.py
"""
import sqlite3
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DB = RAIZ / "data" / "clickbus.db"
RELATORIO = RAIZ / "docs" / "02_relatorio_metricas.md"

REFERENCIA = "2024-04-02"
LIMITE_REVENDEDOR = 100

SQL_METRICAS = """
CREATE TABLE cliente_metricas AS
SELECT
    cliente_id,
    CAST(julianday(:ref) - julianday(MAX(data_compra)) AS INTEGER)               AS recencia_dias,
    COUNT(*)                                                                     AS frequencia,
    ROUND(SUM(valor), 2)                                                         AS valor_total,
    MIN(data_compra)                                                             AS primeira_compra,
    MAX(data_compra)                                                             AS ultima_compra,
    CAST(julianday(MAX(data_compra)) - julianday(MIN(data_compra)) AS INTEGER)   AS dias_primeira_ate_ultima,
    ROUND(SUM(valor) / COUNT(*), 2)                                              AS ticket_medio,
    ROUND(1.0 * SUM(qtd_passagens) / COUNT(*), 2)                                AS passagens_por_compra,
    ROUND(100.0 * SUM(tem_volta) / COUNT(*), 1)                                  AS pct_compras_com_volta,
    COUNT(DISTINCT CASE WHEN origem_ida_id <> destino_ida_id
                        THEN origem_ida_id || '-' || destino_ida_id END)         AS trechos_distintos,
    COUNT(DISTINCT data_compra)                                                  AS dias_com_compra,
    CASE WHEN COUNT(*) >= :lim THEN 1 ELSE 0 END                                 AS possivel_revendedor
FROM fato_compra
WHERE qualidade = 'ok'
GROUP BY cliente_id
"""

FAIXAS_RECENCIA = [("até 30 dias", 0, 30), ("31 a 90", 31, 90), ("91 a 180", 91, 180),
                   ("181 a 365", 181, 365), ("1 a 2 anos", 366, 730), ("mais de 2 anos", 731, 10**6)]
FAIXAS_FREQ = [("1 compra", 1, 1), ("2", 2, 2), ("3 a 4", 3, 4), ("5 a 9", 5, 9),
               ("10 a 19", 10, 19), ("20 a 49", 20, 49), ("50 a 99", 50, 99), ("100 ou mais", 100, 10**6)]
FAIXAS_VALOR = [("até R$ 100", 0, 100), ("100 a 250", 100, 250), ("250 a 500", 250, 500),
                ("500 a 1.000", 500, 1000), ("1.000 a 5.000", 1000, 5000), ("mais de 5.000", 5000, 10**9)]


def n(x):
    return f"{x:_}".replace("_", ".")


def reais(x, casas=0):
    return f"{x:_.{casas}f}".replace(".", ",").replace("_", ".")


def pct(a, b, casas=1):
    return f"{100 * a / b:.{casas}f}%".replace(".", ",")


def percentil(valores, p):
    return valores[min(len(valores) - 1, int(p / 100 * len(valores)))]


def main():
    con = sqlite3.connect(DB)
    con.execute("DROP TABLE IF EXISTS cliente_metricas")
    con.execute(SQL_METRICAS, {"ref": REFERENCIA, "lim": LIMITE_REVENDEDOR})
    con.execute("CREATE UNIQUE INDEX idx_metricas_cliente ON cliente_metricas (cliente_id)")
    con.commit()

    q = lambda sql, *p: con.execute(sql, p).fetchall()
    total_cli = q("SELECT COUNT(*) FROM dim_cliente")[0][0]
    cols = ["cliente_id", "recencia_dias", "frequencia", "valor_total", "ticket_medio", "possivel_revendedor"]
    linhas = q(f"SELECT {','.join(cols)} FROM cliente_metricas")
    N = len(linhas)

    L = []
    add = L.append
    add("# Passo 2: métricas por cliente (base do RFM)\n")
    add(f"Gerado por `src/02_metricas_por_cliente.py`. Data de referência: **{REFERENCIA}**. "
        "Só compras com qualidade `ok`. Todo o histórico (2013 a 2024).\n")

    add("## Resumo\n")
    add("| Item | Valor |\n|---|---|")
    add(f"| Clientes na base | {n(total_cli)} |")
    add(f"| Clientes com métricas | {n(N)} |")
    add(f"| Clientes sem nenhuma compra válida (ficam de fora) | {n(total_cli - N)} |")
    rev = sum(1 for r in linhas if r[5] == 1)
    add(f"| Possíveis revendedores ou agências (100 compras ou mais) | {n(rev)} ({pct(rev, N, 2)}) |")
    rec_rev = sum(r[2] for r in linhas if r[5] == 1)
    val_rev = sum(r[3] for r in linhas if r[5] == 1)
    add(f"| Peso dos possíveis revendedores nas compras / no valor | "
        f"{pct(rec_rev, sum(r[2] for r in linhas))} / {pct(val_rev, sum(r[3] for r in linhas))} |")

    add("\n## Distribuição das três métricas\n")
    add("| Percentil | Recência (dias) | Frequência (compras) | Valor total (R$) | Ticket médio (R$) |\n|---|---|---|---|---|")
    rec = sorted(r[1] for r in linhas)
    fre = sorted(r[2] for r in linhas)
    val = sorted(r[3] for r in linhas)
    tic = sorted(r[4] for r in linhas)
    for p in (10, 25, 50, 75, 90, 99):
        add(f"| p{p} | {n(percentil(rec, p))} | {n(percentil(fre, p))} | "
            f"{reais(percentil(val, p))} | {reais(percentil(tic, p))} |")
    add(f"| máximo | {n(rec[-1])} | {n(fre[-1])} | {reais(val[-1])} | {reais(tic[-1])} |")

    def tabela_faixas(titulo, faixas, idx):
        add(f"\n### {titulo}\n")
        add("| Faixa | Clientes | % |\n|---|---|---|")
        for nome, a, b in faixas:
            c = sum(1 for r in linhas if a <= r[idx] <= b)
            add(f"| {nome} | {n(c)} | {pct(c, N)} |")

    tabela_faixas("Recência: há quanto tempo o cliente comprou pela última vez", FAIXAS_RECENCIA, 1)
    tabela_faixas("Frequência: quantas compras o cliente fez", FAIXAS_FREQ, 2)
    tabela_faixas("Valor: quanto o cliente gastou no total", FAIXAS_VALOR, 3)

    add("\n## Frequência x recência (nº de clientes)\n")
    add("Mostra onde os clientes se concentram. É a base para desenhar os grupos.\n")
    add("| Frequência \\ Recência | " + " | ".join(f[0] for f in FAIXAS_RECENCIA) + " |")
    add("|---|" + "---|" * len(FAIXAS_RECENCIA))
    for nome_f, fa, fb in FAIXAS_FREQ:
        celulas = []
        for _, ra, rb in FAIXAS_RECENCIA:
            celulas.append(n(sum(1 for r in linhas if fa <= r[2] <= fb and ra <= r[1] <= rb)))
        add(f"| {nome_f} | " + " | ".join(celulas) + " |")

    add("\n## Amostra da tabela `cliente_metricas`\n")
    add("| cliente_id | recência | frequência | valor total (R$) | ticket médio (R$) | primeira compra | última compra | % com volta | trechos | revendedor? |\n"
        "|---|---|---|---|---|---|---|---|---|---|")
    amostra = q("""SELECT * FROM (
                      SELECT cliente_id, recencia_dias, frequencia, valor_total, ticket_medio, primeira_compra,
                             ultima_compra, pct_compras_com_volta, trechos_distintos, possivel_revendedor
                      FROM cliente_metricas ORDER BY (cliente_id * 7919) % 100003 LIMIT 8)
                   UNION ALL
                   SELECT * FROM (
                      SELECT cliente_id, recencia_dias, frequencia, valor_total, ticket_medio, primeira_compra,
                             ultima_compra, pct_compras_com_volta, trechos_distintos, possivel_revendedor
                      FROM cliente_metricas ORDER BY valor_total DESC LIMIT 2)""")
    for cid, r_, f_, v_, t_, pc, uc, pv, tr, rv in amostra:
        add(f"| {cid} | {n(r_)} | {n(f_)} | {reais(v_, 2)} | {reais(t_, 2)} | {pc} | {uc} | "
            f"{str(pv).replace('.', ',')} | {tr} | {'sim' if rv else 'não'} |")
    add("\n_As 8 primeiras linhas são um sorteio fixo; as 2 últimas são os clientes que mais gastaram._")

    RELATORIO.parent.mkdir(parents=True, exist_ok=True)
    RELATORIO.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    con.close()


if __name__ == "__main__":
    main()
