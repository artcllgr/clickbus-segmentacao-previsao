"""
Funções comuns aos modelos de previsão (desafios 2 e 3).

Ideia central: uma "foto" do cliente numa data de corte T.
  - As variáveis (features) usam SÓ as compras com data < T.
  - O alvo usa SÓ as compras com data >= T (janela de 7 ou 30 dias).
Assim o modelo é sempre testado em um futuro que ele não viu, como aconteceria na empresa.

As compras válidas (qualidade = 'ok') são lidas do banco uma vez e guardadas em data/previsao/compras.parquet.
"""
import sqlite3
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
DB = RAIZ / "data" / "clickbus.db"
PASTA = RAIZ / "data" / "previsao"
COMPRAS_PARQUET = PASTA / "compras.parquet"

FIM_BASE = pd.Timestamp("2024-04-01")          # último dia com compras
DATA_PREVISAO = pd.Timestamp("2024-04-02")     # "hoje" para as previsões finais


# ---------------------------------------------------------------- dados
def carrega_compras():
    """Compras válidas, ordenadas por cliente e data. Uma linha por compra."""
    if COMPRAS_PARQUET.exists():
        return pd.read_parquet(COMPRAS_PARQUET)
    PASTA.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    df = pd.read_sql_query("""
        SELECT cliente_id, data_compra, hora_compra, origem_ida_id, destino_ida_id, tem_volta,
               viacao_ida_id, valor, qtd_passagens
        FROM fato_compra WHERE qualidade = 'ok'""", con)
    con.close()
    df["data"] = pd.to_datetime(df["data_compra"])
    df["hora"] = pd.to_numeric(df["hora_compra"].str[:2], errors="coerce").astype("float32")
    df = df.drop(columns=["data_compra", "hora_compra"])
    df["rota"] = (df["origem_ida_id"].astype("int64") * 10000 + df["destino_ida_id"]).astype("int64")
    for c in ["cliente_id", "origem_ida_id", "destino_ida_id", "viacao_ida_id", "qtd_passagens"]:
        df[c] = df[c].astype("int32")
    df["tem_volta"] = df["tem_volta"].astype("int8")
    df["valor"] = df["valor"].astype("float32")
    df = df.sort_values(["cliente_id", "data", "hora"], kind="stable").reset_index(drop=True)
    df.to_parquet(COMPRAS_PARQUET, index=False)
    return df


def dias_de_compra(compras):
    """Uma linha por cliente e dia com compra, com o intervalo (dias) desde o dia de compra anterior."""
    d = compras.groupby(["cliente_id", "data"], sort=True).size().rename("n").reset_index()
    d["gap"] = d.groupby("cliente_id")["data"].diff().dt.days.astype("float32")
    return d


# ---------------------------------------------------------------- calendário
def _pascoa(ano):
    a, b, c = ano % 19, ano // 100, ano % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes = (h + l - 7 * m + 114) // 31
    dia = (h + l - 7 * m + 114) % 31 + 1
    return date(ano, mes, dia)


def feriados_nacionais(ano):
    """Feriados nacionais e pontos facultativos que movem viagens (Carnaval, Corpus Christi)."""
    p = _pascoa(ano)
    fixos = [(1, 1), (4, 21), (5, 1), (9, 7), (10, 12), (11, 2), (11, 15), (12, 25)]
    datas = {date(ano, m, d) for m, d in fixos}
    datas |= {p - timedelta(days=48), p - timedelta(days=47), p - timedelta(days=2), p + timedelta(days=60)}
    if ano >= 2024:
        datas.add(date(ano, 11, 20))
    return datas


FERIADOS = sorted(d for a in range(2013, 2026) for d in feriados_nacionais(a))


def feriados_na_janela(T, h):
    ini, fim = T.date(), (T + pd.Timedelta(days=h)).date()
    return sum(ini <= d < fim for d in FERIADOS)


# ---------------------------------------------------------------- features na data de corte
def features_cliente(compras, dias, T):
    """
    Uma linha por cliente com pelo menos uma compra antes de T. Só usa o passado (data < T).
    Retorna DataFrame indexado por cliente_id.
    """
    T = pd.Timestamp(T)
    p = compras[compras["data"] < T]
    dd = dias[dias["data"] < T]
    g = p.groupby("cliente_id", sort=True)

    f = pd.DataFrame({
        "n_compras": g.size(),
        "valor_total": g["valor"].sum(),
        "valor_medio": g["valor"].mean(),
        "passagens_media": g["qtd_passagens"].mean(),
        "pct_volta": g["tem_volta"].mean(),
        "hora_media": g["hora"].mean(),
        "primeira": g["data"].min(),
        "ultima": g["data"].max(),
    })
    f["recencia"] = (T - f["ultima"]).dt.days.astype("float32")
    f["antiguidade"] = (T - f["primeira"]).dt.days.astype("float32")

    idade = (T - p["data"]).dt.days.to_numpy()
    for janela in (7, 14, 30, 90, 180, 365, 730):
        f[f"n_{janela}"] = (p.assign(_x=idade < janela).groupby("cliente_id")["_x"].sum()
                            .reindex(f.index).astype("float32"))
    f["valor_365"] = (p.assign(_v=np.where(idade < 365, p["valor"], 0)).groupby("cliente_id")["_v"].sum()
                      .reindex(f.index).astype("float32"))
    f["tendencia_90"] = f["n_90"] - (f["n_180"] - f["n_90"])

    # sazonalidade: comprou nesta mesma época em anos anteriores?
    for anos in (1, 2):
        for h in (7, 30):
            ini = T - pd.Timedelta(days=365 * anos)
            m = (p["data"] >= ini) & (p["data"] < ini + pd.Timedelta(days=h))
            f[f"n_ano{anos}_{h}d"] = (p[m].groupby("cliente_id").size().reindex(f.index).fillna(0)
                                      .astype("float32"))
    ini = T - pd.Timedelta(days=365 + 30)
    m = (p["data"] >= ini) & (p["data"] < ini + pd.Timedelta(days=90))
    f["n_ano1_90d_centrado"] = p[m].groupby("cliente_id").size().reindex(f.index).fillna(0).astype("float32")

    # dias distintos com compra e intervalos entre eles
    gd = dd.groupby("cliente_id", sort=True)
    f["n_dias_compra"] = gd.size().reindex(f.index).astype("float32")
    gap = dd.dropna(subset=["gap"]).groupby("cliente_id")["gap"]
    f["gap_medio"] = gap.mean().reindex(f.index)
    f["gap_mediano"] = gap.median().reindex(f.index)
    f["gap_desvio"] = gap.std().reindex(f.index)
    f["gap_min"] = gap.min().reindex(f.index)
    f["gap_ultimo"] = gd["gap"].last().reindex(f.index)
    f["atraso_vs_mediana"] = f["recencia"] / f["gap_mediano"]
    f["atraso_vs_media"] = f["recencia"] / f["gap_medio"]
    f["taxa_mensal"] = f["n_dias_compra"] / np.maximum(f["antiguidade"] + 1, 30) * 30
    f["taxa_mensal_365"] = (dd[dd["data"] >= T - pd.Timedelta(days=365)].groupby("cliente_id").size()
                            .reindex(f.index).fillna(0) / 12).astype("float32")
    f["compras_por_dia"] = f["n_compras"] / f["n_dias_compra"]

    # "relógio" do próprio cliente: dos intervalos que ele já teve maiores que a espera atual,
    # quantos terminaram dentro dos próximos h dias? (chance pessoal de voltar agora)
    g2 = dd.dropna(subset=["gap"])
    gv = g2["gap"].to_numpy()
    r = f["recencia"].reindex(g2["cliente_id"]).to_numpy()
    maior = gv >= r
    f["n_gaps_maiores"] = (pd.Series(maior, index=g2["cliente_id"]).groupby(level=0).sum()
                           .reindex(f.index).fillna(0).astype("float32"))
    for h in (7, 30):
        dentro = maior & (gv < r + h)
        n_dentro = (pd.Series(dentro, index=g2["cliente_id"]).groupby(level=0).sum()
                    .reindex(f.index).fillna(0))
        f[f"haz_{h}"] = ((n_dentro + 0.1) / (f["n_gaps_maiores"] + 1)).astype("float32")
        f[f"n_gaps_{h}"] = n_dentro.astype("float32")

    # em quantos dos últimos 5 anos ele comprou nesta mesma janela do ano?
    for h in (7, 30):
        tot = pd.Series(0.0, index=f.index)
        for anos in range(1, 6):
            ini = T - pd.Timedelta(days=365 * anos)
            m = (dd["data"] >= ini) & (dd["data"] < ini + pd.Timedelta(days=h))
            tot = tot.add(pd.Series(1.0, index=dd.loc[m, "cliente_id"].unique()), fill_value=0)
        f[f"anos_mesma_epoca_{h}d"] = tot.reindex(f.index).fillna(0).astype("float32")

    # costuma comprar perto de feriado?
    fer = np.array(FERIADOS, dtype="datetime64[D]")
    dv = p["data"].to_numpy().astype("datetime64[D]")
    prox_fer = fer[np.minimum(np.searchsorted(fer, dv), len(fer) - 1)]
    pre = ((prox_fer - dv).astype(int) <= 14) & ((prox_fer - dv).astype(int) >= 0)
    f["pct_pre_feriado"] = (pd.Series(pre, index=p["cliente_id"]).groupby(level=0).mean()
                            .reindex(f.index).astype("float32"))

    # rotas
    rc = p.groupby(["cliente_id", "rota"]).size()
    f["n_rotas"] = rc.groupby(level=0).size().reindex(f.index).astype("float32")
    f["pct_rota_top"] = (rc.groupby(level=0).max() / f["n_compras"]).astype("float32")
    f["n_viacoes"] = p.groupby("cliente_id")["viacao_ida_id"].nunique().reindex(f.index).astype("float32")

    # última compra
    ult = g.tail(1).set_index("cliente_id")
    f["ult_volta"] = ult["tem_volta"].reindex(f.index).astype("float32")
    f["ult_passagens"] = ult["qtd_passagens"].reindex(f.index).astype("float32")
    f["ult_valor"] = ult["valor"].reindex(f.index).astype("float32")
    # a última ida repete uma rota que o cliente já fazia? (viajante de rota fixa)
    ult_rota = ult["rota"].reindex(f.index)
    rc_df = rc.rename("c").reset_index()
    rc_df = rc_df.merge(ult_rota.rename("rota").reset_index(), on=["cliente_id", "rota"])
    f["ult_rota_vezes"] = rc_df.set_index("cliente_id")["c"].reindex(f.index).astype("float32")
    # a volta da última ida (B→A) já foi comprada antes?
    inv = (ult_rota % 10000) * 10000 + ult_rota // 10000
    rc_inv = rc.rename("c").reset_index().merge(inv.rename("rota").reset_index(), on=["cliente_id", "rota"])
    f["ult_rota_inversa_vezes"] = (rc_inv.set_index("cliente_id")["c"].reindex(f.index).fillna(0)
                                   .astype("float32"))

    # a rota da última compra é de "ida e volta frequente"? (movimento no último ano)
    p365 = p[p["data"] >= T - pd.Timedelta(days=365)]
    rs = p365.groupby("rota").agg(c=("cliente_id", "size"), u=("cliente_id", "nunique"))
    f["rota_pop_365"] = rs["c"].reindex(ult_rota.to_numpy()).fillna(0).to_numpy().astype("float32")
    f["rota_compras_por_cliente"] = (rs["c"] / rs["u"]).reindex(ult_rota.to_numpy()).to_numpy().astype("float32")

    f["revendedor"] = (f["n_compras"] >= 100).astype("int8")
    f = f.drop(columns=["primeira", "ultima"])
    for c in f.columns:
        if f[c].dtype == "float64":
            f[c] = f[c].astype("float32")
    return f


def alvos(compras, T, clientes):
    """Alvos a partir de T: comprou em 7 dias, em 30 dias, e dias até a próxima compra (NaN se não houve)."""
    T = pd.Timestamp(T)
    fut = compras[compras["data"] >= T]
    prox = fut.groupby("cliente_id")["data"].min()
    dias_ate = (prox - T).dt.days.reindex(clientes)
    out = pd.DataFrame(index=clientes)
    out["dias_ate_prox"] = dias_ate.astype("float32")
    out["y7"] = (dias_ate < 7).astype("int8")
    out["y30"] = (dias_ate < 30).astype("int8")
    return out


def calendario(T, h):
    T = pd.Timestamp(T)
    return {"mes_corte": T.month, f"feriados_{h}d": feriados_na_janela(T, h)}


def foto(compras, dias, T, usar_cache=True):
    """Features + alvos + calendário para a data de corte T (com cache em parquet)."""
    T = pd.Timestamp(T)
    arq = PASTA / f"foto_{T.date()}.parquet"
    if usar_cache and arq.exists():
        return pd.read_parquet(arq)
    f = features_cliente(compras, dias, T)
    a = alvos(compras, T, f.index)
    df = f.join(a)
    df["mes_corte"] = np.int8(T.month)
    df["feriados_7d"] = np.int8(feriados_na_janela(T, 7))
    df["feriados_30d"] = np.int8(feriados_na_janela(T, 30))
    df["data_corte"] = T
    df.to_parquet(arq)
    return df


def datas_mensais(inicio, fim):
    return list(pd.date_range(inicio, fim, freq="MS"))


# ---------------------------------------------------------------- treino e avaliação (desafio 2)
NAO_FEATURES = ["dias_ate_prox", "y7", "y30", "data_corte"]
PARAMS_HGB = dict(max_iter=400, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=200,
                  l2_regularization=1.0, early_stopping=False, random_state=0)


def le_foto(T):
    return pd.read_parquet(PASTA / f"foto_{pd.Timestamp(T).date()}.parquet")


def colunas_features(df):
    return [c for c in df.columns if c not in NAO_FEATURES and not c.startswith("y")]


def com_alvo(df, h):
    """Acrescenta o alvo 'comprou em h dias' (y{h}) a partir de dias_ate_prox."""
    df[f"y{h}"] = (df["dias_ate_prox"] < h).astype("int8")
    return df


def datas_treino(T_teste, h, meses=24, inicio="2021-01-01"):
    """Fotos cujo alvo de h dias termina antes da data de teste (nada do futuro entra no treino)."""
    T_teste = pd.Timestamp(T_teste)
    return [T for T in datas_mensais(inicio, "2024-03-01")
            if T + pd.Timedelta(days=h) <= T_teste and T >= T_teste - pd.DateOffset(months=meses)]


def base_treino(datas, h, taxa_neg=0.1, seed=0, so_compradores=False):
    """
    Junta várias fotos. Mantém todos os clientes que compraram e uma amostra de 10% dos que não compraram,
    com peso 10 para estes (assim as probabilidades continuam na escala real).
    """
    rng = np.random.default_rng(seed)
    partes = []
    for T in datas:
        f = com_alvo(le_foto(T), h)
        y = f[f"y{h}"].to_numpy() == 1
        if so_compradores:
            p = f[y].copy()
            p["peso"] = 1.0
        else:
            p = f[y | (rng.random(len(f)) < taxa_neg)].copy()
            p["peso"] = np.where(p[f"y{h}"] == 1, 1.0, 1.0 / taxa_neg)
        partes.append(p)
    return pd.concat(partes)


def metricas_ranking(y, s):
    """AUC, PR-AUC e, para os 1%, 5%, 10% e 20% com maior nota: precisão, lift e % dos compradores alcançados."""
    from sklearn.metrics import roc_auc_score, average_precision_score
    y = np.asarray(y); s = np.asarray(s, dtype=float)
    ordem = np.argsort(-s, kind="stable"); ys = y[ordem]; base = y.mean()
    out = {"auc": roc_auc_score(y, s), "pr_auc": average_precision_score(y, s), "taxa_base": base}
    for q in (0.01, 0.05, 0.10, 0.20):
        k = max(int(len(y) * q), 1)
        out[f"precisao_top{int(q*100)}"] = ys[:k].mean()
        out[f"lift_top{int(q*100)}"] = ys[:k].mean() / base
        out[f"alcance_top{int(q*100)}"] = ys[:k].sum() / y.sum()
    return out


def log_features(X):
    """Para a regressão logística: log nas contagens/valores e -1 nos vazios."""
    X = X.copy()
    for c in X.columns:
        if X[c].min() >= 0 and X[c].max() > 10:
            X[c] = np.log1p(X[c])
    return X.fillna(-1)


# ---------------------------------------------------------------- próximo trecho (desafio 3)
def inversa(rota):
    """Rota A→B vira B→A (rota = origem*10000 + destino)."""
    return (rota % 10000) * 10000 + rota // 10000


def candidatos_trecho(compras, T, clientes, k_ultima=5, k_locais=3):
    """
    Uma linha por (cliente, rota candidata), só com compras < T.
    Candidatas: rotas que o cliente já fez, as voltas delas, e as rotas mais compradas saindo dos locais
    por onde ele já passou (k_ultima para a última origem/destino, k_locais para os demais).
    """
    T = pd.Timestamp(T)
    pa = compras[compras["data"] < T]
    p = pa[pa["cliente_id"].isin(clientes)]
    p365 = pa[pa["data"] >= T - pd.Timedelta(days=365)]
    n_cli = p.groupby("cliente_id").size().rename("n_compras")
    ult = p.groupby("cliente_id").tail(1).set_index("cliente_id")
    ult = ult[["rota", "tem_volta", "data"]].rename(columns={"rota": "ult_rota", "tem_volta": "ult_volta", "data": "ult_data"})

    h = p.groupby(["cliente_id", "rota"]).agg(c=("data", "size"), ultima=("data", "max")).reset_index()
    pop = p365.groupby("rota").size().rename("pop365")
    pop_df = pop.reset_index()
    pop_df["orig"] = pop_df["rota"] // 10000
    pop_df = pop_df.sort_values("pop365", ascending=False)
    top_k = pop_df.groupby("orig").head(k_ultima)[["orig", "rota"]]
    top_l = pop_df.groupby("orig").head(k_locais)[["orig", "rota"]]
    u = ult.reset_index()
    locs = pd.concat([p[["cliente_id", "origem_ida_id"]].set_axis(["cliente_id", "orig"], axis=1),
                      p[["cliente_id", "destino_ida_id"]].set_axis(["cliente_id", "orig"], axis=1)]).drop_duplicates()
    cand = pd.concat([
        h[["cliente_id", "rota"]],
        h.assign(rota=inversa(h["rota"]))[["cliente_id", "rota"]],
        u.assign(orig=u["ult_rota"] % 10000).merge(top_k, on="orig")[["cliente_id", "rota"]],
        u.assign(orig=u["ult_rota"] // 10000).merge(top_k, on="orig")[["cliente_id", "rota"]],
        locs.merge(top_l, on="orig")[["cliente_id", "rota"]],
    ]).drop_duplicates()

    cand = cand.merge(h, on=["cliente_id", "rota"], how="left")
    hi = h.assign(rota=inversa(h["rota"])).rename(columns={"c": "c_inv", "ultima": "ultima_inv"})
    cand = cand.merge(hi, on=["cliente_id", "rota"], how="left")
    cand = cand.merge(n_cli, left_on="cliente_id", right_index=True).merge(ult, left_on="cliente_id", right_index=True)
    cand["c"] = cand["c"].fillna(0)
    cand["c_inv"] = cand["c_inv"].fillna(0)
    cand["share"] = cand["c"] / cand["n_compras"]
    cand["share_inv"] = cand["c_inv"] / cand["n_compras"]
    cand["rec_rota"] = (T - cand["ultima"]).dt.days
    cand["rec_inv"] = (T - cand["ultima_inv"]).dt.days
    cand["recencia"] = (T - cand["ult_data"]).dt.days
    cand["eh_ultima"] = (cand["rota"] == cand["ult_rota"]).astype("int8")
    cand["eh_inv_ultima"] = (cand["rota"] == inversa(cand["ult_rota"])).astype("int8")
    o, d = cand["rota"] // 10000, cand["rota"] % 10000
    uo, ud = cand["ult_rota"] // 10000, cand["ult_rota"] % 10000
    cand["orig_eh_ult_dest"] = (o == ud).astype("int8")
    cand["orig_eh_ult_orig"] = (o == uo).astype("int8")
    cand["dest_eh_ult_orig"] = (d == uo).astype("int8")
    cand["_o"], cand["_d"] = o.astype("int32"), d.astype("int32")
    orig_cli = (p.groupby(["cliente_id", "origem_ida_id"]).size().rename("c_orig").reset_index()
                .rename(columns={"origem_ida_id": "_o"}))
    dest_cli = (p.groupby(["cliente_id", "destino_ida_id"]).size().rename("c_dest").reset_index()
                .rename(columns={"destino_ida_id": "_d"}))
    cand = cand.merge(orig_cli, on=["cliente_id", "_o"], how="left").merge(dest_cli, on=["cliente_id", "_d"], how="left")
    cand[["c_orig", "c_dest"]] = cand[["c_orig", "c_dest"]].fillna(0)
    cand["c_orig_share"] = cand["c_orig"] / cand["n_compras"]
    cand["c_dest_share"] = cand["c_dest"] / cand["n_compras"]
    cand["pop365"] = cand["rota"].map(pop).fillna(0)
    cand["pop30"] = cand["rota"].map(pa[pa["data"] >= T - pd.Timedelta(days=30)].groupby("rota").size()).fillna(0)
    ini = T - pd.Timedelta(days=365)
    pss = pa[(pa["data"] >= ini) & (pa["data"] < ini + pd.Timedelta(days=30))].groupby("rota").size()
    cand["pop_mesma_epoca"] = cand["rota"].map(pss).fillna(0)
    cand["sazonal"] = (cand["pop_mesma_epoca"] + 1) / (cand["pop365"] / 12 + 1)
    cand["share_na_origem"] = cand["pop365"] / cand["_o"].map(p365.groupby("origem_ida_id").size()).fillna(1).clip(lower=1)
    cand["n_cand"] = cand.groupby("cliente_id")["rota"].transform("size")
    h365 = (p[p["data"] >= T - pd.Timedelta(days=365)].groupby(["cliente_id", "rota"]).size()
            .rename("c_365").reset_index())
    cand = cand.merge(h365, on=["cliente_id", "rota"], how="left")
    cand["c_365"] = cand["c_365"].fillna(0)
    hv = p.groupby(["cliente_id", "rota"])["tem_volta"].mean().rename("volta_na_rota").reset_index()
    cand = cand.merge(hv, on=["cliente_id", "rota"], how="left")
    cand["rota_pct_volta"] = cand["rota"].map(p365.groupby("rota")["tem_volta"].mean())
    cand["cli_n_rotas"] = cand["cliente_id"].map(p.groupby("cliente_id")["rota"].nunique())
    cand["rank_c"] = cand.groupby("cliente_id")["c"].rank(ascending=False, method="min")
    cand["rank_pop"] = cand.groupby("cliente_id")["pop365"].rank(ascending=False, method="min")
    cand["mes_corte"] = np.int8(T.month)
    cand = cand.drop(columns=["ultima", "ultima_inv", "ult_data", "_o", "_d", "ult_rota"])
    for col in cand.columns:
        if cand[col].dtype == "float64":
            cand[col] = cand[col].astype("float32")
    return cand.reset_index(drop=True)


FEATURES_TRECHO_FORA = ("cliente_id", "rota", "y")


def proximo_trecho_real(compras, T, h=30):
    """Para clientes com histórico antes de T que compraram em [T, T+h): a rota da primeira compra."""
    T = pd.Timestamp(T)
    fut = compras[(compras["data"] >= T) & (compras["data"] < T + pd.Timedelta(days=h))]
    prox = fut.groupby("cliente_id").head(1).set_index("cliente_id")["rota"]
    antigos = compras.loc[compras["data"] < T, "cliente_id"].unique()
    return prox[prox.index.isin(antigos)]


def base_trecho(compras, T, usar_cache=True):
    """Candidatos com o alvo (1 = foi a rota escolhida) para quem comprou nos 30 dias após T."""
    arq = PASTA / f"trecho_{pd.Timestamp(T).date()}.parquet"
    if usar_cache and arq.exists():
        return pd.read_parquet(arq)
    real = proximo_trecho_real(compras, T)
    cand = candidatos_trecho(compras, T, real.index)
    cand["y"] = (cand["rota"].to_numpy() == real.reindex(cand["cliente_id"]).to_numpy()).astype("int8")
    cand.to_parquet(arq, index=False)
    return cand


def acerto_topk(cand, score, ks=(1, 3)):
    """% de clientes cuja rota real ficou entre as k primeiras do ranking (cliente sem a rota real nas candidatas = erro)."""
    d = cand[["cliente_id", "y"]].copy()
    d["s"] = np.asarray(score, dtype=float)
    d = d.sort_values(["cliente_id", "s"], ascending=[True, False], kind="stable")
    d["pos"] = d.groupby("cliente_id").cumcount()
    n = d["cliente_id"].nunique()
    pos = d.loc[d["y"] == 1, "pos"]
    return {f"top{k}": float((pos < k).sum() / n) for k in ks}
