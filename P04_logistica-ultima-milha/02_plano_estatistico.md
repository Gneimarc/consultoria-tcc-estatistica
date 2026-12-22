# P04 — Atrasos e sinistralidade em logística urbana / última milha
## 02 · Plano estatístico

**Estimandos:** (a) distribuição condicional do atraso de entrega (não só a média: mediana, quantis altos e P(fora do SLA)) dado o planejamento da rota e o contexto do dia; (b) taxa de sinistro por exposição e severidade condicional. Desenho observacional: estimandos preditivos/descritivos ajustados, sem reivindicação causal para intervenções não randomizadas.

---

## 1. Desenho observacional e validação

- **Tipo:** coorte de tentativas de entrega em janela de 12 meses (mínimo para capturar sazonalidade anual; 24 meses preferível para separar tendência de sazonalidade).
- **Unidade:** tentativa de entrega; insucessos mantidos como desfecho concorrente (taxa própria), nunca excluídos silenciosamente.
- **Validação principal — temporal:** treino nos meses iniciais, teste nos 2–3 meses finais, sem embaralhar. É a validação que imita o uso real (prever o próximo período, possivelmente em outra estação).
- **Validação complementar — agrupada:** *group k-fold* por rota (e, separadamente, por condutor) para responder "o modelo generaliza para rota/condutor novo?". Reportar as duas; divergência grande entre elas é achado, não inconveniente.
- **Pré-processamento dentro do treino:** imputação, winsorização, codificação de categorias e qualquer estatística de histórico (ex.: taxa prévia da zona) calculados só com passado disponível no instante de predição (*expanding window*), nunca com a base inteira.
- **Instantâneo de predição declarado:** planejamento (antes da saída) vs. acompanhamento (durante a rota). Conjuntos de X diferentes; resultados não comparáveis entre si.

## 2. Hipóteses e testes

| # | Hipótese | Abordagem | Leitura |
|---|---|---|---|
| H1 | Parcela relevante da variância do atraso está entre rota-dias e condutores (não é ruído por entrega) | Componentes de variância / ICC em modelo misto | Onde intervir: planejamento de rota e escala vs. execução por parada |
| H2 | Chuva e pico de calendário aumentam atraso e sua cauda, além do mix de rotas | Coeficientes ajustados + efeito no p90 (regressão quantílica) | Dimensionamento de janela e de frota em dias críticos |
| H3 | Janelas prometidas mais estreitas elevam P(fora do SLA) sem reduzir o atraso absoluto na mesma proporção | Modelo binário de SLA vs. modelo contínuo de atraso | Promessa comercial vs. capacidade operacional |
| H4 | Taxa de sinistro varia por tipo de zona/horário/valor após ajuste por exposição | Poisson/binomial negativo com offset de exposição; ou logístico com calibração | Segmentação de risco para prevenção e seguro |
| H5 | Outliers de atraso são predominantemente eventos operacionais reais agrupados (rota-dia), não erros isolados | Classificação auditada + concentração dos extremos por rota-dia | Justifica robustez em vez de exclusão |

- **Incerteza:** erros-padrão agrupados por rota-dia (ou bootstrap por rota-dia/condutor) em todos os coeficientes e métricas; IC para ICC e componentes de variância por bootstrap paramétrico ou por agrupamento.
- **Multiplicidade:** hipóteses confirmatórias limitadas à tabela; rankings de CD/condutor são descritivos ajustados, com intervalos — não testes par a par.

## 3. Modelos

### 3.1 Atraso (Y1)

1. **Modelo misto linear (referência interpretável):** atraso transformado — `log1p(atraso_truncado)` ou raiz — ou atraso com sinal, conforme diagnóstico; efeitos fixos de rota/zona, janela, carga, calendário (dia da semana, feriado, harmônicos de Fourier anuais e semanais) e clima; **interceptos aleatórios cruzados** de condutor e rota (e rota-dia quando identificável). Reportar componentes de variância, ICC e efeitos aleatórios encolhidos com incerteza.
2. **Alternativas de distribuição:** gama com ligação log para atraso positivo truncado; modelo em duas partes (*hurdle*): P(atraso > 0) × magnitude dado atraso > 0 — útil porque "chegar no prazo" e "quanto atrasar" têm determinantes distintos.
3. **Regressão quantílica (p50, p80, p90/p95):** a cauda é o objeto do SLA; coeficientes podem diferir fortemente da média (chuva afeta pouco a mediana e muito o p95).
4. **Modelo binário de SLA:** logístico (misto, se viável) para P(fora da janela/limiar), avaliado por calibração — sustenta promessa de janela e multa esperada.
5. **ML de referência (gradient boosting):** teto preditivo com as mesmas divisões temporal/agrupada; se o ganho for marginal, manter o modelo misto interpretável. Sem vazamento de rota-dia, o ganho real costuma ser bem menor que o aparente em validação aleatória.

**Sazonalidade:** dia da semana e feriado como fatores; ciclo anual por pares seno/cosseno (2–3 harmônicos) ou fator mensal se houver ≥ 24 meses; tendência linear/piecewise separada da sazonalidade; interação pré-especificada chuva × período de pico apenas se houver hipótese. Resíduos agregados por dia checados por autocorrelação (ACF) — dependência temporal residual indica choque comum não modelado.

**Outliers:** classificação prévia (erro de registro × evento real); estimação robusta (Huber / quantílica / distribuição de cauda pesada) como análise principal ou de sensibilidade; reportar resultados com e sem extremos classificados como erro, nunca apagar evento real sem declarar. Winsorização, se usada, com limites do treino e sensibilidade reportada.

### 3.2 Sinistralidade (Y2)

1. **Frequência:** contagem de sinistros por rota-dia/semana-zona com **offset log(exposição)** (entregas ou km ou valor transportado): Poisson com checagem de sobredispersão → binomial negativo se necessário. Alternativa por entrega: logístico com penalização (evento raro), avaliado por calibração e Brier, não acurácia.
2. **Zeros em excesso:** comparar Poisson/NB com hurdle/zero-inflado apenas com justificativa substantiva (segmentos sem exposição ao risco), não por ajuste automático.
3. **Severidade:** custo dado sinistro com gama/lognormal; quantis altos e custo esperado = frequência × severidade média, com IC por bootstrap agrupado. Separar tipos de ocorrência (avaria × extravio × roubo) sempre que o n permitir.
4. **Efeitos aleatórios** de zona/rota e CD na frequência, com encolhimento: zona com 200 entregas e 1 sinistro não é "0,5% de risco" comparável a zona com 50.000 entregas.

## 4. Métricas de avaliação

| Desfecho | Métricas | Observações |
|---|---|---|
| Atraso contínuo | MAE, RMSE, erro mediano; cobertura de intervalos de predição; erro nos quantis (pinball loss p80/p90) | RMSE sozinho premia modelo da média e pune cauda real; reportar conjunto |
| SLA binário | AUC, Brier, calibração por faixa/CD/turno; % no prazo observado vs. previsto | Calibração por segmento é o que sustenta promessa diferenciada |
| Sinistro frequência | Calibração observado/esperado por faixa e segmento; Brier/log-loss (por entrega) ou deviance (contagem) | Com evento raro, AUC modesto pode coexistir com utilidade real de segmentação |
| Severidade | Erro em quantis de custo; custo total esperado vs. realizado no teste | Cauda domina o custo; média sem IC é enganosa |
| Estabilidade | Desempenho por mês do teste e por CD; PSI das principais X entre treino/teste | Queda concentrada em mês de pico é achado operacional |

## 5. Pressupostos e checagens

- **Modelo misto:** normalidade aproximada dos efeitos aleatórios e dos resíduos na escala modelada (QQ-plot, resíduo vs. ajustado por CD/turno); homocedasticidade entre segmentos — variância maior em rota longa é esperada e pode pedir pesos ou escala log.
- **Contagem:** sobredispersão (razão deviance/gl; teste de Cameron–Trivedi ou comparação Poisson × NB), zeros observados vs. esperados.
- **Independência condicional:** após efeitos aleatórios e calendário, checar correlação residual dentro de rota-dia e autocorrelação diária; se persistir, erros agrupados/bootstrap por rota-dia em tudo.
- **Colinearidade:** paradas, km, peso total e duração planejada são quase determinísticos; VIF e estabilidade entre períodos; preferir razões substantivas (paradas/km, min/parada planejado).
- **Influência:** rota-dias extremos e CDs pequenos com alavancagem; sensibilidade deixando um CD de fora (*leave-one-CD-out*) para conclusões gerais.

## 6. Incerteza, viés e limitações

- **Confundimento de alocação:** condutores experientes recebem rotas difíceis; veículos melhores vão para zonas de risco. Efeito aleatório de condutor mede desempenho **na carteira de rotas que ele roda**, não habilidade pura. Ranking para gestão exige esse aviso e intervalos.
- **Mudanças de processo** (janela, aplicativo de baixa, política de indenização, novo CD) geram quebras; registrar datas, testar quebra e, se necessário, restringir a janela de análise ou modelar regime.
- **Subnotificação de sinistro e de insucesso** varia por CD/embarcador: diferenças entre unidades podem ser de registro, não de operação. Auditoria de completude por unidade precede qualquer ranking.
- **Erro de medição** em timestamp e clima por zona atenua coeficientes e infla resíduo; declarar fontes e granularidade.
- **Generalização:** modelo válido para a malha, mix de carga e política de janela do período; expansão para nova cidade/CD é extrapolação a ser validada, não presumida.
- **Reprodutibilidade:** semente fixa, script único (`04_roteiro_analise.py`), saídas em `saidas/`, definições congeladas e versionadas; dados simulados, quando usados, validam método — não descrevem operação real.

## 7. Plano de análise em etapas

1. Congelar definições (atraso, SLA, insucesso, sinistro, exposição) e instantâneo de predição.
2. Auditoria de qualidade: timestamps, completude por CD, classificação de outliers, quebras de processo.
3. EDA: quantis de atraso e taxas por segmento; séries diárias com calendário/clima; ICC bruto por agrupamento.
4. Divisões temporal e agrupada; pré-processamento só no treino/passado.
5. Modelo misto de atraso + quantílica da cauda + modelo de SLA; checagem de pressupostos.
6. Frequência e severidade de sinistro com exposição; calibração por segmento.
7. Comparação com ML de referência nas mesmas divisões; decisão por utilidade e interpretabilidade.
8. Tradução operacional: janelas, dimensionamento em pico/chuva, zonas prioritárias — com incerteza e limites causais.
