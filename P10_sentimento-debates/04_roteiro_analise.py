#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
P10 — Sentimento e polarização em debates legislativos/setoriais
Roteiro de análise executável de ponta a ponta com corpus SIMULADO.

Estrutura reproduzida (equivalente à de um TCC real no tema):
  1) corpus de documentos agrupados em sessões, com tema de pauta e período;
  2) representação TF-IDF implementada manualmente (numpy/pandas);
  3) redução de dimensionalidade por decomposição em valores singulares;
  4) tópicos por fatoração de matriz não negativa (NMF) com múltiplas
     sementes, metades por sessão e grade de k (estabilidade é resultado);
  5) sentimento por léxico (linha de base) e por classificador linear
     (regressão softmax treinada por gradiente) sobre componentes reduzidos;
  6) validação agrupada por sessão, temporal e por tema retido — nunca
     aleatória por documento;
  7) polarização agregada por período/tema com bootstrap de sessões.

Dependências: numpy, pandas, matplotlib (sem sklearn/statsmodels).
Semente fixa: todos os resultados são reproduzíveis.
Saídas: tabelas .csv e figuras .png em ./saidas/ (ao lado deste script).

ATENÇÃO: o corpus é simulado com tópicos e sentimento conhecidos por
construção. Nenhum número gerado aqui é evidência sobre debates reais,
e nenhuma saída se refere a pessoas: a unidade é o documento e o agregado.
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

# ----------------------------------------------------------------------
# 1) Vocabulário simulado: 4 temas, sentimento positivo/negativo, neutro
# ----------------------------------------------------------------------
TEMAS = {
    "saude": ["hospital", "vacina", "atendimento", "leitos", "medicamento",
              "prevencao", "clinica", "urgencia", "saneamento", "doenca",
              "tratamento", "profissionais_saude"],
    "educacao": ["escola", "professores", "alunos", "ensino", "curriculo",
                 "universidade", "bolsas", "aprendizagem", "merenda",
                 "biblioteca", "formacao", "aulas"],
    "infraestrutura": ["estrada", "ponte", "transporte", "obra", "saneamento_basico",
                       "energia", "porto", "ferrovia", "pavimentacao",
                       "iluminacao", "drenagem", "mobilidade"],
    "tributacao": ["imposto", "aliquota", "arrecadacao", "fiscal", "contribuinte",
                   "isencao", "tributo", "orcamento", "receita", "desoneracao",
                   "base_calculo", "fiscalizacao"],
}
TERMOS_POS = ["avanco", "beneficio", "melhoria", "apoio", "eficiente", "positivo",
              "progresso", "solucao", "qualidade", "investimento_eficaz",
              "resultado_bom", "aprovacao"]
TERMOS_NEG = ["prejuizo", "crise", "falha", "risco", "ineficiente", "negativo",
              "retrocesso", "problema", "custo_alto", "dano", "rejeicao",
              "inseguranca"]
TERMOS_NEUTROS = ["proposta", "artigo", "comissao", "sessao", "relatorio",
                  "debate", "texto", "pauta", "analise", "documento"]

vocabulario = (
    [t for termos in TEMAS.values() for t in termos]
    + TERMOS_POS + TERMOS_NEG + TERMOS_NEUTROS
)
indice_termo = {t: i for i, t in enumerate(vocabulario)}
N_TERMOS = len(vocabulario)
nomes_temas = list(TEMAS.keys())

# ----------------------------------------------------------------------
# 2) Geração do corpus simulado
# ----------------------------------------------------------------------
# Verdade da simulação:
# - 72 sessões (12 por período, 6 períodos), 10 documentos por sessão.
# - Cada sessão tem um tema de pauta; documentos falam majoritariamente dele.
# - Dois blocos institucionais codificados (A/B), 5 documentos por sessão cada.
# - Polarização crescente: a distância de sentimento entre blocos aumenta
#   com o período, enquanto a média geral fica aproximadamente estável.
#   É o caso clássico em que "média estável" esconde polarização.
N_PERIODOS, SESSOES_POR_PERIODO, DOCS_POR_SESSAO = 6, 12, 10
base_tema = {"saude": 0.10, "educacao": 0.15, "infraestrutura": 0.0, "tributacao": -0.10}

registros = []
contagens = []
id_doc = 0
for periodo in range(N_PERIODOS):
    distancia_blocos = 0.15 + 0.16 * periodo  # cresce de 0,15 a 0,95
    for s in range(SESSOES_POR_PERIODO):
        cod_sessao = f"S{periodo * SESSOES_POR_PERIODO + s + 1:03d}"
        tema_sessao = nomes_temas[(periodo * SESSOES_POR_PERIODO + s) % len(nomes_temas)]
        for d in range(DOCS_POR_SESSAO):
            id_doc += 1
            bloco = "bloco_A" if d < DOCS_POR_SESSAO // 2 else "bloco_B"
            sinal_bloco = 1.0 if bloco == "bloco_A" else -1.0
            # Tema do documento: 80% tema da sessão, 20% outro tema (ruído realista)
            if rng.random() < 0.80:
                tema_doc = tema_sessao
            else:
                tema_doc = nomes_temas[rng.integers(len(nomes_temas))]
            sentimento_latente = (
                base_tema[tema_sessao]
                + sinal_bloco * distancia_blocos / 2.0
                + rng.normal(0, 0.45)
            )
            if sentimento_latente > 0.25:
                rotulo = "positivo"
            elif sentimento_latente < -0.25:
                rotulo = "negativo"
            else:
                rotulo = "neutro"

            # Probabilidades de termo do documento
            prob = np.full(N_TERMOS, 0.0005)
            # Vocabulário de fundo: termos de todos os temas aparecem com
            # baixa frequência em qualquer documento (sobreposição realista).
            for termos_tema in TEMAS.values():
                for termo in termos_tema:
                    prob[indice_termo[termo]] += 0.0015
            for termo in TEMAS[tema_doc]:
                prob[indice_termo[termo]] += 0.038
            for termo in TERMOS_NEUTROS:
                prob[indice_termo[termo]] += 0.012
            intensidade = min(abs(sentimento_latente), 1.2)
            peso_sentimento = 0.004 + 0.020 * intensidade
            termos_favor = TERMOS_POS if sentimento_latente >= 0 else TERMOS_NEG
            termos_contra = TERMOS_NEG if sentimento_latente >= 0 else TERMOS_POS
            for termo in termos_favor:
                prob[indice_termo[termo]] += peso_sentimento
            for termo in termos_contra:
                prob[indice_termo[termo]] += 0.006  # menções contrárias/ironia/ruído
            prob = prob / prob.sum()

            n_tokens = int(rng.poisson(55) + 15)
            contagem = rng.multinomial(n_tokens, prob)
            contagens.append(contagem)
            registros.append(
                {
                    "id_documento": f"D{id_doc:04d}",
                    "cod_sessao": cod_sessao,
                    "periodo": periodo + 1,
                    "tema_pauta": tema_sessao,
                    "tema_documento_simulado": tema_doc,
                    "bloco_institucional": bloco,
                    "formato_debate": "sessao_debate",
                    "n_tokens": n_tokens,
                    "sentimento_latente_simulado": round(float(sentimento_latente), 4),
                    "rotulo_anotado_simulado": rotulo,
                    "origem_dado": "simulado",
                }
            )

docs = pd.DataFrame(registros)
X_contagens = np.vstack(contagens).astype(float)
docs.to_csv(PASTA_SAIDAS / "documentos_simulados.csv", index=False)

print("== Corpus simulado ==")
print(f"Documentos={len(docs)} | sessões={docs['cod_sessao'].nunique()} | "
      f"períodos={docs['periodo'].nunique()} | vocabulário={N_TERMOS} termos")
print(docs.groupby(["periodo", "rotulo_anotado_simulado"]).size().unstack(fill_value=0))
print("\nMédia do sentimento latente por período (estável) vs. desvio (crescente):")
print(
    docs.groupby("periodo")["sentimento_latente_simulado"]
    .agg(["mean", "std", "count"])
    .round(4)
    .to_string()
)

# Auditoria mínima do corpus: duplicatas, comprimento, termos frequentes
hashes = pd.util.hash_pandas_object(pd.DataFrame(X_contagens), index=False)
auditoria = pd.DataFrame(
    [
        {"checagem": "documentos_coletados", "valor": len(docs)},
        {"checagem": "documentos_duplicados_exatos", "valor": int(hashes.duplicated().sum())},
        {"checagem": "tokens_mediana", "valor": float(docs["n_tokens"].median())},
        {"checagem": "tokens_minimo", "valor": int(docs["n_tokens"].min())},
        {"checagem": "sessoes", "valor": int(docs["cod_sessao"].nunique())},
        {"checagem": "documentos_por_sessao_minimo",
         "valor": int(docs.groupby("cod_sessao").size().min())},
    ]
)
auditoria.to_csv(PASTA_SAIDAS / "auditoria_corpus.csv", index=False)
print("\n== Auditoria do corpus ==")
print(auditoria.to_string(index=False))

# ----------------------------------------------------------------------
# 3) Representação TF-IDF (manual) e vocabulário
# ----------------------------------------------------------------------
def tfidf_ajustar(contagens_treino):
    """Aprende IDF no treino. Deve ser chamado só com dados de treino."""
    n_docs = contagens_treino.shape[0]
    freq_docs = (contagens_treino > 0).sum(axis=0)
    idf = np.log((1 + n_docs) / (1 + freq_docs)) + 1.0
    return idf, freq_docs


def tfidf_transformar(contagens_mat, idf):
    tf = contagens_mat / np.maximum(contagens_mat.sum(axis=1, keepdims=True), 1)
    matriz = tf * idf
    normas = np.linalg.norm(matriz, axis=1, keepdims=True)
    return matriz / np.maximum(normas, 1e-12)


idf_total, freq_docs_total = tfidf_ajustar(X_contagens)
X_tfidf = tfidf_transformar(X_contagens, idf_total)

pd.DataFrame(
    {"termo": vocabulario, "freq_documentos": freq_docs_total.astype(int), "idf": idf_total}
).sort_values("freq_documentos", ascending=False).to_csv(
    PASTA_SAIDAS / "vocabulario.csv", index=False
)

# ----------------------------------------------------------------------
# 4) Redução de dimensionalidade: decomposição em valores singulares
# ----------------------------------------------------------------------
U, S, Vt = np.linalg.svd(X_tfidf, full_matrices=False)
variancia_explicada = S**2 / (S**2).sum()
componentes = pd.DataFrame(
    {
        "componente": np.arange(1, 16),
        "variancia_explicada": variancia_explicada[:15],
        "variancia_acumulada": np.cumsum(variancia_explicada[:15]),
    }
)
componentes.to_csv(PASTA_SAIDAS / "svd_variancia.csv", index=False)

linhas_cargas = []
for c in range(6):
    ordem = np.argsort(Vt[c])[::-1]
    for pos in list(ordem[:6]) + list(ordem[-6:]):
        linhas_cargas.append(
            {"componente": c + 1, "termo": vocabulario[pos], "carga": Vt[c, pos],
             "polo": "positivo" if Vt[c, pos] >= 0 else "negativo"}
        )
pd.DataFrame(linhas_cargas).to_csv(PASTA_SAIDAS / "svd_termos_componentes.csv", index=False)

print("\n== Redução por decomposição em valores singulares ==")
print(componentes.round(4).to_string(index=False))
print("Componentes têm polos opostos: interpretar os dois extremos de termos.")

fig, ax = plt.subplots(figsize=(8, 4.5))
ax.bar(componentes["componente"], componentes["variancia_explicada"])
ax.plot(componentes["componente"], componentes["variancia_acumulada"],
        color="tab:red", marker="o", ms=4, label="acumulada")
ax.set_xlabel("Componente")
ax.set_ylabel("Variância explicada")
ax.set_title("Variância explicada por componente (TF-IDF simulado)")
ax.legend()
ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(PASTA_SAIDAS / "fig_svd_variancia.png", dpi=150)
plt.close(fig)

# ----------------------------------------------------------------------
# 5) Tópicos por NMF + estabilidade (sementes, metades, grade de k)
# ----------------------------------------------------------------------
def nmf(matriz, k, semente, iteracoes=300):
    """Fatoração de matriz não negativa por atualizações multiplicativas."""
    gerador = np.random.default_rng(semente)
    n, m = matriz.shape
    W = gerador.random((n, k)) * 0.1 + 0.01
    H = gerador.random((k, m)) * 0.1 + 0.01
    for _ in range(iteracoes):
        H *= (W.T @ matriz) / np.maximum(W.T @ W @ H, 1e-12)
        W *= (matriz @ H.T) / np.maximum(W @ H @ H.T, 1e-12)
    # Normaliza linhas de H (tópicos comparáveis) e absorve a escala em W
    normas = np.linalg.norm(H, axis=1, keepdims=True)
    H = H / np.maximum(normas, 1e-12)
    W = W * normas.T
    erro = np.linalg.norm(matriz - W @ H) / np.linalg.norm(matriz)
    return W, H, erro


def termos_principais(H, n_termos=10):
    return [
        [vocabulario[i] for i in np.argsort(H[t])[::-1][:n_termos]]
        for t in range(H.shape[0])
    ]


def alinhar_topicos(H_ref, H_outra):
    """Alinha tópicos de H_outra aos de H_ref por similaridade de cosseno (guloso)."""
    sim = H_ref @ H_outra.T  # linhas já normalizadas
    pares = []
    usados_ref, usados_outra = set(), set()
    candidatos = sorted(
        [(sim[i, j], i, j) for i in range(sim.shape[0]) for j in range(sim.shape[1])],
        reverse=True,
    )
    for valor, i, j in candidatos:
        if i not in usados_ref and j not in usados_outra:
            pares.append((i, j, float(valor)))
            usados_ref.add(i)
            usados_outra.add(j)
    return sorted(pares)


def jaccard(a, b):
    a, b = set(a), set(b)
    return len(a & b) / len(a | b) if a | b else 0.0


def coerencia_npmi(H, contagens_mat, n_termos=10):
    """Coerência média (NPMI) dos termos principais, por coocorrência em documentos."""
    binaria = (contagens_mat > 0).astype(float)
    n_docs = binaria.shape[0]
    prob_termo = binaria.mean(axis=0)
    valores = []
    for t in range(H.shape[0]):
        idx = np.argsort(H[t])[::-1][:n_termos]
        for a_pos in range(len(idx)):
            for b_pos in range(a_pos + 1, len(idx)):
                a, b = idx[a_pos], idx[b_pos]
                p_ab = (binaria[:, a] * binaria[:, b]).mean()
                if p_ab <= 0:
                    valores.append(-1.0)
                    continue
                pmi = np.log(p_ab / (prob_termo[a] * prob_termo[b]))
                valores.append(pmi / (-np.log(p_ab)))
    return float(np.mean(valores)) if valores else np.nan


# Grade de k: coerência + erro de reconstrução (nenhum critério decide sozinho)
linhas_k = []
for k in [3, 4, 5, 6, 8]:
    W_k, H_k, erro_k = nmf(X_tfidf, k, semente=SEMENTE)
    linhas_k.append(
        {"k_topicos": k, "erro_reconstrucao_relativo": erro_k,
         "coerencia_npmi_media": coerencia_npmi(H_k, X_contagens)}
    )
selecao_k = pd.DataFrame(linhas_k)
selecao_k.to_csv(PASTA_SAIDAS / "selecao_k_topicos.csv", index=False)
print("\n== Grade de k (tópicos) ==")
print(selecao_k.round(4).to_string(index=False))

K_TOPICOS = 4  # coerente com a estrutura simulada; em corpus real, decisão registrada
W_ref, H_ref, erro_ref = nmf(X_tfidf, K_TOPICOS, semente=SEMENTE)
top_termos_ref = termos_principais(H_ref)

linhas_topicos = []
for t in range(K_TOPICOS):
    for ordem_termo, termo in enumerate(top_termos_ref[t], start=1):
        linhas_topicos.append(
            {"topico": t + 1, "ordem": ordem_termo, "termo": termo,
             "peso": H_ref[t, indice_termo[termo]]}
        )
pd.DataFrame(linhas_topicos).to_csv(PASTA_SAIDAS / "topicos_termos.csv", index=False)
print("\n== Tópicos (solução de referência) ==")
for t, termos in enumerate(top_termos_ref, start=1):
    print(f"Tópico {t}: {', '.join(termos)}")

# Estabilidade entre sementes
linhas_estabilidade = []
for semente in [SEMENTE + 11, SEMENTE + 22, SEMENTE + 33, SEMENTE + 44]:
    _, H_s, _ = nmf(X_tfidf, K_TOPICOS, semente=semente)
    top_s = termos_principais(H_s)
    for i, j, sim in alinhar_topicos(H_ref, H_s):
        linhas_estabilidade.append(
            {"comparacao": f"semente_{semente}", "topico_referencia": i + 1,
             "topico_comparado": j + 1, "similaridade_cosseno": sim,
             "jaccard_10_termos": jaccard(top_termos_ref[i], top_s[j])}
        )

# Estabilidade entre metades do corpus divididas por sessão
sessoes_unicas = docs["cod_sessao"].unique()
rng_metades = np.random.default_rng(SEMENTE + 5)
sessoes_embaralhadas = rng_metades.permutation(sessoes_unicas)
metade_a = set(sessoes_embaralhadas[: len(sessoes_unicas) // 2])
mascara_a = docs["cod_sessao"].isin(metade_a).values
_, H_a, _ = nmf(X_tfidf[mascara_a], K_TOPICOS, semente=SEMENTE)
_, H_b, _ = nmf(X_tfidf[~mascara_a], K_TOPICOS, semente=SEMENTE)
top_a, top_b = termos_principais(H_a), termos_principais(H_b)
for i, j, sim in alinhar_topicos(H_a, H_b):
    linhas_estabilidade.append(
        {"comparacao": "metades_por_sessao", "topico_referencia": i + 1,
         "topico_comparado": j + 1, "similaridade_cosseno": sim,
         "jaccard_10_termos": jaccard(top_a[i], top_b[j])}
    )

estabilidade = pd.DataFrame(linhas_estabilidade)
estabilidade.to_csv(PASTA_SAIDAS / "estabilidade_topicos.csv", index=False)
print("\n== Estabilidade de tópicos ==")
print(
    estabilidade.groupby("comparacao")[["similaridade_cosseno", "jaccard_10_termos"]]
    .mean().round(4).to_string()
)
print("Tópico só ganha interpretação temática com estabilidade + leitura de documentos.")

fig, ax = plt.subplots(figsize=(9, 4.5))
resumo_estab = estabilidade.groupby("comparacao")[
    ["similaridade_cosseno", "jaccard_10_termos"]
].mean()
resumo_estab.plot(kind="bar", ax=ax)
ax.set_ylabel("Média entre tópicos alinhados")
ax.set_title("Estabilidade de tópicos: sementes e metades por sessão (simulado)")
ax.set_ylim(0, 1.05)
ax.grid(axis="y", alpha=0.3)
plt.setp(ax.get_xticklabels(), rotation=20, ha="right")
fig.tight_layout()
fig.savefig(PASTA_SAIDAS / "fig_estabilidade_topicos.png", dpi=150)
plt.close(fig)

# Composição temática por período (participação média dos tópicos)
pesos_docs = W_ref / np.maximum(W_ref.sum(axis=1, keepdims=True), 1e-12)
composicao = pd.DataFrame(pesos_docs, columns=[f"topico_{t+1}" for t in range(K_TOPICOS)])
composicao["periodo"] = docs["periodo"].values
composicao_periodo = composicao.groupby("periodo").mean().reset_index()
composicao_periodo.to_csv(PASTA_SAIDAS / "composicao_topicos_periodo.csv", index=False)

# ----------------------------------------------------------------------
# 6) Sentimento: léxico (linha de base) e classificador linear
# ----------------------------------------------------------------------
idx_pos = [indice_termo[t] for t in TERMOS_POS]
idx_neg = [indice_termo[t] for t in TERMOS_NEG]
cont_pos = X_contagens[:, idx_pos].sum(axis=1)
cont_neg = X_contagens[:, idx_neg].sum(axis=1)
escore_lexico = (cont_pos - cont_neg) / np.maximum(cont_pos + cont_neg, 1)
docs["escore_lexico"] = escore_lexico

CLASSES = ["negativo", "neutro", "positivo"]
y = np.array([CLASSES.index(r) for r in docs["rotulo_anotado_simulado"]])


def metricas_classificacao(y_real, y_pred, prob=None):
    """Acurácia, acurácia balanceada, macro-F1, F1 por classe e Brier."""
    n_classes = len(CLASSES)
    matriz = np.zeros((n_classes, n_classes), dtype=int)
    for real, pred in zip(y_real, y_pred):
        matriz[real, pred] += 1
    precisao, revocacao, f1 = [], [], []
    for c in range(n_classes):
        tp = matriz[c, c]
        precisao.append(tp / matriz[:, c].sum() if matriz[:, c].sum() else 0.0)
        revocacao.append(tp / matriz[c, :].sum() if matriz[c, :].sum() else 0.0)
        f1.append(
            2 * precisao[-1] * revocacao[-1] / (precisao[-1] + revocacao[-1])
            if (precisao[-1] + revocacao[-1]) > 0 else 0.0
        )
    resultado = {
        "acuracia": float((y_real == y_pred).mean()),
        "acuracia_balanceada": float(np.mean(revocacao)),
        "macro_f1": float(np.mean(f1)),
        "f1_negativo": f1[0], "f1_neutro": f1[1], "f1_positivo": f1[2],
        "matriz_confusao": matriz,
    }
    if prob is not None:
        one_hot = np.eye(n_classes)[y_real]
        resultado["brier"] = float(((prob - one_hot) ** 2).sum(axis=1).mean())
    return resultado


# Linha de base por léxico com limiares declarados
pred_lexico = np.where(escore_lexico > 0.15, 2, np.where(escore_lexico < -0.15, 0, 1))
met_lexico = metricas_classificacao(y, pred_lexico)
print("\n== Linha de base: léxico (avaliação no corpus inteiro, apenas referência) ==")
print({k: round(v, 4) for k, v in met_lexico.items() if k != "matriz_confusao"})


def treinar_softmax(X_treino, y_treino, iteracoes=600, taxa=0.5, l2=1e-3):
    """Regressão softmax por gradiente descendente em lote (numpy puro)."""
    n, d = X_treino.shape
    n_classes = len(CLASSES)
    W = np.zeros((d, n_classes))
    b = np.zeros(n_classes)
    one_hot = np.eye(n_classes)[y_treino]
    for _ in range(iteracoes):
        logits = X_treino @ W + b
        logits -= logits.max(axis=1, keepdims=True)
        exp_logits = np.exp(logits)
        prob = exp_logits / exp_logits.sum(axis=1, keepdims=True)
        grad_W = X_treino.T @ (prob - one_hot) / n + l2 * W
        grad_b = (prob - one_hot).mean(axis=0)
        W -= taxa * grad_W
        b -= taxa * grad_b
    return W, b


def prever_softmax(X_mat, W, b):
    logits = X_mat @ W + b
    logits -= logits.max(axis=1, keepdims=True)
    exp_logits = np.exp(logits)
    return exp_logits / exp_logits.sum(axis=1, keepdims=True)


N_COMPONENTES = 15


def pipeline_treino_teste(idx_treino, idx_teste):
    """TF-IDF e redução ajustados SÓ no treino; teste é projetado."""
    idf_treino, _ = tfidf_ajustar(X_contagens[idx_treino])
    Xtr_tfidf = tfidf_transformar(X_contagens[idx_treino], idf_treino)
    Xte_tfidf = tfidf_transformar(X_contagens[idx_teste], idf_treino)
    U_tr, S_tr, Vt_tr = np.linalg.svd(Xtr_tfidf, full_matrices=False)
    Z_tr = U_tr[:, :N_COMPONENTES] * S_tr[:N_COMPONENTES]
    Z_te = Xte_tfidf @ Vt_tr[:N_COMPONENTES].T
    media_z, desvio_z = Z_tr.mean(axis=0), Z_tr.std(axis=0) + 1e-9
    Z_tr = (Z_tr - media_z) / desvio_z
    Z_te = (Z_te - media_z) / desvio_z
    W_modelo, b_modelo = treinar_softmax(Z_tr, y[idx_treino])
    return prever_softmax(Z_te, W_modelo, b_modelo)


# --- Validação agrupada por sessão (5 dobras) ---
# Sessões são sorteadas dentro de cada período para equilibrar as dobras;
# documentos da mesma sessão nunca ficam em lados opostos.
rng_dobras = np.random.default_rng(SEMENTE + 7)
dobra_da_sessao = {}
for periodo in sorted(docs["periodo"].unique()):
    sessoes_periodo = docs.loc[docs["periodo"] == periodo, "cod_sessao"].unique()
    for i, sessao in enumerate(rng_dobras.permutation(sessoes_periodo)):
        dobra_da_sessao[sessao] = i % 5
docs["dobra_validacao"] = docs["cod_sessao"].map(dobra_da_sessao)

prob_oof = np.zeros((len(docs), len(CLASSES)))
for dobra in range(5):
    idx_teste = np.where(docs["dobra_validacao"].values == dobra)[0]
    idx_treino = np.where(docs["dobra_validacao"].values != dobra)[0]
    prob_oof[idx_teste] = pipeline_treino_teste(idx_treino, idx_teste)

pred_oof = prob_oof.argmax(axis=1)
met_agrupada = metricas_classificacao(y, pred_oof, prob_oof)

# --- Validação temporal: treino nos períodos 1-4, teste nos períodos 5-6 ---
idx_treino_t = np.where(docs["periodo"].values <= 4)[0]
idx_teste_t = np.where(docs["periodo"].values >= 5)[0]
prob_temporal = pipeline_treino_teste(idx_treino_t, idx_teste_t)
met_temporal = metricas_classificacao(
    y[idx_teste_t], prob_temporal.argmax(axis=1), prob_temporal
)

# --- Validação por tema retido (generalização para tema não visto) ---
linhas_validacao = [
    {"esquema": "lexico_referencia_corpus_inteiro", **{
        k: v for k, v in met_lexico.items() if k != "matriz_confusao"}},
    {"esquema": "agrupada_por_sessao_5_dobras_oof", **{
        k: v for k, v in met_agrupada.items() if k != "matriz_confusao"}},
    {"esquema": "temporal_treino_periodos_1a4_teste_5a6", **{
        k: v for k, v in met_temporal.items() if k != "matriz_confusao"}},
]
for tema in nomes_temas:
    idx_teste = np.where(docs["tema_pauta"].values == tema)[0]
    idx_treino = np.where(docs["tema_pauta"].values != tema)[0]
    prob_tema = pipeline_treino_teste(idx_treino, idx_teste)
    met_tema = metricas_classificacao(y[idx_teste], prob_tema.argmax(axis=1), prob_tema)
    linhas_validacao.append(
        {"esquema": f"tema_retido_{tema}",
         **{k: v for k, v in met_tema.items() if k != "matriz_confusao"}}
    )

validacao = pd.DataFrame(linhas_validacao)
validacao.to_csv(PASTA_SAIDAS / "validacao_modelos.csv", index=False)
print("\n== Validação do sentimento (estrutura respeitada) ==")
print(validacao.round(4).to_string(index=False))
print("Validação aleatória por documento não é usada: vazaria sessão/pauta.")

matriz_oof = pd.DataFrame(
    met_agrupada["matriz_confusao"],
    index=[f"real_{c}" for c in CLASSES],
    columns=[f"previsto_{c}" for c in CLASSES],
)
matriz_oof.to_csv(PASTA_SAIDAS / "matriz_confusao_oof.csv")
print("\nMatriz de confusão (validação agrupada por sessão):")
print(matriz_oof.to_string())

fig, ax = plt.subplots(figsize=(6, 5))
imagem = ax.imshow(met_agrupada["matriz_confusao"], cmap="Blues")
ax.set_xticks(range(3), CLASSES)
ax.set_yticks(range(3), CLASSES)
ax.set_xlabel("Previsto")
ax.set_ylabel("Real (anotado simulado)")
ax.set_title("Matriz de confusão — validação por sessão (simulado)")
for i in range(3):
    for j in range(3):
        ax.text(j, i, str(met_agrupada["matriz_confusao"][i, j]),
                ha="center", va="center")
fig.colorbar(imagem, ax=ax, shrink=0.85)
fig.tight_layout()
fig.savefig(PASTA_SAIDAS / "fig_matriz_confusao.png", dpi=150)
plt.close(fig)

# Calibração do escore (classe positivo) nas previsões fora da dobra
prob_positivo = prob_oof[:, 2]
real_positivo = (y == 2).astype(float)
linhas_calibracao = []
ece = 0.0
for limite_inf in np.arange(0, 1, 0.1):
    mascara = (prob_positivo >= limite_inf) & (prob_positivo < limite_inf + 0.1)
    if mascara.sum() == 0:
        continue
    prob_media = prob_positivo[mascara].mean()
    freq_real = real_positivo[mascara].mean()
    ece += mascara.mean() * abs(prob_media - freq_real)
    linhas_calibracao.append(
        {"faixa_probabilidade": f"{limite_inf:.1f}-{limite_inf + 0.1:.1f}",
         "n": int(mascara.sum()), "prob_media_prevista": prob_media,
         "frequencia_real_positivo": freq_real}
    )
calibracao = pd.DataFrame(linhas_calibracao)
calibracao["erro_calibracao_esperado"] = ece
calibracao.to_csv(PASTA_SAIDAS / "calibracao.csv", index=False)
print(f"\nErro de calibração esperado (positivo, OOF): {ece:.4f}")

# Escore contínuo fora da dobra: alimenta os índices de polarização
docs["escore_modelo_oof"] = prob_oof[:, 2] - prob_oof[:, 0]
docs["classe_prevista_oof"] = [CLASSES[i] for i in pred_oof]
docs.to_csv(PASTA_SAIDAS / "documentos_com_escores.csv", index=False)

# ----------------------------------------------------------------------
# 7) Polarização agregada com bootstrap de sessões
# ----------------------------------------------------------------------
def coef_bimodalidade(x):
    x = np.asarray(x, dtype=float)
    if len(x) < 4 or x.std() == 0:
        return np.nan
    assimetria = (((x - x.mean()) / x.std()) ** 3).mean()
    curtose = (((x - x.mean()) / x.std()) ** 4).mean()
    return float((assimetria**2 + 1) / curtose) if curtose > 0 else np.nan


def indices_polarizacao(df):
    escore = df["escore_modelo_oof"].values
    mediana_a = df.loc[df["bloco_institucional"] == "bloco_A", "escore_modelo_oof"].median()
    mediana_b = df.loc[df["bloco_institucional"] == "bloco_B", "escore_modelo_oof"].median()
    return {
        "n_documentos": len(df),
        "n_sessoes": df["cod_sessao"].nunique(),
        "sentimento_medio": float(escore.mean()),
        "sentimento_mediano": float(np.median(escore)),
        "desvio_padrao": float(escore.std(ddof=1)),
        "amplitude_interquartilica": float(np.percentile(escore, 75) - np.percentile(escore, 25)),
        "prop_extremo_positivo": float((escore > 0.5).mean()),
        "prop_extremo_negativo": float((escore < -0.5).mean()),
        "coef_bimodalidade": coef_bimodalidade(escore),
        "distancia_medianas_entre_blocos": float(abs(mediana_a - mediana_b)),
    }


def bootstrap_sessoes(df, repeticoes=500, semente=SEMENTE + 9):
    """Intervalos reamostrando sessões inteiras (não documentos isolados)."""
    gerador = np.random.default_rng(semente)
    sessoes = df["cod_sessao"].unique()
    por_sessao = {s: df[df["cod_sessao"] == s] for s in sessoes}
    valores = {"desvio_padrao": [], "prop_extremos_total": [],
               "distancia_medianas_entre_blocos": []}
    for _ in range(repeticoes):
        sorteio = gerador.choice(sessoes, size=len(sessoes), replace=True)
        amostra = pd.concat([por_sessao[s] for s in sorteio], ignore_index=True)
        idx = indices_polarizacao(amostra)
        valores["desvio_padrao"].append(idx["desvio_padrao"])
        valores["prop_extremos_total"].append(
            idx["prop_extremo_positivo"] + idx["prop_extremo_negativo"]
        )
        valores["distancia_medianas_entre_blocos"].append(
            idx["distancia_medianas_entre_blocos"]
        )
    return {
        nome: (float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5)))
        for nome, v in valores.items()
    }


linhas_polarizacao = []
for periodo, grupo in docs.groupby("periodo"):
    idx = indices_polarizacao(grupo)
    intervalos = bootstrap_sessoes(grupo)
    idx["periodo"] = periodo
    idx["prop_extremos_total"] = idx["prop_extremo_positivo"] + idx["prop_extremo_negativo"]
    for nome, (inf, sup) in intervalos.items():
        idx[f"{nome}_ic95_inferior"] = inf
        idx[f"{nome}_ic95_superior"] = sup
    linhas_polarizacao.append(idx)

polarizacao = pd.DataFrame(linhas_polarizacao).sort_values("periodo")
polarizacao.to_csv(PASTA_SAIDAS / "polarizacao_periodo.csv", index=False)
print("\n== Polarização por período (escore fora da dobra; IC por bootstrap de sessões) ==")
print(
    polarizacao[
        ["periodo", "n_documentos", "n_sessoes", "sentimento_medio", "desvio_padrao",
         "prop_extremos_total", "coef_bimodalidade", "distancia_medianas_entre_blocos"]
    ].round(4).to_string(index=False)
)
print(
    "Leitura esperada na simulação: média aproximadamente estável com dispersão,\n"
    "extremos e distância entre blocos crescentes — polarização sem mudança de média."
)

# Polarização por período x tema (agregados menores: interpretar com o n ao lado)
linhas_pt = []
for (periodo, tema), grupo in docs.groupby(["periodo", "tema_pauta"]):
    idx = indices_polarizacao(grupo)
    idx.update({"periodo": periodo, "tema_pauta": tema})
    linhas_pt.append(idx)
polarizacao_tema = pd.DataFrame(linhas_pt).sort_values(["periodo", "tema_pauta"])
polarizacao_tema.to_csv(PASTA_SAIDAS / "polarizacao_periodo_tema.csv", index=False)

# Figuras de polarização
fig, eixos = plt.subplots(1, 2, figsize=(11, 4.5))
dados_box = [docs.loc[docs["periodo"] == p, "escore_modelo_oof"] for p in sorted(docs["periodo"].unique())]
eixos[0].boxplot(dados_box, labels=sorted(docs["periodo"].unique()))
eixos[0].axhline(0, color="gray", lw=1)
eixos[0].set_xlabel("Período")
eixos[0].set_ylabel("Escore de sentimento (OOF)")
eixos[0].set_title("Distribuição do sentimento por período")
eixos[0].grid(alpha=0.3)

eixos[1].plot(polarizacao["periodo"], polarizacao["sentimento_medio"],
              marker="o", label="média")
eixos[1].plot(polarizacao["periodo"], polarizacao["desvio_padrao"],
              marker="s", label="desvio-padrão")
eixos[1].fill_between(
    polarizacao["periodo"],
    polarizacao["desvio_padrao_ic95_inferior"],
    polarizacao["desvio_padrao_ic95_superior"],
    alpha=0.25, label="IC95% desvio (bootstrap sessões)",
)
eixos[1].plot(polarizacao["periodo"], polarizacao["prop_extremos_total"],
              marker="^", label="proporção nos extremos")
eixos[1].plot(polarizacao["periodo"], polarizacao["distancia_medianas_entre_blocos"],
              marker="d", label="distância entre blocos")
eixos[1].set_xlabel("Período")
eixos[1].set_title("Nível vs. polarização (simulado)")
eixos[1].legend(fontsize=8)
eixos[1].grid(alpha=0.3)
fig.tight_layout()
fig.savefig(PASTA_SAIDAS / "fig_polarizacao_periodo.png", dpi=150)
plt.close(fig)

print(f"\nConcluído. Tabelas e figuras em: {PASTA_SAIDAS}")
for arquivo in sorted(PASTA_SAIDAS.iterdir()):
    print(f" - {arquivo.name}")
