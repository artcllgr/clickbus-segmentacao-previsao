"""
Desafio 2 — "O Timing é Tudo"
Pergunta: o cliente vai comprar de novo nos próximos 7 dias? E nos próximos 30? Em quantos dias?

Como o teste é feito (igual aconteceria na empresa):
  - Para cada mês de teste (abr/2023 a mar/2024) o modelo é treinado só com fotos do passado cujo alvo
    já tinha terminado antes do mês de teste. Depois ele dá uma nota para cada cliente e conferimos quem comprou.
  - Comparamos com regras simples que uma empresa usaria sem modelo (comprou há pouco tempo / compra muito).

Como rodar:
  python src/05_previsao_recompra.py            # backtest completo (12 meses) + modelos finais, ~30 min
  python src/05_previsao_recompra.py --rapido   # 4 meses de teste, para conferir rápido
Pré-requisito: data/clickbus.db (scripts 01 a 03).

Saídas:
  docs/resultados/d2_*.csv            números agregados (nenhum dado de cliente)
  data/previsao/modelos/d2_*.joblib   modelos finais de 7, 30 e 90 dias (ficam só no computador)
"""
import sys
import time
from functools import lru_cache

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import prev_comum as pc  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
RESULTADOS = pc.RAIZ / "docs" / "resultados"
MODELOS = pc.PASTA / "modelos"
RAPIDO = "--rapido" in sys.argv
MESES_TESTE = (["2023-06-01", "2023-09-01", "2023-12-01", "2024-03-01"] if RAPIDO
               else [str(d.date()) for d in pc.datas_mensais("2023-04-01", "2024-03-01")])
MESES_TESTE_DIAS = ["2023-04-01", "2023-07-01", "2023-10-01", "2024-01-01"]   # precisam de 90 dias de futuro
TAXA_NEG = 0.1


def garantir_fotos():
    datas = pc.datas_mensais("2021-01-01", "2024-03-01") + [pc.DATA_PREVISAO]
    faltam = [T for T in datas if not (pc.PASTA / f"foto_{T.date()}.parquet").exists()]
    if faltam:
        print(f"Montando {len(faltam)} fotos mensais...", flush=True)
        c = pc.carrega_compras()
        d = pc.dias_de_compra(c)
        for T in faltam:
            pc.foto(c, d, T)


@lru_cache(maxsize=None)
def amostra(T, h, so_compradores=False):
    """Uma foto com todos os compradores e 10% dos não compradores (peso 10). Guardada em memória."""
    f = pc.com_alvo(pc.le_foto(T), h)
    y = f[f"y{h}"].to_numpy() == 1
    if so_compradores:
        return f[y].assign(peso=1.0)
    rng = np.random.default_rng(pd.Timestamp(T).toordinal() + h)
    p = f[y | (rng.random(len(f)) < TAXA_NEG)].copy()
    p["peso"] = np.where(p[f"y{h}"] == 1, 1.0, 1.0 / TAXA_NEG)
    return p


def treino(T_teste, h, so_compradores=False):
    return pd.concat([amostra(T, h, so_compradores) for T in pc.datas_treino(T_teste, h)])


def novo_hgb():
    return HistGradientBoostingClassifier(**pc.PARAMS_HGB)


# ---------------------------------------------------------------- 1. backtest de 7 e 30 dias
def backtest(h):
    linhas, guardadas = [], []
    for mes in MESES_TESTE:
        t0 = time.time()
        Tt = pd.Timestamp(mes)
        tr = treino(Tt, h)
        te = pc.com_alvo(pc.le_foto(Tt), h)
        cols = pc.colunas_features(te)
        y = te[f"y{h}"].to_numpy()

        notas = {
            "Regra: comprou há menos tempo": -te["recencia"].to_numpy(),
            "Regra: mais compras no último ano": te["n_365"].to_numpy() - te["recencia"].to_numpy() / 1e5,
        }
        lr = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
        lr.fit(pc.log_features(tr[cols]), tr[f"y{h}"], logisticregression__sample_weight=tr["peso"])
        notas["Regressão logística"] = lr.predict_proba(pc.log_features(te[cols]))[:, 1]
        m = novo_hgb().fit(tr[cols], tr[f"y{h}"], sample_weight=tr["peso"])
        prob = m.predict_proba(te[cols])[:, 1]
        notas["Modelo (gradient boosting)"] = prob

        for nome, s in notas.items():
            r = {"mes_teste": mes, "metodo": nome, "clientes": len(y), **pc.metricas_ranking(y, s)}
            if nome == "Modelo (gradient boosting)":
                r["prob_media_prevista"] = prob.mean()
                r["brier"] = brier_score_loss(y, prob)
            linhas.append(r)
        guardadas.append(pd.DataFrame({"mes_teste": mes, "y": y.astype("int8"), "prob": prob.astype("float32")}))
        print(f"  y{h} {mes}: base {y.mean():.2%}  AUC {linhas[-1]['auc']:.3f}  "
              f"alcance top10 {linhas[-1]['alcance_top10']:.1%}  ({time.time() - t0:.0f}s)", flush=True)
    return pd.DataFrame(linhas), pd.concat(guardadas), m, te, cols


def tabela_decis(prev):
    """Clientes divididos em 10 faixas pela nota (dentro de cada mês). Faixa 1 = 10% com maior chance."""
    prev = prev.copy()
    prev["faixa"] = prev.groupby("mes_teste")["prob"].transform(
        lambda s: 10 - pd.qcut(s.rank(method="first"), 10, labels=False))
    t = prev.groupby("faixa").agg(clientes=("y", "size"), compradores=("y", "sum"),
                                  prob_media_prevista=("prob", "mean"), taxa_real=("y", "mean"))
    t["pct_dos_compradores"] = t["compradores"] / t["compradores"].sum()
    t["pct_acumulado"] = t["pct_dos_compradores"].cumsum()
    t["lift"] = t["taxa_real"] / prev["y"].mean()
    return t.reset_index()


def importancia(m, te, cols, h, n=200_000):
    """Quanto o modelo piora quando embaralhamos cada variável (no último mês de teste)."""
    rng = np.random.default_rng(0)
    y = te[f"y{h}"].to_numpy()
    idx = np.concatenate([np.flatnonzero(y == 1), rng.choice(np.flatnonzero(y == 0), n, replace=False)])
    r = permutation_importance(m, te.iloc[idx][cols], y[idx], scoring="average_precision",
                               n_repeats=3, random_state=0, n_jobs=4)
    return (pd.DataFrame({"variavel": cols, "importancia": r.importances_mean})
            .sort_values("importancia", ascending=False).reset_index(drop=True))


# ---------------------------------------------------------------- 2. em quantos dias? (extra)
def backtest_dias():
    """
    Dois modelos juntos:
      - chance de comprar em 90 dias (classificação), e
      - se comprar dentro de 90 dias, em quantos dias (regressão treinada só com quem comprou).
    Comparação com regras: mediana geral e "ritmo pessoal" (intervalo típico do cliente menos a espera atual).
    Resultado: o dia exato quase não é previsível (o modelo erra ~22 dias, a mediana geral ~23). Por isso as
    previsões finais respondem "quando" com janelas (7, 30 e 90 dias), que são bem calibradas, e não com uma data.
    """
    linhas = []
    for mes in MESES_TESTE_DIAS:
        t0 = time.time()
        Tt = pd.Timestamp(mes)
        te = pc.com_alvo(pc.le_foto(Tt), 90)
        cols = pc.colunas_features(te)
        trc = treino(Tt, 90)
        clf = novo_hgb().fit(trc[cols], trc["y90"], sample_weight=trc["peso"])
        p90 = clf.predict_proba(te[cols])[:, 1]

        trr = treino(Tt, 90, so_compradores=True)
        reg = HistGradientBoostingRegressor(loss="absolute_error", max_iter=400, learning_rate=0.05,
                                            max_leaf_nodes=31, min_samples_leaf=100, random_state=0)
        reg.fit(trr[cols], trr["dias_ate_prox"])
        comp = te[te["y90"] == 1]
        real = comp["dias_ate_prox"].to_numpy()
        prev = np.clip(reg.predict(comp[cols]), 0, 89)
        mediana_geral = np.full(len(comp), trr["dias_ate_prox"].median())
        ritmo = (comp["gap_mediano"] - comp["recencia"]).clip(0, 89).fillna(trr["dias_ate_prox"].median()).to_numpy()

        def faixa(x):
            return np.digitize(x, [7, 30])          # 0 = até 6 dias, 1 = 7 a 29, 2 = 30 a 89

        r = {"mes_teste": mes, "compradores_90d": len(comp), "auc_90d": roc_auc_score(te["y90"], p90)}
        for nome, x in [("modelo", prev), ("mediana_geral", mediana_geral), ("ritmo_pessoal", ritmo)]:
            r[f"erro_medio_dias_{nome}"] = np.abs(x - real).mean()
            r[f"acerto_faixa_{nome}"] = (faixa(x) == faixa(real)).mean()
        linhas.append(r)
        print(f"  dias {mes}: erro médio modelo {r['erro_medio_dias_modelo']:.1f} d | "
              f"mediana {r['erro_medio_dias_mediana_geral']:.1f} d | ritmo {r['erro_medio_dias_ritmo_pessoal']:.1f} d "
              f"({time.time() - t0:.0f}s)", flush=True)
    return pd.DataFrame(linhas)


# ---------------------------------------------------------------- 3. modelos finais
def treinar_finais():
    """Treina com tudo o que já tem alvo conhecido em 02/04/2024 e salva os modelos."""
    MODELOS.mkdir(parents=True, exist_ok=True)
    cols = pc.colunas_features(pc.le_foto(pc.DATA_PREVISAO))
    for h in (7, 30, 90):
        tr = treino(pc.DATA_PREVISAO, h)
        m = novo_hgb().fit(tr[cols], tr[f"y{h}"], sample_weight=tr["peso"])
        joblib.dump({"modelo": m, "colunas": cols, "datas_treino": pc.datas_treino(pc.DATA_PREVISAO, h)},
                    MODELOS / f"d2_compra_{h}d.joblib")
        print(f"  modelo final {h} dias: {len(tr):,} linhas de treino", flush=True)


def main():
    t0 = time.time()
    RESULTADOS.mkdir(parents=True, exist_ok=True)
    garantir_fotos()
    for h in (30, 7):
        print(f"Backtest {h} dias ({len(MESES_TESTE)} meses de teste)...", flush=True)
        met, prev, m, te, cols = backtest(h)
        met.to_csv(RESULTADOS / f"d2_metricas_por_mes_{h}d.csv", index=False)
        resumo = met.groupby("metodo", sort=False).mean(numeric_only=True)
        resumo.to_csv(RESULTADOS / f"d2_resumo_{h}d.csv")
        print(resumo[["auc", "pr_auc", "lift_top5", "alcance_top10", "alcance_top20"]].round(3).to_string())
        tabela_decis(prev).to_csv(RESULTADOS / f"d2_decis_{h}d.csv", index=False)
        importancia(m, te, cols, h).to_csv(RESULTADOS / f"d2_importancia_{h}d.csv", index=False)
    print("Backtest dias até a próxima compra...", flush=True)
    dias = backtest_dias()
    dias.to_csv(RESULTADOS / "d2_dias_ate_compra.csv", index=False)
    print(dias.mean(numeric_only=True).round(3).to_string())
    if not RAPIDO:
        print("Treinando modelos finais...", flush=True)
        treinar_finais()
    print(f"Pronto em {(time.time() - t0) / 60:.0f} min.")


if __name__ == "__main__":
    main()
