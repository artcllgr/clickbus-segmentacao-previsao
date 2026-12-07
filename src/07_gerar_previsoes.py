"""
Previsões finais: desafios 2 e 3 juntos, em 02/04/2024 (dia seguinte ao fim da base).

Para cada cliente:
  - chance de comprar em 7, 30 e 90 dias (desafio 2)
  - faixa de prioridade 1 a 10 (1 = 10% com maior chance de comprar em 30 dias)
  - quando: a janela mais provável (7 dias, 8 a 30, 31 a 90 ou sem compra prevista) (extra do desafio 2)
  - as 3 rotas mais prováveis da próxima compra, com a chance de cada uma (desafio 3)
  - chance de comprar a rota principal nos próximos 30 dias (extra do desafio 3: quando + onde)

Como rodar (depois dos scripts 05 e 06):
  python src/07_gerar_previsoes.py

Saídas (ficam só no computador, data/ não vai para o GitHub):
  data/previsao/previsoes_todos_clientes.csv
  data/previsao/previsoes_50k.csv     os 50 mil clientes com maior chance de comprar em 30 dias
"""
import sqlite3
import sys
import time

import joblib
import numpy as np
import pandas as pd

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import prev_comum as pc  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
MODELOS = pc.PASTA / "modelos"
T = pc.DATA_PREVISAO
LOTE = 60_000


def previsao_d2(f):
    out = pd.DataFrame(index=f.index)
    for h in (7, 30, 90):
        m = joblib.load(MODELOS / f"d2_compra_{h}d.joblib")
        out[f"prob_compra_{h}d"] = m["modelo"].predict_proba(f[m["colunas"]])[:, 1]
    # a chance em 30 dias nunca pode ser menor que em 7 dias (e 90 ≥ 30)
    out["prob_compra_30d"] = np.maximum(out["prob_compra_30d"], out["prob_compra_7d"])
    out["prob_compra_90d"] = np.maximum(out["prob_compra_90d"], out["prob_compra_30d"])
    out["faixa_prioridade"] = 10 - pd.qcut(out["prob_compra_30d"].rank(method="first"), 10, labels=False)
    # quando: a janela com maior chance (o dia exato não é previsível com esta base, ver relatório)
    massas = np.column_stack([out["prob_compra_7d"], out["prob_compra_30d"] - out["prob_compra_7d"],
                              out["prob_compra_90d"] - out["prob_compra_30d"], 1 - out["prob_compra_90d"]])
    nomes = np.array(["nos próximos 7 dias", "entre 8 e 30 dias", "entre 31 e 90 dias", "sem compra prevista em 90 dias"])
    out["quando_mais_provavel"] = nomes[massas.argmax(axis=1)]
    return out


def previsao_d3(compras, clientes):
    m = joblib.load(MODELOS / "d3_trecho.joblib")
    partes = []
    for i in range(0, len(clientes), LOTE):
        lote = clientes[i:i + LOTE]
        cand = pc.candidatos_trecho(compras, T, lote)
        cand["s"] = m["modelo"].predict_proba(cand[m["colunas"]])[:, 1]
        # chance de a próxima compra ser nesta rota (o modelo foi treinado assim: 1 = rota escolhida).
        # Não normalizamos para somar 100%: às vezes o cliente vai para uma rota fora da lista de candidatas.
        cand["chance"] = cand["s"]
        top = (cand.sort_values(["cliente_id", "s"], ascending=[True, False], kind="stable")
               .groupby("cliente_id").head(3)[["cliente_id", "rota", "chance"]])
        top["pos"] = top.groupby("cliente_id").cumcount() + 1
        partes.append(top)
        print(f"  trechos: {min(i + LOTE, len(clientes)):,}/{len(clientes):,}", flush=True)
    top = pd.concat(partes)
    largo = top.pivot(index="cliente_id", columns="pos", values=["rota", "chance"])
    largo.columns = [f"{a}{b}" for a, b in largo.columns]
    return largo


def main():
    t0 = time.time()
    compras = pc.carrega_compras()
    f = pc.le_foto(T)
    print(f"{len(f):,} clientes com histórico em {T.date()}", flush=True)
    d2 = previsao_d2(f)
    d3 = previsao_d3(compras, f.index.to_numpy())

    con = sqlite3.connect(pc.DB)
    loc = pd.read_sql_query("SELECT local_id, rotulo, local_hash FROM dim_local", con).set_index("local_id")
    cli = pd.read_sql_query("SELECT cliente_id, cliente_hash FROM dim_cliente", con).set_index("cliente_id")
    con.close()

    out = cli.reindex(f.index).join(d2)
    for k in (1, 2, 3):
        rota = d3[f"rota{k}"].reindex(f.index)
        o, d = (rota // 10000), (rota % 10000)
        out[f"rota{k}_origem"] = o.map(loc["rotulo"])
        out[f"rota{k}_destino"] = d.map(loc["rotulo"])
        out[f"rota{k}_origem_hash"] = o.map(loc["local_hash"])
        out[f"rota{k}_destino_hash"] = d.map(loc["local_hash"])
        out[f"chance_rota{k}"] = d3[f"chance{k}"].reindex(f.index).astype(float)
    out["chance_compra_30d_na_rota1"] = out["prob_compra_30d"] * out["chance_rota1"]
    out["dias_desde_ultima_compra"] = f["recencia"].astype(int)
    out["compras_ate_hoje"] = f["n_compras"]
    out = out.sort_values("prob_compra_30d", ascending=False)
    for c in out.columns:
        if c.startswith(("prob_", "chance_")):
            out[c] = out[c].round(4)

    out.reset_index().to_csv(pc.PASTA / "previsoes_todos_clientes.csv", index=False, encoding="utf-8-sig")
    out.head(50_000).reset_index().to_csv(pc.PASTA / "previsoes_50k.csv", index=False, encoding="utf-8-sig")
    print(f"Arquivos salvos em {pc.PASTA}  ({(time.time() - t0) / 60:.1f} min)")
    print(out.head(5).T.to_string())
    print("Compradores esperados em 30 dias (soma das chances):", round(out["prob_compra_30d"].sum()))


if __name__ == "__main__":
    main()
