#!/usr/bin/env python3
"""
Passo 1 - Carregar e limpar os dados da ClickBus.

O que faz:
  1. Lê o CSV (1,7 milhão de compras, ids anonimizados) sem alterá-lo.
  2. Troca os códigos longos (hash) por números curtos: cliente, local e viação.
  3. Trata a "viagem de volta ausente" (o CSV usa 0 e 1 como marcadores) e marca como NULL.
  4. Marca compras com valor zero, negativo ou quantidade inválida (não apaga nenhuma linha).
  5. Grava tudo em um banco SQLite local (data/clickbus.db) e escreve um relatório de qualidade.

Uso:  python src/01_carregar_e_limpar.py [caminho_do_csv]
"""
import csv
import sqlite3
import sys
import time
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CSV_PADRAO = RAIZ / "data" / "bruto" / "df_t.csv"   # CSV original do case (fica fora do GitHub)
DB = RAIZ / "data" / "clickbus.db"
RELATORIO = RAIZ / "docs" / "01_relatorio_limpeza.md"

ESQUEMA = """
CREATE TABLE dim_local (
    local_id     INTEGER PRIMARY KEY,   -- 1 = local mais usado
    local_hash   TEXT,                  -- código original anonimizado
    rotulo       TEXT,
    vezes_usado  INTEGER
);
CREATE TABLE dim_viacao (
    viacao_id    INTEGER PRIMARY KEY,   -- 1 = viação com mais compras
    viacao_hash  TEXT,
    rotulo       TEXT,
    vezes_usada  INTEGER
);
CREATE TABLE dim_cliente (
    cliente_id   INTEGER PRIMARY KEY,
    cliente_hash TEXT
);
CREATE TABLE fato_compra (
    compra_id        INTEGER PRIMARY KEY,
    cliente_id       INTEGER,
    data_compra      TEXT,              -- AAAA-MM-DD
    hora_compra      TEXT,              -- HH:MM:SS
    origem_ida_id    INTEGER,
    destino_ida_id   INTEGER,
    origem_volta_id  INTEGER,           -- NULL = sem viagem de volta
    destino_volta_id INTEGER,
    viacao_ida_id    INTEGER,
    viacao_volta_id  INTEGER,           -- NULL = sem viagem de volta
    tem_volta        INTEGER,           -- 1 = a compra inclui volta
    valor            REAL,              -- GMV: valor total da compra
    qtd_passagens    INTEGER,
    qualidade        TEXT               -- ok | valor_zero | valor_negativo | qtd_invalida
);
"""


def passo1_contar(caminho):
    """Conta quantas vezes cada local e cada viação aparece (para numerar por popularidade)."""
    locais, viacoes = Counter(), Counter()
    with open(caminho, newline="", encoding="utf-8") as f:
        r = csv.reader(f)
        cab = next(r)
        ix = {c: i for i, c in enumerate(cab)}
        io, idd = ix["place_origin_departure"], ix["place_destination_departure"]
        ior, idr = ix["place_origin_return"], ix["place_destination_return"]
        vi, vr = ix["fk_departure_ota_bus_company"], ix["fk_return_ota_bus_company"]
        for lin in r:
            locais[lin[io]] += 1
            locais[lin[idd]] += 1
            if lin[ior] != "0":
                locais[lin[ior]] += 1
            if lin[idr] != "0":
                locais[lin[idr]] += 1
            viacoes[lin[vi]] += 1
            if lin[vr] != "1":
                viacoes[lin[vr]] += 1
    return locais, viacoes


def main():
    caminho = Path(sys.argv[1]) if len(sys.argv) > 1 else CSV_PADRAO
    if not caminho.exists():
        raise SystemExit(f"CSV não encontrado: {caminho}")
    t0 = time.time()

    print("1/3 Contando locais e viações...")
    locais, viacoes = passo1_contar(caminho)
    id_local = {h: i for i, (h, _) in enumerate(locais.most_common(), 1)}
    id_via = {h: i for i, (h, _) in enumerate(viacoes.most_common(), 1)}

    DB.parent.mkdir(parents=True, exist_ok=True)
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    con.executescript("PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF;" + ESQUEMA)

    con.executemany("INSERT INTO dim_local VALUES (?,?,?,?)",
                    [(id_local[h], h, f"Local {id_local[h]:04d}", n) for h, n in locais.items()])
    con.executemany("INSERT INTO dim_viacao VALUES (?,?,?,?)",
                    [(id_via[h], h, f"Viação {id_via[h]:03d}", n) for h, n in viacoes.items()])

    print("2/3 Gravando as compras no banco...")
    id_cliente = {}
    problemas = Counter()
    lote, total = [], 0
    with open(caminho, newline="", encoding="utf-8") as f:
        r = csv.reader(f)
        cab = next(r)
        ix = {c: i for i, c in enumerate(cab)}
        c_loc, c_cli = ix["nk_ota_localizer_id"], ix["fk_contact"]
        c_dt, c_hr = ix["date_purchase"], ix["time_purchase"]
        c_oi, c_di = ix["place_origin_departure"], ix["place_destination_departure"]
        c_or, c_dr = ix["place_origin_return"], ix["place_destination_return"]
        c_vi, c_vr = ix["fk_departure_ota_bus_company"], ix["fk_return_ota_bus_company"]
        c_gmv, c_qtd = ix["gmv_success"], ix["total_tickets_quantity_success"]

        for lin in r:
            total += 1
            h = lin[c_cli]
            cid = id_cliente.get(h)
            if cid is None:
                cid = len(id_cliente) + 1
                id_cliente[h] = cid

            sem_volta_o = lin[c_or] == "0"
            sem_volta_d = lin[c_dr] == "0"
            sem_volta_v = lin[c_vr] == "1"
            if not (sem_volta_o == sem_volta_d == sem_volta_v):
                problemas["volta_inconsistente"] += 1
            tem_volta = 0 if (sem_volta_o and sem_volta_d) else 1

            if lin[c_oi] == lin[c_di]:
                problemas["origem_igual_destino_ida"] += 1
            if len(lin[c_dt]) != 10 or len(lin[c_hr]) != 8:
                problemas["data_ou_hora_fora_do_formato"] += 1

            valor = float(lin[c_gmv])
            qtd = int(lin[c_qtd])
            if qtd <= 0:
                qual = "qtd_invalida"
            elif valor < 0:
                qual = "valor_negativo"
            elif valor == 0:
                qual = "valor_zero"
            else:
                qual = "ok"

            lote.append((
                total, cid, lin[c_dt], lin[c_hr],
                id_local[lin[c_oi]], id_local[lin[c_di]],
                None if sem_volta_o else id_local[lin[c_or]],
                None if sem_volta_d else id_local[lin[c_dr]],
                id_via[lin[c_vi]], None if sem_volta_v else id_via[lin[c_vr]],
                tem_volta, valor, qtd, qual))
            if len(lote) >= 50000:
                con.executemany("INSERT INTO fato_compra VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", lote)
                lote = []
        if lote:
            con.executemany("INSERT INTO fato_compra VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", lote)

    con.executemany("INSERT INTO dim_cliente VALUES (?,?)", [(i, h) for h, i in id_cliente.items()])
    con.commit()

    print("3/3 Criando índices e checando a qualidade...")
    con.executescript("""
        CREATE INDEX idx_compra_cliente ON fato_compra (cliente_id);
        CREATE INDEX idx_compra_data    ON fato_compra (data_compra);
    """)
    relatorio(con, total, problemas, time.time() - t0)
    con.close()
    print(f"Pronto em {time.time() - t0:.0f}s. Banco: {DB}")
    print(f"Relatório: {RELATORIO}")


def pct(a, b):
    return f"{100 * a / b:.2f}%".replace(".", ",")


def reais(x):
    return f"{x:_.2f}".replace(".", ",").replace("_", ".")


def relatorio(con, total, problemas, segundos):
    q = lambda sql, *p: con.execute(sql, p).fetchall()
    L = []
    add = L.append

    n_cli = q("SELECT COUNT(*) FROM dim_cliente")[0][0]
    ini, fim = q("SELECT MIN(data_compra), MAX(data_compra) FROM fato_compra")[0]
    add("# Passo 1: relatório de limpeza e qualidade\n")
    add("Gerado por `src/01_carregar_e_limpar.py`. Nenhuma linha do CSV original foi apagada ou alterada; "
        "o que foi tratado está descrito abaixo.\n")

    add("## Resumo\n")
    add("| Item | Valor |\n|---|---|")
    add(f"| Compras carregadas | {total:_} |".replace("_", "."))
    add(f"| Clientes distintos | {n_cli:_} |".replace("_", "."))
    add(f"| Período | {ini} a {fim} |")
    add(f"| Locais distintos | {q('SELECT COUNT(*) FROM dim_local')[0][0]:_} |".replace("_", "."))
    add(f"| Viações distintas | {q('SELECT COUNT(*) FROM dim_viacao')[0][0]:_} |".replace("_", "."))
    com_volta = q("SELECT SUM(tem_volta) FROM fato_compra")[0][0]
    add(f"| Compras com viagem de volta | {com_volta:_} ({pct(com_volta, total)}) |".replace("_", "."))

    add("\n## O que foi tratado\n")
    add("- Códigos longos (hash) de cliente, local e viação viraram números curtos (`cliente_id`, `local_id`, `viacao_id`). "
        "O código original fica guardado nas tabelas `dim_*`. Locais e viações são numerados por popularidade (1 = mais usado).")
    add("- Viagem de volta ausente: o CSV usa `0` nos campos de origem e destino da volta e `1` na viação da volta. "
        "Isso virou `NULL` e a coluna `tem_volta` (0 ou 1).")
    add("- Compras com valor zero, valor negativo ou quantidade inválida foram **marcadas** na coluna `qualidade`, sem remover.\n")

    add("## Qualidade das compras\n")
    add("| Situação | Compras |\n|---|---|")
    for qual, n in q("SELECT qualidade, COUNT(*) FROM fato_compra GROUP BY qualidade ORDER BY COUNT(*) DESC"):
        add(f"| {qual} | {n:_} |".replace("_", "."))
    add(f"\n- Volta marcada de forma inconsistente (ex.: origem da volta preenchida e destino não): "
        f"{problemas.get('volta_inconsistente', 0):_}".replace("_", "."))
    add(f"- Origem igual ao destino na ida: {problemas.get('origem_igual_destino_ida', 0):_}".replace("_", "."))
    add(f"- Data ou hora fora do formato: {problemas.get('data_ou_hora_fora_do_formato', 0):_}".replace("_", "."))

    dup = q("""SELECT COUNT(*), COALESCE(SUM(n - 1), 0) FROM (
                 SELECT COUNT(*) AS n FROM fato_compra
                 GROUP BY cliente_id, data_compra, hora_compra, origem_ida_id, destino_ida_id, valor
                 HAVING COUNT(*) > 1)""")[0]
    add(f"- Possíveis compras duplicadas (mesmo cliente, data, hora, trecho e valor): "
        f"{dup[0]:_} grupos, {dup[1]:_} linhas a mais".replace("_", "."))
    caro = q("SELECT COUNT(*) FROM fato_compra WHERE qtd_passagens > 0 AND valor / qtd_passagens > 1000")[0][0]
    add(f"- Compras com valor por passagem acima de R$ 1.000: {caro:_}".replace("_", "."))
    vmin, vmax, vmed = q("SELECT MIN(valor), MAX(valor), AVG(valor) FROM fato_compra WHERE qualidade = 'ok'")[0]
    add(f"- Valor das compras válidas: mínimo R$ {reais(vmin)}, média R$ {reais(vmed)}, máximo R$ {reais(vmax)}")

    add("\n## Compras por cliente\n")
    contagens = sorted(r[0] for r in q("SELECT COUNT(*) FROM fato_compra GROUP BY cliente_id"))

    def percentil(p):
        return contagens[min(len(contagens) - 1, int(p / 100 * len(contagens)))]

    add("| Percentil | Compras |\n|---|---|")
    for p in (50, 75, 90, 99, 99.9):
        add(f"| p{p} | {percentil(p)} |")
    add(f"| máximo | {contagens[-1]} |")
    uma = sum(1 for c in contagens if c == 1)
    add(f"\nClientes com uma única compra: {uma:_} ({pct(uma, n_cli)})".replace("_", "."))

    add("\n### Clientes que compram muito (possíveis revendedores ou agências)\n")
    gmv_total = q("SELECT SUM(valor) FROM fato_compra WHERE qualidade = 'ok'")[0][0]
    por_cliente = q("SELECT COUNT(*), SUM(valor) FROM fato_compra GROUP BY cliente_id")
    add("| Corte (nº de compras) | Clientes | % das compras | % do valor |\n|---|---|---|---|")
    for corte in (10, 20, 50, 100, 200, 500):
        grupo = [(c, v) for c, v in por_cliente if c >= corte]
        add(f"| {corte} ou mais | {len(grupo):_} | {pct(sum(c for c, _ in grupo), total)} | "
            f"{pct(sum(v for _, v in grupo), gmv_total)} |".replace("_", "."))

    add("\n10 clientes com mais compras:\n")
    add("| cliente_id | Compras | Valor total (R$) | Dias com compra | Trechos distintos | Primeira | Última |\n|---|---|---|---|---|---|---|")
    for cid, n, v, dias, trechos, a, b in q("""
            SELECT cliente_id, COUNT(*), ROUND(SUM(valor)), COUNT(DISTINCT data_compra),
                   COUNT(DISTINCT origem_ida_id || '-' || destino_ida_id), MIN(data_compra), MAX(data_compra)
            FROM fato_compra GROUP BY cliente_id ORDER BY COUNT(*) DESC LIMIT 10"""):
        add(f"| {cid} | {n:_} | {v:_.0f} | {dias:_} | {trechos} | {a} | {b} |".replace("_", "."))

    add("\n## Compras por ano\n")
    add("| Ano | Compras | Clientes ativos | Valor (R$) |\n|---|---|---|---|")
    for ano, n, c, v in q("""SELECT substr(data_compra, 1, 4), COUNT(*), COUNT(DISTINCT cliente_id), ROUND(SUM(valor))
                             FROM fato_compra WHERE qualidade = 'ok' GROUP BY 1 ORDER BY 1"""):
        add(f"| {ano} | {n:_} | {c:_} | {v:_.0f} |".replace("_", "."))
    add("\n_2024 vai apenas até o fim da base (01/04/2024)._")

    RELATORIO.parent.mkdir(parents=True, exist_ok=True)
    RELATORIO.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
