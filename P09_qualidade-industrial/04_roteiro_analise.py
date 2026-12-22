#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
P09 — Qualidade e conformidade de processos industriais
Roteiro de análise executável de ponta a ponta com dados SIMULADOS.

Estrutura reproduzida (equivalente à de um TCC real no tema):
  1) monitoramento longitudinal com subgrupos racionais (Fase I / Fase II);
  2) estudo cruzado de medição peça x condição x réplica (Gage R&R);
  3) capacidade do processo com intervalo por bootstrap de subgrupos;
  4) orçamento de incerteza por propagação analítica + conferência Monte Carlo;
  5) regra de decisão de conformidade com banda de guarda e risco específico.

Dependências: numpy, pandas, matplotlib (sem sklearn/statsmodels).
Semente fixa: todos os resultados são reproduzíveis.
Saídas: tabelas .csv e figuras .png em ./saidas/ (ao lado deste script).

ATENÇÃO: os dados são simulados com parâmetros conhecidos por construção.
Nenhum número gerado aqui é evidência sobre um processo real.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

SEMENTE = 20261222
rng = np.random.default_rng(SEMENTE)

PASTA_SAIDAS = Path(__file__).resolve().parent / "saidas"
PASTA_SAIDAS.mkdir(parents=True, exist_ok=True)

# Especificação da característica crítica simulada (unidade: mm)
LIE, LSE, ALVO = 48.8, 51.2, 50.0
TOLERANCIA = LSE - LIE


# ----------------------------------------------------------------------
# Utilidades estatísticas (implementações simples, sem scipy)
# ----------------------------------------------------------------------
def _betainc_continuada(a, b, x):
    """Fração continuada da função beta incompleta (uso interno)."""
    MAXIT, EPS, FPMIN = 200, 3e-12, 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < FPMIN:
        d = FPMIN
    d = 1.0 / d
    h = d
    for m in range(1, MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < EPS:
            break
    return h


def betainc_regularizada(a, b, x):
    """Beta incompleta regularizada I_x(a, b)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    from math import exp, lgamma, log

    bt = exp(
        lgamma(a + b) - lgamma(a) - lgamma(b) + a * log(x) + b * log(1.0 - x)
    )
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betainc_continuada(a, b, x) / a
    return 1.0 - bt * _betainc_continuada(b, a, 1.0 - x) / b


def p_valor_f(f_estat, gl1, gl2):
    """P(F > f) para a distribuição F com gl1, gl2 graus de liberdade."""
    if not np.isfinite(f_estat) or f_estat <= 0:
        return 1.0
    x = gl2 / (gl2 + gl1 * f_estat)
    return float(betainc_regularizada(gl2 / 2.0, gl1 / 2.0, x))


def teste_normalidade_assimetria_curtose(x):
    """Teste de normalidade baseado em assimetria e curtose (2 gl).

    Sob normalidade, a estatística é aproximadamente qui-quadrado com
    2 graus de liberdade, cuja sobrevivência é exp(-JB/2).
    """
    x = np.asarray(x, dtype=float)
    n = len(x)
    m = x.mean()
    s2 = ((x - m) ** 2).mean()
    assimetria = ((x - m) ** 3).mean() / s2**1.5
    curtose_excesso = ((x - m) ** 4).mean() / s2**2 - 3.0
    jb = n / 6.0 * (assimetria**2 + curtose_excesso**2 / 4.0)
    return {
        "n": n,
        "assimetria": assimetria,
        "curtose_excesso": curtose_excesso,
        "estatistica": jb,
        "p_valor_aprox": float(np.exp(-jb / 2.0)),
    }


def teste_homogeneidade_variancias(grupos):
    """Homogeneidade de variâncias via desvios absolutos da mediana do grupo.

    Aplica análise de variância de um fator sobre |x - mediana do grupo|.
    """
    desvios = [np.abs(np.asarray(g, float) - np.median(g)) for g in grupos]
    todos = np.concatenate(desvios)
    media_geral = todos.mean()
    sq_entre = sum(len(d) * (d.mean() - media_geral) ** 2 for d in desvios)
    sq_dentro = sum(((d - d.mean()) ** 2).sum() for d in desvios)
    gl1 = len(grupos) - 1
    gl2 = len(todos) - len(grupos)
    f_estat = (sq_entre / gl1) / (sq_dentro / gl2) if sq_dentro > 0 else np.nan
    return {"F": f_estat, "gl1": gl1, "gl2": gl2, "p_valor": p_valor_f(f_estat, gl1, gl2)}


def autocorrelacao_lag1(x):
    x = np.asarray(x, dtype=float)
    x = x - x.mean()
    denominador = (x**2).sum()
    return float((x[:-1] * x[1:]).sum() / denominador) if denominador > 0 else np.nan


# ----------------------------------------------------------------------
# 1) Geração dos dados simulados — monitoramento de processo
# ----------------------------------------------------------------------
# Verdade da simulação (para conferência do método, não para "acertar" a análise):
# - 40 subgrupos racionais de n=5; Fase I = subgrupos 1-20, Fase II = 21-40.
# - Média base 50,00; máquina B deslocada em +0,12; sigma dentro = 0,30.
# - A partir do subgrupo 29: deslocamento de nível de +0,45 (causa especial).
# - A partir do subgrupo 35: sigma dentro sobe para 0,42 (perda de dispersão).
N_SUBGRUPOS, N_POR_SUBGRUPO = 40, 5
linhas = []
ordem = 0
for sub in range(1, N_SUBGRUPOS + 1):
    maquina = "A" if sub % 2 == 1 else "B"
    turno = ["T1", "T2", "T3"][(sub - 1) % 3]
    lote = f"L{(sub - 1) // 10 + 1:02d}"
    media = ALVO + (0.12 if maquina == "B" else 0.0) + (0.45 if sub >= 29 else 0.0)
    sigma = 0.42 if sub >= 35 else 0.30
    temp_processo = rng.normal(180.0, 4.0)  # covariável operacional (graus C)
    for pos in range(1, N_POR_SUBGRUPO + 1):
        ordem += 1
        valor = rng.normal(media, sigma)
        linhas.append(
            {
                "id_medicao": f"M{ordem:04d}",
                "id_item": f"I{ordem:04d}",
                "ordem_producao": ordem,
                "fase": "I_referencia" if sub <= 20 else "II_monitoramento",
                "id_subgrupo": sub,
                "posicao_subgrupo": pos,
                "caracteristica": "dimensao_critica_simulada",
                "unidade": "mm",
                "valor_medido": round(float(valor), 3),
                "lie": LIE,
                "lse": LSE,
                "alvo_nominal": ALVO,
                "maquina_linha": maquina,
                "turno": turno,
                "lote_materia_prima": lote,
                "temperatura_processo_c": round(float(temp_processo), 2),
                "tempo_desde_setup_min": int((sub - 1) % 10) * 30 + pos * 2,
                "instrumento": "INST_01",
                "resolucao_instrumento": 0.01,
                "intervencao_registrada": (
                    "mudanca_de_lote" if pos == 1 and (sub - 1) % 10 == 0 and sub > 1
                    else "nenhuma"
                ),
                "origem_dado": "simulado",
            }
        )

processo = pd.DataFrame(linhas)
processo.to_csv(PASTA_SAIDAS / "base_simulada_processo.csv", index=False)

# ----------------------------------------------------------------------
# 2) EDA — resumos por fase, máquina e lote (estratificar antes de agregar)
# ----------------------------------------------------------------------
def resumo_grupo(df, coluna):
    g = df.groupby(coluna)["valor_medido"]
    return pd.DataFrame(
        {
            "agrupamento": coluna,
            "grupo": g.size().index.astype(str),
            "n": g.size().values,
            "media": g.mean().values,
            "desvio_padrao": g.std(ddof=1).values,
            "minimo": g.min().values,
            "q1": g.quantile(0.25).values,
            "mediana": g.median().values,
            "q3": g.quantile(0.75).values,
            "maximo": g.max().values,
            "prop_fora_especificacao": df.groupby(coluna)
            .apply(
                lambda d: float(((d["valor_medido"] < LIE) | (d["valor_medido"] > LSE)).mean())
            )
            .values,
        }
    )


eda = pd.concat(
    [
        resumo_grupo(processo, "fase"),
        resumo_grupo(processo, "maquina_linha"),
        resumo_grupo(processo, "lote_materia_prima"),
        resumo_grupo(processo, "turno"),
    ],
    ignore_index=True,
)
eda.to_csv(PASTA_SAIDAS / "resumo_eda.csv", index=False)
print("== EDA (dados simulados) ==")
print(eda.round(4).to_string(index=False))

# ----------------------------------------------------------------------
# 3) Checagem de pressupostos
# ----------------------------------------------------------------------
fase1 = processo[processo["fase"] == "I_referencia"].copy()
# Resíduos dentro de subgrupo: removem nível do subgrupo e isolam a dispersão curta.
fase1["residuo_dentro"] = fase1["valor_medido"] - fase1.groupby("id_subgrupo")[
    "valor_medido"
].transform("mean")

norm_residuos = teste_normalidade_assimetria_curtose(fase1["residuo_dentro"])
norm_bruto = teste_normalidade_assimetria_curtose(fase1["valor_medido"])
homog_maquinas = teste_homogeneidade_variancias(
    [g["valor_medido"].values for _, g in fase1.groupby("maquina_linha")]
)
homog_fases = teste_homogeneidade_variancias(
    [g["valor_medido"].values for _, g in processo.groupby("fase")]
)
ac_itens_fase1 = autocorrelacao_lag1(
    fase1.sort_values("ordem_producao")["valor_medido"].values
)

pressupostos = pd.DataFrame(
    [
        {"checagem": "normalidade_residuos_dentro_subgrupo_fase1", **norm_residuos},
        {"checagem": "normalidade_valores_brutos_fase1", **norm_bruto},
        {
            "checagem": "homogeneidade_variancia_entre_maquinas_fase1",
            "estatistica": homog_maquinas["F"],
            "p_valor_aprox": homog_maquinas["p_valor"],
            "n": len(fase1),
            "assimetria": np.nan,
            "curtose_excesso": np.nan,
        },
        {
            "checagem": "homogeneidade_variancia_entre_fases",
            "estatistica": homog_fases["F"],
            "p_valor_aprox": homog_fases["p_valor"],
            "n": len(processo),
            "assimetria": np.nan,
            "curtose_excesso": np.nan,
        },
        {
            "checagem": "autocorrelacao_lag1_itens_fase1",
            "estatistica": ac_itens_fase1,
            "p_valor_aprox": np.nan,
            "n": len(fase1),
            "assimetria": np.nan,
            "curtose_excesso": np.nan,
        },
    ]
)
pressupostos.to_csv(PASTA_SAIDAS / "pressupostos.csv", index=False)
print("\n== Pressupostos ==")
print(pressupostos.round(4).to_string(index=False))
print(
    "Leitura: normalidade é avaliada nos resíduos dentro de subgrupo e por estrato;\n"
    "autocorrelação alta entre itens vizinhos exigiria espaçar a amostragem ou\n"
    "modelar a série antes de usar limites clássicos."
)

# ----------------------------------------------------------------------
# 4) Cartas de controle X-barra e R (limites estimados só na Fase I)
# ----------------------------------------------------------------------
# Constantes para n=5
A2, D3, D4, D2 = 0.577, 0.0, 2.114, 2.326

subgrupos = (
    processo.groupby(["id_subgrupo", "fase", "maquina_linha", "lote_materia_prima"])
    .agg(
        n=("valor_medido", "size"),
        media=("valor_medido", "mean"),
        amplitude=("valor_medido", lambda s: s.max() - s.min()),
        desvio=("valor_medido", lambda s: s.std(ddof=1)),
    )
    .reset_index()
)

ref = subgrupos[subgrupos["fase"] == "I_referencia"]
x_dupla_barra = ref["media"].mean()
r_barra = ref["amplitude"].mean()
sigma_dentro = r_barra / D2

limites = {
    "centro_xbar": x_dupla_barra,
    "lic_xbar": x_dupla_barra - A2 * r_barra,
    "lsc_xbar": x_dupla_barra + A2 * r_barra,
    "centro_r": r_barra,
    "lic_r": D3 * r_barra,
    "lsc_r": D4 * r_barra,
    "sigma_dentro_estimado": sigma_dentro,
}
for coluna, valor in limites.items():
    subgrupos[coluna] = valor

# Regras de sinal pré-declaradas (aplicadas à Fase II; Fase I é referência):
#  R1: ponto fora dos limites de controle;
#  R2: 8 pontos consecutivos do mesmo lado da linha central;
#  R3: 6 pontos consecutivos em tendência monotônica.
def aplicar_regras(df):
    medias = df["media"].values
    centro = df["centro_xbar"].iloc[0]
    lic, lsc = df["lic_xbar"].iloc[0], df["lsc_xbar"].iloc[0]
    sinais = []
    for i in range(len(df)):
        regras = []
        if medias[i] < lic or medias[i] > lsc:
            regras.append("R1_fora_dos_limites")
        if i >= 7:
            janela = medias[i - 7 : i + 1]
            if np.all(janela > centro) or np.all(janela < centro):
                regras.append("R2_oito_mesmo_lado")
        if i >= 5:
            janela = medias[i - 5 : i + 1]
            diferencas = np.diff(janela)
            if np.all(diferencas > 0) or np.all(diferencas < 0):
                regras.append("R3_seis_em_tendencia")
        sinais.append(";".join(regras))
    return sinais


subgrupos["sinal_xbar"] = aplicar_regras(subgrupos)
subgrupos["sinal_r"] = np.where(
    (subgrupos["amplitude"] < subgrupos["lic_r"])
    | (subgrupos["amplitude"] > subgrupos["lsc_r"]),
    "R1_fora_dos_limites",
    "",
)
subgrupos.to_csv(PASTA_SAIDAS / "carta_subgrupos.csv", index=False)

sinais_fase2 = subgrupos[
    (subgrupos["fase"] == "II_monitoramento")
    & ((subgrupos["sinal_xbar"] != "") | (subgrupos["sinal_r"] != ""))
]
print("\n== Cartas X-barra/R (limites da Fase I) ==")
print(
    f"Centro X-barra={x_dupla_barra:.4f}  LIC={limites['lic_xbar']:.4f}  "
    f"LSC={limites['lsc_xbar']:.4f}  R-barra={r_barra:.4f}  "
    f"sigma_dentro={sigma_dentro:.4f}"
)
print(f"Subgrupos da Fase II com sinal: {len(sinais_fase2)} de 20")
if len(sinais_fase2):
    print(
        sinais_fase2[["id_subgrupo", "maquina_linha", "media", "amplitude", "sinal_xbar", "sinal_r"]]
        .round(4)
        .to_string(index=False)
    )
print(
    "Nota: limites de especificação NÃO são desenhados na carta de médias;\n"
    "especificação é referência de conformidade, não de estabilidade."
)

fig, eixos = plt.subplots(2, 1, figsize=(10, 6), sharex=True)
for ax, coluna, centro_c, lic_c, lsc_c, titulo in [
    (eixos[0], "media", "centro_xbar", "lic_xbar", "lsc_xbar", "Carta X-barra (simulado)"),
    (eixos[1], "amplitude", "centro_r", "lic_r", "lsc_r", "Carta R (simulado)"),
]:
    ax.plot(subgrupos["id_subgrupo"], subgrupos[coluna], marker="o", ms=4, lw=1)
    for col_lim, estilo, rotulo in [
        (centro_c, "-", "centro (Fase I)"),
        (lic_c, "--", "LIC"),
        (lsc_c, "--", "LSC"),
    ]:
        ax.axhline(subgrupos[col_lim].iloc[0], ls=estilo, lw=1, label=rotulo)
    ax.axvline(20.5, color="gray", lw=1)
    ax.text(10, ax.get_ylim()[1], "Fase I", ha="center", va="top", fontsize=9)
    ax.text(30, ax.get_ylim()[1], "Fase II", ha="center", va="top", fontsize=9)
    ax.set_ylabel(coluna)
    ax.set_title(titulo, fontsize=11)
    ax.legend(fontsize=8, ncol=3)
    ax.grid(alpha=0.3)
eixos[1].set_xlabel("Subgrupo racional (ordem de produção)")
fig.tight_layout()
fig.savefig(PASTA_SAIDAS / "fig_carta_xbar_r.png", dpi=150)
plt.close(fig)

# Histograma por fase com especificação (aqui a especificação pertence)
fig, ax = plt.subplots(figsize=(9, 4.5))
for fase, cor in [("I_referencia", "tab:blue"), ("II_monitoramento", "tab:orange")]:
    dados = processo.loc[processo["fase"] == fase, "valor_medido"]
    ax.hist(dados, bins=18, alpha=0.55, label=fase, color=cor)
for limite_x, rotulo in [(LIE, "LIE"), (LSE, "LSE"), (ALVO, "alvo")]:
    ax.axvline(limite_x, ls="--", lw=1.2, label=rotulo)
ax.set_xlabel("Valor medido (mm) — dados simulados")
ax.set_ylabel("Frequência")
ax.set_title("Distribuição por fase e limites de especificação")
ax.legend(fontsize=8)
ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(PASTA_SAIDAS / "fig_histograma_fases.png", dpi=150)
plt.close(fig)

# ----------------------------------------------------------------------
# 5) Capacidade/desempenho com bootstrap por subgrupos
# ----------------------------------------------------------------------
# Cp/Cpk usam sigma dentro (curto prazo) e só têm leitura plena sob estabilidade.
# Pp/Ppk usam sigma total da janela (longo prazo, descritivo).
def indices_capacidade(media, sigma):
    cp = TOLERANCIA / (6 * sigma)
    cpk = min((LSE - media) / (3 * sigma), (media - LIE) / (3 * sigma))
    return cp, cpk


def prop_fora_normal(media, sigma):
    from math import erf, sqrt

    def phi(z):
        return 0.5 * (1 + erf(z / sqrt(2)))

    return phi((LIE - media) / sigma) + (1 - phi((LSE - media) / sigma))


linhas_capacidade = []
for rotulo, df_itens, df_sub in [
    ("Fase I (referencia)", fase1, ref),
    ("Fase II (monitoramento)", processo[processo["fase"] == "II_monitoramento"],
     subgrupos[subgrupos["fase"] == "II_monitoramento"]),
    ("Janela completa (descritivo)", processo, subgrupos),
]:
    media = df_itens["valor_medido"].mean()
    sigma_d = df_sub["amplitude"].mean() / D2
    sigma_t = df_itens["valor_medido"].std(ddof=1)
    cp, cpk = indices_capacidade(media, sigma_d)
    pp, ppk = indices_capacidade(media, sigma_t)

    # Bootstrap reamostrando subgrupos inteiros (respeita o agrupamento):
    # média dos itens e sigma dentro via R-barra/d2 dos subgrupos sorteados.
    ids_sub = df_sub["id_subgrupo"].values
    medias_sub = df_sub.set_index("id_subgrupo")["media"]
    amplitudes_sub = df_sub.set_index("id_subgrupo")["amplitude"]
    cpk_boot = []
    rng_boot = np.random.default_rng(SEMENTE + 1)
    for _ in range(2000):
        sorteio = rng_boot.choice(ids_sub, size=len(ids_sub), replace=True)
        media_b = medias_sub.loc[sorteio].mean()
        sigma_b = amplitudes_sub.loc[sorteio].mean() / D2
        cpk_boot.append(indices_capacidade(media_b, sigma_b)[1])
    ic_inf, ic_sup = np.percentile(cpk_boot, [2.5, 97.5])

    linhas_capacidade.append(
        {
            "janela": rotulo,
            "n_itens": len(df_itens),
            "n_subgrupos": len(df_sub),
            "media": media,
            "sigma_dentro": sigma_d,
            "sigma_total": sigma_t,
            "Cp": cp,
            "Cpk": cpk,
            "Cpk_ic95_inferior_bootstrap_subgrupos": ic_inf,
            "Cpk_ic95_superior_bootstrap_subgrupos": ic_sup,
            "Pp": pp,
            "Ppk": ppk,
            "prop_fora_estimada_modelo_normal_sigma_total": prop_fora_normal(media, sigma_t),
            "prop_fora_observada": float(
                ((df_itens["valor_medido"] < LIE) | (df_itens["valor_medido"] > LSE)).mean()
            ),
        }
    )

capacidade = pd.DataFrame(linhas_capacidade)
capacidade.to_csv(PASTA_SAIDAS / "capacidade.csv", index=False)
print("\n== Capacidade/desempenho ==")
print(capacidade.round(4).to_string(index=False))
print(
    "Leitura: com sinais de causa especial na Fase II, Cp/Cpk da janela completa\n"
    "não sustentam conclusão de capacidade; reportar por fase e tratar a causa."
)

# ----------------------------------------------------------------------
# 6) Modelo explicativo complementar (OLS manual, com ressalva de agrupamento)
# ----------------------------------------------------------------------
# valor ~ maquina B + temperatura do processo (centrada) + tempo desde setup
# Erros-padrão clássicos são otimistas sob agrupamento/autocorrelação:
# o modelo é exploratório; confirmação de fator exige experimento planejado.
X = np.column_stack(
    [
        np.ones(len(processo)),
        (processo["maquina_linha"] == "B").astype(float),
        processo["temperatura_processo_c"] - processo["temperatura_processo_c"].mean(),
        processo["tempo_desde_setup_min"] / 60.0,
    ]
)
y = processo["valor_medido"].values
coef, *_ = np.linalg.lstsq(X, y, rcond=None)
residuos = y - X @ coef
gl_resid = len(y) - X.shape[1]
s2_resid = (residuos**2).sum() / gl_resid
cov_coef = s2_resid * np.linalg.inv(X.T @ X)
se_coef = np.sqrt(np.diag(cov_coef))
regressao = pd.DataFrame(
    {
        "termo": ["intercepto", "maquina_B_vs_A", "temperatura_processo_por_grau_c",
                  "tempo_desde_setup_por_hora"],
        "coeficiente": coef,
        "erro_padrao_classico": se_coef,
        "t": coef / se_coef,
        "r2_modelo": 1 - (residuos**2).sum() / ((y - y.mean()) ** 2).sum(),
    }
)
regressao.to_csv(PASTA_SAIDAS / "regressao_explicativa.csv", index=False)
print("\n== Regressão explicativa (exploratória; SE clássico é otimista sob agrupamento) ==")
print(regressao.round(4).to_string(index=False))

# ----------------------------------------------------------------------
# 7) Estudo de medição cruzado (Gage R&R) — dados simulados
# ----------------------------------------------------------------------
# Verdade da simulação: peças cobrindo a faixa (desvio entre peças ~0,57);
# sigma_condicao=0,05;
# sigma_interacao=0,04; sigma_repetibilidade=0,08.
N_PECAS, N_CONDICOES, N_REPLICAS = 10, 3, 3
# Peças selecionadas deliberadamente para cobrir a faixa do processo
# (não é amostra aleatória do centro da distribuição): valores igualmente
# espaçados entre -0,85 e +0,85 mm em torno do alvo, em ordem sorteada.
valores_pecas = ALVO + rng.permutation(np.linspace(-0.85, 0.85, N_PECAS))
efeitos_condicao = rng.normal(0, 0.05, N_CONDICOES)
interacoes = rng.normal(0, 0.04, (N_PECAS, N_CONDICOES))

linhas_grr = []
ordem_apresentacao = rng.permutation(N_PECAS * N_CONDICOES * N_REPLICAS) + 1
contador = 0
for i in range(N_PECAS):
    faixa = "baixa" if valores_pecas[i] < ALVO - 0.4 else (
        "alta" if valores_pecas[i] > ALVO + 0.4 else "central"
    )
    for j in range(N_CONDICOES):
        for r in range(1, N_REPLICAS + 1):
            valor = (
                valores_pecas[i]
                + efeitos_condicao[j]
                + interacoes[i, j]
                + rng.normal(0, 0.08)
            )
            linhas_grr.append(
                {
                    "id_medicao_grr": f"G{contador + 1:03d}",
                    "peca_codigo": f"P{i + 1:02d}",
                    "faixa_peca": faixa,
                    "condicao_medicao": f"C{j + 1}",
                    "replica": r,
                    "ordem_apresentacao": int(ordem_apresentacao[contador]),
                    "valor_medido": round(float(valor), 3),
                    "instrumento": "INST_01",
                    "resolucao_instrumento": 0.01,
                    "origem_dado": "simulado",
                }
            )
            contador += 1

grr = pd.DataFrame(linhas_grr)
grr.to_csv(PASTA_SAIDAS / "estudo_grr.csv", index=False)

# Análise de variância de efeitos aleatórios cruzados (método dos momentos)
p_, o_, r_ = N_PECAS, N_CONDICOES, N_REPLICAS
media_geral = grr["valor_medido"].mean()
medias_peca = grr.groupby("peca_codigo")["valor_medido"].mean()
medias_cond = grr.groupby("condicao_medicao")["valor_medido"].mean()
medias_celula = grr.groupby(["peca_codigo", "condicao_medicao"])["valor_medido"].mean()

sq_peca = o_ * r_ * ((medias_peca - media_geral) ** 2).sum()
sq_cond = p_ * r_ * ((medias_cond - media_geral) ** 2).sum()
sq_interacao = 0.0
sq_erro = 0.0
for (peca, cond), grupo in grr.groupby(["peca_codigo", "condicao_medicao"]):
    sq_interacao += r_ * (
        medias_celula.loc[(peca, cond)] - medias_peca.loc[peca] - medias_cond.loc[cond]
        + media_geral
    ) ** 2
    sq_erro += ((grupo["valor_medido"] - medias_celula.loc[(peca, cond)]) ** 2).sum()
sq_total = ((grr["valor_medido"] - media_geral) ** 2).sum()

gl_peca, gl_cond = p_ - 1, o_ - 1
gl_inter, gl_erro = (p_ - 1) * (o_ - 1), p_ * o_ * (r_ - 1)
qm_peca, qm_cond = sq_peca / gl_peca, sq_cond / gl_cond
qm_inter, qm_erro = sq_interacao / gl_inter, sq_erro / gl_erro

anova_grr = pd.DataFrame(
    [
        {"fonte": "peca", "gl": gl_peca, "sq": sq_peca, "qm": qm_peca,
         "F": qm_peca / qm_inter, "p_valor": p_valor_f(qm_peca / qm_inter, gl_peca, gl_inter)},
        {"fonte": "condicao_medicao", "gl": gl_cond, "sq": sq_cond, "qm": qm_cond,
         "F": qm_cond / qm_inter, "p_valor": p_valor_f(qm_cond / qm_inter, gl_cond, gl_inter)},
        {"fonte": "interacao_peca_x_condicao", "gl": gl_inter, "sq": sq_interacao,
         "qm": qm_inter, "F": qm_inter / qm_erro,
         "p_valor": p_valor_f(qm_inter / qm_erro, gl_inter, gl_erro)},
        {"fonte": "erro_repetibilidade", "gl": gl_erro, "sq": sq_erro, "qm": qm_erro,
         "F": np.nan, "p_valor": np.nan},
        {"fonte": "total", "gl": p_ * o_ * r_ - 1, "sq": sq_total, "qm": np.nan,
         "F": np.nan, "p_valor": np.nan},
    ]
)
anova_grr.to_csv(PASTA_SAIDAS / "anova_grr.csv", index=False)

# Componentes de variância (truncados em zero, com registro da estimativa bruta)
var_erro = qm_erro
var_inter_bruta = (qm_inter - qm_erro) / r_
var_cond_bruta = (qm_cond - qm_inter) / (p_ * r_)
var_peca_bruta = (qm_peca - qm_inter) / (o_ * r_)
var_inter = max(var_inter_bruta, 0.0)
var_cond = max(var_cond_bruta, 0.0)
var_peca = max(var_peca_bruta, 0.0)

var_repetibilidade = var_erro
var_reprodutibilidade = var_cond + var_inter  # convenção declarada: inclui interação
var_grr = var_repetibilidade + var_reprodutibilidade
var_total = var_grr + var_peca

componentes = pd.DataFrame(
    [
        {"componente": "repetibilidade", "variancia": var_repetibilidade,
         "desvio_padrao": np.sqrt(var_repetibilidade),
         "pct_variancia_total": 100 * var_repetibilidade / var_total},
        {"componente": "reprodutibilidade_condicao", "variancia": var_cond,
         "desvio_padrao": np.sqrt(var_cond),
         "pct_variancia_total": 100 * var_cond / var_total},
        {"componente": "interacao_peca_x_condicao", "variancia": var_inter,
         "desvio_padrao": np.sqrt(var_inter),
         "pct_variancia_total": 100 * var_inter / var_total},
        {"componente": "GRR_total", "variancia": var_grr,
         "desvio_padrao": np.sqrt(var_grr),
         "pct_variancia_total": 100 * var_grr / var_total},
        {"componente": "peca_processo", "variancia": var_peca,
         "desvio_padrao": np.sqrt(var_peca),
         "pct_variancia_total": 100 * var_peca / var_total},
        {"componente": "total", "variancia": var_total,
         "desvio_padrao": np.sqrt(var_total), "pct_variancia_total": 100.0},
    ]
)
pct_grr_estudo = 100 * np.sqrt(var_grr) / np.sqrt(var_total)
pct_grr_tolerancia = 100 * 6 * np.sqrt(var_grr) / TOLERANCIA
ndc = int(1.41 * np.sqrt(var_peca / var_grr)) if var_grr > 0 else np.nan
componentes["pct_grr_estudo"] = pct_grr_estudo
componentes["pct_grr_tolerancia_convencao_6sigma"] = pct_grr_tolerancia
componentes["ndc_categorias_distintas"] = ndc
componentes.to_csv(PASTA_SAIDAS / "componentes_variancia.csv", index=False)

print("\n== Gage R&R: análise de variância (efeitos aleatórios cruzados) ==")
print(anova_grr.round(5).to_string(index=False))
print("\n== Componentes de variância ==")
print(componentes.round(5).to_string(index=False))
print(
    f"%GRR estudo={pct_grr_estudo:.2f}% | %tolerância (6 sigma)="
    f"{pct_grr_tolerancia:.2f}% | ndc={ndc}"
)

fig, ax = plt.subplots(figsize=(8, 4.5))
rotulos = ["repetibilidade", "reprodutibilidade\n(condição)", "interação", "peça/processo"]
valores_sd = [
    np.sqrt(var_repetibilidade), np.sqrt(var_cond), np.sqrt(var_inter), np.sqrt(var_peca)
]
ax.bar(rotulos, valores_sd, color=["tab:red", "tab:orange", "tab:purple", "tab:green"])
ax.set_ylabel("Desvio-padrão do componente (mm)")
ax.set_title("Componentes de variação do estudo de medição (simulado)")
ax.grid(axis="y", alpha=0.3)
fig.tight_layout()
fig.savefig(PASTA_SAIDAS / "fig_componentes_grr.png", dpi=150)
plt.close(fig)

# ----------------------------------------------------------------------
# 8) Orçamento de incerteza: propagação analítica + Monte Carlo
# ----------------------------------------------------------------------
# Modelo de medição: Y = leitura + correção de calibração + efeito de
# temperatura + efeitos de resolução, fixação e deriva entre calibrações.
# Coeficientes de sensibilidade iguais a 1, exceto temperatura (por grau C).
fontes = pd.DataFrame(
    [
        {"fonte_incerteza": "repetibilidade", "tipo_avaliacao": "A",
         "distribuicao_assumida": "normal", "valor_entrada": np.sqrt(var_repetibilidade),
         "divisor": 1.0, "coeficiente_sensibilidade": 1.0},
        {"fonte_incerteza": "calibracao_certificado_U_k2", "tipo_avaliacao": "B",
         "distribuicao_assumida": "normal", "valor_entrada": 0.06,
         "divisor": 2.0, "coeficiente_sensibilidade": 1.0},
        {"fonte_incerteza": "resolucao_instrumento_meia_largura", "tipo_avaliacao": "B",
         "distribuicao_assumida": "retangular", "valor_entrada": 0.005,
         "divisor": np.sqrt(3), "coeficiente_sensibilidade": 1.0},
        {"fonte_incerteza": "temperatura_medicao", "tipo_avaliacao": "B",
         "distribuicao_assumida": "normal", "valor_entrada": 1.5,
         "divisor": 1.0, "coeficiente_sensibilidade": 0.002},
        {"fonte_incerteza": "fixacao_posicionamento_meia_largura", "tipo_avaliacao": "B",
         "distribuicao_assumida": "retangular", "valor_entrada": 0.04,
         "divisor": np.sqrt(3), "coeficiente_sensibilidade": 1.0},
        {"fonte_incerteza": "deriva_entre_calibracoes_meia_largura", "tipo_avaliacao": "B",
         "distribuicao_assumida": "triangular", "valor_entrada": 0.03,
         "divisor": np.sqrt(6), "coeficiente_sensibilidade": 1.0},
    ]
)
fontes["incerteza_padrao_entrada"] = fontes["valor_entrada"] / fontes["divisor"]
fontes["contribuicao_desvio"] = (
    fontes["coeficiente_sensibilidade"].abs() * fontes["incerteza_padrao_entrada"]
)
fontes["contribuicao_variancia"] = fontes["contribuicao_desvio"] ** 2
# Independência entre fontes assumida e declarada; fonte compartilhada
# (mesmo padrão/correção) exigiria termo de covariância.
var_combinada = fontes["contribuicao_variancia"].sum()
u_combinada = np.sqrt(var_combinada)
fontes["contribuicao_variancia_pct"] = 100 * fontes["contribuicao_variancia"] / var_combinada
fontes.to_csv(PASTA_SAIDAS / "orcamento_incerteza.csv", index=False)

U_expandida = 2.0 * u_combinada  # k=2, abrangência aproximada de 95% sob normalidade

# Conferência por Monte Carlo com as distribuições declaradas
rng_mc = np.random.default_rng(SEMENTE + 2)
N_MC = 100_000
amostras_mc = (
    rng_mc.normal(0, np.sqrt(var_repetibilidade), N_MC)
    + rng_mc.normal(0, 0.06 / 2, N_MC)
    + rng_mc.uniform(-0.005, 0.005, N_MC)
    + 0.002 * rng_mc.normal(0, 1.5, N_MC)
    + rng_mc.uniform(-0.04, 0.04, N_MC)
    + rng_mc.triangular(-0.03, 0.0, 0.03, N_MC)
)
u_mc = amostras_mc.std(ddof=1)
ic_mc = np.percentile(amostras_mc, [2.5, 97.5])

print("\n== Orçamento de incerteza ==")
print(fontes.round(5).to_string(index=False))
print(
    f"u_combinada analítica={u_combinada:.5f} mm | U (k=2)={U_expandida:.5f} mm | "
    f"Monte Carlo: u={u_mc:.5f} mm, intervalo 95%=[{ic_mc[0]:.5f}, {ic_mc[1]:.5f}]"
)

fig, ax = plt.subplots(figsize=(9, 4.5))
ordenado = fontes.sort_values("contribuicao_variancia_pct")
ax.barh(ordenado["fonte_incerteza"], ordenado["contribuicao_variancia_pct"])
ax.set_xlabel("Contribuição para a variância combinada (%)")
ax.set_title("Orçamento de incerteza — contribuição por fonte (simulado)")
ax.grid(axis="x", alpha=0.3)
fig.tight_layout()
fig.savefig(PASTA_SAIDAS / "fig_orcamento_incerteza.png", dpi=150)
plt.close(fig)

# ----------------------------------------------------------------------
# 9) Regra de decisão de conformidade e risco específico
# ----------------------------------------------------------------------
# Para valor medido próximo ao LSE, sob modelo normal para o erro e
# prior não informativa local: P(valor verdadeiro > LSE | medido) =
# 1 - Phi((LSE - medido)/u_combinada). É risco específico do item,
# não a taxa global de não conformidade do processo.
from math import erf, sqrt


def phi(z):
    return 0.5 * (1 + erf(z / sqrt(2)))


valores_grade = np.round(np.arange(LSE - 0.30, LSE + 0.101, 0.05), 2)
regra = pd.DataFrame(
    {
        "valor_medido_mm": valores_grade,
        "distancia_ao_lse_mm": LSE - valores_grade,
        "prob_valor_verdadeiro_acima_do_lse": [
            1 - phi((LSE - v) / u_combinada) for v in valores_grade
        ],
        "aceita_aceitacao_simples": valores_grade <= LSE,
        "aceita_banda_guarda_U": valores_grade <= LSE - U_expandida,
        "aceita_banda_guarda_meio_U": valores_grade <= LSE - 0.5 * U_expandida,
        "u_combinada_mm": u_combinada,
        "U_expandida_k2_mm": U_expandida,
        "limite_aceitacao_banda_U_mm": LSE - U_expandida,
    }
)
regra.to_csv(PASTA_SAIDAS / "regra_decisao_risco.csv", index=False)
print("\n== Regra de decisão perto do LSE ==")
print(regra.round(5).to_string(index=False))
print(
    "Leitura: aceitação simples compartilha o risco no limite; banda de guarda\n"
    "reduz aceitação indevida ao custo de reter itens provavelmente conformes,\n"
    "cujo destino (remedir/disposição) deve estar definido antes da inspeção."
)

print(f"\nConcluído. Tabelas e figuras em: {PASTA_SAIDAS}")
for arquivo in sorted(PASTA_SAIDAS.iterdir()):
    print(f" - {arquivo.name}")
