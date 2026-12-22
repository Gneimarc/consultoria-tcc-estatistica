# P07 — Churn e retenção em assinaturas digitais
## 05 · Entregável de consultoria: tradução para o TCC

**Uso:** mapa de onde cada resultado entra no texto final, com tabelas/figuras sugeridas e frases-modelo neutras. Nenhum resultado deve ser transcrito sem conferir os números gerados pelo roteiro na base efetivamente analisada.

---

## 1. Sumário executivo do entregável

O trabalho entrega: (i) definição operacional auditável de churn, origem do tempo e censura; (ii) curvas de retenção por plano/canal com incerteza e número em risco; (iii) modelo de Cox com HRs ajustados, checagem de riscos proporcionais e diagnósticos; (iv) avaliação de discriminação e calibração em horizonte operacional; (v) análises de sensibilidade separando churn voluntário e involuntário. A contribuição não é “prever churn com X% de acurácia”, e sim quantificar **quando** o risco se concentra e **quais fatores** se associam a cancelar mais cedo, com magnitude e incerteza.

## 2. O que entra em cada capítulo

### Metodologia
- Desenho de coorte, critérios de elegibilidade, janela de entrada e data de corte.
- Definição do evento, da origem do tempo, da censura e do tratamento do churn involuntário (tabela de decisões).
- Dicionário resumido de variáveis e janela de medição de cada covariável, com a regra anti-vazamento.
- Estimadores: Kaplan–Meier/Nelson–Aalen, log-rank, Cox (empates, erros robustos), checagem de proporcionalidade e conduta em caso de violação.
- Métricas: concordância, calibração em horizonte, validação temporal e tratamento de faltantes.
- Reprodutibilidade: semente, versões, script e separação base bruta/analítica/saídas.
- Aspectos éticos/LGPD quando houver dados reais: pseudonimização e minimização.

### Resultados
- Fluxo da coorte e auditoria de qualidade (episódios, eventos, censura, seguimento mediano).
- Retenção global e por grupos em horizontes fixos, com IC95% e número em risco.
- HRs brutos e ajustados lado a lado, para mostrar o efeito do ajuste (confundimento visível).
- Diagnósticos: proporcionalidade, influentes e forma funcional — em texto curto com figura/tabela suplementar.
- Desempenho: concordância com IC, calibração por faixas de risco e captura de churns ao priorizar os maiores riscos.
- Sensibilidades: definições alternativas e riscos competitivos, com conclusão sobre estabilidade.

### Discussão
- Interpretação substantiva dos picos de risco (trial, renovação, reajuste) e dos fatores associados, em linguagem de associação.
- Confronto com literatura do setor sem forçar comparabilidade entre definições de churn distintas.
- Implicações operacionais condicionais: onde intervir primeiro *se* a associação se mantiver, e que experimento seria necessário para afirmar efeito da intervenção.
- Limitações declaradas (seção 5) e trabalhos futuros concretos (covariáveis dependentes do tempo, experimento de retenção, modelo dinâmico).

## 3. Tabelas e figuras sugeridas

| # | Item | Conteúdo mínimo |
|---|---|---|
| Tabela 1 | Características da coorte | n, eventos e seguimento por plano/canal/coorte |
| Tabela 2 | Retenção em horizontes | S(t) e risco acumulado em 30/90/180/365 dias, IC95%, n em risco |
| Tabela 3 | Modelo de Cox | HR bruto e ajustado, IC95%, p, referência de cada categoria |
| Tabela 4 | Desempenho e calibração | C (IC), risco predito vs. observado por faixa, em horizonte declarado |
| Figura 1 | Kaplan–Meier por plano | Curvas com IC, tabela de risco, truncamento justificado |
| Figura 2 | Risco acumulado / hazard suavizado | Picos em marcos contratuais anotados |
| Figura 3 | Floresta de HRs | HRs ajustados com IC95% e linha em 1 |
| Figura 4 | Calibração em horizonte | Predito vs. observado por decis/quartis de risco |
| Suplemento | Diagnósticos | Schoenfeld por covariável, sensibilidade de definições |

Regras de apresentação: toda curva declara origem do tempo e truncamento; todo HR declara categoria de referência e unidade de variação das contínuas (ex.: “por 10 dias ativos adicionais”, “por R$ 10 de preço”); percentuais sempre com denominador.

## 4. Frases-modelo neutras (adaptar aos números reais)

- “O evento de interesse foi o primeiro cancelamento voluntário; assinantes ativos na data de corte foram censurados nessa data, e cancelamentos por falha definitiva de pagamento foram tratados como risco competitivo na análise de sensibilidade.”
- “A retenção estimada em 180 dias foi de __% (IC95%: __–__), com __ assinantes ainda em risco nesse horizonte.”
- “Após ajuste por plano, ciclo de cobrança, canal e preço, cada dia ativo adicional nos primeiros 14 dias associou-se a um risco instantâneo __% menor de cancelamento (HR = __; IC95%: __–__).”
- “O HR deve ser interpretado como razão de riscos instantâneos entre assinantes que permaneceram até cada instante, e não como razão de probabilidades acumuladas de cancelamento.”
- “A hipótese de riscos proporcionais foi avaliada por resíduos de Schoenfeld; para [variável], observou-se [resultado], motivo pelo qual os efeitos são reportados por período.”
- “Na validação temporal, o índice de concordância foi de __ (IC95%: __–__) e o risco médio predito em 180 dias aproximou-se do observado nas faixas de risco, exceto em [faixa], onde houve [super/sub]estimação.”
- “Os resultados descrevem associações em coorte observacional e não estimam o efeito causal de ações de retenção.”

## 5. Limitações a declarar

1. Desenho observacional: confundimento não medido (renda, concorrência, qualidade percebida) impede leitura causal.
2. Censura assumida não informativa condicional às covariáveis; expurgos administrativos podem violá-la.
3. Definição de churn depende de regras do sistema (pausa, reativação, falha de pagamento); definições alternativas foram testadas, mas não eliminam a dependência.
4. Covariáveis de engajamento medidas em janela inicial não capturam mudanças posteriores; modelo dinâmico exigiria formato start–stop completo.
5. Validação temporal em uma única base não garante transporte para outro serviço, período ou política de preços.
6. Risco predito prioriza quem tende a cancelar, não quem responderia a uma oferta; direcionar retenção só pelo risco pode gastar com quem cancelaria de qualquer forma ou com quem ficaria sem intervenção.

## 6. Critérios de aceite do entregável

- [ ] Evento, origem do tempo e censura definidos em tabela reproduzível.
- [ ] Nenhuma covariável construída com informação posterior ao evento.
- [ ] Curvas com IC, número em risco e truncamento declarado.
- [ ] HRs com referência, unidade, IC e checagem de proporcionalidade.
- [ ] Discriminação e calibração reportadas; acurácia não usada como métrica principal.
- [ ] Validação temporal (ou justificativa explícita da alternativa) sem vazamento entre treino e teste.
- [ ] Sensibilidade voluntário vs. involuntário e limitações declaradas.
- [ ] Script roda de ponta a ponta e regenera tabelas/figuras finais.
