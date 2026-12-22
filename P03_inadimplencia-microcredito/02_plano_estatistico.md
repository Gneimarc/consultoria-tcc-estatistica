# P03 — Inadimplência em microcrédito regional
## 02 · Plano estatístico

**Estimando primário:** P(Y = 1 | X na concessão, contrato aprovado sob a política vigente), com Y definido em `01_diagnostico_dor.md` (atraso ≥ 90 dias em janela de performance de 12 meses). Trata-se de estimando **preditivo e condicional à aprovação**; nenhuma interpretação causal é reivindicada para coeficientes de variáveis de contrato.

---

## 1. Desenho observacional

- **Tipo:** coorte retrospectiva de contratos concedidos, com seguimento fixo de 12 meses por contrato.
- **Critérios de inclusão:** contratos com janela de performance completa na data de extração; excluir contratos cancelados antes do desembolso e operações de renegociação da base de concessão (são outro produto).
- **Divisão temporal (validação principal):** treino nas safras mais antigas (≈ 70% do período), teste *out-of-time* nas safras mais recentes (≈ 30%), sem embaralhar. Se houver ≥ 36 meses, reservar um terceiro bloco final como validação intocada para a decisão de implantação.
- **Validação complementar:** *group k-fold* por tomador dentro do treino, para seleção de hiperparâmetros sem vazamento entre contratos do mesmo tomador; e validação por agência/município (*leave-one-region-out*) para medir transportabilidade regional.
- **Pré-processamento dentro do treino:** imputação, padronização, bins de WOE, seleção de variáveis e calibração são ajustados só no treino e aplicados ao teste. Qualquer estatística calculada na base inteira invalida a leitura do teste.
- **Tamanho amostral:** reportar nº de contratos, nº de eventos e eventos por parâmetro (EPP). Meta de planejamento: EPP ≥ 15 no modelo final; se inviável, reduzir parâmetros (agregar categorias, penalização) em vez de aceitar sobreajuste silencioso.

## 2. Hipóteses e testes

Hipóteses substantivas pré-especificadas (evitar "pescar" significância em dezenas de variáveis):

| # | Hipótese | Teste / modelo | Leitura |
|---|---|---|---|
| H1 | Maior comprometimento parcela/renda aumenta a probabilidade de inadimplência | Coeficiente na regressão logística ajustada; IC 95% para a razão de chances por +10 p.p. | Capacidade de pagamento é o mecanismo central |
| H2 | Histórico interno de atraso prévio prediz inadimplência além das variáveis cadastrais | Teste de razão de verossimilhanças (modelo com vs. sem bloco histórico) + ΔAUC/ΔBrier fora do tempo | Valor incremental, não só p-valor |
| H3 | A taxa-base varia por safra além do explicado por X (drift de intercepto) | Efeito de safra / comparação observado vs. previsto por mês no teste | Se confirmado, recalibração periódica é necessária |
| H4 | A relação risco–escore é monotônica e calibrada nas faixas operacionais | Tabela de calibração por decil/faixa de corte; teste de Hosmer–Lemeshow apenas como complemento descritivo | Calibração por faixa importa mais que teste global |
| H5 | O desempenho não difere materialmente entre subgrupos regionais/segmentos | AUC, Brier e calibração por segmento com IC por bootstrap agrupado | Auditoria de equidade e transportabilidade |

- **Multiplicidade:** testes confirmatórios limitados às hipóteses acima; demais comparações são exploratórias e rotuladas como tal.
- **Incerteza:** intervalos de confiança por bootstrap agrupado por tomador (≥ 1.000 réplicas) para AUC, KS, Brier e diferenças entre modelos; erros-padrão robustos/agrupados nos coeficientes quando houver recorrência relevante.
- **Significância ≠ relevância:** reportar tamanho de efeito em probabilidade (efeito marginal médio) além de razão de chances.

## 3. Modelos candidatos

Ordem de complexidade crescente; o modelo simples é o referencial a ser batido fora do tempo, não um enfeite.

1. **Scorecard logístico clássico (referência).** Regressão logística com variáveis agrupadas em bins monotônicos e transformação WOE (*weight of evidence*), IV (*information value*) para triagem, penalização L2 leve. Vantagens: monotonicidade imposta, pontos por atributo explicáveis ao comitê, calibração natural. Limitações: perde interações; bins mal construídos desperdiçam informação — comparar com versão em variáveis contínuas com splines.
2. **Logística penalizada em variáveis contínuas** (L2/elastic net), com termos não lineares parcimoniosos (splines ou quadráticos pré-especificados para comprometimento e idade do negócio) e interações substantivas limitadas (ex.: comprometimento × informalidade).
3. **Gradient boosting / random forest** como teto de discriminação: se o ganho fora do tempo for pequeno (< ~0,01–0,02 de AUC e sem melhora de Brier), o scorecard logístico é preferível por auditabilidade. Se usado, exige calibração posterior (Platt ou isotônica ajustada em bloco de calibração separado do teste) e explicação por importância/permutação com cautela.
4. **Modelo de sobrevivência (alternativa quando a censura é grande):** Cox ou tempo discreto (logística por mês em risco) para o tempo até o primeiro atraso ≥ 90 dias, aproveitando contratos com janela incompleta como censurados. Útil se a carteira é jovem; a PD de 12 meses é derivada da curva de sobrevivência.
5. **Efeitos de canal:** agência/agente como efeito aleatório (intercepto) em versão diagnóstica, para quantificar quanto da variação é política local de seleção/cobrança (ICC). Decisão explícita e justificada sobre incluir ou não esse efeito no escore aplicado ao cliente.

**Calibração:** intercepto e inclinação de calibração no teste (regressão de Y sobre o logit previsto); curva de calibração por faixa; se houver descalibração de intercepto com inclinação ≈ 1, recalibração de intercepto por safra é a correção mínima. Nunca calibrar no mesmo bloco usado para reportar desempenho final.

## 4. Métricas de avaliação

| Dimensão | Métricas | Observações |
|---|---|---|
| Discriminação | AUC (≡ Gini = 2·AUC − 1), KS | Reportar com IC; KS no ponto de máxima separação, não no corte operacional |
| Calibração | Brier score (e decomposição), log-loss, ECE por faixas, intercepto/inclinação de calibração, observado vs. previsto por safra | Brier compara modelos na mesma base; é a métrica que pune probabilidade mal calibrada |
| Utilidade econômica | Curva de custo esperado por ponto de corte; taxa de aprovação × taxa de inadimplência da carteira aprovada (*trade-off*); ganho vs. política atual | Corte ótimo onde custo marginal de aprovar = custo marginal de recusar, com custos declarados |
| Estabilidade / drift | PSI do escore e das principais variáveis (treino vs. cada safra do teste); CSI por característica | Convenção operacional: PSI < 0,10 estável; 0,10–0,25 atenção; > 0,25 ação — declarar que são limiares de governança, não testes estatísticos |
| Equidade | Calibração e taxas de aprovação/erro por segmento e região | Diferença de taxa de aprovação sozinha não prova viés; calibração dentro do grupo é o critério técnico mínimo |

Acurácia, precisão e revocação só fazem sentido **no ponto de corte escolhido** e com os custos declarados; fora disso, não reportar como métrica principal.

## 5. Pressupostos e checagens

- **Logística:** linearidade no logit (checar com bins/splines e gráficos de resíduo parcial), ausência de separação completa (categorias raras → agregar/penalizar), colinearidade (VIF e estabilidade de sinal entre safras), observações influentes (alavancagem/Cook aproximado, contratos de valor atípico).
- **WOE:** monotonicidade dos bins com a taxa observada; bins com < ~5% da amostra ou < ~30 eventos são instáveis.
- **Independência condicional:** recorrência de tomador e grupo solidário tratados por agrupamento no bootstrap/erros-padrão; se o ICC de agência for alto, modelo multinível.
- **Estacionariedade:** não assumida — é testada via validação temporal e PSI. Quebra de política conhecida entra como marco na análise de safras, não como variável do escore.
- **Dados faltantes:** mecanismo investigado por safra e por desfecho (ver `03_estrutura_dados.md`); ausência de histórico interno é estrutural (primeiro contrato) e vira categoria própria, não imputação pela média.

## 6. Incerteza, viés e limitações a tratar explicitamente

- **Seleção de aprovados (*reject inference*):** o modelo vale para o espaço de perfis historicamente aprovados. Qualquer expansão de corte para perfis fora desse suporte é extrapolação; se o TCC simular expansão, fazê-lo como cenário com hipóteses declaradas e análise de sensibilidade, nunca como estimativa direta.
- **Censura:** janela incompleta excluída ou modelada via sobrevivência; reportar quantos contratos foram excluídos por censura, por safra.
- **Confundimento de política:** valor, prazo e taxa são decisões da instituição baseadas em risco percebido; coeficientes descrevem associação sob a política vigente.
- **Drift:** distinguir *covariate shift* (mudou quem pede/aprova — PSI alto, calibração preservada) de *concept drift* (mudou a relação X→Y — inclinação de calibração ≠ 1). As correções são diferentes: recalibração de intercepto no primeiro caso; reestimação/redesenho no segundo.
- **Equidade e LGPD:** variáveis sensíveis e proxies geográficos só entram com base legal, finalidade declarada e auditoria de impacto; na dúvida, manter fora do escore e usar apenas na auditoria de equidade. Registrar a decisão.
- **Reprodutibilidade:** semente fixa, versões de pacotes, dicionário de dados versionado, script único de ponta a ponta (`04_roteiro_analise.py`), tabelas e figuras geradas por código em `saidas/`, sem edição manual de números no texto.

## 7. Plano de análise em etapas

1. Congelar definição de Y, janela e critérios de inclusão; documentar extração.
2. EDA por safra: volume, taxa-base, completude, distribuição das principais variáveis (primeiro olhar de drift).
3. Divisão temporal; pré-processamento ajustado no treino.
4. Scorecard logístico de referência; checagem de pressupostos.
5. Modelos alternativos; comparação fora do tempo por AUC, Brier e calibração (com IC).
6. Calibração e análise de drift (PSI, observado vs. previsto por safra).
7. Ponto de corte por custo; simulação de carteira aprovada sob cortes alternativos.
8. Auditoria por segmento/região; limitações; tabelas finais para o TCC.
