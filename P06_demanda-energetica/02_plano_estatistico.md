# P06 — Plano estatístico: previsão multivariada com intervalos

## 1. Estimando e desenho

**Desenho:** previsão fora da amostra (out-of-sample) de série temporal multivariada horária, com emissão diária e horizonte de 24 h. Não há aleatorização nem estimando causal: o objeto é a **distribuição preditiva** da carga líquida condicional à informação admissível na emissão, e a qualidade dessa distribuição é avaliada em dados futuros em relação a cada origem de previsão.

Para cada origem $T$ (00h do dia D) e horizonte $h \in \{1,\dots,24\}$:

$$\hat{F}_{T+h \mid T} = \text{distribuição prevista de } Y_{T+h} \text{ dado } \mathcal{I}_T$$

onde $\mathcal{I}_T$ contém apenas: histórico de carga até $T$, calendário, previsão meteorológica emitida até $T$ e estoque de GD conhecido em $T$. Qualquer variável fora de $\mathcal{I}_T$ invalida o exercício como previsão operacional.

**Alvo primário:** carga líquida horária (MW). Derivados avaliados separadamente: energia do dia (MWh), pico diário (MW e hora), rampa máxima de subida no entardecer (MW/h).

## 2. Hipóteses de trabalho (testáveis fora da amostra)

| # | Hipótese | Operacionalização |
|---|---|---|
| H1 | Modelo multivariado supera a referência sazonal ingênua (lag 168 h) em MAE no horizonte dia-seguinte | Comparação pareada por origem; diferença média de erro absoluto com IC por bootstrap em blocos (dias), respeitando dependência |
| H2 | Incluir irradiação prevista × capacidade de GD reduz o erro nas horas solares (9h–16h) e o viés do meio-dia, em relação ao mesmo modelo sem bloco GD | Ablação pré-especificada: mesmo algoritmo, mesmo protocolo, com/sem bloco de variáveis |
| H3 | Intervalos conformais por faixa horária atingem cobertura empírica próxima da nominal (80% e 95%) no teste | Cobertura observada vs. nominal, com largura média; cobertura por faixa horária, não só global |
| H4 | O erro é heterogêneo e estruturado: maior no entardecer (rampa) e em dias atípicos (feriado, onda de calor) | MAE/viés por hora e por tipo de dia; análise dos maiores erros |
| H0 de sanidade | Resíduos fora da amostra não têm viés sistemático por hora nem autocorrelação explorável simples | Viés médio por hora ≈ 0; autocorrelação residual nas defasagens 24/168 h reportada |

“Significância” aqui é secundária: o que decide é magnitude do ganho sobre a referência, estabilidade entre origens e calibração — um ganho de 0,3% instável não justifica complexidade operacional.

## 3. Modelos candidatos (do simples ao flexível, todos sob o mesmo protocolo)

| Família | Especificação de referência | Papel |
|---|---|---|
| Referências ingênuas | Persistência sazonal lag 24 h; lag 168 h (mesma hora da semana anterior); média das últimas 4 semanas na mesma hora/dia | Piso obrigatório: modelo que não bate o ingênuo não entra em produção |
| Regressão regularizada (ridge) com engenharia de características | Lags 24/48/168 h, médias móveis pré-emissão, harmônicos de Fourier (diário/semanal/anual), calendário/feriados, temperatura prevista com termos não lineares (graus de resfriamento), irradiação prevista × capacidade GD; padronização ajustada só no treino | Modelo principal interpretável; coeficientes auditáveis por bloco |
| Decomposição em componentes | Prever demanda bruta e geração GD separadamente e subtrair | Diagnóstico físico; comparar erro da soma vs. previsão direta da líquida |
| Árvores com gradiente (gradient boosting) | Mesmas características admissíveis; hiperparâmetros selecionados só na validação por origem móvel | Teto de flexibilidade; só adotar se ganho sobre o ridge for material e estável |
| Modelos clássicos de série (ARIMA/ETS com regressores) | Por hora do dia ou com sazonalidade múltipla | Referência clássica; custo de manutenção e fragilidade com feriados/GD devem ser discutidos |

Regra de seleção: **complexidade precisa pagar aluguel** em erro fora da amostra, calibração e estabilidade. O roteiro executável (`04_roteiro_analise.py`) implementa referências ingênuas + ridge com numpy/pandas, sem dependências pesadas, para que o protocolo seja auditável de ponta a ponta.

**Características — princípios:**

- Defasagens sempre ≥ horizonte (para prever o dia D inteiro a partir de 00h, o lag mínimo admissível é 24 h para a última hora do dia; usar lag 1 h “porque está na planilha” é vazamento para horizontes longos).
- Temperatura entra de forma não linear (resposta em V/U: aquecimento e resfriamento) e com defasagem térmica (média das últimas horas previstas).
- Bloco GD: irradiação prevista interagida com capacidade instalada acumulada — é essa interação que captura o aprofundamento progressivo da curva do pato; irradiação sozinha, sem o estoque, subestima a tendência.
- Feriados: indicador de feriado, ponte e véspera; feriado em dia útil não é “domingo” em magnitude para todos os segmentos — deixar o modelo estimar, com dados suficientes.

## 4. Validação: origem móvel, sem vazamento

Protocolo obrigatório (a validação aleatória é proibida neste projeto):

1. **Partição temporal em três blocos:** treino inicial → validação (seleção de modelo/hiperparâmetros e calibração de intervalos) → teste final intocado, sempre nesta ordem cronológica.
2. **Origem móvel (rolling origin):** origens diárias (ou semanais, se custo computacional exigir, declarado) ao longo da validação e do teste; a cada origem, reajustar ou atualizar o modelo apenas com dados anteriores à origem; prever as 24 h seguintes; avançar a origem.
3. **Janela:** expansível (usa todo o passado) vs. deslizante (últimos 12–24 meses). Com crescimento rápido de GD, janela deslizante ou ponderação por recência tende a reduzir viés; a escolha é empírica, feita na validação e declarada.
4. **Pré-processamento dentro do treino:** médias/desvios de padronização, imputações e seleções de variáveis recalculados em cada origem só com o passado. Normalizar a série inteira antes de partir é vazamento.
5. **Embargo:** quando características usam janelas móveis longas, garantir que nenhuma janela de treino contenha horas do período previsto.

## 5. Intervalos de previsão

Objetivo: quantis preditivos calibrados por faixa horária, não um ± global.

- **Método de referência — conformal por resíduos de validação:** coletar resíduos fora da amostra das origens de validação; para cada faixa horária (madrugada, manhã, horas solares, entardecer/pico) e nível (80%, 95%), tomar os quantis empíricos dos resíduos e somá-los à previsão pontual. Sob permutabilidade aproximada dos resíduos dentro da faixa, a cobertura marginal é garantida em amostra finita; a deriva (GD crescente, mudança de regime) enfraquece a garantia — por isso a calibração usa janela recente e a cobertura é **monitorada** no teste, não presumida.
- **Alternativas:** regressão quantílica direta (estimar P10/P50/P90) e modelos probabilísticos paramétricos; comparar por cobertura, largura e perda quantílica (pinball).
- **Avaliação de intervalo:** cobertura empírica (global e por faixa), largura média normalizada pelo nível da carga, perda quantílica nos quantis reportados e escore de intervalo. Intervalo que cobre 95% por ser largo demais é inútil; intervalo estreito com cobertura de 70% é desonesto. Reportar o par (cobertura, largura) sempre junto.
- **Coerência:** quantis não devem cruzar (P10 ≤ P50 ≤ P90 por construção/ordenação pós-ajuste); trajetória do pico derivada dos quantis horários não é o quantil do pico — declarar essa distinção se o pico for reportado com incerteza.

## 6. Métricas de avaliação

| Dimensão | Métricas | Observações |
|---|---|---|
| Erro pontual | MAE (MW), RMSE (MW), viés médio (MW e %) | Por horizonte/faixa horária e por tipo de dia; RMSE penaliza erros grandes no pico — reportar junto ao MAE, não no lugar |
| Erro relativo/escalado | sMAPE com cautela; erro escalado pela MAE da referência sazonal (MASE) | MAPE proibido como métrica principal quando a líquida cruza zero; MASE < 1 indica ganho sobre o ingênuo sazonal |
| Operacional | Erro de pico (MW e %), erro de hora do pico, erro de energia diária, erro de rampa máxima | São as grandezas da decisão; um modelo pode vencer no MAE e perder no pico |
| Intervalo | Cobertura 80%/95%, largura média, perda quantílica | Global e por faixa horária |
| Estabilidade | MAE por mês de teste; pior semana; viés por mês | Detecta deriva por GD/regime que a média esconde |

Comparações entre modelos: pareadas por origem (mesmos dias previstos), com incerteza por bootstrap em blocos de dias para a diferença de MAE — tratar 24 horas do mesmo dia como independentes subestima a incerteza da comparação.

## 7. Pressupostos, incerteza e viés

- **Não estacionariedade:** tendência de GD e de consumo, mudança de tarifa/comportamento. Mitigação: covariável de estoque de GD, janela deslizante, monitoramento de viés e recalibração periódica declarada como parte do método, não como remendo.
- **Erro da previsão meteorológica:** no exercício com dados reais, usar a previsão arquivada; se só houver meteorologia realizada, declarar que o desempenho é um limite superior e quantificar, se possível, a degradação com ruído adicionado à temperatura/irradiação em sensibilidade.
- **Contaminação do alvo:** desligamentos, manobras e falhas de telemetria não são demanda. Mascarar e excluir da avaliação (com registro), sob pena de treinar o modelo para prever defeito de medição.
- **Heterocedasticidade por hora:** variância residual maior nas horas solares e no entardecer; intervalos por faixa e, no modelo pontual, eventual ponderação por hora se o custo operacional justificar.
- **Extrapolação:** onda de calor fora do histórico de treino produz previsão fora do suporte; sinalizar origens em que covariáveis excedem o intervalo de treino e tratar a incerteza como maior, não igual.

## 8. Reprodutibilidade

Semente fixa; calendário de feriados versionado como dado de entrada; definição exata de cada característica (janela, defasagem, fonte prevista vs. realizada) em tabela; script único (`04_roteiro_analise.py`) que gera dados simulados, roda o protocolo de origem móvel e exporta tabelas/figuras para `saidas/`. Em dados reais, o mesmo script troca apenas a camada de leitura — o protocolo de validação não muda entre simulação e produção.
