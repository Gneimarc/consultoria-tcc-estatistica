#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
P02 — Tempo de espera e gargalos em triagem hospitalar
Roteiro de análise reproduzível (dados simulados, semente fixa).

Desenho implementado:
  1) Simulação de episódios de urgência/emergência por 12 semanas, com
     perfil horário/semanal de demanda, níveis de prioridade, escala
     por turno, ocupação de leitos, boarding, espera assimétrica com
     cauda longa nos picos e desistências antes do atendimento.
  2) Auditoria de qualidade dos tempos (negativos, ausências,
     desistências) antes de qualquer modelo.
  3) EDA distributiva: quantis e excedência da meta por prioridade e
     etapa, perfil horário da mediana e do percentil 90.
  4) Modelagem principal: regressão quantílica (tau = 0,50; 0,80; 0,90;
     0,95) do log do tempo triagem->médico — escala multiplicativa,
     para que os níveis de baixa prioridade (esperas de horas) não
     dominem o ajuste e descalibrem os níveis urgentes (esperas de
     minutos). Estimada por mínimos quadrados ponderados
     iterativamente sobre a perda pinball suavizada, com inferência
     por bootstrap agrupado por dia. Efeitos são reportados em
     percentual e convertidos para minutos no perfil de referência.
  5) Comparação com modelo log-linear e validação temporal em blocos
     (últimas semanas como teste): perda pinball e cobertura.
  6) Exportação de tabelas (CSV) e figuras (PNG) para saidas/.

Dependências: numpy e pandas. matplotlib é opcional (figuras).
Nenhuma biblioteca de ML é necessária.

Para usar a base real: substituir `simular_episodios()` pela leitura da
base autorizada, mapeando as colunas para o dicionário de
03_estrutura_dados.md e ajustando METAS_MIN ao protocolo local.
"""

from pathlib import Path

import numpy as np
import pandas as pd

try:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    TEM_MATPLOTLIB = True
except ImportError:  # figuras são opcionais; tabelas sempre são geradas
    TEM_MATPLOTLIB = False

SEMENTE = 20261222
rng = np.random.default_rng(SEMENTE)

BASE = Path(__file__).resolve().parent
SAIDAS = BASE / "saidas"
SAIDAS.mkdir(exist_ok=True)

# Metas de espera triagem->médico (minutos) por nível de prioridade.
# Parâmetro explícito: ajustar ao protocolo do serviço estudado.
METAS_MIN = {1: 5, 2: 15, 3: 30, 4: 60, 5: 120}

# ----------------------------------------------------------------------
# 1. SIMULAÇÃO DOS EPISÓDIOS
# ----------------------------------------------------------------------
# Mecanismo gerador (para a simulação ser um teste honesto do pipeline):
# a espera cresce de forma multiplicativa com a utilização do sistema
# (chegadas em relação à capacidade), com a ocupação de leitos e com o
# boarding; níveis menos urgentes têm mediana maior e cauda mais larga,
# e absorvem o choque de demanda dos picos. Desistência é mais provável
# quanto maior a espera que o paciente enfrentaria.


def simular_episodios(n_dias: int = 84) -> pd.DataFrame:
    # Perfil de chegadas por hora (média de um dia útil).
    perfil_hora = np.array(
        [4, 3, 2, 2, 2, 3, 5, 8, 12, 16, 18, 17,
         15, 15, 16, 15, 14, 13, 12, 11, 9, 8, 6, 5], dtype=float)
    # Médicos em primeiro atendimento por hora (escala por turno).
    escala_hora = np.array(
        [3, 2, 2, 2, 2, 3, 4, 5, 6, 7, 7, 7,
         6, 6, 7, 7, 6, 6, 6, 5, 5, 4, 4, 3], dtype=float)

    mediana_base = {1: 2, 2: 8, 3: 20, 4: 45, 5: 80}   # minutos
    sigma_log = {1: 0.45, 2: 0.55, 3: 0.65, 4: 0.75, 5: 0.80}
    prob_prioridade = np.array([0.03, 0.17, 0.35, 0.30, 0.15])

    registros = []
    ocupacao_dia = 78.0
    chegadas_hora_anterior = 6
    id_episodio = 0
    for dia in range(n_dias):
        dia_semana = dia % 7  # 0=segunda ... 6=domingo
        fator_dia = {0: 1.25, 1: 1.10, 2: 1.05, 3: 1.05,
                      4: 1.00, 5: 0.80, 6: 0.75}[dia_semana]
        # Ocupação com persistência entre dias (processo autorregressivo).
        ocupacao_dia = float(np.clip(
            78 + 0.65 * (ocupacao_dia - 78) + rng.normal(0, 6), 55, 99))
        for hora in range(24):
            lam = perfil_hora[hora] * fator_dia
            chegadas = int(rng.poisson(lam))
            profissionais = int(escala_hora[hora])
            ocupacao = float(np.clip(ocupacao_dia + rng.normal(0, 3), 40, 100))
            boarding = int(rng.poisson(max(ocupacao - 70, 0) / 6))
            utilizacao = chegadas_hora_anterior / max(profissionais * 2.9, 1)
            # Fila aguardando atendimento, coerente em ordem de grandeza
            # com a lei de Little (fila ≈ taxa de chegada × espera).
            fila = int(rng.poisson(3 + 9 * max(utilizacao - 0.45, 0)
                                   + 0.3 * boarding))

            for _ in range(chegadas):
                id_episodio += 1
                prioridade = int(rng.choice([1, 2, 3, 4, 5],
                                            p=prob_prioridade))
                modo_ambulancia = int(rng.random()
                                      < (0.45 if prioridade <= 2 else 0.08))
                idoso = int(rng.random() < 0.28)

                # Etapa 1: chegada -> fim da triagem (curta, mas piora
                # quando a fila de entrada cresce).
                espera_triagem = float(rng.lognormal(
                    mean=np.log(6 + 4 * max(utilizacao - 0.7, 0)),
                    sigma=0.5))

                # Etapa 2: triagem -> primeiro atendimento médico (Y).
                # Efeito da utilização é mais forte nos níveis 4-5:
                # a cauda absorve o pico (hipóteses H1/H5 do plano).
                sensibilidade = {1: 0.10, 2: 0.25, 3: 0.55,
                                 4: 0.85, 5: 1.00}[prioridade]
                log_espera = (
                    np.log(mediana_base[prioridade])
                    + sensibilidade * 1.15 * max(utilizacao - 0.65, 0)
                    + 0.014 * (ocupacao - 75)
                    + 0.045 * boarding
                    + rng.normal(0, sigma_log[prioridade])
                )
                espera_latente = float(np.exp(log_espera))

                # Desistência: probabilidade cresce com a espera
                # enfrentada e é rara nos níveis mais urgentes.
                logit_desist = (-4.2 + 0.012 * espera_latente
                                + 0.55 * (prioridade >= 4)
                                - 1.2 * (prioridade <= 2))
                p_desist = 1 / (1 + np.exp(-logit_desist))
                desistiu = int(rng.random() < p_desist)

                registros.append(
                    {
                        "id_episodio": f"EP{id_episodio:06d}",
                        "dia": dia,
                        "dia_semana": dia_semana,
                        "fim_de_semana": int(dia_semana >= 5),
                        "hora_chegada": hora,
                        "prioridade": prioridade,
                        "meta_min": METAS_MIN[prioridade],
                        "idoso": idoso,
                        "modo_ambulancia": modo_ambulancia,
                        "chegadas_hora_anterior": chegadas_hora_anterior,
                        "fila_na_chegada": fila,
                        "profissionais_turno": profissionais,
                        "ocupacao_leitos_pct": round(ocupacao, 1),
                        "boarding_n": boarding,
                        "espera_triagem_min": round(espera_triagem, 1),
                        "espera_medico_min": (np.nan if desistiu
                                              else round(espera_latente, 1)),
                        "desistiu": desistiu,
                        "tempo_ate_desistencia_min": (
                            round(espera_latente * rng.uniform(0.4, 0.9), 1)
                            if desistiu else np.nan),
                    }
                )
            chegadas_hora_anterior = chegadas

    df = pd.DataFrame(registros)
    df["acima_da_meta"] = np.where(
        df["desistiu"] == 1, np.nan,
        (df["espera_medico_min"] > df["meta_min"]).astype(float))
    return df


# ----------------------------------------------------------------------
# 2. FUNÇÕES ESTATÍSTICAS (implementações próprias, auditáveis)
# ----------------------------------------------------------------------


def perda_pinball(y, pred, tau) -> float:
    """Perda pinball média: critério próprio da regressão quantílica."""
    resid = np.asarray(y) - np.asarray(pred)
    return float(np.mean(np.where(resid >= 0, tau * resid,
                                  (tau - 1) * resid)))


def regressao_quantilica(X, y, tau, ridge=1e-4, max_iter=50):
    """Regressão quantílica por mínimos quadrados ponderados iterativos.

    Minimiza uma versão suavizada da perda pinball: pesos
    |tau - I(residuo < 0)| / max(|residuo|, eps), com eps = 0,01 na
    escala do log do tempo. Coeficientes têm leitura multiplicativa:
    exp(beta) é a razão entre quantis associada à covariável.
    """
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)  # partida: OLS
    for _ in range(max_iter):
        resid = y - X @ beta
        pesos = np.abs(tau - (resid < 0)) / np.maximum(np.abs(resid), 0.01)
        XtW = X.T * pesos
        sistema = XtW @ X + ridge * np.eye(X.shape[1])
        beta_novo = np.linalg.solve(sistema, XtW @ y)
        if np.max(np.abs(beta_novo - beta)) < 1e-5:
            beta = beta_novo
            break
        beta = beta_novo
    return beta


def quantis_resumo(serie: pd.Series) -> dict:
    q = serie.quantile([0.10, 0.25, 0.50, 0.75, 0.90, 0.95, 0.99])
    return {f"p{int(k * 100)}": round(float(v), 1) for k, v in q.items()}


# ----------------------------------------------------------------------
# 3. AUDITORIA E EDA DISTRIBUTIVA
# ----------------------------------------------------------------------


def main() -> None:
    df = simular_episodios()

    # Auditoria de qualidade dos tempos (antes de qualquer modelo).
    assert df["id_episodio"].is_unique
    negativos = int((df["espera_medico_min"] < 0).sum()
                    + (df["espera_triagem_min"] < 0).sum())
    print("== P02 Triagem hospitalar (dados simulados) ==")
    print(f"Episódios: {len(df)} em {df['dia'].nunique()} dias")
    print(f"Tempos negativos (erro de registro): {negativos}")
    print(f"Desistências: {df['desistiu'].sum()} "
          f"({100 * df['desistiu'].mean():.1f}% dos episódios)")
    atendidos = df[df["desistiu"] == 0].copy()
    print(f"Espera triagem->médico (atendidos): mediana "
          f"{atendidos['espera_medico_min'].median():.1f} min | média "
          f"{atendidos['espera_medico_min'].mean():.1f} min | p90 "
          f"{atendidos['espera_medico_min'].quantile(0.90):.1f} min "
          f"(a média não resume esta distribuição)")

    # Tabela 1: fluxo e desistência por prioridade.
    fluxo = (
        df.groupby("prioridade")
        .agg(episodios=("id_episodio", "size"),
             desistencias=("desistiu", "sum"),
             taxa_desistencia_pct=("desistiu",
                                   lambda s: round(100 * s.mean(), 2)),
             meta_min=("meta_min", "first"))
        .reset_index()
    )
    fluxo.to_csv(SAIDAS / "tabela_fluxo_prioridade.csv", index=False)
    print("\nFluxo por prioridade:\n", fluxo.to_string(index=False))

    # Tabela 2: quantis por prioridade e etapa + excedência da meta.
    linhas = []
    for prioridade, grupo in df.groupby("prioridade"):
        atend = grupo[grupo["desistiu"] == 0]
        linha = {"prioridade": prioridade, "meta_min": METAS_MIN[prioridade],
                 "n_atendidos": len(atend)}
        linha.update({f"triagem_{k}": v for k, v in
                      quantis_resumo(grupo["espera_triagem_min"]).items()
                      if k in ("p50", "p90")})
        linha.update({f"medico_{k}": v for k, v in
                      quantis_resumo(atend["espera_medico_min"]).items()})
        linha["acima_da_meta_pct"] = round(
            100 * atend["acima_da_meta"].mean(), 1)
        # Sensibilidade: desistência contada como acima da meta.
        linha["acima_da_meta_com_desistencia_pct"] = round(
            100 * (atend["acima_da_meta"].sum() + grupo["desistiu"].sum())
            / len(grupo), 1)
        desist = grupo[grupo["desistiu"] == 1]
        linha["tempo_mediano_ate_desistir"] = (
            round(float(desist["tempo_ate_desistencia_min"].median()), 1)
            if len(desist) else np.nan)
        linhas.append(linha)
    tabela_quantis = pd.DataFrame(linhas)
    tabela_quantis.to_csv(SAIDAS / "tabela_quantis_prioridade.csv",
                          index=False)
    print("\nQuantis da espera por prioridade (minutos):\n",
          tabela_quantis.to_string(index=False))

    # Tabela 3: perfil horário — mediana vs. percentil 90.
    perfil = (
        atendidos.groupby("hora_chegada")
        .agg(episodios=("id_episodio", "size"),
             chegadas_media_hora_anterior=("chegadas_hora_anterior", "mean"),
             espera_p50=("espera_medico_min", "median"),
             espera_p90=("espera_medico_min",
                         lambda s: s.quantile(0.90)))
        .round(1)
        .reset_index()
    )
    perfil.to_csv(SAIDAS / "tabela_espera_hora.csv", index=False)
    print("\nPerfil horário da espera:\n", perfil.to_string(index=False))

    # Coerência de Little (ordem de grandeza): fila média ≈ λ × W.
    lam_hora = len(df) / (df["dia"].nunique() * 24)
    w_horas = atendidos["espera_medico_min"].mean() / 60
    print(f"\nLei de Little (checagem): chegadas/hora={lam_hora:.1f}, "
          f"espera média={w_horas:.2f} h -> fila média implícita "
          f"{lam_hora * w_horas:.1f} pacientes; fila registrada média "
          f"{df['fila_na_chegada'].mean():.1f}")

    # ------------------------------------------------------------------
    # 4. MODELAGEM: REGRESSÃO QUANTÍLICA
    # ------------------------------------------------------------------
    # Só covariáveis conhecidas na chegada/triagem ou estado do sistema
    # naquele instante. Nada posterior ao primeiro atendimento.
    continuas = ["chegadas_hora_anterior", "profissionais_turno",
                 "ocupacao_leitos_pct", "boarding_n", "fila_na_chegada"]
    corte_dia = int(df["dia"].max() * 0.70)  # últimas ~30% semanas: teste
    treino = atendidos[atendidos["dia"] <= corte_dia].copy()
    teste = atendidos[atendidos["dia"] > corte_dia].copy()

    medias = treino[continuas].mean()      # padronização só no treino
    desvios = treino[continuas].std(ddof=0).replace(0, 1)

    def montar_matriz(d: pd.DataFrame):
        partes = [np.ones(len(d))]
        nomes = ["intercepto"]
        for nivel in (1, 2, 4, 5):  # referência: prioridade 3
            partes.append((d["prioridade"] == nivel).astype(float).to_numpy())
            nomes.append(f"prioridade_{nivel}")
        for col in continuas:
            partes.append(((d[col] - medias[col]) / desvios[col]).to_numpy())
            nomes.append(col)
        chegadas_z = ((d["chegadas_hora_anterior"]
                       - medias["chegadas_hora_anterior"])
                      / desvios["chegadas_hora_anterior"]).to_numpy()
        partes.append(chegadas_z * (d["prioridade"] >= 4).to_numpy(float))
        nomes.append("chegadas_x_prioridade_baixa")
        partes.append(((d["hora_chegada"].between(8, 12))
                       | (d["hora_chegada"].between(18, 21)))
                      .astype(float).to_numpy())
        nomes.append("horario_pico")
        partes.append(d["fim_de_semana"].to_numpy(float))
        nomes.append("fim_de_semana")
        partes.append(d["idoso"].to_numpy(float))
        nomes.append("idoso")
        partes.append(d["modo_ambulancia"].to_numpy(float))
        nomes.append("modo_ambulancia")
        return np.column_stack(partes), nomes

    X_treino, nomes = montar_matriz(treino)
    # Modelagem na escala log (multiplicativa); validação e cobertura
    # são calculadas de volta em minutos, após exponenciar.
    y_treino = np.log(treino["espera_medico_min"].to_numpy(float))
    X_teste, _ = montar_matriz(teste)
    y_teste = teste["espera_medico_min"].to_numpy(float)

    taus = [0.50, 0.80, 0.90, 0.95]
    betas = {tau: regressao_quantilica(X_treino, y_treino, tau)
             for tau in taus}

    # Inferência: bootstrap agrupado por dia (episódios do mesmo dia
    # compartilham escala, ocupação e surtos de demanda).
    dias_treino = treino["dia"].unique()
    linhas_por_dia = {d: np.where(treino["dia"].to_numpy() == d)[0]
                      for d in dias_treino}
    n_boot = 40
    boot = {0.50: [], 0.90: []}
    for _ in range(n_boot):
        dias_sorteados = rng.choice(dias_treino, size=len(dias_treino),
                                    replace=True)
        idx = np.concatenate([linhas_por_dia[d] for d in dias_sorteados])
        for tau in boot:
            boot[tau].append(regressao_quantilica(
                X_treino[idx], y_treino[idx], tau, max_iter=30))
    eps = {tau: np.array(v).std(axis=0, ddof=1) for tau, v in boot.items()}

    # Conversão para minutos no perfil de referência (prioridade 3,
    # covariáveis contínuas na média do treino): quantil de referência
    # = exp(intercepto). Efeito em minutos = referencia × (exp(beta)-1).
    ref_p50 = float(np.exp(betas[0.50][0]))
    ref_p90 = float(np.exp(betas[0.90][0]))
    tabela_modelo = pd.DataFrame(
        {
            "variavel": nomes,
            "efeito_mediana_pct": np.round(
                100 * (np.exp(betas[0.50]) - 1), 1),
            "ep_mediana_pct": np.round(
                100 * np.exp(betas[0.50]) * eps[0.50], 1),
            "efeito_p90_pct": np.round(100 * (np.exp(betas[0.90]) - 1), 1),
            "ep_p90_pct": np.round(100 * np.exp(betas[0.90]) * eps[0.90], 1),
            "ic95_p90_pct_inferior": np.round(
                100 * (np.exp(betas[0.90] - 1.96 * eps[0.90]) - 1), 1),
            "ic95_p90_pct_superior": np.round(
                100 * (np.exp(betas[0.90] + 1.96 * eps[0.90]) - 1), 1),
            "efeito_p90_min_ref_prioridade3": np.round(
                ref_p90 * (np.exp(betas[0.90]) - 1), 1),
            "nota": ["por desvio-padrão" if n in continuas else ""
                     for n in nomes],
        }
    )
    # Intercepto não é efeito: é o próprio quantil de referência.
    colunas_efeito = [c for c in tabela_modelo.columns
                      if c.startswith(("efeito", "ep_", "ic95"))]
    tabela_modelo.loc[0, colunas_efeito] = np.nan
    tabela_modelo.loc[0, "nota"] = "quantil de referência (prioridade 3)"
    print(f"Quantis de referência (prioridade 3, médias do treino): "
          f"mediana {ref_p50:.1f} min | p90 {ref_p90:.1f} min")
    tabela_modelo.to_csv(SAIDAS / "tabela_regressao_quantilica.csv",
                         index=False)
    print("\nRegressão quantílica do log da espera (efeitos em %):\n",
          tabela_modelo.to_string(index=False))

    # Comparação: modelo log-linear (leitura multiplicativa) como apoio.
    beta_log, *_ = np.linalg.lstsq(X_treino, y_treino, rcond=None)
    pred_log_mediana = np.exp(X_teste @ beta_log)

    # ------------------------------------------------------------------
    # 5. VALIDAÇÃO TEMPORAL EM BLOCOS
    # ------------------------------------------------------------------
    linhas_valid = []
    for tau in taus:
        pred = np.exp(X_teste @ betas[tau])  # de volta para minutos
        linhas_valid.append(
            {
                "quantil": tau,
                "perda_pinball_teste": round(
                    perda_pinball(y_teste, pred, tau), 3),
                "cobertura_teste": round(
                    float(np.mean(y_teste <= pred)), 3),
                "cobertura_alvo": tau,
            }
        )
    linhas_valid.append(
        {
            "quantil": 0.50,
            "perda_pinball_teste": round(
                perda_pinball(y_teste, pred_log_mediana, 0.50), 3),
            "cobertura_teste": round(
                float(np.mean(y_teste <= pred_log_mediana)), 3),
            "cobertura_alvo": 0.50,
            "modelo": "log-linear (comparação)",
        }
    )
    validacao = pd.DataFrame(linhas_valid)
    validacao["modelo"] = validacao.get("modelo", pd.Series(
        ["quantilica"] * len(validacao))).fillna("quantilica")
    validacao.to_csv(SAIDAS / "tabela_validacao.csv", index=False)
    print(f"\nValidação temporal (dias > {corte_dia}, "
          f"n={len(teste)} atendidos):\n",
          validacao.to_string(index=False))

    # Cobertura do p90 por prioridade no teste (calibração por estrato).
    pred_p90 = np.exp(X_teste @ betas[0.90])
    cobertura = (
        pd.DataFrame({"prioridade": teste["prioridade"].to_numpy(),
                      "abaixo_p90": (y_teste <= pred_p90).astype(float)})
        .groupby("prioridade")["abaixo_p90"].mean().round(3)
        .rename("cobertura_p90_teste").reset_index()
    )
    cobertura.to_csv(SAIDAS / "tabela_cobertura_prioridade.csv", index=False)
    print("\nCobertura do percentil 90 previsto, por prioridade:\n",
          cobertura.to_string(index=False))

    # ------------------------------------------------------------------
    # 6. FIGURAS
    # ------------------------------------------------------------------
    if TEM_MATPLOTLIB:
        fig, ax = plt.subplots(figsize=(7, 4.2))
        dados_box = [atendidos.loc[atendidos["prioridade"] == p,
                                   "espera_medico_min"].to_numpy()
                     for p in sorted(atendidos["prioridade"].unique())]
        ax.boxplot(dados_box, labels=[f"Nível {p}" for p in range(1, 6)],
                   showfliers=False)
        ax.set_yscale("log")
        ax.set_ylabel("Espera triagem→médico (min, escala log)")
        ax.set_title("P02 — Distribuição da espera por prioridade (simulado)")
        ax.grid(alpha=0.3, which="both")
        fig.tight_layout()
        fig.savefig(SAIDAS / "fig_distribuicao_espera.png", dpi=150)
        plt.close(fig)

        fig, ax = plt.subplots(figsize=(7.5, 4.2))
        ax.plot(perfil["hora_chegada"], perfil["espera_p50"], "o-",
                color="#0b6e6e", label="Mediana da espera")
        ax.plot(perfil["hora_chegada"], perfil["espera_p90"], "s-",
                color="#c0392b", label="Percentil 90 da espera")
        ax.set_xlabel("Hora de chegada")
        ax.set_ylabel("Espera triagem→médico (min)")
        ax.set_title("P02 — Perfil horário: mediana vs. cauda (simulado)")
        ax2 = ax.twinx()
        ax2.bar(perfil["hora_chegada"],
                perfil["chegadas_media_hora_anterior"], alpha=0.18,
                color="gray", label="Chegadas médias na hora anterior")
        ax2.set_ylabel("Chegadas/hora anterior")
        linhas_ax, rotulos_ax = ax.get_legend_handles_labels()
        linhas_ax2, rotulos_ax2 = ax2.get_legend_handles_labels()
        ax.legend(linhas_ax + linhas_ax2, rotulos_ax + rotulos_ax2,
                  loc="upper left", fontsize=8)
        ax.grid(alpha=0.3)
        fig.tight_layout()
        fig.savefig(SAIDAS / "fig_perfil_horario.png", dpi=150)
        plt.close(fig)

    print(f"\nSaídas exportadas para: {SAIDAS}")
    for arquivo in sorted(SAIDAS.iterdir()):
        print(f" - {arquivo.name}")


if __name__ == "__main__":
    main()
