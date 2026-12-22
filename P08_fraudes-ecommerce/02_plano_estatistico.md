# P08 — Detecção de fraudes em transações de e-commerce
## 02 · Plano estatístico

**Desenho:** estudo observacional de fluxo transacional ordenado no tempo, com desfecho binário raro e rótulo atrasado. O plano combina modelo supervisionado regularizado, escore de anomalia não supervisionado como complemento e camada de decisão por custo/capacidade. Não há randomização; afirmações são preditivas e operacionais, não causais sobre “o que causa fraude”.

---

## 1. Estimandos e hipóteses

| # | Estimando | Pergunta associada |
|---|---|---|
| E1 | Precisão e revocação em limiares operacionais | Dos alertas gerados, quantos são fraude? Das fraudes, quantas são capturadas? |
| E2 | Custo total esperado por 1.000 transações | Qual limiar minimiza perda + atrito sob custos declarados? |
| E3 | Precisão@k sob capacidade de revisão | Se a equipe revisa k transações/dia, quantas fraudes ela encontra? |
| E4 | PR-AUC (precisão média) e ROC-AUC | Qual a qualidade de ordenação do escore, com ênfase na classe rara? |
| E5 | Calibração do escore | O escore pode ser lido como probabilidade para decisão econômica? |
| E6 | Estabilidade temporal | O desempenho se mantém no mês seguinte ou degrada com deriva/ataque novo? |

Hipóteses substantivas típicas: variáveis de velocidade e dispositivo novo acrescentam discriminação além de valor/categoria; escore de anomalia captura fraudes fora do padrão histórico que o supervisionado perde, ao custo de mais falsos alertas; limiar por custo supera o limiar 0,5 em custo total mesmo com revocação menor.

## 2. Partição dos dados adequada à estrutura

- **Divisão temporal em três blocos:** treino (período mais antigo, rótulos maduros) → validação (período intermediário: seleção de modelo, calibração e limiar) → teste (período mais recente, tocado uma vez, com rótulos maduros).
- **Janela de maturação:** entre o fim de cada bloco e o uso dos rótulos, respeitar o atraso de chargeback declarado (ex.: 60 dias). Na prática, isso impõe um *gap* entre treino e avaliação ou a exclusão das transações imaturas.
- **Agrupamento:** contas/cartões/dispositivos repetidos não devem vazar identidade entre blocos quando a pergunta é generalização para novos atores; quando a pergunta é operação contínua (mesma base de clientes), declarar que a validação temporal já é o estimando correto e reportar desempenho separado para contas novas vs. recorrentes.
- **Pré-processamento dentro do treino:** imputação, codificação de alta cardinalidade, seleção de variáveis e qualquer balanceamento são ajustados só no treino e aplicados aos demais blocos. Balanceamento, se usado, nunca altera a prevalência de validação/teste.
- **Validação cruzada:** se necessária para ajuste de hiperparâmetros, usar dobras temporais expansivas (*forward chaining*), não k-fold aleatório.

## 3. Modelos

### 3.1 Linha de base interpretável (obrigatória)
Regressão logística regularizada (ridge/lasso) com variáveis padronizadas, pesos de classe opcionais e codificação parcimoniosa de categóricas. Serve como referência auditável: coeficientes mostram direção dos sinais e o ganho de modelos complexos é medido contra ela.

### 3.2 Modelo supervisionado principal
Gradient boosting em árvores (ou floresta aleatória) quando houver fraudes suficientes, capturando interações (valor alto × dispositivo novo × velocidade) sem especificação manual. Controlar profundidade, taxa de aprendizado e regularização em validação temporal; monitorar importância de variáveis com cautela (importância por permutação no bloco de validação, não no treino).

### 3.3 Escore de anomalia (complemento não supervisionado)
Distância de Mahalanobis regularizada, floresta de isolamento ou autoencoder simples, ajustado predominantemente em transações legítimas. Papel: sinalizar padrões novos sem exemplos rotulados. Avaliação idêntica à do supervisionado (precisão@k, custo), e combinação com o escore supervisionado testada em validação (média de postos ou modelo empilhado simples), nunca assumida superior por princípio.

### 3.4 Alta dimensionalidade
- Agrupar categorias raras; codificação por frequência/target encoding calculada só no treino e com suavização, ciente do risco de vazamento do alvo.
- Variáveis de velocidade em múltiplas janelas são correlacionadas: regularização e seleção por estabilidade temporal, não por importância em uma única amostra.
- Redução de dimensionalidade (PCA) apenas se houver justificativa e ganho em validação; em dados tabulares transacionais, raramente é o gargalo.

### 3.5 Desbalanceamento
Opções em ordem de preferência: (i) pesos de classe/custo no objetivo; (ii) limiar ajustado por custo (muitas vezes dispensa balancear); (iii) subamostragem de legítimas no treino com recalibração posterior. SMOTE e variantes exigem justificativa forte e avaliação na prevalência real; por padrão, evitar em variáveis comportamentais mistas. Em nenhum caso a base de teste é balanceada.

## 4. Métricas de avaliação

Com TP, FP, FN, TN definidos no limiar operacional:

- **Precisão** = TP/(TP+FP): qualidade dos alertas; determina viabilidade da revisão.
- **Revocação (sensibilidade)** = TP/(TP+FN): fração das fraudes capturadas.
- **PR-AUC / precisão média:** resumo da curva precisão–revocação; linha de base = prevalência π. É a métrica-resumo primária sob raridade.
- **ROC-AUC:** complementar; declarar que pode ser otimista sob desbalanceamento extremo.
- **Precisão@k e revocação@k:** desempenho sob capacidade fixa de revisão (k alertas por dia/período).
- **Taxa de falsos positivos** entre legítimas e **alertas por 1.000 transações:** traduzem atrito e carga operacional.
- **Custo total esperado:** `C = FN · c_FN + FP · c_FP + TP · c_revisão` (com `c_FN` podendo escalar com o valor da transação), reportado por 1.000 transações e comparado a aprovar tudo e a bloquear por regra simples.
- **Calibração:** curva e intercepto/inclinação de calibração em validação; recalibração (Platt/isotônica) ajustada fora do teste.
- **Intervalos de incerteza:** bootstrap por blocos temporais (dias/semanas) ou por conta, respeitando dependência; precisão com poucos alertas tem IC largo e deve mostrá-lo.

Acurácia e F1 com limiar 0,5 podem aparecer apenas como referência secundária rotulada, nunca como critério de escolha.

## 5. Camada de decisão: limiares por custo e capacidade

1. Declarar cenários de custo: ex.: `c_FP` = margem perdida + atrito (valor monetário assumido), `c_FN` = valor da transação + taxa de chargeback. Como custos reais são internos, trabalhar com **razões de custo** (ex.: FN custa 5×, 10×, 20× o FP) e mostrar sensibilidade do limiar ótimo.
2. Na validação, varrer limiares e escolher o que minimiza custo esperado sujeito a alertas ≤ capacidade de revisão. Se a capacidade for o gargalo, o limiar é definido pelo quantil do escore que gera k alertas.
3. Considerar **dois limiares** (aprovar / revisar / bloquear): zona intermediária vai à revisão manual; bloqueio automático só acima de limiar alto, onde a precisão sustenta o atrito.
4. Travar limiares antes do teste. Reportar no teste o custo realizado e a distância para o ótimo retrospectivo apenas como diagnóstico de deriva, não como novo ajuste.

## 6. Pressupostos, incerteza e viés

- **Rótulos:** fraude confirmada é medição imperfeita (nem toda fraude vira chargeback; nem todo chargeback é fraude de terceiro). Discutir erro de rótulo e separar fraude amigável quando possível.
- **Seleção:** só aprovadas geram chargeback observável; desempenho estimado vale para o fluxo que passou pelo sistema anterior. Amostragem aleatória para revisão, se existir, permite corrigir; sem ela, declarar a limitação.
- **Deriva:** monitorar prevalência, distribuição do escore e precisão@k por semana; definir gatilho de retreino (queda de precisão, novo padrão de velocidade) em vez de retreinar “quando lembrar”.
- **Adversário:** variáveis facilmente manipuláveis (horário, valor fracionado) degradam mais rápido; preferir sinais custosos de falsificar (histórico, rede, dispositivo) e não publicar regras exatas de bloqueio.
- **Justiça e atrito diferencial:** medir taxa de bloqueio/revisão de legítimas por segmentos relevantes (região, dispositivo, meio de pagamento) para detectar atrito concentrado; variáveis sensíveis não entram como preditoras sem justificativa legal e ética.
- **Multiplicidade de modelos:** muitos modelos testados no mesmo bloco de validação geram otimismo; manter registro de experimentos e confirmar o escolhido no teste temporal intocado.

## 7. Tamanho de amostra e precisão

Planejar pelo número de fraudes: estimar precisão de 50% com margem de ±5 p.p. exige ~384 alertas; comparar PR-AUC entre modelos com diferença pequena exige centenas a milhares de fraudes no teste. Com poucas dezenas de fraudes, o entregável honesto é modelo parcimonioso, ICs largos e ênfase em custo/capacidade, não ranking fino de algoritmos.

## 8. Reprodutibilidade e operação

- Semente fixa, versões registradas, *snapshot* de variáveis com definição e janela de cada uma (feature store ou equivalente documentado).
- Separar treino/validação/teste por data em arquivo de configuração; script único regenera tabelas/figuras.
- Registrar latência e disponibilidade de cada variável em produção: variável que só existe no dia seguinte não pode entrar no escore de autorização.
- Plano de monitoramento pós-implantação: prevalência, alertas, precisão@k com rótulo maduro, custo realizado e gatilhos de retreino/rollback.
