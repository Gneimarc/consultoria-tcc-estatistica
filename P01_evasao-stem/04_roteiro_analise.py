#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
P01 — Evasão universitária em cursos STEM
Roteiro de análise reproduzível (dados simulados, semente fixa).

Desenho implementado:
  1) Simulação de coortes com censura à direita, formatura como saída
     concorrente, desbalanceamento do evento por semestre e
     multicolinearidade entre indicadores de desempenho inicial.
  2) EDA: fluxo por coorte, hazard empírico e probabilidade acumulada
     de evasão por semestre (tabela de vida).
  3) Checagem de pressupostos: correlações e VIF do bloco de desempenho.
  4) Modelagem: hazard discreto logístico penalizado (ridge) em formato
     pessoa-período, com marco temporal (landmark) no início do 3º
     semestre — só entram covariáveis já observadas até o fim do 1º ano
     ou defasadas, para não vazar informação do futuro.
  5) Validação temporal por coorte (treino em coortes antigas, teste nas
     recentes): AUC, precisão média, Brier, calibração e utilidade no
     limiar operacional de sinalizar 15% de maior risco.
  6) Exportação de tabelas (CSV) e figuras (PNG) para saidas/.

Dependências: numpy e pandas. matplotlib é opcional (figuras).
Nenhuma biblioteca de ML é necessária: a regressão logística penalizada
é estimada por Newton-Raphson implementado abaixo, de forma auditável.

Para usar a base real: substituir `simular_coortes()` pela leitura da
base autorizada, mapeando as colunas para o dicionário de
03_estrutura_dados.md. O restante do pipeline não muda.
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

# ----------------------------------------------------------------------
# 1. SIMULAÇÃO DAS COORTES
# ----------------------------------------------------------------------
# Parâmetros escolhidos para reproduzir os três problemas do projeto:
# censura (coortes recentes têm menos seguimento), evento raro por
# semestre e indicadores de desempenho fortemente correlacionados
# (todos derivam de um fator latente comum de preparação/desempenho).


def simular_coortes(n: int = 3000) -> tuple[pd.DataFrame, pd.DataFrame]:
    coortes = np.array([2019, 2020, 2021, 2022, 2023, 2024])
    # Semestres máximos observáveis até o fechamento da base simulada.
    seguimento_max = {2019: 10, 2020: 10, 2021: 8, 2022: 7, 2023: 6, 2024: 4}

    coorte = rng.choice(coortes, size=n)
    curso = rng.integers(0, 4, size=n)  # 4 cursos STEM (códigos)
    turno_noturno = rng.binomial(1, 0.38, size=n)
    idade_ingresso = np.clip(rng.normal(19.5, 3.2, size=n), 16, 45).round(1)
    distancia_km = np.round(rng.lognormal(mean=2.2, sigma=0.9, size=n), 1)
    # Quem estuda à noite tende a trabalhar mais horas.
    horas_trabalho_base = np.clip(
        rng.normal(8 + 18 * turno_noturno, 9, size=n), 0, 44
    ).round(0)

    # Fator latente de preparação: gera a multicolinearidade do bloco.
    preparacao = rng.normal(0, 1, size=n)
    escore_ingresso = np.round(600 + 85 * preparacao + rng.normal(0, 55, size=n), 0)
    nota_calculo1 = np.clip(5.8 + 1.5 * preparacao + rng.normal(0, 1.1, size=n), 0, 10)
    nota_fisica1 = np.clip(6.0 + 1.4 * preparacao + rng.normal(0, 1.15, size=n), 0, 10)
    coef_1sem = np.clip(
        0.45 * nota_calculo1 + 0.35 * nota_fisica1 + 1.2 + rng.normal(0, 0.55, size=n),
        0,
        10,
    )
    # Reprovações no 1º ano: contagem maior quando o desempenho é menor.
    lam_reprov = np.exp(0.55 - 0.55 * preparacao)
    reprovacoes_1ano = np.minimum(rng.poisson(lam_reprov), 8)

    estudantes = pd.DataFrame(
        {
            "id_estudante": [f"E{i:05d}" for i in range(n)],
            "coorte": coorte,
            "curso_codigo": curso,
            "turno_noturno": turno_noturno,
            "idade_ingresso": idade_ingresso,
            "distancia_km": distancia_km,
            "horas_trabalho_base": horas_trabalho_base,
            "escore_ingresso": escore_ingresso,
            "nota_calculo1": np.round(nota_calculo1, 2),
            "nota_fisica1": np.round(nota_fisica1, 2),
            "coef_1sem": np.round(coef_1sem, 2),
            "reprovacoes_1ano": reprovacoes_1ano,
        }
    )

    # Hazard basal por semestre: pico nos semestres 2-4 (H4 do plano).
    alfa = {1: -4.0, 2: -3.4, 3: -3.2, 4: -3.3, 5: -3.6,
            6: -3.8, 7: -4.0, 8: -4.2, 9: -4.3, 10: -4.4}

    linhas_periodo = []
    desfechos = []
    for i in range(n):
        max_sem = seguimento_max[int(coorte[i])]
        reprov_acum = 0
        trancamento_previo = 0
        apoio_anterior = 0  # participação no semestre anterior (defasada)
        tipo_saida = "censurado"
        tempo_evento = max_sem
        for sem in range(1, max_sem + 1):
            # Covariáveis do semestre, sempre conhecidas no seu início.
            horas_trabalho = float(
                np.clip(horas_trabalho_base[i] + rng.normal(0, 3), 0, 44)
            )
            bolsa = int(rng.random() < 0.22)

            logit = (
                alfa[sem]
                - 0.45 * preparacao[i]
                + 0.28 * reprov_acum
                + 0.018 * horas_trabalho
                + 0.35 * turno_noturno[i]
                + 0.012 * horas_trabalho * turno_noturno[i] / 10
                + 0.10 * np.log1p(distancia_km[i])
                - 0.35 * apoio_anterior
                - 0.25 * bolsa
                + 0.15 * trancamento_previo
            )
            p_evasao = 1 / (1 + np.exp(-logit))
            evento = int(rng.random() < p_evasao)

            linhas_periodo.append(
                {
                    "id_estudante": estudantes.at[i, "id_estudante"],
                    "coorte": int(coorte[i]),
                    "semestre": sem,
                    "evento": evento,
                    "reprov_acum_defasada": reprov_acum,
                    "horas_trabalho": round(horas_trabalho, 1),
                    "apoio_sem_anterior": apoio_anterior,
                    "bolsa_auxilio": bolsa,
                    "trancamento_previo": trancamento_previo,
                }
            )

            if evento:
                tipo_saida, tempo_evento = "evasao", sem
                break
            # Formatura como saída concorrente a partir do 8º semestre.
            if sem >= 8 and rng.random() < 0.40:
                tipo_saida, tempo_evento = "formatura", sem
                break
            # Atualiza o estado para o semestre seguinte (defasagem).
            # Apoio é mais procurado por quem está em maior risco
            # (confundimento por indicação, discutido no plano); a
            # participação deste semestre só afeta o risco do próximo.
            p_apoio = 1 / (1 + np.exp(-(-1.6 + 0.35 * reprov_acum
                                        - 0.3 * preparacao[i])))
            apoio_anterior = int(rng.random() < p_apoio)
            novas_reprov = rng.poisson(np.exp(-0.4 - 0.45 * preparacao[i]))
            reprov_acum = min(reprov_acum + int(novas_reprov), 15)
            if rng.random() < 0.03:
                trancamento_previo = 1
        desfechos.append((tempo_evento, tipo_saida))

    estudantes["tempo_evento"] = [d[0] for d in desfechos]
    estudantes["tipo_saida"] = [d[1] for d in desfechos]
    # Y secundária: só definida com seguimento potencial de 4 semestres
    # (na simulação todas as coortes têm >= 4; na base real, coortes sem
    # seguimento completo recebem NaN aqui, nunca 0).
    estudantes["evasao_ate_4sem"] = np.where(
        (estudantes["tipo_saida"] == "evasao") & (estudantes["tempo_evento"] <= 4),
        1,
        0,
    )
    pessoa_periodo = pd.DataFrame(linhas_periodo)
    return estudantes, pessoa_periodo


# ----------------------------------------------------------------------
# 2. FUNÇÕES ESTATÍSTICAS (implementações próprias, auditáveis)
# ----------------------------------------------------------------------


def sigmoide(z: np.ndarray) -> np.ndarray:
    return 1 / (1 + np.exp(-np.clip(z, -35, 35)))


def ajustar_logistico_ridge(X, y, lam=10.0, penalizar=None, max_iter=100):
    """Regressão logística penalizada (ridge) por Newton-Raphson.

    Penaliza todos os coeficientes exceto os marcados em `penalizar`
    como False (interceptos). A penalidade estabiliza o bloco de
    desempenho sob multicolinearidade sem zerar variáveis.
    """
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    p = X.shape[1]
    if penalizar is None:
        penalizar = np.ones(p, dtype=bool)
        penalizar[0] = False
    beta = np.zeros(p)
    for _ in range(max_iter):
        prob = sigmoide(X @ beta)
        grad = X.T @ (prob - y) + lam * penalizar * beta
        w = np.maximum(prob * (1 - prob), 1e-9)
        hess = (X * w[:, None]).T @ X + lam * np.diag(penalizar.astype(float))
        passo = np.linalg.solve(hess + 1e-8 * np.eye(p), grad)
        beta -= passo
        if np.max(np.abs(passo)) < 1e-8:
            break
    return beta


def auc(y, escore) -> float:
    """Área sob a curva ROC via estatística de postos."""
    y = np.asarray(y)
    ordem = np.argsort(escore)
    postos = np.empty(len(escore), dtype=float)
    postos[ordem] = np.arange(1, len(escore) + 1)
    # Empates recebem posto médio.
    s = pd.Series(escore)
    postos = s.rank(method="average").to_numpy()
    n1 = y.sum()
    n0 = len(y) - n1
    return float((postos[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def precisao_media(y, escore) -> float:
    """Área sob a curva precisão-revocação (precisão média)."""
    y = np.asarray(y)
    ordem = np.argsort(-np.asarray(escore))
    y_ord = y[ordem]
    precisao = np.cumsum(y_ord) / np.arange(1, len(y) + 1)
    return float((precisao * y_ord).sum() / y.sum())


def vif(df: pd.DataFrame) -> pd.DataFrame:
    """Fator de inflação de variância de cada coluna sobre as demais."""
    linhas = []
    for col in df.columns:
        outras = [c for c in df.columns if c != col]
        X = np.column_stack([np.ones(len(df)), df[outras].to_numpy(float)])
        y = df[col].to_numpy(float)
        beta, *_ = np.linalg.lstsq(X, y, rcond=None)
        resid = y - X @ beta
        r2 = 1 - (resid @ resid) / ((y - y.mean()) @ (y - y.mean()))
        linhas.append({"variavel": col, "r2_sobre_demais": round(r2, 3),
                       "vif": round(1 / max(1 - r2, 1e-9), 2)})
    return pd.DataFrame(linhas)


# ----------------------------------------------------------------------
# 3. EDA E AUDITORIA DE QUALIDADE
# ----------------------------------------------------------------------


def main() -> None:
    estudantes, pp = simular_coortes()

    # Auditoria mínima: unicidade, faixas e consistência do desfecho.
    assert estudantes["id_estudante"].is_unique
    assert estudantes["tempo_evento"].between(1, 10).all()
    assert pp.groupby("id_estudante")["evento"].sum().max() <= 1
    assert (estudantes[["nota_calculo1", "nota_fisica1", "coef_1sem"]]
            .apply(lambda s: s.between(0, 10).all()).all())

    print("== P01 Evasão STEM (dados simulados) ==")
    print(f"Estudantes: {len(estudantes)} | linhas pessoa-período: {len(pp)}")
    print(estudantes["tipo_saida"].value_counts().to_string())
    print(f"Evento por semestre (desbalanceamento): "
          f"{pp['evento'].mean():.3f}")

    # Tabela 1: fluxo por coorte.
    fluxo = (
        estudantes.groupby("coorte")
        .agg(ingressantes=("id_estudante", "size"),
             evasoes=("tipo_saida", lambda s: (s == "evasao").sum()),
             formaturas=("tipo_saida", lambda s: (s == "formatura").sum()),
             censurados=("tipo_saida", lambda s: (s == "censurado").sum()),
             evasao_ate_4sem_pct=("evasao_ate_4sem", lambda s: round(100 * s.mean(), 1)))
        .reset_index()
    )
    fluxo.to_csv(SAIDAS / "tabela_fluxo_coorte.csv", index=False)
    print("\nFluxo por coorte:\n", fluxo.to_string(index=False))

    # Tabela 2: tabela de vida — hazard e probabilidade acumulada.
    vida = (
        pp.groupby("semestre")
        .agg(em_risco=("evento", "size"), eventos=("evento", "sum"))
        .reset_index()
    )
    vida["hazard"] = vida["eventos"] / vida["em_risco"]
    vida["sobrevivencia"] = np.cumprod(1 - vida["hazard"])
    vida["evasao_acumulada"] = 1 - vida["sobrevivencia"]
    vida.round(4).to_csv(SAIDAS / "tabela_risco_semestre.csv", index=False)
    print("\nRisco por semestre:\n", vida.round(4).to_string(index=False))

    # ------------------------------------------------------------------
    # 4. CHECAGEM DE PRESSUPOSTOS: MULTICOLINEARIDADE
    # ------------------------------------------------------------------
    bloco = estudantes[["nota_calculo1", "nota_fisica1", "coef_1sem",
                        "reprovacoes_1ano", "escore_ingresso"]]
    print("\nCorrelações do bloco de desempenho:\n",
          bloco.corr().round(2).to_string())
    tabela_vif = vif(bloco)
    tabela_vif.to_csv(SAIDAS / "tabela_vif.csv", index=False)
    print("\nVIF:\n", tabela_vif.to_string(index=False))
    # Decisão registrada: manter o bloco com penalização ridge e
    # interpretar os indicadores de desempenho em conjunto.

    # ------------------------------------------------------------------
    # 5. MODELAGEM: HAZARD DISCRETO COM MARCO NO 3º SEMESTRE
    # ------------------------------------------------------------------
    # Landmark: só estudantes em risco no início do 3º semestre, quando
    # notas do ciclo básico, coeficiente e reprovações do 1º ano já são
    # conhecidos. Isso elimina vazamento temporal por construção.
    dados = pp[pp["semestre"] >= 3].merge(
        estudantes.drop(columns=["tempo_evento", "tipo_saida",
                                 "evasao_ate_4sem"]),
        on=["id_estudante", "coorte"], how="left",
    )

    continuas = ["nota_calculo1", "nota_fisica1", "coef_1sem",
                 "reprovacoes_1ano", "escore_ingresso", "idade_ingresso",
                 "horas_trabalho", "reprov_acum_defasada"]
    dados["log_distancia"] = np.log1p(dados["distancia_km"])
    continuas.append("log_distancia")

    # Validação temporal: treino em coortes antigas, teste nas recentes.
    treino = dados[dados["coorte"] <= 2022].copy()
    teste = dados[dados["coorte"] >= 2023].copy()

    # Padronização estimada só no treino e aplicada ao teste.
    medias = treino[continuas].mean()
    desvios = treino[continuas].std(ddof=0).replace(0, 1)

    def montar_matriz(df: pd.DataFrame):
        partes = [np.ones(len(df))]
        nomes = ["intercepto_sem3"]
        # Interceptos por semestre (referência: 3º), sem penalização.
        for sem in range(4, 11):
            partes.append((df["semestre"] == sem).astype(float).to_numpy())
            nomes.append(f"semestre_{sem}")
        for col in continuas:
            partes.append(((df[col] - medias[col]) / desvios[col]).to_numpy())
            nomes.append(col)
        partes.append(df["turno_noturno"].to_numpy(float))
        nomes.append("turno_noturno")
        horas_z = ((df["horas_trabalho"] - medias["horas_trabalho"])
                   / desvios["horas_trabalho"]).to_numpy()
        partes.append(horas_z * df["turno_noturno"].to_numpy(float))
        nomes.append("horas_x_noturno")
        for col in ["apoio_sem_anterior", "bolsa_auxilio",
                    "trancamento_previo"]:
            partes.append(df[col].to_numpy(float))
            nomes.append(col)
        for curso in range(1, 4):  # referência: curso 0
            partes.append((df["curso_codigo"] == curso).astype(float).to_numpy())
            nomes.append(f"curso_{curso}")
        return np.column_stack(partes), nomes

    X_treino, nomes = montar_matriz(treino)
    y_treino = treino["evento"].to_numpy(float)
    penalizar = np.array([not (n.startswith("intercepto")
                               or n.startswith("semestre_")) for n in nomes])
    beta = ajustar_logistico_ridge(X_treino, y_treino, lam=10.0,
                                   penalizar=penalizar)

    # Incerteza: bootstrap agrupado por estudante (respeita a correlação
    # entre semestres do mesmo estudante), semente fixa.
    ids_treino = treino["id_estudante"].unique()
    linhas_por_id = {i: np.where(treino["id_estudante"].to_numpy() == i)[0]
                     for i in ids_treino}
    n_boot = 60
    betas_boot = []
    for _ in range(n_boot):
        ids_sorteados = rng.choice(ids_treino, size=len(ids_treino),
                                   replace=True)
        idx = np.concatenate([linhas_por_id[i] for i in ids_sorteados])
        betas_boot.append(ajustar_logistico_ridge(
            X_treino[idx], y_treino[idx], lam=10.0, penalizar=penalizar))
    betas_boot = np.array(betas_boot)
    ep = betas_boot.std(axis=0, ddof=1)

    tabela_modelo = pd.DataFrame(
        {
            "variavel": nomes,
            "coeficiente": np.round(beta, 4),
            "ep_bootstrap": np.round(ep, 4),
            "razao_chances": np.round(np.exp(beta), 3),
            "ic95_inferior": np.round(np.exp(beta - 1.96 * ep), 3),
            "ic95_superior": np.round(np.exp(beta + 1.96 * ep), 3),
            "nota": ["por desvio-padrão" if n in continuas else ""
                     for n in nomes],
        }
    )
    tabela_modelo.to_csv(SAIDAS / "tabela_modelo.csv", index=False)
    print("\nModelo de hazard discreto (landmark 3º semestre):\n",
          tabela_modelo.to_string(index=False))

    # ------------------------------------------------------------------
    # 6. VALIDAÇÃO TEMPORAL NO NÍVEL DO ESTUDANTE
    # ------------------------------------------------------------------
    # Risco acumulado de evadir nos semestres 3-4, dado estar em risco
    # no 3º: 1 - (1-h3)(1-h4), mantendo covariáveis do 3º semestre.
    base_teste = teste[teste["semestre"] == 3].copy()
    riscos = {}
    for sem in (3, 4):
        copia = base_teste.copy()
        copia["semestre"] = sem
        X_sem, _ = montar_matriz(copia)
        riscos[sem] = sigmoide(X_sem @ beta)
    risco_acumulado = 1 - (1 - riscos[3]) * (1 - riscos[4])

    desfecho = (
        teste[teste["semestre"].isin([3, 4])]
        .groupby("id_estudante")["evento"].max()
        .reindex(base_teste["id_estudante"]).to_numpy()
    )

    # Limiar operacional: sinalizar os 15% de maior risco (capacidade
    # de acompanhamento), em vez de limiar estatístico abstrato.
    limiar = np.quantile(risco_acumulado, 0.85)
    sinalizado = risco_acumulado >= limiar
    sensibilidade = float((sinalizado & (desfecho == 1)).sum()
                          / max(desfecho.sum(), 1))
    precisao = float((sinalizado & (desfecho == 1)).sum()
                     / max(sinalizado.sum(), 1))

    validacao = pd.DataFrame(
        [
            {"metrica": "n_teste_em_risco_sem3", "valor": len(desfecho)},
            {"metrica": "prevalencia_evasao_sem3_4",
             "valor": round(float(desfecho.mean()), 4)},
            {"metrica": "auc_roc", "valor": round(auc(desfecho, risco_acumulado), 4)},
            {"metrica": "precisao_media_pr",
             "valor": round(precisao_media(desfecho, risco_acumulado), 4)},
            {"metrica": "brier",
             "valor": round(float(np.mean((risco_acumulado - desfecho) ** 2)), 4)},
            {"metrica": "sensibilidade_top15pct_risco",
             "valor": round(sensibilidade, 4)},
            {"metrica": "precisao_top15pct_risco",
             "valor": round(precisao, 4)},
        ]
    )
    validacao.to_csv(SAIDAS / "tabela_validacao.csv", index=False)
    print("\nValidação temporal (coortes 2023-2024):\n",
          validacao.to_string(index=False))

    # Calibração por decis de risco previsto.
    calib = pd.DataFrame({"risco": risco_acumulado, "desfecho": desfecho})
    calib["decil"] = pd.qcut(calib["risco"], 10, duplicates="drop")
    calib_resumo = (
        calib.groupby("decil", observed=True)
        .agg(n=("desfecho", "size"), risco_medio_previsto=("risco", "mean"),
             frequencia_observada=("desfecho", "mean"))
        .reset_index(drop=True)
    )
    calib_resumo.round(4).to_csv(SAIDAS / "tabela_calibracao.csv", index=False)
    print("\nCalibração por decis de risco:\n",
          calib_resumo.round(4).to_string(index=False))

    # ------------------------------------------------------------------
    # 7. FIGURAS
    # ------------------------------------------------------------------
    if TEM_MATPLOTLIB:
        fig, ax = plt.subplots(figsize=(7, 4.2))
        ax.step(vida["semestre"], vida["evasao_acumulada"], where="post",
                color="#0b6e6e", linewidth=2)
        ax.set_xlabel("Semestre desde o ingresso")
        ax.set_ylabel("Probabilidade acumulada de evasão")
        ax.set_title("P01 — Evasão acumulada por semestre (simulado)")
        ax.grid(alpha=0.3)
        fig.tight_layout()
        fig.savefig(SAIDAS / "fig_sobrevivencia.png", dpi=150)
        plt.close(fig)

        fig, ax = plt.subplots(figsize=(7, 4.2))
        lim = max(calib_resumo["risco_medio_previsto"].max(),
                  calib_resumo["frequencia_observada"].max()) * 1.15
        ax.plot([0, lim], [0, lim], "--", color="gray",
                label="Calibração perfeita")
        ax.plot(calib_resumo["risco_medio_previsto"],
                calib_resumo["frequencia_observada"], "o-",
                color="#0b6e6e", label="Coortes de teste (2023-2024)")
        ax.set_xlabel("Risco médio previsto (evasão nos semestres 3-4)")
        ax.set_ylabel("Frequência observada")
        ax.set_title("P01 — Calibração na validação temporal (simulado)")
        ax.legend()
        ax.grid(alpha=0.3)
        fig.tight_layout()
        fig.savefig(SAIDAS / "fig_calibracao.png", dpi=150)
        plt.close(fig)

    print(f"\nSaídas exportadas para: {SAIDAS}")
    for arquivo in sorted(SAIDAS.iterdir()):
        print(f" - {arquivo.name}")


if __name__ == "__main__":
    main()
