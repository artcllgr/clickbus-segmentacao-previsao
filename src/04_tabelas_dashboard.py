#!/usr/bin/env python3
"""
Passo 4 - Tabelas extras para o dashboard.

Gera duas tabelas pequenas, a partir dos grupos criados no passo 3:

  1. grupo_mes   Evolução mensal de cada grupo: compras, clientes ativos, receita, ticket, % com volta.
                 Lê-se assim: "como os clientes que HOJE são do grupo X compraram ao longo do tempo".
  2. grupo_rota  As 20 rotas (trecho de ida) mais compradas por grupo, com o índice que mostra se o
                 grupo compra aquela rota mais (ou menos) do que a média de todos os clientes.

Os locais são anonimizados na origem dos dados: as rotas aparecem como "Local 0012 -> Local 0034".
Compras com origem igual ao destino (código de local desconhecido) ficam fora da tabela de rotas.

Saídas: tabelas no banco, CSVs em data/powerbi/ (formato brasileiro) e docs/04_relatorio_tabelas_dashboard.md.

Uso:  python src/04_tabelas_dashboard.py
"""
import csv
import sqlite3
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DB = RAIZ / "data" / "clickbus.db"
PASTA_PBI = RAIZ / "data" / "powerbi"
RELATORIO = RAIZ / "docs" / "04_relatorio_tabelas_dashboard.md"

TOP_ROTAS = 20
MESES_PARCIAIS = {"2013-09", "2024-04"}  # a base começa em 12/09/2013 e termina em 01/04/2024
ORDEM = ["Campeões", "Fiéis", "Novos e promissores", "Em risco", "Compra única esfriando", "Perdidos",
         "Possível revendedor"]


def n(x):
    return f"{x:_}".replace("_", ".")


def br(x, casas=2):
    return f"{x:.{casas}f}".replace(".", ",")


def pct(a, b, casas=1):
    return f"{100 * a / b:.{casas}f}%".replace(".", ",")


def escreve_csv(caminho, cabecalho, linhas):
    with open(caminho, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(cabecalho)
        w.writerows(linhas)


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # o terminal do Windows não aceita "→" por padrão
    con = sqlite3.connect(DB)
    q = lambda sql, *p: con.execute(sql, p).fetchall()
    PASTA_PBI.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------ 1. evolução mensal por grupo
    base_mes = q("""
        SELECT m.grupo, substr(f.data_compra, 1, 7) AS mes, COUNT(*), COUNT(DISTINCT f.cliente_id),
               SUM(f.valor), SUM(f.qtd_passagens), SUM(f.tem_volta)
        FROM fato_compra f
        JOIN cliente_metricas m ON m.cliente_id = f.cliente_id
        WHERE f.qualidade = 'ok'
        GROUP BY m.grupo, mes ORDER BY m.grupo, mes""")
    linhas_mes = []
    for grupo, mes, compras, ativos, receita, passagens, com_volta in base_mes:
        linhas_mes.append({
            "grupo": grupo, "mes": f"{mes}-01", "ano": int(mes[:4]), "mes_numero": int(mes[5:7]),
            "mes_completo": 0 if mes in MESES_PARCIAIS else 1,
            "compras": compras, "clientes_ativos": ativos, "receita": round(receita, 2),
            "ticket_medio": round(receita / compras, 2), "passagens": passagens,
            "pct_compras_com_volta": round(100 * com_volta / compras, 1),
        })

    con.execute("DROP TABLE IF EXISTS grupo_mes")
    con.execute("""CREATE TABLE grupo_mes (grupo TEXT, mes TEXT, ano INTEGER, mes_numero INTEGER, mes_completo INTEGER,
                   compras INTEGER, clientes_ativos INTEGER, receita REAL, ticket_medio REAL, passagens INTEGER,
                   pct_compras_com_volta REAL)""")
    cols_mes = list(linhas_mes[0].keys())
    con.executemany(f"INSERT INTO grupo_mes VALUES ({','.join('?' * len(cols_mes))})",
                    [tuple(r[c] for c in cols_mes) for r in linhas_mes])
    escreve_csv(PASTA_PBI / "grupo_mes.csv", cols_mes,
                [[r[c] if isinstance(r[c], (str, int)) else br(r[c], 1 if c == "pct_compras_com_volta" else 2)
                  for c in cols_mes] for r in linhas_mes])

    # conferência com o resumo do passo 3
    res = {g: (c, r) for g, c, r in q("SELECT grupo, compras, receita FROM grupo_resumo")}
    soma_mes = {}
    for r in linhas_mes:
        a, b = soma_mes.get(r["grupo"], (0, 0.0))
        soma_mes[r["grupo"]] = (a + r["compras"], b + r["receita"])
    confere_mes = all(res[g][0] == soma_mes[g][0] and abs(res[g][1] - soma_mes[g][1]) < 1 for g in res)

    # ------------------------------------------------------------------ 2. rotas por grupo
    rotulo = dict(q("SELECT local_id, rotulo FROM dim_local"))
    brutas = q("""
        SELECT m.grupo, f.origem_ida_id, f.destino_ida_id, COUNT(*), COUNT(DISTINCT f.cliente_id), SUM(f.valor)
        FROM fato_compra f
        JOIN cliente_metricas m ON m.cliente_id = f.cliente_id
        WHERE f.qualidade = 'ok' AND f.origem_ida_id <> f.destino_ida_id
        GROUP BY m.grupo, f.origem_ida_id, f.destino_ida_id""")
    excluidas = dict(q("""
        SELECT m.grupo, COUNT(*) FROM fato_compra f JOIN cliente_metricas m ON m.cliente_id = f.cliente_id
        WHERE f.qualidade = 'ok' AND f.origem_ida_id = f.destino_ida_id GROUP BY m.grupo"""))

    total_grupo, total_rota, total_geral = {}, {}, 0
    for g, o, d, c, _cli, _v in brutas:
        total_grupo[g] = total_grupo.get(g, 0) + c
        total_rota[(o, d)] = total_rota.get((o, d), 0) + c
        total_geral += c

    por_grupo = {}
    for g, o, d, c, cli, v in brutas:
        por_grupo.setdefault(g, []).append((c, v, o, d, cli))

    linhas_rota = []
    resumo_rotas = {}
    for g in ORDEM:
        rotas = sorted(por_grupo[g], key=lambda x: (-x[0], -x[1]))
        top10 = sum(x[0] for x in rotas[:10])
        resumo_rotas[g] = {"rotas": len(rotas), "pct_top10": 100 * top10 / total_grupo[g], "top": rotas[0]}
        for pos, (c, v, o, d, cli) in enumerate(rotas[:TOP_ROTAS], 1):
            p_grupo = c / total_grupo[g]
            p_geral = total_rota[(o, d)] / total_geral
            linhas_rota.append({
                "grupo": g, "posicao": pos, "rota": f"{rotulo[o]} → {rotulo[d]}",
                "origem": rotulo[o], "destino": rotulo[d],
                "compras": c, "clientes": cli, "receita": round(v, 2),
                "pct_compras_do_grupo": round(100 * p_grupo, 2),
                "pct_compras_geral": round(100 * p_geral, 2),
                "indice_vs_geral": round(p_grupo / p_geral, 2),
            })

    con.execute("DROP TABLE IF EXISTS grupo_rota")
    con.execute("""CREATE TABLE grupo_rota (grupo TEXT, posicao INTEGER, rota TEXT, origem TEXT, destino TEXT,
                   compras INTEGER, clientes INTEGER, receita REAL, pct_compras_do_grupo REAL,
                   pct_compras_geral REAL, indice_vs_geral REAL)""")
    cols_rota = list(linhas_rota[0].keys())
    con.executemany(f"INSERT INTO grupo_rota VALUES ({','.join('?' * len(cols_rota))})",
                    [tuple(r[c] for c in cols_rota) for r in linhas_rota])
    con.commit()
    escreve_csv(PASTA_PBI / "grupo_rota.csv", cols_rota,
                [[r[c] if isinstance(r[c], (str, int)) else br(r[c]) for c in cols_rota] for r in linhas_rota])

    # ------------------------------------------------------------------ relatório
    L = []
    add = L.append
    add("# Passo 4: tabelas extras para o dashboard\n")
    add("Gerado por `src/04_tabelas_dashboard.py`. Os grupos são os do passo 3 (foto em 02/04/2024).\n")

    add("## 1. Evolução mensal por grupo (`grupo_mes.csv`)\n")
    add(f"{n(len(linhas_mes))} linhas: uma por grupo e mês, de 2013-09 a 2024-04. "
        "Leitura correta: _como os clientes que hoje estão no grupo compraram ao longo do tempo_. "
        "Por isso o grupo \"Perdidos\" não tem compras nos últimos 2 anos: é assim que ele é definido. "
        "A coluna `mes_completo` vale 0 em 2013-09 e 2024-04 (meses parciais): filtre no Power BI para não distorcer as linhas.\n")
    anos = sorted({r["ano"] for r in linhas_mes})
    por_ano = {}
    for r in linhas_mes:
        por_ano[(r["grupo"], r["ano"])] = por_ano.get((r["grupo"], r["ano"]), 0) + r["compras"]
    add("Compras por ano (todas as compras dos clientes de cada grupo):\n")
    add("| Grupo | " + " | ".join(str(a) for a in anos) + " |")
    add("|---|" + "---|" * len(anos))
    for g in ORDEM:
        add(f"| {g} | " + " | ".join(n(por_ano.get((g, a), 0)) for a in anos) + " |")
    add("\n_2013 e 2024 são anos parciais._")
    add(f"\nConferência: soma de compras e receita de `grupo_mes` por grupo igual a `grupo_resumo`: "
        f"{'**sim**' if confere_mes else '**NÃO**'}.\n")

    add("## 2. Rotas por grupo (`grupo_rota.csv`)\n")
    add(f"As {TOP_ROTAS} rotas (trecho de ida) mais compradas de cada grupo: {n(len(linhas_rota))} linhas. "
        "`indice_vs_geral` = participação da rota nas compras do grupo ÷ participação da rota nas compras de todos os clientes. "
        "Acima de 1, o grupo compra a rota mais que a média; abaixo de 1, menos.\n")
    add("| Grupo | Rotas distintas | % das compras nas 10 maiores rotas | Rota nº 1 | % das compras do grupo | Índice vs geral |\n|---|---|---|---|---|---|")
    for g in ORDEM:
        c, v, o, d, cli = resumo_rotas[g]["top"]
        add(f"| {g} | {n(resumo_rotas[g]['rotas'])} | {br(resumo_rotas[g]['pct_top10'], 1).replace('.', ',')}% | "
            f"{rotulo[o]} → {rotulo[d]} | {pct(c, total_grupo[g], 1)} | "
            f"{br((c / total_grupo[g]) / (total_rota[(o, d)] / total_geral))} |")
    add("\nCompras fora da tabela de rotas (origem igual ao destino, código de local desconhecido):\n")
    add("| Grupo | Compras excluídas | % das compras do grupo |\n|---|---|---|")
    for g in ORDEM:
        ex = excluidas.get(g, 0)
        add(f"| {g} | {n(ex)} | {pct(ex, ex + total_grupo[g], 2)} |")

    add("\n## Arquivos novos em `data/powerbi/`\n")
    add("- `grupo_mes.csv`: relacione `grupo_mes[grupo]` com `grupo_resumo[grupo]` e use `mes` (data) no eixo de tempo.")
    add("- `grupo_rota.csv`: relacione `grupo_rota[grupo]` com `grupo_resumo[grupo]`.")
    RELATORIO.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    con.close()


if __name__ == "__main__":
    main()
