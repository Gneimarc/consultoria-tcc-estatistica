#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
P06 — Previsão de demanda energética com geração distribuída
Roteiro de análise: série horária multivariada, validação por origem móvel
(horizonte dia-seguinte, 24 h), referências ingênuas sazonais, regressão
ridge e intervalos de previsão conformais por faixa horária.
Dados SIMULADOS com semente fixa: nenhum número aqui é resultado operacional.

Dependências: numpy e pandas (matplotlib é opcional, só para figuras).
Execução:  python3 04_roteiro_analise.py
Saídas:    pasta saidas/ ao lado deste script (tabelas .csv e figuras .png).
"""

from pathlib import Path

import numpy as np
import pandas as pd

SEMENTE = 42
rng = np.random.default_rng(SEMENTE)
PASTA_SAIDAS = Path(__file__).resolve().parent / "saidas"
PASTA_SAIDAS.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# 1. Geração de dados simulados (horário, 2021-2023)
# ---------------------------------------------------------------------------
# Estrutura embutida: sazonalidades diária/semanal/anual, efeito térmico não
# linear, feriados, crescimento da capacidade de geração distribuída (GD)
# aprofundando a queda do meio-dia (curva do pato) e ruído autocorrelacionado.
# Meteorologia entra em duas versões: realizada (verdade) e prevista
# (realizada + erro de previsão). Só a prevista é admissível como entrada.
datas = pd.date_range("2021-01-01", "2023-12-31 23:00", freq="h")
n = len(datas)
hora = datas.hour.to_numpy()
dia_semana = datas.dayofweek.to_numpy()
dia_ano = datas.dayofyear.to_numpy()
dias_desde_inicio = (datas - datas[0]).days.to_numpy(dtype=float)
anos_desde_inicio = dias_desde_inicio / 365.25

FERIADOS_MD = {(1, 1), (4, 21), (5, 1), (9, 7), (10, 12), (11, 2),
               (11, 15), (12, 25), (12, 31)}
eh_feriado = np.array([(d.month, d.day) in FERIADOS_MD for d in datas])
# Ponte: segunda/sexta adjacente a feriado
datas_feriado = {d.normalize() for d in datas[eh_feriado]}
eh_ponte = np.array([
    (d.dayofweek in (0, 4)) and not f
    and ((d.normalize() - pd.Timedelta(days=1)) in datas_feriado
         or (d.normalize() + pd.Timedelta(days=1)) in datas_feriado)
    for d, f in zip(datas, eh_feriado)])

# Temperatura realizada: ciclo anual (verão no início do ano), ciclo diário
# e anomalia diária persistente (ondas de calor/frio).
n_dias = int(dias_desde_inicio.max()) + 1
anomalia_diaria = np.zeros(n_dias)
for d in range(1, n_dias):
    anomalia_diaria[d] = 0.85 * anomalia_diaria[d - 1] + rng.normal(0, 1.6)
temp_media_dia = 23 + 5 * np.cos(2 * np.pi * (dia_ano - 15) / 365.25)
temperatura_real = (temp_media_dia
                    + 4.5 * np.sin(2 * np.pi * (hora - 9) / 24)
                    + anomalia_diaria[dias_desde_inicio.astype(int)]
                    + rng.normal(0, 0.6, n))

# Irradiação realizada (0-1): arco solar diurno, sazonalidade e nebulosidade
arco_solar = np.clip(np.sin(np.pi * (hora - 6) / 12), 0, None) ** 1.3
fator_sazonal_solar = 0.85 + 0.25 * np.cos(2 * np.pi * (dia_ano - 15) / 365.25)
nebulosidade_dia = np.clip(rng.beta(5, 2, n_dias), 0.15, 1.0)
irradiacao_real = np.clip(
    arco_solar * fator_sazonal_solar
    * nebulosidade_dia[dias_desde_inicio.astype(int)]
    * rng.normal(1, 0.08, n), 0, 1.05)

# Versões previstas (o que a operação conheceria na emissão)
temperatura_prev = temperatura_real + rng.normal(0, 1.2, n)
irradiacao_prev = np.clip(irradiacao_real * np.exp(rng.normal(0, 0.18, n)),
                          0, 1.05)

# Capacidade de GD instalada: estoque crescente de 40 MW para ~320 MW
capacidade_gd = 40 + 280 / (1 + np.exp(-(anos_desde_inicio - 1.6) / 0.55))
geracao_gd = capacidade_gd * irradiacao_real * 0.85

# Demanda bruta: perfil horário, semana, feriado, temperatura e tendência
perfil_horario = np.array([680, 640, 620, 610, 620, 660, 740, 840, 920, 960,
                           980, 990, 970, 960, 970, 980, 990, 1040, 1120,
                           1150, 1100, 1000, 880, 770], dtype=float)
fator_semana = np.where(dia_semana >= 5, 0.88, 1.0)
fator_feriado = np.where(eh_feriado, 0.85, np.where(eh_ponte, 0.93, 1.0))
efeito_termico = (18 * np.clip(temperatura_real - 24, 0, None)
                  + 8 * np.clip(16 - temperatura_real, 0, None))
ruido = np.zeros(n)
for t in range(1, n):
    ruido[t] = 0.70 * ruido[t - 1] + rng.normal(0, 11)
demanda_bruta = ((perfil_horario[hora] * fator_semana * fator_feriado
                  + efeito_termico) * (1 + 0.02 * anos_desde_inicio)
                 + ruido)
carga_liquida = demanda_bruta - geracao_gd

serie = pd.DataFrame({
    "timestamp": datas,
    "carga_liquida_mw": carga_liquida,
    "demanda_bruta_mw": demanda_bruta,
    "geracao_gd_mw": geracao_gd,
    "capacidade_gd_mw": capacidade_gd,
    "temperatura_prev_c": temperatura_prev,
    "temperatura_real_c": temperatura_real,
    "irradiacao_prev": irradiacao_prev,
    "hora": hora,
    "dia_semana": dia_semana,
    "feriado": eh_feriado.astype(int),
    "ponte": eh_ponte.astype(int),
})
print(f"Série simulada: {len(serie)} horas "
      f"({serie['timestamp'].min()} a {serie['timestamp'].max()}).")
print(f"Carga líquida: média {carga_liquida.mean():.0f} MW, "
      f"mínimo {carga_liquida.min():.0f} MW, máximo {carga_liquida.max():.0f} MW.")
print(f"Capacidade GD: {capacidade_gd[0]:.0f} MW -> {capacidade_gd[-1]:.0f} MW.\n")

# ---------------------------------------------------------------------------
# 2. EDA: perfil horário por ano (aprofundamento da curva do pato)
# ---------------------------------------------------------------------------
serie["ano"] = serie["timestamp"].dt.year
perfil = (serie.groupby(["ano", "hora"])["carga_liquida_mw"].mean()
          .unstack("ano").round(1))
perfil.columns = [f"media_{int(c)}_mw" for c in perfil.columns]
perfil.to_csv(PASTA_SAIDAS / "01_eda_perfil_horario_por_ano.csv")
print("=== EDA: carga líquida média por hora e ano (MW) ===")
print(perfil.round(0).to_string(), "\n")

# ---------------------------------------------------------------------------
# 3. Características admissíveis na emissão (dia D, a partir das 00h)
# ---------------------------------------------------------------------------
# Defasagens >= 24 h (conhecidas para todas as horas do dia-alvo),
# calendário, meteorologia PREVISTA e estoque de GD. Nada de variável
# realizada contemporânea: isso seria vazamento.
df = serie.copy()
for lag in (24, 48, 168):
    df[f"lag{lag}"] = df["carga_liquida_mw"].shift(lag)
df["media_mesma_hora_7d"] = pd.concat(
    [df["carga_liquida_mw"].shift(24 * k) for k in range(1, 8)], axis=1
).mean(axis=1)
df["fim_de_semana"] = (df["dia_semana"] >= 5).astype(int)
df["graus_resfriamento_prev"] = np.clip(df["temperatura_prev_c"] - 24, 0, None)
df["graus_aquecimento_prev"] = np.clip(16 - df["temperatura_prev_c"], 0, None)
df["irradiacao_x_capacidade"] = df["irradiacao_prev"] * df["capacidade_gd_mw"]
for nome, periodo, valores in [
        ("hora", 24, df["hora"]), ("dia_semana", 7, df["dia_semana"]),
        ("dia_ano", 365.25, df["timestamp"].dt.dayofyear)]:
    df[f"sen_{nome}"] = np.sin(2 * np.pi * valores / periodo)
    df[f"cos_{nome}"] = np.cos(2 * np.pi * valores / periodo)
df["tendencia_anos"] = (df["timestamp"] - df["timestamp"].iloc[0]).dt.days / 365.25
# Indicadoras de hora e de dia da semana: o perfil diário/semanal não é
# senoidal; sem elas, a regularização encolhe a previsão para a média geral
# e gera viés sistemático (superestima a madrugada, subestima o pico).
for h in range(1, 24):
    df[f"hora_{h}"] = (df["hora"] == h).astype(int)
for d in range(1, 7):
    df[f"dia_semana_{d}"] = (df["dia_semana"] == d).astype(int)

BLOCO_GD = ["irradiacao_prev", "irradiacao_x_capacidade", "capacidade_gd_mw"]
CARACTERISTICAS = (["lag24", "lag48", "lag168", "media_mesma_hora_7d",
                    "fim_de_semana", "feriado", "ponte",
                    "temperatura_prev_c", "graus_resfriamento_prev",
                    "graus_aquecimento_prev",
                    "sen_hora", "cos_hora", "sen_dia_semana", "cos_dia_semana",
                    "sen_dia_ano", "cos_dia_ano", "tendencia_anos"]
                   + [f"hora_{h}" for h in range(1, 24)]
                   + [f"dia_semana_{d}" for d in range(1, 7)]
                   + BLOCO_GD)
df = df.dropna(subset=CARACTERISTICAS).reset_index(drop=True)


def faixa_horaria(h):
    if h <= 5:
        return "madrugada (0-5h)"
    if h <= 8:
        return "manha (6-8h)"
    if h <= 16:
        return "horas solares (9-16h)"
    if h <= 21:
        return "entardecer/pico (17-21h)"
    return "noite (22-23h)"


df["faixa_horaria"] = df["hora"].map(faixa_horaria)

# ---------------------------------------------------------------------------
# 4. Modelo ridge (forma fechada, só numpy) e protocolo de origem móvel
# ---------------------------------------------------------------------------
def ajustar_ridge(X_treino, y_treino, lam):
    """Ridge com padronização ajustada só no treino e intercepto livre."""
    media_x, dp_x = X_treino.mean(axis=0), X_treino.std(axis=0, ddof=1)
    dp_x = np.where(dp_x == 0, 1.0, dp_x)
    X_pad = (X_treino - media_x) / dp_x
    media_y = y_treino.mean()
    beta = np.linalg.solve(X_pad.T @ X_pad + lam * np.eye(X_pad.shape[1]),
                           X_pad.T @ (y_treino - media_y))
    return {"media_x": media_x, "dp_x": dp_x, "media_y": media_y, "beta": beta}


def prever_ridge(modelo, X):
    return modelo["media_y"] + ((X - modelo["media_x"]) / modelo["dp_x"]) @ modelo["beta"]


def gerar_previsoes(origens, lambdas, caracteristicas):
    """Origem móvel diária: a cada origem (00h do dia D) prevê as 24 h de D.
    Reajuste semanal, janela deslizante de 730 dias anteriores à origem.
    Retorna DataFrame longo com observado e uma coluna de previsão por lambda."""
    registros = []
    modelo_por_lambda = {}
    for i, origem in enumerate(origens):
        alvo = df[(df["timestamp"] >= origem)
                  & (df["timestamp"] < origem + pd.Timedelta(days=1))]
        if len(alvo) != 24:
            continue
        if i % 7 == 0 or not modelo_por_lambda:
            treino = df[(df["timestamp"] < origem)
                        & (df["timestamp"] >= origem - pd.Timedelta(days=730))]
            X_tr = treino[caracteristicas].to_numpy(dtype=float)
            y_tr = treino["carga_liquida_mw"].to_numpy(dtype=float)
            modelo_por_lambda = {lam: ajustar_ridge(X_tr, y_tr, lam)
                                 for lam in lambdas}
        X_alvo = alvo[caracteristicas].to_numpy(dtype=float)
        bloco = pd.DataFrame({
            "origem": origem,
            "timestamp": alvo["timestamp"].to_numpy(),
            "hora": alvo["hora"].to_numpy(),
            "faixa_horaria": alvo["faixa_horaria"].to_numpy(),
            "feriado": alvo["feriado"].to_numpy(),
            "observado_mw": alvo["carga_liquida_mw"].to_numpy(),
            "ingenua_lag24_mw": alvo["lag24"].to_numpy(),
            "ingenua_lag168_mw": alvo["lag168"].to_numpy(),
        })
        for lam, modelo in modelo_por_lambda.items():
            bloco[f"ridge_lambda_{lam}_mw"] = prever_ridge(modelo, X_alvo)
        registros.append(bloco)
    return pd.concat(registros, ignore_index=True)


# Partição temporal: validação (out-dez/2022) -> teste intocado (2023)
origens_validacao = pd.date_range("2022-10-01", "2022-12-31", freq="D")
origens_teste = pd.date_range("2023-01-01", "2023-12-31", freq="D")
LAMBDAS = [1, 10, 100]

print("Rodando origem móvel na validação (seleção de lambda)...")
prev_validacao = gerar_previsoes(origens_validacao, LAMBDAS, CARACTERISTICAS)
selecao = pd.DataFrame([{
    "lambda": lam,
    "mae_validacao_mw": np.mean(np.abs(
        prev_validacao["observado_mw"] - prev_validacao[f"ridge_lambda_{lam}_mw"])),
} for lam in LAMBDAS])
selecao.to_csv(PASTA_SAIDAS / "02_selecao_lambda_validacao.csv", index=False)
lambda_escolhido = int(selecao.loc[selecao["mae_validacao_mw"].idxmin(), "lambda"])
print(selecao.round(2).to_string(index=False))
print(f"Lambda escolhido na validação: {lambda_escolhido}\n")

print("Rodando origem móvel no teste (2023, modelo completo e ablação sem GD)...")
prev_teste = gerar_previsoes(origens_teste, [lambda_escolhido], CARACTERISTICAS)
prev_teste = prev_teste.rename(
    columns={f"ridge_lambda_{lambda_escolhido}_mw": "ridge_mw"})
caracteristicas_sem_gd = [c for c in CARACTERISTICAS if c not in BLOCO_GD]
prev_sem_gd = gerar_previsoes(origens_teste, [lambda_escolhido],
                              caracteristicas_sem_gd)
prev_teste["ridge_sem_bloco_gd_mw"] = prev_sem_gd[
    f"ridge_lambda_{lambda_escolhido}_mw"].to_numpy()

# ---------------------------------------------------------------------------
# 5. Métricas pontuais e operacionais no teste
# ---------------------------------------------------------------------------
def metricas(observado, previsto):
    erro = previsto - observado
    return {
        "mae_mw": np.mean(np.abs(erro)),
        "rmse_mw": np.sqrt(np.mean(erro ** 2)),
        "vies_mw": np.mean(erro),
        "smape_pct": 100 * np.mean(2 * np.abs(erro)
                                   / (np.abs(observado) + np.abs(previsto))),
    }


MODELOS = {"Ingenua lag 24h": "ingenua_lag24_mw",
           "Ingenua sazonal lag 168h": "ingenua_lag168_mw",
           "Ridge sem bloco GD (ablacao)": "ridge_sem_bloco_gd_mw",
           "Ridge multivariado (principal)": "ridge_mw"}
mae_ingenua_sazonal = metricas(prev_teste["observado_mw"],
                               prev_teste["ingenua_lag168_mw"])["mae_mw"]
tabela_modelos = pd.DataFrame([
    {"modelo": nome, **metricas(prev_teste["observado_mw"], prev_teste[col]),
     "mase_vs_ingenua_sazonal": metricas(prev_teste["observado_mw"],
                                         prev_teste[col])["mae_mw"]
     / mae_ingenua_sazonal}
    for nome, col in MODELOS.items()])
tabela_modelos.to_csv(PASTA_SAIDAS / "03_metricas_teste_por_modelo.csv",
                      index=False)
print("=== Métricas no teste (origem móvel, horizonte 1-24 h) ===")
print(tabela_modelos.round(3).to_string(index=False), "\n")

# Erro por faixa horária (modelo principal vs. referência sazonal)
linhas_faixa = []
for faixa, grupo in prev_teste.groupby("faixa_horaria", sort=False):
    m_ridge = metricas(grupo["observado_mw"], grupo["ridge_mw"])
    m_ing = metricas(grupo["observado_mw"], grupo["ingenua_lag168_mw"])
    linhas_faixa.append({"faixa_horaria": faixa, "horas": len(grupo),
                         "mae_ridge_mw": m_ridge["mae_mw"],
                         "vies_ridge_mw": m_ridge["vies_mw"],
                         "mae_ingenua_sazonal_mw": m_ing["mae_mw"]})
por_faixa = pd.DataFrame(linhas_faixa)
por_faixa.to_csv(PASTA_SAIDAS / "04_metricas_por_faixa_horaria.csv", index=False)
print("=== Erro por faixa horária ===")
print(por_faixa.round(2).to_string(index=False), "\n")

# Métricas operacionais derivadas da trajetória diária prevista
linhas_op = []
for origem, dia in prev_teste.groupby("origem"):
    obs, prev = dia["observado_mw"].to_numpy(), dia["ridge_mw"].to_numpy()
    linhas_op.append({
        "origem": origem,
        "erro_pico_mw": prev.max() - obs.max(),
        "erro_hora_pico_h": int(np.argmax(prev)) - int(np.argmax(obs)),
        "erro_energia_mwh": prev.sum() - obs.sum(),
        "erro_rampa_maxima_mw_h": np.diff(prev).max() - np.diff(obs).max(),
        "mae_dia_mw": np.mean(np.abs(prev - obs)),
        "feriado": int(dia["feriado"].max()),
    })
operacional_dia = pd.DataFrame(linhas_op)
resumo_operacional = pd.DataFrame([{
    "mae_pico_mw": operacional_dia["erro_pico_mw"].abs().mean(),
    "vies_pico_mw": operacional_dia["erro_pico_mw"].mean(),
    "erro_abs_medio_hora_pico_h": operacional_dia["erro_hora_pico_h"].abs().mean(),
    "mae_energia_diaria_mwh": operacional_dia["erro_energia_mwh"].abs().mean(),
    "mae_rampa_maxima_mw_h": operacional_dia["erro_rampa_maxima_mw_h"].abs().mean(),
}])
resumo_operacional.to_csv(PASTA_SAIDAS / "05_metricas_operacionais.csv",
                          index=False)
print("=== Métricas operacionais (derivadas da trajetória de 24 h) ===")
print(resumo_operacional.round(2).to_string(index=False), "\n")

maiores_erros = (operacional_dia.nlargest(10, "mae_dia_mw")
                 [["origem", "mae_dia_mw", "erro_pico_mw", "feriado"]])
maiores_erros.to_csv(PASTA_SAIDAS / "06_maiores_erros_dias.csv", index=False)
print("=== Dias de maior erro médio (diagnóstico obrigatório) ===")
print(maiores_erros.round(1).to_string(index=False), "\n")

# ---------------------------------------------------------------------------
# 6. Intervalos conformais por faixa horária (calibração móvel de 90 dias)
# ---------------------------------------------------------------------------
# Resíduos fora da amostra da validação + origens de teste já realizadas.
# Para cada origem de teste, calibra-se só com resíduos de origens
# anteriores (janela de 90 dias): nenhum resíduo futuro entra no intervalo.
prev_validacao["residuo"] = (prev_validacao["observado_mw"]
                             - prev_validacao[f"ridge_lambda_{lambda_escolhido}_mw"])
prev_teste["residuo"] = prev_teste["observado_mw"] - prev_teste["ridge_mw"]
historico_residuos = prev_validacao[["origem", "faixa_horaria", "residuo"]].copy()

for nivel, (q_inf, q_sup) in [(80, (0.10, 0.90)), (95, (0.025, 0.975))]:
    prev_teste[f"inf{nivel}_mw"] = np.nan
    prev_teste[f"sup{nivel}_mw"] = np.nan

for origem in origens_teste:
    calibracao = historico_residuos[
        (historico_residuos["origem"] < origem)
        & (historico_residuos["origem"] >= origem - pd.Timedelta(days=90))]
    mascara_dia = prev_teste["origem"] == origem
    for faixa, grupo_cal in calibracao.groupby("faixa_horaria"):
        mascara = mascara_dia & (prev_teste["faixa_horaria"] == faixa)
        residuos_faixa = grupo_cal["residuo"].to_numpy()
        for nivel, (q_inf, q_sup) in [(80, (0.10, 0.90)),
                                      (95, (0.025, 0.975))]:
            # Quantil empírico com correção de amostra finita (conformal)
            def quantil_conformal(valores, q):
                k = int(np.ceil((len(valores) + 1) * q))
                return np.sort(valores)[min(max(k - 1, 0), len(valores) - 1)]
            prev_teste.loc[mascara, f"inf{nivel}_mw"] = (
                prev_teste.loc[mascara, "ridge_mw"]
                + quantil_conformal(residuos_faixa, q_inf))
            prev_teste.loc[mascara, f"sup{nivel}_mw"] = (
                prev_teste.loc[mascara, "ridge_mw"]
                + quantil_conformal(residuos_faixa, q_sup))
    # Só depois de prever o dia os resíduos dele entram no histórico
    historico_residuos = pd.concat(
        [historico_residuos,
         prev_teste.loc[mascara_dia, ["origem", "faixa_horaria", "residuo"]]],
        ignore_index=True)

linhas_intervalo = []
for nivel in (80, 95):
    dentro = ((prev_teste["observado_mw"] >= prev_teste[f"inf{nivel}_mw"])
              & (prev_teste["observado_mw"] <= prev_teste[f"sup{nivel}_mw"]))
    largura = prev_teste[f"sup{nivel}_mw"] - prev_teste[f"inf{nivel}_mw"]
    linhas_intervalo.append({"nivel_nominal_pct": nivel, "faixa_horaria": "todas",
                             "cobertura_empirica_pct": 100 * dentro.mean(),
                             "largura_media_mw": largura.mean()})
    for faixa, grupo in prev_teste.groupby("faixa_horaria", sort=False):
        dentro_f = ((grupo["observado_mw"] >= grupo[f"inf{nivel}_mw"])
                    & (grupo["observado_mw"] <= grupo[f"sup{nivel}_mw"]))
        linhas_intervalo.append({
            "nivel_nominal_pct": nivel, "faixa_horaria": faixa,
            "cobertura_empirica_pct": 100 * dentro_f.mean(),
            "largura_media_mw": (grupo[f"sup{nivel}_mw"]
                                 - grupo[f"inf{nivel}_mw"]).mean()})
intervalos = pd.DataFrame(linhas_intervalo)
intervalos.to_csv(PASTA_SAIDAS / "07_intervalos_cobertura.csv", index=False)
print("=== Intervalos conformais: cobertura empírica e largura ===")
print(intervalos.round(2).to_string(index=False), "\n")

prev_teste.to_csv(PASTA_SAIDAS / "08_previsoes_teste.csv", index=False)

# ---------------------------------------------------------------------------
# 7. Figuras (matplotlib opcional; o roteiro não quebra sem ele)
# ---------------------------------------------------------------------------
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, eixo = plt.subplots(figsize=(8, 4.5))
    for ano in (2021, 2022, 2023):
        eixo.plot(perfil.index, perfil[f"media_{ano}_mw"], marker="o",
                  markersize=3, label=str(ano))
    eixo.set_xlabel("Hora do dia")
    eixo.set_ylabel("Carga líquida média (MW)")
    eixo.set_title("P06 — Perfil horário por ano: aprofundamento da curva do pato")
    eixo.legend()
    fig.tight_layout()
    fig.savefig(PASTA_SAIDAS / "fig1_perfil_horario_por_ano.png", dpi=150)
    plt.close(fig)

    ultima_semana = prev_teste[prev_teste["origem"] >= "2023-12-25"]
    fig, eixo = plt.subplots(figsize=(9, 4.5))
    eixo.fill_between(ultima_semana["timestamp"], ultima_semana["inf95_mw"],
                      ultima_semana["sup95_mw"], alpha=0.18,
                      label="Intervalo 95%")
    eixo.fill_between(ultima_semana["timestamp"], ultima_semana["inf80_mw"],
                      ultima_semana["sup80_mw"], alpha=0.30,
                      label="Intervalo 80%")
    eixo.plot(ultima_semana["timestamp"], ultima_semana["observado_mw"],
              label="Observado")
    eixo.plot(ultima_semana["timestamp"], ultima_semana["ridge_mw"],
              label="Previsto (ridge)")
    eixo.set_ylabel("Carga líquida (MW)")
    eixo.set_title("P06 — Última semana de teste: previsão e intervalos")
    eixo.legend()
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(PASTA_SAIDAS / "fig2_previsao_intervalos.png", dpi=150)
    plt.close(fig)

    mae_por_hora = (prev_teste.assign(erro_abs=lambda d: np.abs(
        d["observado_mw"] - d["ridge_mw"]))
        .groupby("hora")["erro_abs"].mean())
    fig, eixo = plt.subplots(figsize=(8, 4.5))
    eixo.bar(mae_por_hora.index, mae_por_hora.to_numpy())
    eixo.set_xlabel("Hora do dia")
    eixo.set_ylabel("MAE no teste (MW)")
    eixo.set_title("P06 — Erro médio absoluto por hora")
    fig.tight_layout()
    fig.savefig(PASTA_SAIDAS / "fig3_mae_por_hora.png", dpi=150)
    plt.close(fig)
    print("Figuras exportadas para saidas/.")
except ImportError:
    print("matplotlib indisponível: figuras não geradas (tabelas ok).")

print(f"\nConcluído. Tabelas e figuras em: {PASTA_SAIDAS}")
