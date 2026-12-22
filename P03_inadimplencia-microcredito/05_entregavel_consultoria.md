# P03 — Inadimplência em microcrédito regional
## 05 · Entregável de consultoria: tradução para o TCC

Este documento orienta como os resultados do projeto se convertem em capítulos. Regra geral: **todo número no texto nasce de uma tabela ou figura gerada por código** (`saidas/`), e toda afirmação forte é acompanhada da condição sob a qual vale (definição de Y, janela, período, população de aprovados).

---

## 1. Sumário executivo do entregável

- **Pergunta:** qual é a probabilidade de um contrato de microcrédito atingir atraso ≥ 90 dias em 12 meses, estimada na concessão, e por quanto tempo essa estimativa permanece válida entre safras?
- **Método em uma frase:** scorecard logístico (com alternativas de ML como teto de desempenho), validado fora do tempo, avaliado por discriminação, calibração e custo de decisão, com monitoramento de drift por PSI e observado vs. previsto por safra.
- **Decisão que o trabalho sustenta:** ponto de corte de aprovação e necessidade (ou não) de recalibração periódica — não apenas "um modelo com AUC X".

## 2. O que entra em cada capítulo

### Metodologia

1. Desenho: coorte retrospectiva de contratos, unidade = contrato, população = contratos aprovados sob a política vigente no período (declarar datas e mudanças de política).
2. Definição operacional de Y: limiar de atraso, janela de performance, tratamento de renegociação e de censura (exclusão de janela incompleta, com contagens).
3. Variáveis candidatas restritas à informação pré-concessão; dicionário resumido em tabela (versão completa em apêndice/`03_estrutura_dados.md`).
4. Divisão temporal treino/teste e justificativa (drift); pré-processamento ajustado só no treino; tratamento de faltantes e de ausência estrutural de histórico.
5. Modelos: scorecard logístico/WOE como referência, alternativas e critério de escolha pré-especificado (Brier e calibração fora do tempo, não só AUC).
6. Métricas: AUC/Gini, KS, Brier, calibração por faixa e por safra, PSI, custo esperado por corte; IC por bootstrap agrupado por tomador.
7. Reprodutibilidade: linguagem, pacotes e versões, semente, script único; privacidade/LGPD e pseudonimização.

### Resultados

Ordem sugerida, do descritivo ao decisório:

1. Fluxo de inclusão e caracterização da carteira (volume e taxa-base por safra — figura de série mensal).
2. Associação bivariada das principais variáveis com Y (taxas por faixa, IV) — sem linguagem causal.
3. Modelo final: coeficientes/razões de chances com IC, ou pontos do scorecard por atributo; checagens de pressupostos resumidas.
4. Desempenho fora do tempo: tabela comparativa dos modelos (AUC, KS, Brier, log-loss, com IC) e curva ROC como figura secundária.
5. Calibração: tabela/figura observado vs. previsto por faixa de escore e por safra do teste; intercepto e inclinação de calibração.
6. Drift: PSI do escore e das variáveis principais por safra; interpretação covariate shift vs. concept drift.
7. Decisão: curva de custo por ponto de corte, trade-off aprovação × inadimplência da carteira aprovada, corte recomendado sob custos declarados e sensibilidade a custos alternativos.
8. Auditoria por segmento/região: calibração e taxas de aprovação por grupo.

### Discussão

1. Leitura substantiva: quais mecanismos (capacidade de pagamento, histórico, desenho do contrato) os resultados sustentam — e quais não sustentam.
2. Comparação com a literatura de microfinanças e com benchmarks públicos de inadimplência da modalidade, respeitando diferenças de definição de Y.
3. Implicações operacionais: corte, recalibração, monitoramento mensal de PSI/calibração, gatilhos de reestimação.
4. Limitações (seção própria, ver §4) e trabalhos futuros: reject inference com desenho apropriado, modelo de sobrevivência, LGD/EAD e perda esperada, validação prospectiva.

## 3. Tabelas e figuras sugeridas

| # | Elemento | Conteúdo | Fonte no roteiro |
|---|---|---|---|
| T1 | Fluxo de inclusão | Extraídos → janela completa → treino/teste | Contagens do script |
| T2 | Dicionário resumido | Variável, tipo, papel | `03_estrutura_dados.md` |
| T3 | Taxa-base e volume por safra | n, eventos, taxa por mês | `saidas/eda_taxa_por_safra.csv` |
| T4 | Modelo final | Coeficiente, OR, IC 95%, efeito marginal | `saidas/coeficientes_modelo.csv` |
| T5 | Comparação de modelos fora do tempo | AUC, KS, Brier, log-loss (IC) | `saidas/metricas_teste.csv` |
| T6 | Calibração por faixa de escore | Previsto médio vs. observado, n por faixa | `saidas/calibracao_faixas.csv` |
| T7 | Drift por safra | PSI do escore, observado vs. previsto | `saidas/drift_por_safra.csv` |
| T8 | Corte e custo | Aprovação, inadimplência aprovada, custo esperado | `saidas/custo_por_corte.csv` |
| F1 | Série da taxa-base por safra | Linha com volume em barras | `saidas/fig_taxa_por_safra.png` |
| F2 | Curva de calibração | Diagonal de referência + faixas com IC | `saidas/fig_calibracao.png` |
| F3 | Curva ROC (teste) | Com AUC anotado | `saidas/fig_roc.png` |
| F4 | Distribuição do escore treino vs. teste | Histogramas sobrepostos (leitura visual do PSI) | `saidas/fig_distribuicao_escore.png` |

## 4. Limitações a declarar (não omitir)

- Estimativas condicionais à aprovação sob a política histórica; sem inferência sobre recusados (*reject inference* não realizado ou realizado apenas como sensibilidade).
- Censura: contratos sem janela completa excluídos; se a exclusão é grande, a carteira analisada é mais antiga que a carteira atual.
- Coeficientes de valor/prazo/taxa refletem a política de concessão; não são efeitos causais de redesenho do produto.
- Renda declarada de tomadores informais tem erro de medição possivelmente correlacionado com risco.
- Validade temporal limitada: desempenho fora do tempo vale para o horizonte testado; drift futuro exige monitoramento, não é garantido pelo resultado do TCC.
- Se dados simulados forem usados em qualquer etapa, declarar que validam o método e não descrevem carteira real alguma.

## 5. Frases-modelo neutras (adaptar números, manter as condições)

- "Definiu-se inadimplência como atraso igual ou superior a 90 dias em qualquer momento dos 12 meses seguintes à concessão; contratos sem janela completa de observação foram excluídos da modelagem (n = …)."
- "A validação foi temporal: o modelo foi estimado nas safras de [período] e avaliado, sem reajuste, nas safras de [período], de modo a medir desempenho sob mudança de composição da carteira."
- "No período de teste, o modelo apresentou AUC de … (IC 95%: …) e Brier score de …, com probabilidade média prevista de … frente a frequência observada de …, indicando [boa calibração / subestimação sistemática] no horizonte avaliado."
- "O PSI do escore nas safras de teste variou entre … e …, faixa interpretada, pelos limiares de governança adotados, como [estabilidade / atenção / necessidade de ação]."
- "Sob a razão de custos assumida de … entre aprovar um contrato inadimplente e recusar um contrato adimplente, o ponto de corte que minimiza o custo esperado é …, correspondente a taxa de aprovação de … e inadimplência esperada de … na carteira aprovada; o corte é sensível a essa razão, conforme análise de sensibilidade."
- "Os coeficientes estimados descrevem associação condicional à aprovação sob a política vigente e não devem ser interpretados como efeito causal de alterações no desenho do contrato."
- "Como apenas contratos aprovados possuem desfecho observado, os resultados não se estendem, sem hipóteses adicionais, ao perfil de solicitantes historicamente recusados."

## 6. Checklist de qualidade antes da entrega

- [ ] Definição de Y idêntica em Metodologia, Resultados e código.
- [ ] Nenhuma variável pós-concessão entre as preditoras.
- [ ] Pré-processamento e seleção ajustados só no treino.
- [ ] Calibração e drift reportados, não apenas AUC.
- [ ] Corte justificado por custo declarado, com sensibilidade.
- [ ] IC acompanhando as métricas principais.
- [ ] Limitações de seleção, censura e causalidade explicitadas.
- [ ] Todas as tabelas/figuras regeneráveis pelo script, sem número editado à mão.
