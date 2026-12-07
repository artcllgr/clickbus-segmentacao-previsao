"""
Desafio 3 — "A Estrada à Frente"
Pergunta: na próxima compra, qual trecho (origem → destino da ida) o cliente vai escolher?

Como funciona:
  - Para cada cliente montamos uma lista de rotas candidatas: as que ele já fez, as voltas delas e as rotas
    mais compradas saindo dos lugares por onde ele já passou.
  - O modelo dá uma nota para cada candidata; a de maior nota é o palpite principal (top 1) e as 3 maiores
    formam a lista curta (top 3).
  - Teste igual ao do desafio 2: para cada mês de teste, treino só com meses anteriores, e conferimos a rota
    real da primeira compra de quem comprou nos 30 dias seguintes.

Como rodar:
  python src/06_previsao_trecho.py            # 12 meses de teste + modelo final, ~25 min
  python src/06_previsao_trecho.py --rapido   # 4 meses de teste

Saídas:
  docs/resultados/d3_*.csv               números agregados
  data/previsao/modelos/d3_trecho.joblib modelo final (fica só no computador)
"""
import sys
import time

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import prev_comum as pc  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
RESULTADOS = pc.RAIZ / "docs" / "resultados"
MODELOS = pc.PASTA / "modelos"
RAPIDO = "--rapido" in sys.argv
MESES_TESTE = (["2023-06-01", "2023-09-01", "2023-12-01", "2024-03-01"] if RAPIDO
               else [str(d.date()) for d in pc.datas_mensais("2023-04-01", "2024-03-01")])
MESES_TREINO = 18
PARAMS = dict(max_iter=400, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=100,
              l2_regularization=1.0, early_stopping=False, random_state=0)

_bases = {}


def base(T):
    T = pd.Timestamp(T)
    if T not in _bases:
        _bases[T] = pc.base_trecho(COMPRAS, T)
    return _bases[T]


def datas_treino(Tt):
    Tt = pd.Timestamp(Tt)
    return [T for T in pc.datas_mensais("2021-06-01", "2024-03-01")
            if T + pd.Timedelta(days=30) <= Tt and T >= Tt - pd.DateOffset(months=MESES_TREINO)]


def features(df):
    return [c for c in df.columns if c not in pc.FEATURES_TRECHO_FORA]


def regras(te):
    f = te[["eh_ultima", "eh_inv_ultima", "ult_volta", "c"]].astype(float)
    rec = te["rec_rota"].astype(float).fillna(99999)
    return {
        "Regra: repetir a última rota": f["eh_ultima"] * 1000 + f["c"],
        "Regra: rota mais frequente": f["c"] * 1000 - rec / 100,
        "Regra: última rota ou a volta dela": (f["eh_ultima"] * f["ult_volta"] * 2000
                                               + f["eh_inv_ultima"] * (1 - f["ult_volta"]) * 2000
                                               + f["eh_ultima"] * 1000 + f["c"]),
    }


def perfil(te):
    """Tipo de cliente pelo número de compras antes da data de corte."""
    n = te.groupby("cliente_id")["n_compras"].first()
    return pd.cut(n, [0, 1, 5, 1e9], labels=["1 compra", "2 a 5 compras", "6 ou mais"])


def backtest():
    linhas, por_perfil = [], []
    for mes in MESES_TESTE:
        t0 = time.time()
        tr = pd.concat([base(T) for T in datas_treino(mes)])
        te = base(mes)
        cols = features(te)
        notas = regras(te)
        m = HistGradientBoostingClassifier(**PARAMS).fit(tr[cols], tr["y"])
        notas["Modelo (gradient boosting)"] = m.predict_proba(te[cols])[:, 1]
        cobertura = te.groupby("cliente_id")["y"].max().mean()
        for nome, s in notas.items():
            linhas.append({"mes_teste": mes, "metodo": nome, "clientes": te["cliente_id"].nunique(),
                           "rota_real_entre_candidatas": cobertura, **pc.acerto_topk(te, s, ks=(1, 3, 5))})
        # a "chance" que o modelo dá para a rota principal bate com o acerto real? (calibração)
        linhas[-1]["chance_media_rota1"] = (te.assign(s=notas["Modelo (gradient boosting)"])
                                            .groupby("cliente_id")["s"].max().mean())
        # acerto por tipo de cliente
        pf = perfil(te)
        for grupo, ids in pf.groupby(pf, observed=True).groups.items():
            sub = te["cliente_id"].isin(ids).to_numpy()
            for nome in ("Regra: rota mais frequente", "Modelo (gradient boosting)"):
                por_perfil.append({"mes_teste": mes, "perfil": grupo, "metodo": nome, "clientes": len(ids),
                                   **pc.acerto_topk(te[sub], np.asarray(notas[nome])[sub], ks=(1, 3))})
        print(f"  {mes}: {te['cliente_id'].nunique():,} clientes | modelo top1 {linhas[-1]['top1']:.1%} "
              f"top3 {linhas[-1]['top3']:.1%} | melhor regra top1 {linhas[-3]['top1']:.1%} ({time.time() - t0:.0f}s)",
              flush=True)
    return pd.DataFrame(linhas), pd.DataFrame(por_perfil)


def treinar_final():
    MODELOS.mkdir(parents=True, exist_ok=True)
    datas = datas_treino(pc.DATA_PREVISAO)
    tr = pd.concat([base(T) for T in datas])
    cols = features(tr)
    m = HistGradientBoostingClassifier(**PARAMS).fit(tr[cols], tr["y"])
    joblib.dump({"modelo": m, "colunas": cols, "datas_treino": datas}, MODELOS / "d3_trecho.joblib")
    print(f"  modelo final: {len(tr):,} linhas de treino ({datas[0].date()} a {datas[-1].date()})", flush=True)


def main():
    global COMPRAS
    t0 = time.time()
    RESULTADOS.mkdir(parents=True, exist_ok=True)
    COMPRAS = pc.carrega_compras()
    print(f"Backtest próximo trecho ({len(MESES_TESTE)} meses de teste)...", flush=True)
    met, pf = backtest()
    met.to_csv(RESULTADOS / "d3_metricas_por_mes.csv", index=False)
    resumo = met.groupby("metodo", sort=False).mean(numeric_only=True)
    resumo.to_csv(RESULTADOS / "d3_resumo.csv")
    print(resumo.round(3).to_string())
    pf_res = pf.groupby(["perfil", "metodo"], sort=False, observed=True).mean(numeric_only=True)
    pf_res.to_csv(RESULTADOS / "d3_por_perfil.csv")
    print(pf_res.round(3).to_string())
    if not RAPIDO:
        print("Treinando modelo final...", flush=True)
        treinar_final()
    print(f"Pronto em {(time.time() - t0) / 60:.0f} min.")


if __name__ == "__main__":
    main()
