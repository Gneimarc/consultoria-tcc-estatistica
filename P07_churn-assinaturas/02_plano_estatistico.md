# P07 — Churn e retenção em assinaturas digitais
## 02 · Plano estatístico

**Desenho:** coorte observacional retrospectiva (ou prospectiva, se a coleta for planejada) de episódios de assinatura, com seguimento até cancelamento voluntário, censura administrativa ou risco competitivo. Não há randomização; portanto, o plano sustenta inferência associativa e predição de risco, não efeito causal de intervenções de retenção sem desenho adicional.

---

## 1. Estimandos e hipóteses

Definir antes da análise, em ordem:

| # | Estimando | Hipótese / pergunta associada |
|---|---|---|
| E1 | `S(t)` global e por plano/canal em 30, 90, 180 e 365 dias | A retenção difere entre planos além do acaso? |
| E2 | HR ajustado de cada covariável basal (modelo de Cox) | Engajamento inicial baixo e falha de pagamento associam-se a maior risco instantâneo, ajustando por plano, preço e canal? |
| E3 | Risco acumulado `1 − S(t)` em horizontes operacionais (próximo ciclo) | Qual fração de cada perfil tende a cancelar no próximo ciclo? |
| E4 | Discriminação e calibração do escore de risco | O escore ordena bem quem cancela antes e acerta o nível absoluto de risco? |
| E5 (sensibilidade) | Incidência acumulada com churn involuntário como risco competitivo | As conclusões mudam ao separar os mecanismos de saída? |

Hipóteses devem ser direcionais quando houver justificativa substantiva (ex.: “maior engajamento nos primeiros 14 dias associa-se a menor risco”) e acompanhadas do tamanho de efeito mínimo relevante (ex.: HR ≤ 0,85 ou ≥ 1,18), para que “significância” não seja confundida com relevância gerencial.

## 2. Análise descritiva e curvas não paramétricas

1. **Fluxo da coorte:** episódios elegíveis → excluídos (com motivo) → analisados; eventos, censuras e seguimento mediano (Kaplan–Meier reverso).
2. **Kaplan–Meier** `Ŝ(t) = ∏_{t_i ≤ t} (1 − d_i / n_i)`, com intervalos de confiança (log-log), tabela de número em risco e truncamento quando `n_i` < 20 ou < 10% do inicial.
3. **Risco acumulado de Nelson–Aalen** `Ĥ(t) = Σ d_i / n_i` para visualizar picos de risco em marcos contratuais (fim do trial, renovações). A inclinação da curva é a leitura substantiva: trechos íngremes = períodos críticos.
4. **Tempo mediano até o churn** e percentis (25º, 75º) quando atingidos; se `S(t)` não cruza 0,5, declarar “mediana não atingida no seguimento” em vez de extrapolar.
5. **Teste log-rank** para igualdade de curvas entre grupos (plano, canal), com a ressalva de que ele pondera todo o seguimento; se as curvas se cruzam, complementar com comparação em horizontes fixos e/ou log-rank ponderado, declarando a escolha.

## 3. Modelo principal: Cox de riscos proporcionais

`h(t | X) = h_0(t) · exp(β₁X₁ + … + β_pX_p)`

- **Estimação:** verossimilhança parcial, tratamento de empates por Efron (preferencial) ou Breslow (declarar); erros-padrão robustos agrupados por assinante se houver episódios repetidos.
- **Seleção de covariáveis:** por relevância substantiva e grafo causal simples (DAG) desenhado antes, não por *stepwise* automático. Evitar ajustar por mediadores quando o objetivo é o efeito total (ex.: não ajustar “engajamento no mês 3” ao estimar o efeito do canal de aquisição) e evitar colisores (ex.: condicionar em “abriu ticket e foi respondido”).
- **Forma funcional:** contínuas avaliadas com splines cúbicas restritas ou categorização apenas para exibição; testar não linearidade de preço e engajamento. Não dicotomizar variáveis contínuas no modelo principal — perde-se informação e cria-se um corte arbitrário difícil de defender.
- **Interações pré-especificadas (no máximo poucas):** plano × engajamento inicial; desconto promocional × ciclo de cobrança. Interação sem hipótese prévia vira exploração e deve ser rotulada como tal.
- **Pressuposto de riscos proporcionais:** resíduos de Schoenfeld (teste global e por covariável + gráfico contra o tempo) e, para categóricas, curvas `log(−log Ŝ(t))`. Se violado:
  - estratificar pela variável violadora (se ela não for o foco), ou
  - incluir coeficiente dependente do tempo `β(t)` / interação com função do tempo, ou
  - reportar HR por período (ex.: 0–30, 31–90, >90 dias) via divisão do seguimento.
  Um HR único sob violação forte é uma média ponderada de efeitos distintos e deve ser apresentado com essa ressalva.
- **Diagnósticos adicionais:** resíduos de martingale/deviance para valores influentes; dfbeta para observações que movem coeficientes; verificação de separação quase completa em categorias raras (agrupar ou penalizar).

## 4. Modelos complementares e alternativas

| Situação | Modelo | Quando preferir |
|---|---|---|
| Covariáveis que mudam no tempo | Cox em formato start–stop | Engajamento móvel, falhas de pagamento, troca de plano |
| Marco fixo de predição | Análise *landmark* (ex.: risco após o dia 30, entre quem sobreviveu até lá, usando só dados até o dia 30) | Priorização de retenção sem vazamento |
| Riscos competitivos | Incidência acumulada (Aalen–Johansen); Cox causa-específico e/ou Fine–Gray | Separar churn voluntário de involuntário; Fine–Gray quando o estimando é a incidência acumulada |
| Forma do risco basal interessa | Weibull / log-normal / spline paramétrico flexível | Extrapolação cautelosa e comunicação de `S(t)` |
| Predição com muitas variáveis | Cox penalizado (ridge/lasso), floresta de sobrevivência aleatória | Apenas com validação temporal e comparação honesta com o Cox clássico |
| Eventos recorrentes (reativação) | Andersen–Gill ou Prentice–Williams–Peterson | Se o TCC incluir ciclos de saída e retorno |

Modelo de ML não substitui a definição de evento/censura: qualquer algoritmo recebe os mesmos `(T, δ)` e o mesmo cuidado anti-vazamento. Ganho de discriminação pequeno com perda total de interpretabilidade raramente compensa em TCC; reportar os dois lados.

## 5. Métricas de avaliação

Acurácia não é métrica deste problema. Usar, conforme o objetivo:

**Discriminação**
- Índice de concordância de Harrell (C) e, preferencialmente, C de Uno com ponderação por censura em horizonte τ declarado (ex.: 365 dias). C = 0,5 é acaso; interpretar junto ao intervalo de confiança.
- AUC dependente do tempo em horizontes operacionais (90/180/365 dias), se houver predição.

**Calibração**
- Comparar risco predito vs. incidência observada (Kaplan–Meier) por quintis/decis de risco, em horizonte fixo. Um modelo pode ordenar bem (C alto) e errar o nível absoluto — e é o nível absoluto que dimensiona orçamento de retenção.
- Inclinação de calibração do preditor linear em validação.

**Utilidade operacional**
- Curva de ganho/lift: fração dos churns do próximo ciclo capturada ao abordar os 10%/20% de maior risco.
- Análise de decisão simplificada: benefício líquido para limiares plausíveis de intervenção, declarando custo/benefício assumidos como cenários, não como fatos.

**Validação adequada à estrutura**
- **Validação temporal:** treinar em coortes anteriores e testar em coortes posteriores (ex.: treino adesões até dez/2024, teste adesões de 2025). É a validação que imita o uso real e expõe deriva de produto/preço.
- Validação cruzada aleatória apenas como complemento, estratificada por evento, e nunca misturando episódios do mesmo assinante entre treino e teste (agrupar por assinante).
- Otimismo via bootstrap (correção de Harrell) quando a amostra de eventos for modesta.
- Todo pré-processamento (imputação, codificação, seleção) refeito dentro de cada dobra/período — nada ajustado com o teste.

## 6. Incerteza, viés e sensibilidade

- **Intervalos de confiança** para `S(t)`, HRs, C e riscos em horizonte; valores-p acompanham, não substituem, o tamanho do efeito.
- **Censura:** assumir censura não informativa condicional às covariáveis e discutir plausibilidade; sensibilidade com ponderação por probabilidade inversa de censura se houver perda diferencial.
- **Confundimento:** listar confundidores não medidos prováveis (renda, concorrência, qualidade percebida) e limitar a linguagem causal. Se houver ação de retenção registrada, seu efeito exige desenho próprio (ex.: emulação de ensaio-alvo), fora do escopo associativo.
- **Dados faltantes:** ver regras em `03_estrutura_dados.md`; comparar casos completos vs. imputação múltipla como sensibilidade.
- **Definições alternativas:** repetir o modelo principal com (a) origem do tempo no fim do trial, (b) churn involuntário como evento composto, (c) exclusão dos primeiros 7 dias. Conclusões estáveis entre definições são mais críveis que um único p < 0,05.
- **Multiplicidade:** com muitas covariáveis/subgrupos, destacar análises confirmatórias vs. exploratórias; não caçar significância em dezenas de cortes.

## 7. Tamanho de amostra e precisão

Planejar pelo número de eventos: para detectar HR = 1,40 de uma exposição binária com prevalência de 30%, poder de 80% e α = 0,05 bilateral, são necessários aproximadamente 280–320 eventos (fórmula de Schoenfeld). Com taxa de churn acumulada de 25% no seguimento, isso implica ~1.200 episódios. Se os eventos disponíveis forem menos, reduzir parâmetros, agrupar categorias e apresentar a precisão alcançável em vez de prometer detecção inviável.

## 8. Reprodutibilidade

- Semente fixa, versões de pacotes registradas, dicionário de variáveis versionado e script único que gera tabelas/figuras finais a partir da base tratada.
- Separar base bruta (somente leitura), base analítica e saídas; nenhuma edição manual em planilha intermediária.
- Registrar data de extração e data de corte: em sobrevivência, mudar o corte muda censuras e resultados.
