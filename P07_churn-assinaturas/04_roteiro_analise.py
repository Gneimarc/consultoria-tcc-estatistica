#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
P07 — Churn e retenção em assinaturas digitais
Roteiro de análise reproduzível (dados simulados, semente fixa).

Método: Kaplan-Meier, Nelson-Aalen, log-rank simplificado e modelo de Cox
de riscos proporcionais estimado por verossimilhança parcial (Newton-Raphson,
empates de Breslow), implementados com numpy/pandas/matplotlib apenas.

Uso:  python3 04_roteiro_analise.py
Saídas em ./saidas/ (relativo a este arquivo): tabelas .csv e figuras .png.
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEMENTE = 42
BASE = Path(__file__).resolve().parent
SAIDAS = BASE / "saidas"
SAIDAS.mkdir(exist_ok=True)
rng = np.random.default_rng(SEMENTE)

# ----------------------------------------------------------------------
# 1) SIMULAÇÃO — verdade conhecida para validar o procedimento
#    Risco basal Weibull; HRs verdadeiros declarados abaixo.
#    Censura administrativa: adesões escalonadas + corte comum.
# ----------------------------------------------------------------------
N = 2500
plano = rng.choice(["basico", "intermediario", "premium"], N, p=[0.45, 0.35, 0.20])
ciclo_anual = rng.binomial(1, np.where(plano == "premium", 0.55, 0.30))
usou_trial = rng.binomial(1, 0.40, N)
canal_pago = rng.binomial(1, 0.45, N)                 # mídia paga vs. demais
preco = np.select([plano == "basico", plano == "intermediario"], [29.9, 49.9], 79.9)
preco = preco * rng.uniform(0.65, 1.15, N)              # desconto inicial
dias_ativos_14d = np.clip(rng.poisson(6, N), 0, 14)   # engajamento inicial
falha_pagamento = rng.binomial(1, 0.12, N)            # falha precoce de cobrança

# log-HR verdadeiros
lp = (np.where(plano == "intermediario", -0.25, 0.0)
      + np.where(plano == "premium", -0.55, 0.0)
      - 0.65 * ciclo_anual
      + 0.35 * usou_trial
      + 0.30 * canal_pago
      + 0.012 * (preco - 45.0)
      - 0.09 * dias_ativos_14d
      + 0.80 * falha_pagamento)

# Tempo até churn: Weibull com forma k e escala dependente de exp(lp)
k_forma, escala0 = 1.15, 420.0
u = rng.uniform(size=N)
tempo_evento = escala0 * (-np.log(u)) ** (1.0 / k_forma) * np.exp(-lp / k_forma)

# Censura: entrada escalonada ao longo de 540 dias, corte em 720 dias
entrada = rng.uniform(0, 540, N)
tempo_censura = 720.0 - entrada
tempo = np.minimum(tempo_evento, tempo_censura)
evento = (tempo_evento <= tempo_censura).astype(int)

df = pd.DataFrame({
    "id_episodio": np.arange(1, N + 1),
    "plano": plano, "ciclo_anual": ciclo_anual, "usou_trial": usou_trial,
    "canal_pago": canal_pago, "preco_mensal_eq": np.round(preco, 2),
    "dias_ativos_14d": dias_ativos_14d, "falha_pagamento": falha_pagamento,
    "tempo_dias": np.round(tempo, 1), "evento_churn": evento,
})
print(f"Episódios: {N} | eventos: {evento.sum()} ({evento.mean():.1%}) | "
      f"censurados: {(1-evento).sum()}")

# ----------------------------------------------------------------------
# 2) EDA E AUDITORIA
# ----------------------------------------------------------------------
auditoria = pd.DataFrame({
    "metrica": ["episodios", "eventos", "pct_censurado", "tempo_mediano_obs_dias",
                "tempo_max_dias", "faltantes_total"],
    "valor": [N, int(evento.sum()), round(100 * (1 - evento.mean()), 2),
              float(np.median(tempo)), float(tempo.max()), int(df.isna().sum().sum())],
})
auditoria.to_csv(SAIDAS / "tabela_auditoria.csv", index=False)

resumo_plano = (df.groupby("plano")
                  .agg(episodios=("id_episodio", "count"),
                       eventos=("evento_churn", "sum"),
                       pct_evento=("evento_churn", "mean"),
                       tempo_mediano=("tempo_dias", "median"))
                  .reset_index())
resumo_plano.to_csv(SAIDAS / "tabela_resumo_por_plano.csv", index=False)
print(resumo_plano.to_string(index=False))

# ----------------------------------------------------------------------
# 3) KAPLAN-MEIER E NELSON-AALEN (implementação direta)
# ----------------------------------------------------------------------
def kaplan_meier(tempos, eventos):
    """Retorna tempos de evento, S(t), H(t) de Nelson-Aalen e n em risco."""
    ordem = np.argsort(tempos)
    t, e = np.asarray(tempos)[ordem], np.asarray(eventos)[ordem]
    tempos_ev = np.unique(t[e == 1])
    S, H, n_risco = [], [], []
    s, h = 1.0, 0.0
    for ti in tempos_ev:
        n_i = np.sum(t >= ti)
        d_i = np.sum((t == ti) & (e == 1))
        s *= (1.0 - d_i / n_i)
        h += d_i / n_i
        S.append(s); H.append(h); n_risco.append(n_i)
    return tempos_ev, np.array(S), np.array(H), np.array(n_risco)

def sobrevivencia_em(t_ev, S, horizontes):
    return [float(S[t_ev <= h][-1]) if np.any(t_ev <= h) else 1.0 for h in horizontes]

horizontes = [30, 90, 180, 365]
linhas_km = []
fig, ax = plt.subplots(figsize=(8, 5))
for nome, grupo in [("global", df)] + list(df.groupby("plano")):
    t_ev, S, H, n_risco = kaplan_meier(grupo["tempo_dias"], grupo["evento_churn"])
    ax.step(np.r_[0, t_ev], np.r_[1.0, S], where="post", label=str(nome))
    for h, s_h in zip(horizontes, sobrevivencia_em(t_ev, S, horizontes)):
        linhas_km.append({"grupo": nome, "horizonte_dias": h,
                          "sobrevivencia": round(s_h, 4),
                          "risco_acumulado": round(1 - s_h, 4)})
ax.set_xlabel("Dias desde a adesão"); ax.set_ylabel("S(t) — probabilidade de permanecer")
ax.set_ylim(0, 1.02); ax.grid(alpha=0.3); ax.legend(title="Plano")
ax.set_title("Curvas de Kaplan-Meier por plano (dados simulados)")
fig.tight_layout(); fig.savefig(SAIDAS / "figura_km_por_plano.png", dpi=150); plt.close(fig)
pd.DataFrame(linhas_km).to_csv(SAIDAS / "tabela_sobrevivencia_horizontes.csv", index=False)

# Mediana de sobrevivência global (se atingida)
t_ev, S, H, _ = kaplan_meier(df["tempo_dias"], df["evento_churn"])
mediana = float(t_ev[S <= 0.5][0]) if np.any(S <= 0.5) else np.nan
print(f"Mediana de permanência (global): {mediana:.0f} dias" if np.isfinite(mediana)
      else "Mediana de permanência não atingida no seguimento.")

# ----------------------------------------------------------------------
# 4) MODELO DE COX — verossimilhança parcial (Breslow), Newton-Raphson
# ----------------------------------------------------------------------
X = pd.DataFrame({
    "plano_intermediario": (df["plano"] == "intermediario").astype(float),
    "plano_premium": (df["plano"] == "premium").astype(float),
    "ciclo_anual": df["ciclo_anual"].astype(float),
    "usou_trial": df["usou_trial"].astype(float),
    "canal_pago": df["canal_pago"].astype(float),
    "preco_mensal_eq": df["preco_mensal_eq"].astype(float),
    "dias_ativos_14d": df["dias_ativos_14d"].astype(float),
    "falha_pagamento": df["falha_pagamento"].astype(float),
})
nomes = list(X.columns)
Xm = X.to_numpy()
# Padronizar contínuas para estabilidade numérica; reportar HR por 1 DP e
# também a escala original via transformação do coeficiente.
medias, desvios = Xm.mean(axis=0), Xm.std(axis=0)
desvios[desvios == 0] = 1.0
Xz = (Xm - medias) / desvios
T, D = df["tempo_dias"].to_numpy(), df["evento_churn"].to_numpy()

def cox_ajustar(Xz, T, D, max_iter=50, tol=1e-8):
    beta = np.zeros(Xz.shape[1])
    tempos_ev = np.unique(T[D == 1])
    for _ in range(max_iter):
        eta = Xz @ beta
        w = np.exp(np.clip(eta, -30, 30))
        grad = np.zeros_like(beta); hess = np.zeros((len(beta), len(beta)))
        for ti in tempos_ev:
            risco = T >= ti
            eventos_i = (T == ti) & (D == 1)
            d_i = eventos_i.sum()
            wr, Xr = w[risco], Xz[risco]
            S0 = wr.sum()
            S1 = (wr[:, None] * Xr).sum(axis=0)
            S2 = (Xr * wr[:, None]).T @ Xr
            grad += Xz[eventos_i].sum(axis=0) - d_i * S1 / S0
            hess -= d_i * (S2 / S0 - np.outer(S1, S1) / S0**2)
        passo = np.linalg.solve(-hess, grad)
        beta = beta + passo
        if np.max(np.abs(passo)) < tol:
            break
    cov = np.linalg.inv(-hess)
    return beta, cov

beta_z, cov_z = cox_ajustar(Xz, T, D)
# Voltar à escala original: beta = beta_z / desvio
beta = beta_z / desvios
se = np.sqrt(np.diag(cov_z)) / desvios
z = beta / se
from math import erf, sqrt
p_valor = np.array([2 * (1 - 0.5 * (1 + erf(abs(v) / sqrt(2)))) for v in z])

tabela_cox = pd.DataFrame({
    "variavel": nomes, "coef_log_hr": np.round(beta, 4),
    "erro_padrao": np.round(se, 4), "hr": np.round(np.exp(beta), 3),
    "ic95_inf": np.round(np.exp(beta - 1.96 * se), 3),
    "ic95_sup": np.round(np.exp(beta + 1.96 * se), 3),
    "z": np.round(z, 2), "p_valor": np.round(p_valor, 4),
})
tabela_cox.to_csv(SAIDAS / "tabela_cox_hr.csv", index=False)
print(tabela_cox.to_string(index=False))

# ----------------------------------------------------------------------
# 5) CHECAGEM DE RISCOS PROPORCIONAIS — resíduos de Schoenfeld
#    Correlação de cada resíduo com o tempo do evento (triagem).
# ----------------------------------------------------------------------
eta = Xz @ beta_z
w = np.exp(np.clip(eta, -30, 30))
residuos, tempos_res = [], []
for ti in np.unique(T[D == 1]):
    risco = T >= ti
    media_pond = (w[risco, None] * Xz[risco]).sum(axis=0) / w[risco].sum()
    for idx in np.where((T == ti) & (D == 1))[0]:
        residuos.append(Xz[idx] - media_pond)
        tempos_res.append(ti)
residuos = np.array(residuos); tempos_res = np.array(tempos_res)
correlacoes = [np.corrcoef(residuos[:, j], tempos_res)[0, 1] for j in range(len(nomes))]
pd.DataFrame({"variavel": nomes, "corr_schoenfeld_tempo": np.round(correlacoes, 3),
              "sinal_alerta_|r|>0.10": [abs(c) > 0.10 for c in correlacoes]}
             ).to_csv(SAIDAS / "tabela_checagem_proporcionalidade.csv", index=False)
print("Correlações de Schoenfeld com o tempo:", dict(zip(nomes, np.round(correlacoes, 3))))

# ----------------------------------------------------------------------
# 6) DISCRIMINAÇÃO — concordância de Harrell (pares comparáveis)
# ----------------------------------------------------------------------
escore = Xm @ beta  # maior escore = maior risco = menor tempo esperado
# Amostragem determinística de pares para custo computacional controlado
idx_ev = np.where(D == 1)[0]
comparaveis = concordantes = 0
rng_pares = np.random.default_rng(SEMENTE)
for i in idx_ev:
    candidatos = np.where(T > T[i])[0]
    if len(candidatos) == 0:
        continue
    amostra = rng_pares.choice(candidatos, size=min(60, len(candidatos)), replace=False)
    comparaveis += len(amostra)
    concordantes += int(np.sum(escore[i] > escore[amostra])
                        + 0.5 * np.sum(escore[i] == escore[amostra]))
c_harrell = concordantes / comparaveis if comparaveis else np.nan
print(f"Concordância de Harrell (pares amostrados): {c_harrell:.3f} "
      f"em {comparaveis} pares comparáveis")

# Calibração em 180 dias por quartis de risco (predito via Breslow vs. KM)
# Risco basal acumulado de Breslow
H0_tempos, H0 = [], []
h_acum = 0.0
for ti in np.unique(T[D == 1]):
    risco = T >= ti
    h_acum += np.sum((T == ti) & (D == 1)) / np.sum(w[risco])
    H0_tempos.append(ti); H0.append(h_acum)
H0_tempos, H0 = np.array(H0_tempos), np.array(H0)
horizonte = 180
H0_h = H0[H0_tempos <= horizonte][-1]
risco_predito = 1 - np.exp(-H0_h * np.exp(eta - eta.mean()))
df["risco_predito_180d"] = risco_predito
df["quartil_risco"] = pd.qcut(df["risco_predito_180d"], 4, labels=["Q1", "Q2", "Q3", "Q4"])
linhas_cal = []
for q, grupo in df.groupby("quartil_risco", observed=True):
    t_q, S_q, _, _ = kaplan_meier(grupo["tempo_dias"], grupo["evento_churn"])
    obs = 1 - sobrevivencia_em(t_q, S_q, [horizonte])[0]
    linhas_cal.append({"quartil_risco": q, "n": len(grupo),
                       "risco_medio_predito_180d": round(grupo["risco_predito_180d"].mean(), 4),
                       "risco_observado_km_180d": round(obs, 4)})
calibracao = pd.DataFrame(linhas_cal)
calibracao.to_csv(SAIDAS / "tabela_calibracao_180d.csv", index=False)
print(calibracao.to_string(index=False))

# Figura: risco acumulado de Nelson-Aalen global
fig, ax = plt.subplots(figsize=(8, 5))
ax.step(np.r_[0, t_ev], np.r_[0, H], where="post")
ax.set_xlabel("Dias desde a adesão"); ax.set_ylabel("H(t) — risco acumulado (Nelson-Aalen)")
ax.grid(alpha=0.3); ax.set_title("Risco acumulado de churn (dados simulados)")
fig.tight_layout(); fig.savefig(SAIDAS / "figura_risco_acumulado.png", dpi=150); plt.close(fig)

df.to_csv(SAIDAS / "base_analitica_simulada.csv", index=False)
print(f"\nConcluído. Saídas em: {SAIDAS}")
