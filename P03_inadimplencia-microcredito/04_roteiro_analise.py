#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
P03 — Inadimplência em microcrédito regional
Roteiro de análise reproduzível (dados SIMULADOS, semente fixa).

Objetivo: demonstrar, de ponta a ponta, o pipeline de um scorecard de
concessão com validação temporal (out-of-time), calibração, drift (PSI)
e ponto de corte por custo. Os dados simulados validam o MÉTODO; não
descrevem nenhuma carteira real.

Dependências: numpy, pandas, matplotlib (sem sklearn/statsmodels).
Saídas: tabelas .csv e figuras .png em ./saidas/ (ao lado deste script).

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


# ----------------------------------------------------------------------
# Utilidades estatísticas (implementações simples e auditáveis)
# ----------------------------------------------------------------------
def sigmoide(z):
    return 1.0 / (1.0 + np.exp(-np.clip(z, -35, 35)))


def ajustar_logistica(X, y, l2=1.0, iteracoes=100):
    """Regressão logística por IRLS/Newton com penalização L2.

    X deve incluir a coluna de intercepto na posição 0 (não penalizada).
    Retorna coeficientes e matriz de covariância aproximada (inversa da
    Hessiana penalizada), para erros-padrão e IC dos coeficientes.
    """
    n, p = X.shape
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
    hessiana = (X.T * w) @ X + penalidade
    covariancia = np.linalg.inv(hessiana)
    return beta, covariancia


def auc(y, escore):
    """AUC pela estatística de Mann-Whitney (com tratamento de empates)."""
    y = np.asarray(y)
    escore = np.asarray(escore, dtype=float)
    ordem = pd.Series(escore).rank(method="average").to_numpy()
    n_pos = y.sum()
    n_neg = len(y) - n_pos
    return float((ordem[y == 1].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))


def ks(y, escore):
    """KS: máxima distância entre CDFs do escore em inadimplentes e adimplentes."""
    ordem = np.argsort(escore)
    y_ord = np.asarray(y)[ordem]
    cdf_pos = np.cumsum(y_ord == 1) / max((y_ord == 1).sum(), 1)
    cdf_neg = np.cumsum(y_ord == 0) / max((y_ord == 0).sum(), 1)
    return float(np.max(np.abs(cdf_pos - cdf_neg)))


def psi(esperado, observado, n_faixas=10):
    """Population Stability Index entre duas distribuições (faixas por quantis
    da distribuição de referência/treino)."""
    cortes = np.unique(np.quantile(esperado, np.linspace(0, 1, n_faixas + 1)))
    cortes[0], cortes[-1] = -np.inf, np.inf
    prop_esp = np.histogram(esperado, bins=cortes)[0] / len(esperado)
    prop_obs = np.histogram(observado, bins=cortes)[0] / len(observado)
    prop_esp = np.clip(prop_esp, 1e-4, None)
    prop_obs = np.clip(prop_obs, 1e-4, None)
    return float(np.sum((prop_obs - prop_esp) * np.log(prop_obs / prop_esp)))


def tabela_calibracao(y, prob, n_faixas=10):
    df = pd.DataFrame({"y": y, "prob": prob})
    df["faixa"] = pd.qcut(df["prob"], q=n_faixas, duplicates="drop")
    tab = (
        df.groupby("faixa", observed=True)
        .agg(n=("y", "size"), prob_prevista_media=("prob", "mean"),
             taxa_observada=("y", "mean"))
        .reset_index(drop=True)
    )
    tab.insert(0, "faixa_escore", range(1, len(tab) + 1))
    return tab


# ----------------------------------------------------------------------
# 1) Geração de dados simulados
# ----------------------------------------------------------------------
# Processo gerador conhecido (para validar recuperação dos efeitos):
# - 36 safras mensais (2022-01 a 2024-12), ~220 contratos/mês.
# - Risco depende de comprometimento parcela/renda, histórico de atraso,
#   idade do negócio, informalidade, grupo solidário e sazonalidade.
# - DRIFT: a partir de 2024-07, intercepto sobe (+0,45 no logit) e a
#   carteira fica mais informal -> modelo treinado até 2023 deve
#   subestimar a taxa nas safras finais (calibração/drift detectáveis).
def gerar_dados():
    linhas = []
    id_contrato = 0
    for indice_mes in range(36):
        ano = 2022 + indice_mes // 12
        mes = indice_mes % 12 + 1
        safra = f"{ano:04d}-{mes:02d}"
        n_mes = int(rng.integers(190, 251))
        periodo_drift = indice_mes >= 30  # 2024-07 em diante

        renda = rng.lognormal(mean=np.log(2600), sigma=0.55, size=n_mes)
        formalizado = rng.binomial(1, 0.42 if periodo_drift else 0.55, n_mes)
        idade_negocio = np.clip(rng.gamma(2.2, 16, n_mes), 1, 180)
        n_anteriores = rng.poisson(1.1, n_mes)
        sem_historico = (n_anteriores == 0).astype(int)
        maior_atraso_previo = np.where(
            sem_historico == 1, 0, np.clip(rng.gamma(1.4, 14, n_mes), 0, 180)
        )
        grupo_solidario = rng.binomial(1, 0.35, n_mes)
        valor = np.clip(rng.lognormal(np.log(5200), 0.6, n_mes), 800, 30000)
        prazo = rng.choice([6, 9, 12, 18, 24], size=n_mes, p=[.18, .22, .32, .18, .10])
        taxa_am = np.clip(rng.normal(0.028, 0.006, n_mes), 0.012, 0.05)
        parcela = valor * taxa_am / (1 - (1 + taxa_am) ** (-prazo))
        comprometimento = np.clip(parcela / renda, 0.02, 1.6)
        idade_tomador = np.clip(rng.normal(41, 11, n_mes), 18, 75)
        distancia_km = np.clip(rng.gamma(2.0, 6.0, n_mes), 0.2, 90)
        setor = rng.choice(
            ["comercio", "servicos", "agro", "industria"],
            size=n_mes, p=[.42, .33, .17, .08],
        )

        sazonalidade = 0.22 * np.sin(2 * np.pi * (mes - 1) / 12)
        logit = (
            -3.55
            + 2.6 * comprometimento
            + 0.016 * maior_atraso_previo
            + 0.45 * sem_historico
            - 0.010 * np.minimum(idade_negocio, 72)
            - 0.38 * formalizado
            - 0.30 * grupo_solidario
            + 0.004 * distancia_km
            + sazonalidade
            + (0.45 if periodo_drift else 0.0)
        )
        prob_real = sigmoide(logit)
        y = rng.binomial(1, prob_real)

        for i in range(n_mes):
            id_contrato += 1
            linhas.append({
                "id_contrato": id_contrato,
                "safra_concessao": safra,
                "indice_mes": indice_mes,
                "inadimplente_90_12m": int(y[i]),
                "renda_declarada_brl": round(float(renda[i]), 2),
                "formalizado": int(formalizado[i]),
                "idade_negocio_meses": float(idade_negocio[i]),
                "n_contratos_anteriores": int(n_anteriores[i]),
                "sem_historico": int(sem_historico[i]),
                "maior_atraso_previo_dias": float(maior_atraso_previo[i]),
                "grupo_solidario": int(grupo_solidario[i]),
                "valor_contrato_brl": round(float(valor[i]), 2),
                "prazo_meses": int(prazo[i]),
                "taxa_juros_am": float(taxa_am[i]),
                "parcela_mensal_brl": round(float(parcela[i]), 2),
                "comprometimento": float(comprometimento[i]),
                "idade_tomador_anos": float(idade_tomador[i]),
                "distancia_agencia_km": float(distancia_km[i]),
                "setor_atividade": setor[i],
            })
    return pd.DataFrame(linhas)


# ----------------------------------------------------------------------
# 2) EDA e checagens de qualidade/pressupostos
# ----------------------------------------------------------------------
def eda(df):
    taxa_safra = (
        df.groupby("safra_concessao")
        .agg(n_contratos=("inadimplente_90_12m", "size"),
             eventos=("inadimplente_90_12m", "sum"),
             taxa_inadimplencia=("inadimplente_90_12m", "mean"),
             comprometimento_medio=("comprometimento", "mean"),
             prop_formalizado=("formalizado", "mean"))
        .reset_index()
    )
    taxa_safra.to_csv(SAIDAS / "eda_taxa_por_safra.csv", index=False)

    fig, eixo1 = plt.subplots(figsize=(10, 4.2))
    eixo1.bar(taxa_safra["safra_concessao"], taxa_safra["n_contratos"],
              color="#cfe3ea", label="Contratos")
    eixo1.set_ylabel("Contratos por safra")
    eixo2 = eixo1.twinx()
    eixo2.plot(taxa_safra["safra_concessao"], taxa_safra["taxa_inadimplencia"] * 100,
               color="#0b6e6e", marker="o", ms=3, label="Taxa de inadimplência (%)")
    eixo2.set_ylabel("Inadimplência 90d/12m (%)")
    eixo1.set_title("P03 (simulado) — Volume e taxa de inadimplência por safra")
    eixo1.tick_params(axis="x", rotation=60, labelsize=7)
    fig.tight_layout()
    fig.savefig(SAIDAS / "fig_taxa_por_safra.png", dpi=150)
    plt.close(fig)
    return taxa_safra


def checagens(df, variaveis):
    """Completude, faixas plausíveis e colinearidade (correlações altas)."""
    linhas = []
    for var in variaveis:
        serie = df[var]
        linhas.append({
            "variavel": var,
            "pct_ausentes": float(serie.isna().mean() * 100),
            "minimo": float(serie.min()), "mediana": float(serie.median()),
            "maximo": float(serie.max()),
        })
    qualidade = pd.DataFrame(linhas)
    qualidade.to_csv(SAIDAS / "checagem_qualidade.csv", index=False)

    corr = df[variaveis].corr().abs()
    pares = []
    for i, a in enumerate(variaveis):
        for b in variaveis[i + 1:]:
            if corr.loc[a, b] >= 0.70:
                pares.append({"variavel_a": a, "variavel_b": b,
                              "correlacao_abs": float(corr.loc[a, b])})
    pd.DataFrame(pares, columns=["variavel_a", "variavel_b", "correlacao_abs"]).to_csv(
        SAIDAS / "checagem_colinearidade.csv", index=False)
    return qualidade


# ----------------------------------------------------------------------
# 3) Modelagem: scorecard logístico com validação temporal
# ----------------------------------------------------------------------
VARIAVEIS_X = [
    "comprometimento", "maior_atraso_previo_dias", "sem_historico",
    "idade_negocio_meses", "formalizado", "grupo_solidario",
    "distancia_agencia_km", "idade_tomador_anos", "prazo_meses",
    "log_valor_contrato",
]


def preparar(df):
    df = df.copy()
    df["log_valor_contrato"] = np.log(df["valor_contrato_brl"])
    # Winsorização simples de comprometimento (limites fixos e declarados;
    # em base real, limites estimados apenas no treino).
    df["comprometimento"] = df["comprometimento"].clip(0.02, 1.20)
    return df


def matriz_desenho(df, medias, desvios):
    X = (df[VARIAVEIS_X].to_numpy(dtype=float) - medias) / desvios
    return np.column_stack([np.ones(len(df)), X])


def main():
    df = preparar(gerar_dados())
    print(f"[P03] Contratos simulados: {len(df)} | "
          f"taxa geral de inadimplência: {df['inadimplente_90_12m'].mean():.3f}")

    eda(df)
    checagens(df, VARIAVEIS_X)

    # Divisão TEMPORAL: treino 2022-2023 (meses 0-23), teste 2024 (24-35).
    treino = df[df["indice_mes"] < 24].copy()
    teste = df[df["indice_mes"] >= 24].copy()
    print(f"[P03] Treino: {len(treino)} contratos "
          f"({treino['inadimplente_90_12m'].sum()} eventos) | "
          f"Teste out-of-time: {len(teste)} contratos "
          f"({teste['inadimplente_90_12m'].sum()} eventos)")

    # Padronização ajustada SOMENTE no treino.
    medias = treino[VARIAVEIS_X].mean().to_numpy()
    desvios = treino[VARIAVEIS_X].std(ddof=0).replace(0, 1).to_numpy()
    X_treino = matriz_desenho(treino, medias, desvios)
    X_teste = matriz_desenho(teste, medias, desvios)
    y_treino = treino["inadimplente_90_12m"].to_numpy(dtype=float)
    y_teste = teste["inadimplente_90_12m"].to_numpy(dtype=float)

    beta, covariancia = ajustar_logistica(X_treino, y_treino, l2=1.0)
    erros_padrao = np.sqrt(np.diag(covariancia))

    nomes = ["intercepto"] + VARIAVEIS_X
    coef = pd.DataFrame({
        "termo": nomes,
        "coeficiente_padronizado": beta,
        "erro_padrao": erros_padrao,
        "ic95_inferior": beta - 1.96 * erros_padrao,
        "ic95_superior": beta + 1.96 * erros_padrao,
        "razao_chances_por_dp": np.exp(beta),
    })
    coef.to_csv(SAIDAS / "coeficientes_modelo.csv", index=False)
    print(coef.round(3).to_string(index=False))

    prob_treino = sigmoide(X_treino @ beta)
    prob_teste = sigmoide(X_teste @ beta)
    teste = teste.assign(prob_prevista=prob_teste)

    def metricas(y, prob, rotulo):
        eps = 1e-12
        return {
            "conjunto": rotulo, "n": len(y), "eventos": int(y.sum()),
            "taxa_observada": float(y.mean()),
            "prob_media_prevista": float(prob.mean()),
            "auc": auc(y, prob), "gini": 2 * auc(y, prob) - 1,
            "ks": ks(y, prob),
            "brier": float(np.mean((prob - y) ** 2)),
            "log_loss": float(-np.mean(y * np.log(np.clip(prob, eps, 1))
                                        + (1 - y) * np.log(np.clip(1 - prob, eps, 1)))),
        }

    tab_metricas = pd.DataFrame([
        metricas(y_treino, prob_treino, "treino_2022_2023"),
        metricas(y_teste, prob_teste, "teste_2024_out_of_time"),
    ])
    tab_metricas.to_csv(SAIDAS / "metricas_teste.csv", index=False)
    print(tab_metricas.round(4).to_string(index=False))

    # ---- Calibração no teste (faixas de escore) ----
    calib = tabela_calibracao(y_teste, prob_teste, n_faixas=10)
    calib.to_csv(SAIDAS / "calibracao_faixas.csv", index=False)

    fig, eixo = plt.subplots(figsize=(5.2, 5.2))
    eixo.plot([0, calib[["prob_prevista_media", "taxa_observada"]].max().max()],
              [0, calib[["prob_prevista_media", "taxa_observada"]].max().max()],
              ls="--", color="gray", label="Calibração perfeita")
    eixo.plot(calib["prob_prevista_media"], calib["taxa_observada"],
              marker="o", color="#0b6e6e", label="Teste 2024 (decis)")
    eixo.set_xlabel("Probabilidade prevista média")
    eixo.set_ylabel("Taxa observada de inadimplência")
    eixo.set_title("P03 (simulado) — Calibração fora do tempo")
    eixo.legend()
    fig.tight_layout()
    fig.savefig(SAIDAS / "fig_calibracao.png", dpi=150)
    plt.close(fig)

    # ---- Curva ROC no teste ----
    limiares = np.sort(np.unique(prob_teste))[::-1]
    tpr, fpr = [], []
    for limiar in limiares:
        pred = prob_teste >= limiar
        tpr.append(((pred == 1) & (y_teste == 1)).sum() / max((y_teste == 1).sum(), 1))
        fpr.append(((pred == 1) & (y_teste == 0)).sum() / max((y_teste == 0).sum(), 1))
    fig, eixo = plt.subplots(figsize=(5.2, 5.2))
    eixo.plot(fpr, tpr, color="#0b6e6e",
              label=f"ROC teste (AUC = {auc(y_teste, prob_teste):.3f})")
    eixo.plot([0, 1], [0, 1], ls="--", color="gray")
    eixo.set_xlabel("Taxa de falsos positivos")
    eixo.set_ylabel("Taxa de verdadeiros positivos")
    eixo.set_title("P03 (simulado) — Curva ROC fora do tempo")
    eixo.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(SAIDAS / "fig_roc.png", dpi=150)
    plt.close(fig)

    # ---- Drift: PSI do escore e observado vs. previsto por safra ----
    linhas_drift = []
    for safra, grupo in teste.groupby("safra_concessao"):
        linhas_drift.append({
            "safra_concessao": safra,
            "n": len(grupo),
            "taxa_observada": float(grupo["inadimplente_90_12m"].mean()),
            "prob_media_prevista": float(grupo["prob_prevista"].mean()),
            "psi_escore_vs_treino": psi(prob_treino, grupo["prob_prevista"].to_numpy()),
            "psi_comprometimento_vs_treino": psi(
                treino["comprometimento"].to_numpy(),
                grupo["comprometimento"].to_numpy()),
        })
    drift = pd.DataFrame(linhas_drift)
    drift.to_csv(SAIDAS / "drift_por_safra.csv", index=False)
    print(drift.round(4).to_string(index=False))

    fig, eixo = plt.subplots(figsize=(7, 4.2))
    eixo.hist(prob_treino, bins=30, alpha=0.55, density=True, label="Treino 2022–2023")
    eixo.hist(prob_teste, bins=30, alpha=0.55, density=True, label="Teste 2024")
    eixo.set_xlabel("Probabilidade prevista de inadimplência")
    eixo.set_ylabel("Densidade")
    eixo.set_title("P03 (simulado) — Distribuição do escore: treino vs. teste")
    eixo.legend()
    fig.tight_layout()
    fig.savefig(SAIDAS / "fig_distribuicao_escore.png", dpi=150)
    plt.close(fig)

    # ---- Ponto de corte por custo (custos declarados, em unidades de
    # "contrato adimplente recusado" = 1; aprovar inadimplente = 6) ----
    custo_aprovar_inadimplente = 6.0
    custo_recusar_adimplente = 1.0
    linhas_corte = []
    for corte in np.arange(0.02, 0.61, 0.02):
        aprovado = prob_teste < corte
        custo = (
            custo_aprovar_inadimplente * ((aprovado) & (y_teste == 1)).sum()
            + custo_recusar_adimplente * ((~aprovado) & (y_teste == 0)).sum()
        ) / len(y_teste)
        linhas_corte.append({
            "ponto_corte_prob": round(float(corte), 2),
            "taxa_aprovacao": float(aprovado.mean()),
            "inadimplencia_carteira_aprovada": float(
                y_teste[aprovado].mean()) if aprovado.any() else np.nan,
            "custo_esperado_por_solicitante": float(custo),
        })
    cortes = pd.DataFrame(linhas_corte)
    cortes.to_csv(SAIDAS / "custo_por_corte.csv", index=False)
    melhor = cortes.loc[cortes["custo_esperado_por_solicitante"].idxmin()]
    print(f"[P03] Corte de menor custo (razão 6:1): prob < {melhor['ponto_corte_prob']:.2f} | "
          f"aprovação {melhor['taxa_aprovacao']:.1%} | "
          f"inadimplência aprovada {melhor['inadimplencia_carteira_aprovada']:.1%}")

    # ---- IV (information value) univariado no treino, como triagem ----
    linhas_iv = []
    for var in VARIAVEIS_X:
        serie = treino[var]
        try:
            faixas = pd.qcut(serie, q=5, duplicates="drop")
        except ValueError:
            continue
        tab = treino.groupby(faixas, observed=True)["inadimplente_90_12m"].agg(
            ["sum", "count"])
        eventos = np.clip(tab["sum"] / max(tab["sum"].sum(), 1), 1e-4, None)
        nao_eventos = np.clip(
            (tab["count"] - tab["sum"]) / max((tab["count"] - tab["sum"]).sum(), 1),
            1e-4, None)
        iv = float(np.sum((eventos - nao_eventos) * np.log(eventos / nao_eventos)))
        linhas_iv.append({"variavel": var, "iv_treino": iv})
    pd.DataFrame(linhas_iv).sort_values("iv_treino", ascending=False).to_csv(
        SAIDAS / "iv_variaveis_treino.csv", index=False)

    print(f"[P03] Saídas gravadas em {SAIDAS}")
    for arquivo in sorted(SAIDAS.iterdir()):
        print(f"  - {arquivo.name}")


if __name__ == "__main__":
    main()
