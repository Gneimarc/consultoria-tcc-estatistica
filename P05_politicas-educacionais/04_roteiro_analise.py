#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
P05 — Efetividade de políticas públicas educacionais
Roteiro de análise: diferença em diferenças (DiD), estudo de evento e
pareamento por escore de propensão, com dados SIMULADOS e semente fixa.

Objetivo do esqueleto: validar o protocolo completo (EDA, diagnósticos de
pressupostos, modelagem, exportação) antes da aplicação aos dados reais.
Nenhum número gerado aqui é resultado empírico.

Dependências: numpy e pandas (matplotlib é opcional, só para figuras).
Execução:  python3 04_roteiro_analise.py
Saídas:    pasta saidas/ ao lado deste script (tabelas .csv e figuras .png).
"""

from pathlib import Path
import math

import numpy as np
import pandas as pd

SEMENTE = 42
rng = np.random.default_rng(SEMENTE)
PASTA_SAIDAS = Path(__file__).resolve().parent / "saidas"
PASTA_SAIDAS.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# 1. Geração de dados simulados (painel escola-ano, adoção simultânea)
# ---------------------------------------------------------------------------
# Desenho simulado: 600 escolas, 2016-2023, política a partir de 2020.
# A seleção para o tratamento depende de características basais observáveis
# (focalização em escolas mais vulneráveis e com pior trajetória prévia),
# reproduzindo o confundimento típico. O efeito verdadeiro é dinâmico e
# conhecido, o que permite conferir se os estimadores o recuperam.
N_ESCOLAS = 600
ANOS = np.arange(2016, 2024)
ANO_ADOCAO = 2020
EFEITO_VERDADEIRO = {2020: 0.05, 2021: 0.10, 2022: 0.14, 2023: 0.16}  # em DP

# Covariáveis basais (pré-tratamento)
nivel_socioeconomico = rng.normal(0, 1, N_ESCOLAS)
pct_vulneravel = 1 / (1 + np.exp(-(-0.8 * nivel_socioeconomico
                                   + rng.normal(0, 0.7, N_ESCOLAS))))
log_matriculas = rng.normal(5.8, 0.7, N_ESCOLAS)          # ~330 alunos (mediana)
infraestrutura = 1 / (1 + np.exp(-(0.6 * nivel_socioeconomico
                                   + rng.normal(0, 0.8, N_ESCOLAS))))
alunos_por_turma = np.clip(rng.normal(28, 5, N_ESCOLAS)
                           - 1.5 * nivel_socioeconomico, 12, 45)
urbana = (rng.random(N_ESCOLAS) < 0.78).astype(int)

# Efeito fixo da escola (diferença permanente, parcialmente não observada)
efeito_escola = (0.45 * nivel_socioeconomico + 0.35 * infraestrutura
                 - 0.50 * pct_vulneravel + rng.normal(0, 0.45, N_ESCOLAS))
# Inclinação individual de tendência (pequena; independente do tratamento
# condicional às covariáveis, de modo que tendências paralelas valem)
inclinacao = rng.normal(0, 0.015, N_ESCOLAS)

# Seleção focalizada: maior probabilidade onde há vulnerabilidade e pior base
logit_trat = (-1.05 - 0.85 * efeito_escola + 1.15 * pct_vulneravel
              - 0.35 * infraestrutura + 0.25 * urbana)
prob_trat = 1 / (1 + np.exp(-logit_trat))
tratada = (rng.random(N_ESCOLAS) < prob_trat).astype(int)

# Choques comuns de ano (mudança de escala, calendário, conjuntura)
efeito_ano = {2016: 0.00, 2017: 0.02, 2018: 0.03, 2019: 0.05,
               2020: -0.18, 2021: -0.10, 2022: 0.02, 2023: 0.06}

linhas = []
for i in range(N_ESCOLAS):
    for ano in ANOS:
        efeito = EFEITO_VERDADEIRO.get(ano, 0.0) if tratada[i] else 0.0
        proficiencia_z = (efeito_escola[i] + efeito_ano[ano]
                          + inclinacao[i] * (ano - 2016) + efeito
                          + rng.normal(0, 0.22))
        # Fluxo: aprovação responde pouco e com defasagem (mecanismo distinto)
        efeito_fluxo = 0.012 if (tratada[i] and ano >= 2021) else 0.0
        taxa_aprovacao = np.clip(
            0.88 + 0.05 * efeito_escola[i] + efeito_fluxo
            + (efeito_ano[ano] * 0.05) + rng.normal(0, 0.025), 0.50, 0.999)
        linhas.append({
            "id_escola": i + 1,
            "ano": ano,
            "tratada": tratada[i],
            "ano_adocao": ANO_ADOCAO if tratada[i] else np.nan,
            "pos": int(ano >= ANO_ADOCAO),
            "proficiencia_z": proficiencia_z,
            "taxa_aprovacao": taxa_aprovacao,
            "matriculas": int(round(np.exp(log_matriculas[i]))),
            "nivel_socioeconomico_pre": nivel_socioeconomico[i],
            "pct_vulneravel_pre": pct_vulneravel[i],
            "infraestrutura_pre": infraestrutura[i],
            "alunos_por_turma_pre": alunos_por_turma[i],
            "log_matriculas_pre": log_matriculas[i],
            "urbana": urbana[i],
        })
painel = pd.DataFrame(linhas)
print(f"Painel simulado: {painel.shape[0]} linhas, "
      f"{painel['id_escola'].nunique()} escolas, "
      f"{int(tratada.sum())} tratadas ({tratada.mean():.1%}).")
print(f"ATT verdadeiro médio no pós (2020-2023): "
      f"{np.mean(list(EFEITO_VERDADEIRO.values())):.3f} DP\n")

# ---------------------------------------------------------------------------
# 2. EDA e diagnósticos descritivos
# ---------------------------------------------------------------------------
eda = (painel.groupby(["ano", "tratada"])
       .agg(escolas=("id_escola", "nunique"),
            proficiencia_media=("proficiencia_z", "mean"),
            proficiencia_dp=("proficiencia_z", "std"),
            aprovacao_media=("taxa_aprovacao", "mean"),
            matriculas_media=("matriculas", "mean"))
       .reset_index())
eda.to_csv(PASTA_SAIDAS / "01_eda_por_ano_grupo.csv", index=False)
print("=== EDA: médias por ano e grupo ===")
print(eda.round(3).to_string(index=False), "\n")

# Trajetória prévia por escola (nível e tendência) — base do pareamento
pre = painel[painel["ano"] < ANO_ADOCAO].copy()
pre["t"] = pre["ano"] - pre["ano"].min()


def nivel_e_tendencia(grupo):
    """Nível médio pré e inclinação anual (MQO por escola)."""
    t = grupo["t"].to_numpy(dtype=float)
    y = grupo["proficiencia_z"].to_numpy(dtype=float)
    inclin = np.polyfit(t, y, 1)[0] if len(grupo) >= 3 else np.nan
    return pd.Series({"proficiencia_pre_media": y.mean(),
                      "proficiencia_pre_tendencia": inclin})


trajetoria = pre.groupby("id_escola").apply(nivel_e_tendencia)
basal = (painel.drop_duplicates("id_escola")
         .set_index("id_escola")
         .join(trajetoria)
         .reset_index())

COVARIAVEIS = ["proficiencia_pre_media", "proficiencia_pre_tendencia",
               "nivel_socioeconomico_pre", "pct_vulneravel_pre",
               "infraestrutura_pre", "alunos_por_turma_pre",
               "log_matriculas_pre", "urbana"]


def diferenca_padronizada(a, b):
    """SMD: diferença de médias dividida pelo DP combinado."""
    return (a.mean() - b.mean()) / math.sqrt((a.var(ddof=1) + b.var(ddof=1)) / 2)


# ---------------------------------------------------------------------------
# 3. Escore de propensão (logística por Newton-Raphson, só com numpy)
# ---------------------------------------------------------------------------
def ajustar_logistica(X, y, iteracoes=50):
    """Regressão logística por IRLS/Newton com pequena regularização."""
    X1 = np.column_stack([np.ones(len(X)), X])
    beta = np.zeros(X1.shape[1])
    for _ in range(iteracoes):
        p = 1 / (1 + np.exp(-X1 @ beta))
        W = np.clip(p * (1 - p), 1e-9, None)
        gradiente = X1.T @ (y - p) - 1e-4 * beta
        hessiana = (X1.T * W) @ X1 + 1e-4 * np.eye(len(beta))
        passo = np.linalg.solve(hessiana, gradiente)
        beta += passo
        if np.max(np.abs(passo)) < 1e-10:
            break
    return beta


X_bruto = basal[COVARIAVEIS].to_numpy(dtype=float)
media_x, dp_x = X_bruto.mean(axis=0), X_bruto.std(axis=0, ddof=1)
X_pad = (X_bruto - media_x) / dp_x
y_trat = basal["tratada"].to_numpy(dtype=float)
beta_ps = ajustar_logistica(X_pad, y_trat)
logit_ps = np.column_stack([np.ones(len(X_pad)), X_pad]) @ beta_ps
basal["escore_propensao"] = 1 / (1 + np.exp(-logit_ps))
basal["logit_escore"] = logit_ps

# Pareamento 1:2 dentro de caliper de 0,2 DP do logit do escore,
# com reposição (uma controle pode parear várias tratadas).
caliper = 0.2 * basal["logit_escore"].std(ddof=1)
tratadas_idx = basal.index[basal["tratada"] == 1].tolist()
controles_idx = basal.index[basal["tratada"] == 0].tolist()
logit_controle = basal.loc[controles_idx, "logit_escore"].to_numpy()
pares, sem_par = [], 0
posicao = {idx: i for i, idx in enumerate(basal.index)}
for idx in tratadas_idx:
    distancias_escore = np.abs(logit_controle - basal.at[idx, "logit_escore"])
    dentro_caliper = np.where(distancias_escore <= caliper)[0]
    if len(dentro_caliper) == 0:
        sem_par += 1
        continue
    # Entre as controles dentro do caliper, escolhe as duas mais próximas
    # nas covariáveis padronizadas (melhora o balanceamento variável a
    # variável, em especial da tendência prévia, que o escore resume mal).
    candidatos = [controles_idx[j] for j in dentro_caliper]
    distancias_cov = np.sqrt(((X_pad[[posicao[c] for c in candidatos]]
                               - X_pad[posicao[idx]]) ** 2).sum(axis=1))
    ordem = np.argsort(distancias_cov)[:2]
    pares.append((idx, [candidatos[j] for j in ordem]))
print(f"Pareamento: {len(pares)} tratadas pareadas, {sem_par} sem par "
      f"dentro do caliper ({caliper:.3f} no logit do escore).")

# Balanceamento antes/depois (SMD; meta |SMD| < 0,1)
idx_trat_pareadas = [p[0] for p in pares]
idx_ctrl_pareadas = [c for p in pares for c in p[1]]
linhas_bal = []
for var in COVARIAVEIS + ["escore_propensao"]:
    smd_antes = diferenca_padronizada(
        basal.loc[basal["tratada"] == 1, var],
        basal.loc[basal["tratada"] == 0, var])
    smd_depois = diferenca_padronizada(
        basal.loc[idx_trat_pareadas, var],
        basal.loc[idx_ctrl_pareadas, var])
    linhas_bal.append({"variavel": var, "smd_antes": smd_antes,
                       "smd_depois": smd_depois})
balanceamento = pd.DataFrame(linhas_bal)
balanceamento.to_csv(PASTA_SAIDAS / "02_balanceamento.csv", index=False)
print("\n=== Balanceamento (SMD) ===")
print(balanceamento.round(3).to_string(index=False), "\n")

# ---------------------------------------------------------------------------
# 4. Estimação DiD com efeitos fixos bidirecionais e EP agrupado por escola
# ---------------------------------------------------------------------------
def residualizar_efeitos_fixos(df, colunas):
    """Remove efeitos fixos de escola e de ano (painel balanceado):
    subtrai média da escola e média do ano e soma a média geral."""
    resultado = {}
    for col in colunas:
        serie = df[col].astype(float)
        resultado[col] = (serie
                          - serie.groupby(df["id_escola"]).transform("mean")
                          - serie.groupby(df["ano"]).transform("mean")
                          + serie.mean()).to_numpy()
    return resultado


def ols_agrupado(X, y, grupos):
    """MQO com covariância sanduíche agrupada (cluster) por escola."""
    XtX_inv = np.linalg.pinv(X.T @ X)
    beta = XtX_inv @ (X.T @ y)
    residuos = y - X @ beta
    # Escore somado dentro de cada agrupamento
    escores = pd.DataFrame(X * residuos[:, None]).groupby(
        pd.Series(grupos).to_numpy()).sum().to_numpy()
    carne = escores.T @ escores
    n_grupos = escores.shape[0]
    correcao = n_grupos / (n_grupos - 1)
    cov = correcao * XtX_inv @ carne @ XtX_inv
    return beta, np.sqrt(np.diag(cov)), residuos


def p_valor_normal(z):
    return math.erfc(abs(z) / math.sqrt(2))


def linha_resultado(especificacao, coef, ep):
    return {"especificacao": especificacao, "coeficiente": coef,
            "erro_padrao_agrupado": ep,
            "ic95_inferior": coef - 1.96 * ep,
            "ic95_superior": coef + 1.96 * ep,
            "p_valor_aprox": p_valor_normal(coef / ep) if ep > 0 else np.nan}


resultados = []

# 4.1 Comparação ingênua só no pós (para evidenciar o viés de seleção)
pos_trat = painel[(painel["pos"] == 1) & (painel["tratada"] == 1)]["proficiencia_z"]
pos_ctrl = painel[(painel["pos"] == 1) & (painel["tratada"] == 0)]["proficiencia_z"]
dif_ingenua = pos_trat.mean() - pos_ctrl.mean()
resultados.append(linha_resultado(
    "Ingênua: diferença de médias só no pós (enviesada)", dif_ingenua,
    math.sqrt(pos_trat.var(ddof=1) / pos_trat.size
              + pos_ctrl.var(ddof=1) / pos_ctrl.size)))

# 4.2 DiD principal (efeitos fixos de escola e ano)
painel["tratada_x_pos"] = painel["tratada"] * painel["pos"]
resid = residualizar_efeitos_fixos(painel, ["proficiencia_z", "tratada_x_pos"])
beta, ep, _ = ols_agrupado(resid["tratada_x_pos"].reshape(-1, 1),
                           resid["proficiencia_z"],
                           painel["id_escola"].to_numpy())
resultados.append(linha_resultado("DiD efeitos fixos (principal)",
                                  beta[0], ep[0]))

# 4.3 DiD no desfecho secundário (aprovação)
resid_fluxo = residualizar_efeitos_fixos(painel, ["taxa_aprovacao"])
beta_f, ep_f, _ = ols_agrupado(resid["tratada_x_pos"].reshape(-1, 1),
                               resid_fluxo["taxa_aprovacao"],
                               painel["id_escola"].to_numpy())
resultados.append(linha_resultado("DiD efeitos fixos — taxa de aprovação",
                                  beta_f[0], ep_f[0]))

# 4.4 DiD pareado (mudança pós-pré dentro dos pares; EP pelos pares)
mudanca = (painel.assign(periodo=np.where(painel["pos"] == 1, "pos", "pre"))
           .groupby(["id_escola", "periodo"])["proficiencia_z"].mean()
           .unstack())
mudanca["delta"] = mudanca["pos"] - mudanca["pre"]
basal = basal.set_index("id_escola").join(mudanca[["delta"]]).reset_index()
# basal está indexado por posição; recuperar id_escola dos pares
id_por_posicao = basal["id_escola"].to_numpy()
delta_por_id = dict(zip(basal["id_escola"], basal["delta"]))
diferencas_pares = np.array([
    delta_por_id[id_por_posicao[t]]
    - np.mean([delta_por_id[id_por_posicao[c]] for c in controles])
    for t, controles in pares])
att_pareado = diferencas_pares.mean()
ep_pareado = diferencas_pares.std(ddof=1) / math.sqrt(len(diferencas_pares))
resultados.append(linha_resultado(
    "DiD pareado por escore de propensão (suporte comum)",
    att_pareado, ep_pareado))

# 4.5 Placebo temporal: adoção fictícia em 2018, só com anos pré (2016-2019)
placebo = painel[painel["ano"] < ANO_ADOCAO].copy()
placebo["tratada_x_pos_falso"] = placebo["tratada"] * (placebo["ano"] >= 2018)
resid_pl = residualizar_efeitos_fixos(
    placebo, ["proficiencia_z", "tratada_x_pos_falso"])
beta_pl, ep_pl, _ = ols_agrupado(
    resid_pl["tratada_x_pos_falso"].reshape(-1, 1),
    resid_pl["proficiencia_z"], placebo["id_escola"].to_numpy())
resultados.append(linha_resultado(
    "Placebo temporal (adoção fictícia em 2018)", beta_pl[0], ep_pl[0]))

tabela_resultados = pd.DataFrame(resultados)
tabela_resultados.to_csv(PASTA_SAIDAS / "03_resultados_did.csv", index=False)
print("=== Resultados DiD (proficiência em DP, salvo aprovação) ===")
print(tabela_resultados.round(4).to_string(index=False), "\n")

# ---------------------------------------------------------------------------
# 5. Estudo de evento (pré-tendências e dinâmica; referência k = -1)
# ---------------------------------------------------------------------------
painel["tempo_relativo"] = np.where(painel["tratada"] == 1,
                                    painel["ano"] - ANO_ADOCAO, np.nan)
tempos = [k for k in range(-4, 4) if k != -1]
for k in tempos:
    painel[f"evento_{k:+d}"] = ((painel["tratada"] == 1)
                                & (painel["tempo_relativo"] == k)).astype(float)
colunas_evento = [f"evento_{k:+d}" for k in tempos]
resid_ev = residualizar_efeitos_fixos(painel,
                                      ["proficiencia_z"] + colunas_evento)
X_ev = np.column_stack([resid_ev[c] for c in colunas_evento])
beta_ev, ep_ev, _ = ols_agrupado(X_ev, resid_ev["proficiencia_z"],
                                 painel["id_escola"].to_numpy())
estudo_evento = pd.DataFrame({
    "tempo_relativo": tempos,
    "coeficiente": beta_ev,
    "erro_padrao_agrupado": ep_ev,
})
estudo_evento["ic95_inferior"] = (estudo_evento["coeficiente"]
                                  - 1.96 * estudo_evento["erro_padrao_agrupado"])
estudo_evento["ic95_superior"] = (estudo_evento["coeficiente"]
                                  + 1.96 * estudo_evento["erro_padrao_agrupado"])
estudo_evento.to_csv(PASTA_SAIDAS / "04_estudo_de_evento.csv", index=False)
print("=== Estudo de evento (referência: ano anterior à adoção) ===")
print(estudo_evento.round(4).to_string(index=False), "\n")

# Sensibilidade a tendências não paralelas: que tendência diferencial
# (DP/ano) no pós anularia o ATT estimado? (ponto de ruptura simples)
att_principal = resultados[1]["coeficiente"]
anos_pos_medio = np.mean([1, 2, 3, 4])  # distância média do pós ao pré
ruptura = att_principal / anos_pos_medio
sensibilidade = pd.DataFrame([{
    "att_did": att_principal,
    "tendencia_diferencial_que_anula_dp_por_ano": ruptura,
    "leitura": ("Seria necessária uma tendência diferencial favorável às "
                "tratadas dessa magnitude, sustentada no pós, para explicar "
                "todo o efeito estimado sem efeito real da política."),
}])
sensibilidade.to_csv(PASTA_SAIDAS / "05_sensibilidade_tendencias.csv",
                     index=False)
print(f"Sensibilidade: tendência diferencial de {ruptura:.3f} DP/ano "
      f"anularia o ATT estimado.\n")

# ---------------------------------------------------------------------------
# 6. Figuras (matplotlib opcional; o roteiro não quebra sem ele)
# ---------------------------------------------------------------------------
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    # Trajetórias médias por grupo
    fig, eixo = plt.subplots(figsize=(8, 4.5))
    for trat, rotulo in [(1, "Tratadas"), (0, "Controle")]:
        serie = eda[eda["tratada"] == trat]
        eixo.plot(serie["ano"], serie["proficiencia_media"],
                  marker="o", label=rotulo)
    eixo.axvline(ANO_ADOCAO - 0.5, color="gray", linestyle="--",
                 label="Início da política")
    eixo.set_xlabel("Ano")
    eixo.set_ylabel("Proficiência média (DP)")
    eixo.set_title("P05 — Trajetórias médias por grupo (dados simulados)")
    eixo.legend()
    fig.tight_layout()
    fig.savefig(PASTA_SAIDAS / "fig1_trajetorias_por_grupo.png", dpi=150)
    plt.close(fig)

    # Estudo de evento com IC 95%
    fig, eixo = plt.subplots(figsize=(8, 4.5))
    eixo.errorbar(estudo_evento["tempo_relativo"],
                  estudo_evento["coeficiente"],
                  yerr=1.96 * estudo_evento["erro_padrao_agrupado"],
                  fmt="o-", capsize=3)
    eixo.axhline(0, color="gray", linewidth=0.8)
    eixo.axvline(-0.5, color="gray", linestyle="--")
    eixo.set_xlabel("Anos em relação à adoção (referência: -1)")
    eixo.set_ylabel("Coeficiente (DP)")
    eixo.set_title("P05 — Estudo de evento com IC 95% (dados simulados)")
    fig.tight_layout()
    fig.savefig(PASTA_SAIDAS / "fig2_estudo_de_evento.png", dpi=150)
    plt.close(fig)

    # Suporte comum do escore de propensão
    fig, eixo = plt.subplots(figsize=(8, 4.5))
    eixo.hist(basal.loc[basal["tratada"] == 0, "escore_propensao"],
              bins=30, alpha=0.6, label="Controle")
    eixo.hist(basal.loc[basal["tratada"] == 1, "escore_propensao"],
              bins=30, alpha=0.6, label="Tratadas")
    eixo.set_xlabel("Escore de propensão estimado")
    eixo.set_ylabel("Escolas")
    eixo.set_title("P05 — Suporte comum (dados simulados)")
    eixo.legend()
    fig.tight_layout()
    fig.savefig(PASTA_SAIDAS / "fig3_suporte_comum.png", dpi=150)
    plt.close(fig)
    print("Figuras exportadas para saidas/.")
except ImportError:
    print("matplotlib indisponível: figuras não geradas (tabelas ok).")

print(f"\nConcluído. Tabelas e figuras em: {PASTA_SAIDAS}")
