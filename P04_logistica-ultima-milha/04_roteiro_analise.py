#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
P04 — Atrasos e sinistralidade em logística urbana / última milha
Roteiro de análise reproduzível (dados SIMULADOS, semente fixa).

Demonstra: EDA por quantis, classificação de outliers, sazonalidade
(dia da semana + harmônicos anuais), decomposição de variância com
efeitos aleatórios aproximados por encolhimento empírico (condutor e
rota), regressão robusta (Huber) vs. OLS, modelo de SLA e modelo de
sinistro raro — com validação temporal. Sem sklearn/statsmodels:
apenas numpy, pandas e matplotlib. Dados simulados validam o MÉTODO;
não descrevem nenhuma operação real.

Saídas: tabelas .csv e figuras .png em ./saidas/ (ao lado do script).
Uso:  python3 04_roteiro_analise.py
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

SEMENTE = 20261222
rng = np.random.default_rng(SEMENTE)

BASE_DIR = Path(__file__).resolve().parent
SAIDAS = BASE_DIR / "saidas"
SAIDAS.mkdir(exist_ok=True)

LIMIAR_SLA_MIN = 60  # fora do SLA: atraso > 60 min além da janela


# ----------------------------------------------------------------------
# Utilidades
# ----------------------------------------------------------------------
def sigmoide(z):
    return 1.0 / (1.0 + np.exp(-np.clip(z, -35, 35)))


def ajustar_logistica(X, y, l2=1.0, iteracoes=100):
    """Logística por IRLS/Newton com L2 (intercepto não penalizado)."""
    p = X.shape[1]
    beta = np.zeros(p)
    penalidade = np.eye(p) * l2
    penalidade[0, 0] = 0.0
    for _ in range(iteracoes):
        prob = sigmoide(X @ beta)
        w = np.clip(prob * (1.0 - prob), 1e-9, None)
        gradiente = X.T @ (y - prob) - penalidade @ beta
        hessiana = (X.T * w) @ X + penalidade
        passo = np.linalg.solve(hessiana, gradiente)
        beta = beta + passo
        if np.max(np.abs(passo)) < 1e-8:
            break
    prob = sigmoide(X @ beta)
    w = np.clip(prob * (1.0 - prob), 1e-9, None)
    covariancia = np.linalg.inv((X.T * w) @ X + penalidade)
    return beta, covariancia


def ajustar_ols(X, y):
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    residuos = y - X @ beta
    n, p = X.shape
    sigma2 = float(residuos @ residuos / max(n - p, 1))
    covariancia = sigma2 * np.linalg.pinv(X.T @ X)
    return beta, covariancia, residuos


def ajustar_huber(X, y, c=1.345, iteracoes=50):
    """Regressão robusta de Huber por IRLS (escala MAD dos resíduos)."""
    beta, _, residuos = ajustar_ols(X, y)
    for _ in range(iteracoes):
        escala = 1.4826 * np.median(np.abs(residuos - np.median(residuos))) + 1e-9
        u = residuos / escala
        pesos = np.where(np.abs(u) <= c, 1.0, c / np.maximum(np.abs(u), 1e-9))
        Xw = X * np.sqrt(pesos)[:, None]
        yw = y * np.sqrt(pesos)
        beta_novo, *_ = np.linalg.lstsq(Xw, yw, rcond=None)
        residuos = y - X @ beta_novo
        if np.max(np.abs(beta_novo - beta)) < 1e-8:
            beta = beta_novo
            break
        beta = beta_novo
    return beta, residuos


def auc(y, escore):
    y = np.asarray(y)
    ordem = pd.Series(np.asarray(escore, dtype=float)).rank(method="average").to_numpy()
    n_pos, n_neg = y.sum(), len(y) - y.sum()
    return float((ordem[y == 1].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))


def componentes_variancia(df, coluna_grupo, coluna_residuo):
    """Componentes de variância por método dos momentos (ANOVA de um fator,
    grupos desbalanceados) sobre resíduos já ajustados pelos efeitos fixos.
    Retorna variância entre grupos, variância residual e ICC."""
    grupos = df.groupby(coluna_grupo)[coluna_residuo]
    tamanhos = grupos.size().to_numpy(dtype=float)
    medias = grupos.mean().to_numpy()
    n_total = tamanhos.sum()
    n_grupos = len(tamanhos)
    media_geral = float(np.average(medias, weights=tamanhos))
    ss_entre = float(np.sum(tamanhos * (medias - media_geral) ** 2))
    ss_dentro = float(grupos.apply(lambda s: float(((s - s.mean()) ** 2).sum())).sum())
    ms_entre = ss_entre / max(n_grupos - 1, 1)
    ms_dentro = ss_dentro / max(n_total - n_grupos, 1)
    n0 = (n_total - np.sum(tamanhos ** 2) / n_total) / max(n_grupos - 1, 1)
    var_entre = max((ms_entre - ms_dentro) / max(n0, 1e-9), 0.0)
    icc = var_entre / (var_entre + ms_dentro) if (var_entre + ms_dentro) > 0 else 0.0
    return {"grupo": coluna_grupo, "n_grupos": int(n_grupos),
            "variancia_entre": float(var_entre),
            "variancia_residual": float(ms_dentro), "icc": float(icc)}


def efeitos_encolhidos(df, coluna_grupo, coluna_residuo, var_entre, var_residual):
    """Interceptos aleatórios aproximados: média residual do grupo encolhida
    pelo fator var_entre / (var_entre + var_residual/n_grupo)."""
    tab = df.groupby(coluna_grupo)[coluna_residuo].agg(["mean", "size"]).reset_index()
    fator = var_entre / (var_entre + var_residual / tab["size"])
    tab["efeito_encolhido"] = fator * tab["mean"]
    tab["fator_encolhimento"] = fator
    return tab.rename(columns={"mean": "residuo_medio_bruto", "size": "n_entregas"})


# ----------------------------------------------------------------------
# 1) Geração de dados simulados
# ----------------------------------------------------------------------
# Processo conhecido: 12 meses de 2024; 3 CDs, 40 rotas, 90 condutores.
# Atraso = base + efeito de condutor + efeito de rota + sazonalidade
# semanal/anual + picos de varejo (maio/nov./dez.) + chuva + janela estreita
# + paradas/km + ruído lognormal; 1,2% de eventos operacionais extremos
# (quebra/congestionamento severo) e 0,3% de erros de registro.
# Sinistro raro (~1,6%): depende de zona, turno noturno, valor e fragilidade.
def gerar_dados():
    datas = pd.date_range("2024-01-01", "2024-12-31", freq="D")
    efeito_condutor = {c: rng.normal(0, 9) for c in range(90)}
    efeito_rota = {r: rng.normal(0, 12) for r in range(40)}
    cd_da_rota = {r: r % 3 for r in range(40)}
    zona_da_rota = {r: ["centro", "residencial", "periferia", "condominio"][r % 4]
                    for r in range(40)}
    efeito_zona = {"centro": 10, "residencial": 0, "periferia": 14, "condominio": 7}
    linhas = []
    id_tentativa = 0
    for data in datas:
        dia_semana = data.dayofweek  # 0=segunda
        if dia_semana == 6 and rng.random() < 0.75:
            continue  # domingo com operação reduzida
        feriado = int((data.month, data.day) in
                      {(1, 1), (5, 1), (9, 7), (11, 15), (12, 25)})
        semana_pico = int(data.month in (5, 11, 12))  # picos de varejo (maio, nov., dez.); maio no treino identifica o efeito
        chuva = float(rng.gamma(1.1, 4.0)) if rng.random() < 0.38 else 0.0
        sazonal_anual = 6 * np.sin(2 * np.pi * data.dayofyear / 365.25)
        efeito_dia_semana = [4, 2, 0, 1, 7, -3, -6][dia_semana]
        n_rotas_dia = int(rng.integers(9, 14)) + (3 if semana_pico else 0)
        rotas_do_dia = rng.choice(40, size=min(n_rotas_dia, 40), replace=False)
        for rota in rotas_do_dia:
            condutor = int(rng.integers(0, 90))
            n_paradas = int(np.clip(rng.normal(30, 8), 12, 60))
            km_rota = float(np.clip(rng.normal(85, 28), 25, 190))
            turno = rng.choice(["manha", "tarde", "noite"], p=[.5, .38, .12])
            choque_rota_dia = rng.normal(0, 11)  # congestionamento comum à rota-dia
            for parada in range(n_paradas):
                id_tentativa += 1
                largura_janela = int(rng.choice([60, 120, 180, 240],
                                                p=[.22, .38, .25, .15]))
                peso = float(np.clip(rng.lognormal(np.log(3.2), 0.8), 0.1, 60))
                fragil = int(rng.binomial(1, 0.18))
                valor = float(np.clip(rng.lognormal(np.log(420), 0.9), 25, 9000))
                terceirizado = int(rng.binomial(1, 0.30))

                atraso_base = (
                    -18
                    + efeito_condutor[condutor]
                    + efeito_rota[rota]
                    + efeito_zona[zona_da_rota[rota]]
                    + choque_rota_dia
                    + efeito_dia_semana
                    + sazonal_anual
                    + 13 * semana_pico
                    + 1.15 * chuva
                    + 0.55 * n_paradas
                    + 0.10 * km_rota
                    - 0.055 * largura_janela
                    + 0.35 * parada
                    + (6 if turno == "noite" else 0)
                    + 4 * terceirizado
                )
                ruido = rng.lognormal(mean=2.35, sigma=0.75) - 13.5
                atraso = atraso_base + ruido
                evento_extremo = rng.random() < 0.012
                if evento_extremo:
                    atraso += float(rng.gamma(2.0, 95))
                erro_registro = rng.random() < 0.003
                if erro_registro:
                    atraso = float(rng.choice([-1400, 2600, 4300]))

                # Insucesso (desfecho concorrente): sem atraso observado.
                prob_insucesso = sigmoide(
                    -3.1 + 0.5 * (zona_da_rota[rota] == "condominio")
                    + 0.35 * (turno == "noite") + 0.02 * chuva)
                realizada = int(rng.binomial(1, 1 - prob_insucesso))

                logit_sinistro = (
                    -4.85
                    + 0.75 * (zona_da_rota[rota] == "periferia")
                    + 0.45 * (zona_da_rota[rota] == "centro")
                    + 0.65 * (turno == "noite")
                    + 0.55 * fragil
                    + 0.38 * np.log(valor / 420)
                    + 0.25 * terceirizado
                )
                sinistro = int(rng.binomial(1, sigmoide(logit_sinistro)))
                custo_sinistro = (float(rng.lognormal(np.log(380), 0.95))
                                  if sinistro else 0.0)

                linhas.append({
                    "id_tentativa": id_tentativa,
                    "data_entrega": data,
                    "id_rota_dia": f"{data:%Y-%m-%d}_R{rota:02d}",
                    "id_rota": int(rota),
                    "id_condutor": condutor,
                    "id_cd": int(cd_da_rota[rota]),
                    "tipo_zona": zona_da_rota[rota],
                    "turno": turno,
                    "dia_semana": int(dia_semana),
                    "feriado": feriado,
                    "semana_pico": semana_pico,
                    "chuva_mm_dia_zona": round(chuva, 2),
                    "largura_janela_min": largura_janela,
                    "n_paradas_rota": n_paradas,
                    "km_planejados_rota": round(km_rota, 1),
                    "posicao_parada": parada + 1,
                    "peso_kg": round(peso, 2),
                    "fragil": fragil,
                    "valor_declarado_brl": round(valor, 2),
                    "terceirizado": terceirizado,
                    "entrega_realizada": realizada,
                    "atraso_min": round(float(atraso), 1) if realizada else np.nan,
                    "sinistro": sinistro,
                    "custo_sinistro_brl": round(custo_sinistro, 2),
                })
    return pd.DataFrame(linhas)


# ----------------------------------------------------------------------
# 2) EDA, outliers e sazonalidade
# ----------------------------------------------------------------------
def eda(df):
    realizadas = df[df["entrega_realizada"] == 1].copy()
    realizadas["fora_sla"] = (realizadas["atraso_min"] > LIMIAR_SLA_MIN).astype(int)
    realizadas["no_prazo"] = (realizadas["atraso_min"] <= 0).astype(int)

    def resumo(grupo):
        a = grupo["atraso_min"]
        return pd.Series({
            "n_entregas": len(grupo),
            "atraso_mediano_min": a.median(),
            "atraso_p80_min": a.quantile(0.80),
            "atraso_p90_min": a.quantile(0.90),
            "atraso_p95_min": a.quantile(0.95),
            "pct_no_prazo": grupo["no_prazo"].mean() * 100,
            "pct_fora_sla": grupo["fora_sla"].mean() * 100,
        })

    por_cd = realizadas.groupby("id_cd").apply(resumo).reset_index()
    por_cd.insert(0, "segmento", "cd")
    por_zona = realizadas.groupby("tipo_zona").apply(resumo).reset_index()
    por_zona = por_zona.rename(columns={"tipo_zona": "id_cd"})
    por_zona.insert(0, "segmento", "tipo_zona")
    por_turno = realizadas.groupby("turno").apply(resumo).reset_index()
    por_turno = por_turno.rename(columns={"turno": "id_cd"})
    por_turno.insert(0, "segmento", "turno")
    tab = pd.concat([por_cd, por_zona, por_turno], ignore_index=True)
    tab = tab.rename(columns={"id_cd": "categoria"})
    tab.to_csv(SAIDAS / "eda_atraso_por_segmento.csv", index=False)

    # Distribuição do atraso (recorte visual em [-60, 360] min)
    fig, eixo = plt.subplots(figsize=(8, 4.2))
    eixo.hist(realizadas["atraso_min"].clip(-60, 360), bins=60, color="#7fb3b0")
    eixo.axvline(0, color="#0b6e6e", ls="--", label="Fim da janela prometida")
    eixo.axvline(LIMIAR_SLA_MIN, color="#b03a2e", ls="--",
                 label=f"Limiar de SLA (+{LIMIAR_SLA_MIN} min)")
    eixo.set_xlabel("Atraso (minutos; valores fora de [-60, 360] agrupados nas bordas)")
    eixo.set_ylabel("Entregas")
    eixo.set_title("P04 (simulado) — Distribuição do atraso de entrega")
    eixo.legend()
    fig.tight_layout()
    fig.savefig(SAIDAS / "fig_distribuicao_atraso.png", dpi=150)
    plt.close(fig)

    # Série diária: mediana e p90
    diaria = realizadas.groupby("data_entrega")["atraso_min"].agg(
        mediana="median", p90=lambda s: s.quantile(0.90)).reset_index()
    fig, eixo = plt.subplots(figsize=(10, 4.2))
    eixo.plot(diaria["data_entrega"], diaria["mediana"], color="#0b6e6e",
              lw=1, label="Mediana diária")
    eixo.plot(diaria["data_entrega"], diaria["p90"], color="#b03a2e",
              lw=1, alpha=0.7, label="p90 diário")
    eixo.axhline(LIMIAR_SLA_MIN, color="gray", ls=":")
    eixo.set_ylabel("Atraso (min)")
    eixo.set_title("P04 (simulado) — Atraso diário: mediana e percentil 90")
    eixo.legend()
    fig.tight_layout()
    fig.savefig(SAIDAS / "fig_serie_diaria_atraso.png", dpi=150)
    plt.close(fig)

    # Sazonalidade semanal
    nomes_dia = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]
    semanal = realizadas.groupby("dia_semana")["atraso_min"].agg(
        mediana="median", p90=lambda s: s.quantile(0.90)).reset_index()
    fig, eixo = plt.subplots(figsize=(7, 4))
    x = np.arange(len(semanal))
    eixo.bar(x - 0.2, semanal["mediana"], width=0.4, label="Mediana", color="#0b6e6e")
    eixo.bar(x + 0.2, semanal["p90"], width=0.4, label="p90", color="#b03a2e", alpha=0.75)
    eixo.set_xticks(x, [nomes_dia[d] for d in semanal["dia_semana"]])
    eixo.set_ylabel("Atraso (min)")
    eixo.set_title("P04 (simulado) — Sazonalidade semanal do atraso")
    eixo.legend()
    fig.tight_layout()
    fig.savefig(SAIDAS / "fig_sazonalidade_semanal.png", dpi=150)
    plt.close(fig)
    return realizadas


def classificar_outliers(realizadas):
    """Regra auditável: erro provável de registro = atraso fora de
    [-240, 1440] min; extremo operacional = acima do p99,5 dentro da
    faixa plausível (mantido na análise, tratado com robustez)."""
    df = realizadas.copy()
    df["erro_registro_provavel"] = (
        (df["atraso_min"] < -240) | (df["atraso_min"] > 1440)).astype(int)
    plausivel = df[df["erro_registro_provavel"] == 0]["atraso_min"]
    limiar_extremo = float(plausivel.quantile(0.995))
    df["extremo_operacional"] = (
        (df["erro_registro_provavel"] == 0)
        & (df["atraso_min"] > limiar_extremo)).astype(int)
    resumo = pd.DataFrame([{
        "n_entregas_realizadas": len(df),
        "n_erro_registro_provavel": int(df["erro_registro_provavel"].sum()),
        "limiar_extremo_p99_5_min": limiar_extremo,
        "n_extremo_operacional": int(df["extremo_operacional"].sum()),
        "pct_extremo_operacional": float(df["extremo_operacional"].mean() * 100),
    }])
    resumo.to_csv(SAIDAS / "checagem_outliers.csv", index=False)
    print(resumo.round(2).to_string(index=False))
    return df


# ----------------------------------------------------------------------
# 3) Modelagem do atraso: efeitos fixos + aleatórios aproximados
# ----------------------------------------------------------------------
def matriz_atraso(df):
    """Efeitos fixos: calendário (dia da semana, harmônicos anuais, pico,
    feriado), clima, janela, rota planejada, zona, turno e CD."""
    dia_ano = df["data_entrega"].dt.dayofyear.to_numpy(dtype=float)
    colunas = {"intercepto": np.ones(len(df))}
    colunas["chuva_mm"] = df["chuva_mm_dia_zona"].to_numpy(dtype=float)
    colunas["semana_pico"] = df["semana_pico"].to_numpy(dtype=float)
    colunas["feriado"] = df["feriado"].to_numpy(dtype=float)
    colunas["largura_janela_60min"] = df["largura_janela_min"].to_numpy(dtype=float) / 60
    colunas["n_paradas_rota"] = df["n_paradas_rota"].to_numpy(dtype=float)
    colunas["km_planejados_10km"] = df["km_planejados_rota"].to_numpy(dtype=float) / 10
    colunas["posicao_parada"] = df["posicao_parada"].to_numpy(dtype=float)
    colunas["terceirizado"] = df["terceirizado"].to_numpy(dtype=float)
    colunas["seno_anual"] = np.sin(2 * np.pi * dia_ano / 365.25)
    colunas["cosseno_anual"] = np.cos(2 * np.pi * dia_ano / 365.25)
    for dia in range(1, 7):  # segunda (0) é a referência
        colunas[f"dia_semana_{dia}"] = (df["dia_semana"] == dia).to_numpy(dtype=float)
    for zona in ["centro", "periferia", "condominio"]:  # residencial = referência
        colunas[f"zona_{zona}"] = (df["tipo_zona"] == zona).to_numpy(dtype=float)
    for turno in ["tarde", "noite"]:  # manhã = referência
        colunas[f"turno_{turno}"] = (df["turno"] == turno).to_numpy(dtype=float)
    for cd in [1, 2]:  # CD 0 = referência
        colunas[f"cd_{cd}"] = (df["id_cd"] == cd).to_numpy(dtype=float)
    nomes = list(colunas.keys())
    return np.column_stack([colunas[n] for n in nomes]), nomes


def main():
    df = gerar_dados()
    taxa_insucesso = 1 - df["entrega_realizada"].mean()
    print(f"[P04] Tentativas simuladas: {len(df)} | insucesso: {taxa_insucesso:.2%} | "
          f"sinistro: {df['sinistro'].mean():.2%}")

    realizadas = classificar_outliers(eda(df))
    analise = realizadas[realizadas["erro_registro_provavel"] == 0].copy()
    analise["fora_sla"] = (analise["atraso_min"] > LIMIAR_SLA_MIN).astype(int)

    # Validação TEMPORAL: treino jan–set, teste out–dez (inclui pico).
    treino = analise[analise["data_entrega"] < "2024-10-01"].copy()
    teste = analise[analise["data_entrega"] >= "2024-10-01"].copy()
    print(f"[P04] Treino: {len(treino)} entregas | Teste temporal: {len(teste)} entregas")

    X_treino, nomes = matriz_atraso(treino)
    X_teste, _ = matriz_atraso(teste)
    y_treino = treino["atraso_min"].to_numpy(dtype=float)
    y_teste = teste["atraso_min"].to_numpy(dtype=float)

    # OLS (sensível à cauda) vs. Huber (robusto) — comparação explícita.
    beta_ols, cov_ols, res_ols = ajustar_ols(X_treino, y_treino)
    beta_huber, res_huber = ajustar_huber(X_treino, y_treino)
    erros_padrao = np.sqrt(np.diag(cov_ols))
    coef = pd.DataFrame({
        "termo": nomes,
        "coef_ols_min": beta_ols,
        "erro_padrao_ols": erros_padrao,
        "ic95_inferior_ols": beta_ols - 1.96 * erros_padrao,
        "ic95_superior_ols": beta_ols + 1.96 * erros_padrao,
        "coef_huber_min": beta_huber,
    })
    coef.to_csv(SAIDAS / "coeficientes_atraso.csv", index=False)
    print(coef.round(3).to_string(index=False))

    # Componentes de variância sobre resíduos do modelo robusto (treino).
    treino = treino.assign(residuo=res_huber)
    comp_condutor = componentes_variancia(treino, "id_condutor", "residuo")
    comp_rota = componentes_variancia(treino, "id_rota", "residuo")
    comp_rota_dia = componentes_variancia(treino, "id_rota_dia", "residuo")
    componentes = pd.DataFrame([comp_condutor, comp_rota, comp_rota_dia])
    componentes.to_csv(SAIDAS / "componentes_variancia.csv", index=False)
    print(componentes.round(4).to_string(index=False))

    # Efeitos aleatórios encolhidos (treino) aplicados ao teste quando o
    # grupo é conhecido; grupo novo recebe efeito 0 (predição populacional).
    ef_condutor = efeitos_encolhidos(
        treino, "id_condutor", "residuo",
        comp_condutor["variancia_entre"], comp_condutor["variancia_residual"])
    ef_rota = efeitos_encolhidos(
        treino, "id_rota", "residuo",
        comp_rota["variancia_entre"], comp_rota["variancia_residual"])
    ef_condutor.to_csv(SAIDAS / "efeitos_condutor_encolhidos.csv", index=False)
    ef_rota.to_csv(SAIDAS / "efeitos_rota_encolhidos.csv", index=False)
    mapa_condutor = dict(zip(ef_condutor["id_condutor"], ef_condutor["efeito_encolhido"]))
    mapa_rota = dict(zip(ef_rota["id_rota"], ef_rota["efeito_encolhido"]))

    pred_fixa = X_teste @ beta_huber
    pred_mista = (pred_fixa
                  + teste["id_condutor"].map(mapa_condutor).fillna(0).to_numpy()
                  + teste["id_rota"].map(mapa_rota).fillna(0).to_numpy())

    def metricas_atraso(y, pred, rotulo):
        erro = y - pred
        return {"modelo": rotulo, "n_teste": len(y),
                "mae_min": float(np.mean(np.abs(erro))),
                "erro_abs_mediano_min": float(np.median(np.abs(erro))),
                "rmse_min": float(np.sqrt(np.mean(erro ** 2))),
                "vies_medio_min": float(np.mean(erro))}

    # ---- Modelo binário de SLA (logístico, mesmos efeitos fixos) ----
    y_sla_treino = treino["fora_sla"].to_numpy(dtype=float)
    y_sla_teste = teste["fora_sla"].to_numpy(dtype=float)
    beta_sla, _ = ajustar_logistica(X_treino, y_sla_treino, l2=1.0)
    prob_sla = sigmoide(X_teste @ beta_sla)

    tab_metricas = pd.DataFrame([
        metricas_atraso(y_teste, pred_fixa, "atraso_huber_efeitos_fixos"),
        metricas_atraso(y_teste, pred_mista, "atraso_huber_mais_aleatorios_encolhidos"),
        {"modelo": "sla_logistico", "n_teste": len(y_sla_teste),
         "mae_min": np.nan, "erro_abs_mediano_min": np.nan, "rmse_min": np.nan,
         "vies_medio_min": np.nan,
         "auc_sla": auc(y_sla_teste, prob_sla),
         "brier_sla": float(np.mean((prob_sla - y_sla_teste) ** 2)),
         "taxa_fora_sla_observada": float(y_sla_teste.mean()),
         "prob_media_prevista_sla": float(prob_sla.mean())},
    ])
    tab_metricas.to_csv(SAIDAS / "metricas_teste.csv", index=False)
    print(tab_metricas.round(4).to_string(index=False))

    # Calibração do SLA por faixa (teste)
    calib = pd.DataFrame({"y": y_sla_teste, "prob": prob_sla})
    calib["faixa"] = pd.qcut(calib["prob"], q=10, duplicates="drop")
    tab_calib = (calib.groupby("faixa", observed=True)
                 .agg(n=("y", "size"), prob_prevista_media=("prob", "mean"),
                      taxa_observada=("y", "mean")).reset_index(drop=True))
    tab_calib.insert(0, "faixa_escore", range(1, len(tab_calib) + 1))
    tab_calib.to_csv(SAIDAS / "calibracao_sla_faixas.csv", index=False)

    fig, eixo = plt.subplots(figsize=(5.2, 5.2))
    limite = float(tab_calib[["prob_prevista_media", "taxa_observada"]].max().max())
    eixo.plot([0, limite], [0, limite], ls="--", color="gray",
              label="Calibração perfeita")
    eixo.plot(tab_calib["prob_prevista_media"], tab_calib["taxa_observada"],
              marker="o", color="#0b6e6e", label="Teste out–dez (decis)")
    eixo.set_xlabel("P(fora do SLA) prevista média")
    eixo.set_ylabel("Frequência observada fora do SLA")
    eixo.set_title("P04 (simulado) — Calibração do modelo de SLA")
    eixo.legend()
    fig.tight_layout()
    fig.savefig(SAIDAS / "fig_calibracao_sla.png", dpi=150)
    plt.close(fig)

    # ------------------------------------------------------------------
    # 4) Sinistralidade: frequência por exposição + severidade
    # ------------------------------------------------------------------
    base_sinistro = df.copy()  # sinistro pode ocorrer também em insucesso
    base_sinistro["mes"] = base_sinistro["data_entrega"].dt.to_period("M").astype(str)
    treino_s = base_sinistro[base_sinistro["data_entrega"] < "2024-10-01"]
    teste_s = base_sinistro[base_sinistro["data_entrega"] >= "2024-10-01"]

    def matriz_sinistro(d):
        colunas = {
            "intercepto": np.ones(len(d)),
            "zona_periferia": (d["tipo_zona"] == "periferia").to_numpy(dtype=float),
            "zona_centro": (d["tipo_zona"] == "centro").to_numpy(dtype=float),
            "zona_condominio": (d["tipo_zona"] == "condominio").to_numpy(dtype=float),
            "turno_noite": (d["turno"] == "noite").to_numpy(dtype=float),
            "turno_tarde": (d["turno"] == "tarde").to_numpy(dtype=float),
            "fragil": d["fragil"].to_numpy(dtype=float),
            "log_valor": np.log(d["valor_declarado_brl"].to_numpy(dtype=float) / 420),
            "terceirizado": d["terceirizado"].to_numpy(dtype=float),
            "semana_pico": d["semana_pico"].to_numpy(dtype=float),
        }
        nomes_s = list(colunas.keys())
        return np.column_stack([colunas[n] for n in nomes_s]), nomes_s

    Xs_treino, nomes_s = matriz_sinistro(treino_s)
    Xs_teste, _ = matriz_sinistro(teste_s)
    ys_treino = treino_s["sinistro"].to_numpy(dtype=float)
    ys_teste = teste_s["sinistro"].to_numpy(dtype=float)
    beta_sin, cov_sin = ajustar_logistica(Xs_treino, ys_treino, l2=1.0)
    ep_sin = np.sqrt(np.diag(cov_sin))
    coef_sin = pd.DataFrame({
        "termo": nomes_s, "coeficiente": beta_sin, "erro_padrao": ep_sin,
        "razao_chances": np.exp(beta_sin),
        "ic95_inferior_or": np.exp(beta_sin - 1.96 * ep_sin),
        "ic95_superior_or": np.exp(beta_sin + 1.96 * ep_sin),
    })
    coef_sin.to_csv(SAIDAS / "coeficientes_sinistro.csv", index=False)
    print(coef_sin.round(3).to_string(index=False))

    prob_sin_teste = sigmoide(Xs_teste @ beta_sin)
    print(f"[P04] Sinistro no teste: observado {ys_teste.mean():.3%} vs. "
          f"previsto {prob_sin_teste.mean():.3%} | AUC {auc(ys_teste, prob_sin_teste):.3f} | "
          f"Brier {np.mean((prob_sin_teste - ys_teste) ** 2):.5f}")

    # Taxas por segmento com exposição e severidade (base completa)
    linhas_seg = []
    for dimensao in ["tipo_zona", "turno"]:
        for categoria, grupo in base_sinistro.groupby(dimensao):
            sinistros = grupo[grupo["sinistro"] == 1]
            taxa_mil = len(sinistros) / len(grupo) * 1000
            # IC aproximado de Poisson para a contagem
            margem = 1.96 * np.sqrt(max(len(sinistros), 1)) / len(grupo) * 1000
            linhas_seg.append({
                "dimensao": dimensao, "categoria": categoria,
                "n_entregas_exposicao": len(grupo),
                "n_sinistros": int(len(sinistros)),
                "taxa_por_mil_entregas": float(taxa_mil),
                "ic95_inferior": float(max(taxa_mil - margem, 0)),
                "ic95_superior": float(taxa_mil + margem),
                "severidade_mediana_brl": float(
                    sinistros["custo_sinistro_brl"].median()) if len(sinistros) else np.nan,
                "severidade_p90_brl": float(
                    sinistros["custo_sinistro_brl"].quantile(0.90)) if len(sinistros) else np.nan,
                "custo_esperado_por_mil_brl": float(
                    grupo["custo_sinistro_brl"].sum() / len(grupo) * 1000),
            })
    tab_sinistro = pd.DataFrame(linhas_seg)
    tab_sinistro.to_csv(SAIDAS / "sinistro_por_segmento.csv", index=False)
    print(tab_sinistro.round(2).to_string(index=False))

    print(f"[P04] Saídas gravadas em {SAIDAS}")
    for arquivo in sorted(SAIDAS.iterdir()):
        print(f"  - {arquivo.name}")


if __name__ == "__main__":
    main()
