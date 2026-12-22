# P08 — Detecção de fraudes em transações de e-commerce
## 05 · Entregável de consultoria: tradução para o TCC

**Uso:** mapa de onde cada resultado entra no texto final, com tabelas/figuras sugeridas e frases-modelo neutras. Números devem vir da execução do roteiro na base efetivamente analisada, com prevalência e período sempre declarados.

---

## 1. Sumário executivo do entregável

O trabalho entrega: (i) definição auditável de fraude confirmada e janela de maturação do rótulo; (ii) escore supervisionado regularizado comparado a escore de anomalia e à combinação dos dois, sob validação temporal; (iii) avaliação por precisão–revocação, precisão sob capacidade de revisão, calibração e custo esperado — não por acurácia; (iv) limiar de decisão escolhido na validação por custo assimétrico e testado uma única vez no período futuro; (v) discussão de deriva, viés de seleção e monitoramento. A contribuição é um **sistema de decisão avaliado economicamente**, não um ranking de algoritmos em divisão aleatória.

## 2. O que entra em cada capítulo

### Metodologia
- Unidade de decisão, definição de fraude confirmada, janela de maturação e destino de recusas não relacionadas a fraude.
- Partição temporal treino/validação/teste com datas e prevalência de cada bloco; agrupamento e regra anti-vazamento das variáveis históricas/de velocidade.
- Dicionário resumido de variáveis, disponibilidade no instante da autorização e tratamento de alta cardinalidade e faltantes.
- Modelos: linha de base logística regularizada, modelo principal, escore de anomalia e regra de combinação; hiperparâmetros ajustados só na validação.
- Métricas primárias (PR-AUC, precisão@k, custo) e secundárias (ROC-AUC), com justificativa ligada à raridade.
- Camada de decisão: cenários de custo, capacidade de revisão, limiar(es) e travamento antes do teste.
- Privacidade/LGPD, pseudonimização e não exposição de regras exatas de bloqueio.

### Resultados
- Auditoria por período: transações, fraudes maduras, prevalência, faltantes e rajadas de ataque.
- Comparação de modelos em validação e teste temporal, com ICs e prevalência ao lado de cada precisão.
- Curva precisão–revocação e desempenho sob capacidade (precisão@k/revocação@k).
- Decisão: limiar escolhido, matriz de confusão operacional, alertas por 1.000 transações, custo por 1.000 transações vs. aprovar tudo e vs. limiar 0,5.
- Calibração do escore e leitura econômica permitida (ou proibida, se descalibrado).
- Estabilidade temporal: desempenho por semana/mês e efeito de padrões novos no teste.

### Discussão
- Por que precisão operacional e custo contam mais que ROC-AUC/ acurácia neste problema.
- O que o escore de anomalia acrescenta ou não acrescenta, e em que tipo de fraude ele ajuda.
- Sensibilidade das conclusões à razão de custos assumida e à capacidade de revisão.
- Deriva e adversário: como o sistema degrada, sinais de monitoramento e gatilhos de retreino.
- Limitações declaradas (seção 5) e trabalhos futuros: grafo de rede em tempo real, revisão amostral para corrigir seleção, modelo em dois limiares com fila de revisão, experimento controlado de atrito.

## 3. Tabelas e figuras sugeridas

| # | Item | Conteúdo mínimo |
|---|---|---|
| Tabela 1 | Auditoria por período | Transações, fraudes, prevalência, valor mediano, faltantes críticos |
| Tabela 2 | Comparação de modelos | PR-AUC, ROC-AUC, precisão@k e revocação@k em validação e teste |
| Tabela 3 | Decisão no limiar travado | TP/FP/FN/TN, precisão, revocação, alertas/1.000, custo/1.000 |
| Tabela 4 | Sensibilidade de custo | Limiar ótimo e custo sob razões de custo alternativas |
| Figura 1 | Curva precisão–revocação (teste) | Modelos comparados + linha da prevalência |
| Figura 2 | Custo vs. limiar (validação) | Mínimo marcado; região viável sob capacidade |
| Figura 3 | Calibração | Taxa observada vs. escore médio por faixa |
| Figura 4 | Estabilidade temporal | Prevalência, alertas e precisão@k por semana |
| Suplemento | Coeficientes/importâncias | Direção dos sinais, sem expor regra de bloqueio reutilizável |

Regras de apresentação: toda precisão acompanhada de prevalência e denominador de alertas; todo custo acompanhado dos valores assumidos de `c_FP` e `c_FN`; nenhum desempenho reportado sem dizer se é validação ou teste e qual o período.

## 4. Frases-modelo neutras (adaptar aos números reais)

- “Fraude foi definida como confirmação registrada dentro de __ dias da transação; transações sem janela completa de maturação foram excluídas do treino e da avaliação.”
- “A prevalência de fraude foi de __% no treino, __% na validação e __% no teste temporal, motivo pelo qual a métrica-resumo primária foi a área sob a curva precisão–revocação, cuja referência de acaso é a própria prevalência.”
- “No teste temporal, o escore supervisionado alcançou PR-AUC de __ e, revisando 1% das transações de maior escore, precisão de __% e revocação de __%.”
- “O limiar de alerta foi escolhido na validação minimizando o custo esperado sob `c_FP` = R$ __ e `c_FN` = valor da transação + R$ __, e foi mantido fixo no teste.”
- “No limiar travado, foram gerados __ alertas por 1.000 transações, com custo estimado de R$ __ por 1.000 transações, frente a R$ __ da política de aprovar todas as transações sob os mesmos custos assumidos.”
- “A acurácia não foi usada como critério de escolha: aprovar todas as transações alcançaria __% de acurácia capturando nenhuma fraude.”
- “Como apenas transações aprovadas pelo sistema anterior podem gerar chargeback observável, o desempenho estimado refere-se a esse fluxo e pode não representar fraudes já bloqueadas pelas regras vigentes.”

## 5. Limitações a declarar

1. Rótulo imperfeito e atrasado: nem toda fraude vira chargeback e nem todo chargeback é fraude de terceiro; fraude amigável pode contaminar o desfecho.
2. Viés de seleção: o aprendizado ocorre sobre o que passou pelo filtro anterior; pontos cegos históricos são sub-representados.
3. Custos assumidos são cenários: limiar ótimo muda com margem, atrito e taxas reais da operação; por isso a sensibilidade à razão de custos é parte do resultado.
4. Deriva e adversário adaptativo degradam o escore; desempenho no teste é fotografia de um período, não garantia futura.
5. Base pública/simulada não reproduz mix, instrumentação nem política de risco de uma operação específica; transferência exige revalidação temporal local.
6. Escore de anomalia sinaliza atipicidade, não fraude: promoções e clientes novos legítimos geram falsos alertas que precisam de capacidade de revisão.
7. Atrito diferencial entre segmentos deve ser monitorado; bloquear mais um grupo legítimo pode ser custo oculto não capturado pelo custo médio.

## 6. Critérios de aceite do entregável

- [ ] Fraude, maturação do rótulo e prevalência por período definidos e reportados.
- [ ] Partição temporal sem vazamento de variáveis, identidade ou pré-processamento.
- [ ] Linha de base interpretável comparada a modelo principal e anomalia.
- [ ] PR-AUC, precisão@k, calibração e custo reportados; acurácia fora do critério de escolha.
- [ ] Limiar escolhido na validação por custo/capacidade e travado antes do teste.
- [ ] Sensibilidade à razão de custos e estabilidade temporal discutidas.
- [ ] Viés de seleção, deriva e limitações declarados sem promessa causal.
- [ ] Script roda de ponta a ponta e regenera tabelas/figuras finais.
