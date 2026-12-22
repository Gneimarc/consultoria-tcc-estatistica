#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
P08 — Detecção de fraudes em transações de e-commerce
Roteiro reproduzível (dados simulados, semente fixa, numpy/pandas/matplotlib).

Desenho: partição temporal treino/validação/teste; regressão logística
regularizada com pesos de classe; escore de anomalia por distância de
Mahalanobis diagonal robusta; limiar escolhido na validação por custo
assimétrico e capacidade; métricas PR-AUC, precisão@k, calibração e custo.
Uso:  python3 04_roteiro_analise.py   -> saídas em ./saidas/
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
# 1) SIMULAÇÃO — fluxo temporal de 180 dias, fraude rara (~0,9%),
#    com deriva no último período (ataque muda de padrão).
# ----------------------------------------------------------------------
N = 40000
dia = np.sort(rng.uniform(0, 180, N))
hora = rng.integers(0, 24, N)
# Probabilidade latente de fraude varia com "campanhas" ao longo do tempo
campanha = np.where((dia > 60) & (dia < 75), 2.2, 1.0) * np.where(dia > 150, 1.6, 1.0)
p_fraude = 0.006 * campanha
y = rng.binomial(1, p_fraude)
fraude = y == 1
deriva = dia > 150  # no fim, fraude usa valores menores e mais velocidade

def gerar(media_leg, media_fraude, desvio, minimo=None):
    valores = np.where(fraude, rng.normal(media_fraude, desvio, N),
                       rng.normal(media_leg, desvio, N))
    return np.maximum(valores, minimo) if minimo is not None else valores

valor = np.exp(np.where(fraude,
                        rng.normal(np.where(deriva, 5.1, 5.45), 0.85, N),
                        rng.normal(5.0, 0.85, N)))          # R$ (log-normal)
idade_conta = np.exp(gerar(5.5, 4.1, 1.25))                  # dias
compras_ant = np.where(fraude, rng.poisson(4.0, N), rng.poisson(9, N))
dispositivo_novo = rng.binomial(1, np.where(fraude, 0.45, 0.20))
cartao_novo = rng.binomial(1, np.where(fraude, 0.40, 0.16))
pais_divergente = rng.binomial(1, np.where(fraude, 0.18, 0.05))
troca_senha_7d = rng.binomial(1, np.where(fraude, 0.16, 0.04))
tentativas_1h = np.where(fraude, rng.poisson(np.where(deriva, 3.0, 2.0), N),
                         rng.poisson(0.8, N))
cartoes_24h = np.where(fraude, rng.poisson(1.8, N), rng.poisson(0.6, N)) + 1
distancia_km = np.exp(gerar(2.5, 3.6, 1.3))
hora_sin, hora_cos = np.sin(2 * np.pi * hora / 24), np.cos(2 * np.pi * hora / 24)
# Alta dimensionalidade: 30 variáveis ruidosas/esparsas sem sinal
ruido = rng.normal(0, 1, (N, 30))
ruido[rng.uniform(size=(N, 30)) < 0.85] = 0.0

df = pd.DataFrame({
    "dia": np.round(dia, 2), "fraude_confirmada": y,
    "valor": np.round(valor, 2), "log_valor": np.log(valor),
    "log_idade_conta": np.log1p(idade_conta), "compras_anteriores": compras_ant,
    "dispositivo_novo": dispositivo_novo, "cartao_novo": cartao_novo,
    "pais_divergente": pais_divergente, "troca_senha_7d": troca_senha_7d,
    "tentativas_1h": tentativas_1h, "cartoes_24h": cartoes_24h,
    "log_distancia": np.log1p(distancia_km),
    "hora_sin": hora_sin, "hora_cos": hora_cos,
})
for j in range(30):
    df[f"ruido_{j:02d}"] = ruido[:, j]
print(f"Transações: {N} | fraudes: {y.sum()} | prevalência: {y.mean():.3%}")

# ----------------------------------------------------------------------
# 2) EDA / AUDITORIA por período
# ----------------------------------------------------------------------
df["periodo"] = pd.cut(df["dia"], [0, 100, 140, 180],
                       labels=["treino", "validacao", "teste"], include_lowest=True)
auditoria = (df.groupby("periodo", observed=True)
               .agg(transacoes=("fraude_confirmada", "size"),
                    fraudes=("fraude_confirmada", "sum"),
                    prevalencia=("fraude_confirmada", "mean"),
                    valor_mediano=("valor", "median"))
               .reset_index())
auditoria.to_csv(SAIDAS / "tabela_auditoria_periodos.csv", index=False)
print(auditoria.to_string(index=False))

# ----------------------------------------------------------------------
# 3) PARTIÇÃO TEMPORAL (nunca aleatória) + padronização pelo treino
# ----------------------------------------------------------------------
variaveis = [c for c in df.columns if c not in
             ("dia", "fraude_confirmada", "valor", "periodo")]
treino = df[df["periodo"] == "treino"]
valid = df[df["periodo"] == "validacao"]
teste = df[df["periodo"] == "teste"]
medias = treino[variaveis].mean()
desvios = treino[variaveis].std().replace(0, 1.0)

def matriz(parte):
    return ((parte[variaveis] - medias) / desvios).to_numpy()

X_tr, y_tr = matriz(treino), treino["fraude_confirmada"].to_numpy()
X_va, y_va = matriz(valid), valid["fraude_confirmada"].to_numpy()
X_te, y_te = matriz(teste), teste["fraude_confirmada"].to_numpy()

# ----------------------------------------------------------------------
# 4) MODELO SUPERVISIONADO — logística L2 com pesos de classe (Newton)
# ----------------------------------------------------------------------
def ajustar_logistica(X, y, lambda_l2=1.0, peso_pos=20.0, max_iter=30):
    Xb = np.c_[np.ones(len(X)), X]
    beta = np.zeros(Xb.shape[1])
    pesos = np.where(y == 1, peso_pos, 1.0)
    penal = np.r_[0.0, np.full(X.shape[1], lambda_l2)]
    for _ in range(max_iter):
        eta = np.clip(Xb @ beta, -35, 35)
        p = 1 / (1 + np.exp(-eta))
        grad = Xb.T @ (pesos * (y - p)) - penal * beta
        W = pesos * p * (1 - p)
        hess = -(Xb.T @ (Xb * W[:, None])) - np.diag(penal)
        passo = np.linalg.solve(-hess, grad)
        beta += passo
        if np.max(np.abs(passo)) < 1e-7:
            break
    return beta

def prever(beta, X):
    eta = np.clip(np.c_[np.ones(len(X)), X] @ beta, -35, 35)
    return 1 / (1 + np.exp(-eta))

beta = ajustar_logistica(X_tr, y_tr)
coef = pd.DataFrame({"variavel": variaveis, "coef_padronizado": np.round(beta[1:], 4)})
coef.reindex(coef["coef_padronizado"].abs().sort_values(ascending=False).index) \
    .to_csv(SAIDAS / "tabela_coeficientes_logistica.csv", index=False)

# ----------------------------------------------------------------------
# 5) ESCORE DE ANOMALIA — Mahalanobis diagonal robusto (mediana/MAD do treino)
# ----------------------------------------------------------------------
mediana = treino[variaveis].median()
mad = (treino[variaveis] - mediana).abs().median().replace(0, 1.0) * 1.4826
def escore_anomalia(parte):
    z = ((parte[variaveis] - mediana) / mad).to_numpy()
    return np.sqrt(np.mean(np.clip(z, -8, 8) ** 2, axis=1))

# ----------------------------------------------------------------------
# 6) MÉTRICAS — PR-AUC (precisão média), ROC-AUC, precisão@k
# ----------------------------------------------------------------------
def precisao_media(y_true, escore):
    ordem = np.argsort(-escore)
    y_ord = y_true[ordem]
    tp = np.cumsum(y_ord)
    precisao = tp / np.arange(1, len(y_ord) + 1)
    return float(np.sum(precisao * y_ord) / max(y_true.sum(), 1))

def roc_auc(y_true, escore):
    ordem = np.argsort(escore)
    postos = np.empty(len(escore)); postos[ordem] = np.arange(1, len(escore) + 1)
    # empates: posto médio
    s = pd.Series(escore)
    postos = s.rank(method="average").to_numpy()
    n_pos, n_neg = y_true.sum(), len(y_true) - y_true.sum()
    return float((postos[y_true == 1].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))

def precisao_revocacao_em_k(y_true, escore, k):
    idx = np.argsort(-escore)[:k]
    tp = int(y_true[idx].sum())
    return tp / k, tp / max(y_true.sum(), 1)

def curva_pr(y_true, escore):
    ordem = np.argsort(-escore)
    y_ord = y_true[ordem]
    tp = np.cumsum(y_ord); fp = np.cumsum(1 - y_ord)
    return tp / max(y_true.sum(), 1), tp / np.maximum(tp + fp, 1)

escores = {
    "logistica": (prever(beta, X_va), prever(beta, X_te)),
    "anomalia": (escore_anomalia(valid), escore_anomalia(teste)),
}
# Combinação por média de postos percentuais (ajustada só na validação)
def posto_pct(v):
    return pd.Series(v).rank(pct=True).to_numpy()
escores["combinado"] = (
    0.7 * posto_pct(escores["logistica"][0]) + 0.3 * posto_pct(escores["anomalia"][0]),
    0.7 * posto_pct(escores["logistica"][1]) + 0.3 * posto_pct(escores["anomalia"][1]),
)

linhas_met = []
for nome, (e_va, e_te) in escores.items():
    for bloco, y_b, e_b in [("validacao", y_va, e_va), ("teste", y_te, e_te)]:
        k = max(int(0.01 * len(y_b)), 1)  # capacidade: revisar 1% das transações
        p_k, r_k = precisao_revocacao_em_k(y_b, e_b, k)
        linhas_met.append({
            "modelo": nome, "bloco": bloco, "prevalencia": round(float(y_b.mean()), 5),
            "pr_auc": round(precisao_media(y_b, e_b), 4),
            "roc_auc": round(roc_auc(y_b, e_b), 4),
            "capacidade_k_1pct": k, "precisao_em_k": round(p_k, 4),
            "revocacao_em_k": round(r_k, 4),
        })
metricas = pd.DataFrame(linhas_met)
metricas.to_csv(SAIDAS / "tabela_metricas_modelos.csv", index=False)
print(metricas.to_string(index=False))

# ----------------------------------------------------------------------
# 7) DECISÃO POR CUSTO — limiar na validação, travado para o teste
#    c_FP = R$ 40 (margem + atrito); c_FN = valor + R$ 60 (chargeback)
# ----------------------------------------------------------------------
C_FP, TAXA_CB = 40.0, 60.0
def custo_total(y_true, valores, escore, limiar):
    alerta = escore >= limiar
    fn = (y_true == 1) & ~alerta
    fp = (y_true == 0) & alerta
    return float(np.sum(valores[fn] + TAXA_CB) + C_FP * fp.sum()), int(alerta.sum())

e_va, e_te = escores["logistica"]
val_va, val_te = valid["valor"].to_numpy(), teste["valor"].to_numpy()
limiares = np.quantile(e_va, np.linspace(0.80, 0.999, 120))
custos_va = [custo_total(y_va, val_va, e_va, lim)[0] for lim in limiares]
limiar_otimo = float(limiares[int(np.argmin(custos_va))])
print(f"Limiar ótimo na validação (custo): {limiar_otimo:.4f}")

def relatorio_limiar(y_true, valores, escore, limiar, bloco):
    alerta = escore >= limiar
    tp = int(((y_true == 1) & alerta).sum()); fp = int(((y_true == 0) & alerta).sum())
    fn = int(((y_true == 1) & ~alerta).sum()); tn = int(((y_true == 0) & ~alerta).sum())
    custo, _ = custo_total(y_true, valores, escore, limiar)
    custo_aprovar_tudo = float(np.sum(valores[y_true == 1] + TAXA_CB))
    return {"bloco": bloco, "limiar": round(limiar, 4), "tp": tp, "fp": fp,
            "fn": fn, "tn": tn,
            "precisao": round(tp / max(tp + fp, 1), 4),
            "revocacao": round(tp / max(tp + fn, 1), 4),
            "alertas_por_1000": round(1000 * (tp + fp) / len(y_true), 2),
            "custo_por_1000": round(1000 * custo / len(y_true), 2),
            "custo_aprovar_tudo_por_1000": round(1000 * custo_aprovar_tudo / len(y_true), 2)}

decisao = pd.DataFrame([
    relatorio_limiar(y_va, val_va, e_va, limiar_otimo, "validacao"),
    relatorio_limiar(y_te, val_te, e_te, limiar_otimo, "teste"),
    relatorio_limiar(y_te, val_te, e_te, 0.5, "teste_limiar_0.5"),
])
decisao.to_csv(SAIDAS / "tabela_decisao_custo.csv", index=False)
print(decisao.to_string(index=False))

# Sensibilidade à razão de custo (validação)
linhas_sens = []
for c_fp in [10, 25, 40, 80, 160]:
    custos = []
    for lim in limiares:
        alerta = e_va >= lim
        fn = (y_va == 1) & ~alerta; fp = (y_va == 0) & alerta
        custos.append(np.sum(val_va[fn] + TAXA_CB) + c_fp * fp.sum())
    linhas_sens.append({"c_fp_assumido": c_fp,
                        "limiar_otimo_validacao": round(float(limiares[int(np.argmin(custos))]), 4)})
pd.DataFrame(linhas_sens).to_csv(SAIDAS / "tabela_sensibilidade_custo.csv", index=False)

# ----------------------------------------------------------------------
# 8) CALIBRAÇÃO no teste (decis do escore logístico)
# ----------------------------------------------------------------------
teste_out = teste[["fraude_confirmada", "valor"]].copy()
teste_out["escore"] = e_te
teste_out["faixa"] = pd.qcut(teste_out["escore"].rank(method="first"), 10,
                             labels=[f"D{i}" for i in range(1, 11)])
calibracao = (teste_out.groupby("faixa", observed=True)
              .agg(n=("fraude_confirmada", "size"),
                   escore_medio=("escore", "mean"),
                   taxa_fraude_observada=("fraude_confirmada", "mean"))
              .reset_index())
calibracao.to_csv(SAIDAS / "tabela_calibracao_teste.csv", index=False)
print(calibracao.to_string(index=False))

# ----------------------------------------------------------------------
# 9) FIGURAS — curva PR e custo vs. limiar
# ----------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(8, 5))
for nome in ["logistica", "anomalia", "combinado"]:
    rec, prec = curva_pr(y_te, escores[nome][1])
    ax.plot(rec, prec, label=nome)
ax.axhline(y_te.mean(), linestyle="--", color="gray", label="prevalência (acaso)")
ax.set_xlabel("Revocação"); ax.set_ylabel("Precisão"); ax.set_ylim(0, 1.02)
ax.grid(alpha=0.3); ax.legend(); ax.set_title("Curva precisão–revocação no teste temporal")
fig.tight_layout(); fig.savefig(SAIDAS / "figura_curva_pr_teste.png", dpi=150); plt.close(fig)

fig, ax = plt.subplots(figsize=(8, 5))
ax.plot(limiares, np.array(custos_va) / len(y_va) * 1000)
ax.axvline(limiar_otimo, linestyle="--", color="red", label="limiar escolhido")
ax.set_xlabel("Limiar do escore"); ax.set_ylabel("Custo por 1.000 transações (R$, validação)")
ax.grid(alpha=0.3); ax.legend(); ax.set_title("Custo esperado vs. limiar (validação)")
fig.tight_layout(); fig.savefig(SAIDAS / "figura_custo_vs_limiar.png", dpi=150); plt.close(fig)

df.drop(columns=["periodo"]).to_csv(SAIDAS / "base_analitica_simulada.csv", index=False)
print(f"\nConcluído. Saídas em: {SAIDAS}")
