# P05 — Plano estatístico: diferença em diferenças e pareamento

## 1. Estimando e desenho

**Desenho:** observacional longitudinal (painel escola–ano), sem aleatorização. A identificação causal repousa em pressupostos explícitos, não no tamanho da amostra.

**Estimando primário:** ATT — efeito médio da política sobre as escolas tratadas, nos anos pós-implantação, sobre a proficiência padronizada (Y primário). Estimandos secundários: ATT por ano desde a adoção (perfil dinâmico), ATT sobre aprovação e heterogeneidade pré-especificada (porte, nível socioeconômico, desempenho basal).

Formalmente, com $D_i \in \{0,1\}$ indicando tratamento e $Y_{it}(1), Y_{it}(0)$ os resultados potenciais:

$$\text{ATT} = E[Y_{it}(1) - Y_{it}(0) \mid D_i = 1,\ t \geq t_0]$$

O termo $E[Y_{it}(0)\mid D_i=1]$ é inobservável; todo o desenho existe para construí-lo de forma defensável.

**Estrutura de adoção a declarar antes de estimar:**

| Cenário | Estimador adequado |
|---|---|
| Adoção simultânea (todas tratadas no mesmo ano) | DiD clássico / efeitos fixos bidirecionais com estudo de evento |
| Adoção escalonada (coortes em anos distintos) | Estimadores por coorte–tempo agregados (comparações limpas: nunca tratadas ou ainda não tratadas como controle), evitando comparações “já tratada como controle” que geram pesos negativos sob heterogeneidade |
| Dose contínua (cobertura/carga horária) | DiD com dose ou análise dose–resposta separada; não dicotomizar arbitrariamente sem sensibilidade ao corte |

## 2. Hipóteses

| # | Hipótese | Teste/operacionalização |
|---|---|---|
| H1 (principal) | ATT ≠ 0 sobre proficiência padronizada no pós | Coeficiente DiD com IC 95% agrupado; leitura por magnitude e intervalo, não só p |
| H2 (dinâmica) | Efeito cresce/estabiliza com tempo de exposição | Coeficientes de estudo de evento por ano relativo à adoção |
| H3 (fluxo) | ATT sobre aprovação difere de zero, sem queda de proficiência (ausência de “aprovação automática” disfarçada) | Mesmo desenho no Y secundário; leitura conjunta dos dois |
| H0 de diagnóstico | Pré-tendências diferenciais = 0 nos anos anteriores à adoção | Coeficientes placebo do estudo de evento; teste conjunto; inspeção gráfica com IC |
| H0 placebo temporal | “Efeito” em data fictícia anterior à política = 0 | DiD com adoção antecipada artificialmente em 2 anos, só com dados pré |
| H0 placebo de desfecho | Efeito sobre desfecho que a política não deveria mover ≈ 0 | Desfecho negativo pré-especificado, quando existir |

Pré-tendências não significativas **não provam** tendências paralelas: o teste tem poder limitado e o pressuposto é sobre o contrafactual pós, inobservável. Reportar a magnitude das pré-tendências em DP/ano e discutir que violação seria necessária para anular o resultado (sensibilidade, seção 7).

## 3. Estratégia de identificação em camadas

### 3.1 Diferença em diferenças (camada principal)

$$Y_{it} = \alpha_i + \lambda_t + \beta\,(D_i \times \text{Pós}_t) + X_{i,\text{pré}}'\gamma_t + \varepsilon_{it}$$

- $\alpha_i$: efeito fixo de escola (absorve toda diferença permanente entre escolas, observada ou não).
- $\lambda_t$: efeito fixo de ano (absorve choques comuns: escala da avaliação, calendário, conjuntura).
- $\beta$: ATT sob tendências paralelas condicionais às covariáveis pré-tratamento.
- Covariáveis pré-tratamento interagidas com ano ($X_{i,\text{pré}}'\gamma_t$) permitem tendências diferenciais por características basais, em vez de impor paralelismo incondicional — ao custo de mais parâmetros; declarar a especificação.

**Pressuposto central — tendências paralelas:** na ausência da política, tratadas e controles teriam seguido a mesma trajetória média de Y. Não é testável no pós; sustenta-se por (i) pré-tendências semelhantes, (ii) argumento institucional sobre a regra de focalização, (iii) robustez a controles alternativos e a pareamento.

**Pressupostos auxiliares:** ausência de antecipação (escolas não mudam comportamento antes por saberem que serão tratadas — se houver anúncio prévio, deslocar $t_0$ ou excluir o ano de anúncio); ausência de transbordamento relevante sobre controles; composição estável (a política não muda quem é medido de forma diferencial — checar matrículas e participação na avaliação por grupo).

### 3.2 Estudo de evento (diagnóstico + dinâmica)

Substituir $D_i \times \text{Pós}_t$ por indicadores de tempo relativo $k = t - t_{0i}$, omitindo $k=-1$ como referência, agrupando caudas ($k \leq -4$, $k \geq +4$) quando houver poucas escolas. Entrega: gráfico de coeficientes com IC agrupado — a figura mais importante do trabalho, pois mostra pré-tendências e perfil dinâmico de uma vez.

### 3.3 Pareamento por escore de propensão (camada complementar)

Função: tornar o grupo de controle comparável nas **observáveis pré-tratamento**, inclusive nível e tendência prévia de Y, e revelar falta de suporte comum que o DiD sozinho esconde.

1. Estimar $e(X_i) = P(D_i=1 \mid X_{i,\text{pré}})$ por regressão logística com covariáveis basais (incluir proficiência prévia média e inclinação prévia, nível socioeconômico, porte, infraestrutura, rede/região).
2. Parear cada tratada à controle mais próxima no escore (vizinho mais próximo, com reposição declarada) dentro de um caliper (ex.: 0,2 DP do logit do escore); descartar tratadas sem par e reportar quantas — o estimando passa a ser o ATT no suporte comum.
3. Avaliar **balanceamento**: diferença média padronizada (SMD) de cada covariável antes/depois; meta |SMD| < 0,1 e razões de variância próximas de 1. P-valores de balanceamento não são critério (dependem de n).
4. Estimar o **DiD pareado**: diferença em diferenças dentro do conjunto pareado (ou ponderado), que combina seleção em observáveis com remoção de diferenças permanentes e choques comuns. Convergência entre DiD simples, DiD com covariáveis e DiD pareado é evidência de robustez; divergência exige explicação, não escolha do maior coeficiente.

Alternativas/robustez: ponderação por probabilidade inversa do tratamento, estratificação por quantis do escore e estimador duplamente robusto (combina modelo de resultado e de propensão; consistente se um dos dois estiver correto). Declarar um método principal antes de ver resultados.

### 3.4 O que não usar como estratégia principal

- Regressão transversal pós com controles: não remove confundimento não observado permanente.
- Aprendizado de máquina para “prever Y” e chamar resíduo de efeito: sem desenho de identificação, flexibilidade preditiva não cria contrafactual. ML tem papel legítimo restrito: estimar escore de propensão/nuisance com validação cruzada adequada (cross-fitting) em estimadores duplamente robustos, e explorar heterogeneidade com cautela de multiplicidade.

## 4. Inferência e incerteza

- **Erros-padrão agrupados** no nível de atribuição do tratamento (escola, ou município se a adesão for municipal). Com poucos agrupamentos (< ~40), usar inferência por bootstrap selvagem agrupado ou permutação da atribuição, e declarar a limitação.
- Reportar **intervalo de confiança de 95%** e efeito em unidades substantivas: DP da proficiência e, quando houver escala estável, pontos; comparar com o ganho médio de um ano letivo típico na mesma avaliação, com fonte declarada.
- **Poder/detectabilidade:** com o n de escolas e a correlação intra-escola observados, qual o menor efeito detectável com poder de 80%? Se o IC inclui tanto zero quanto efeitos educacionalmente relevantes, a conclusão é “inconclusivo”, não “sem efeito”.
- Ponderação por matrículas: definir se o ATT é por escola ou por aluno; reportar a alternativa como sensibilidade.

## 5. Métricas de avaliação do desenho (não “acurácia”)

| Diagnóstico | Critério de leitura |
|---|---|
| Pré-tendências (estudo de evento) | Coeficientes pré próximos de zero em magnitude (DP/ano), sem padrão monotônico; teste conjunto reportado sem fetichismo do p |
| Balanceamento pós-pareamento | |SMD| < 0,1 nas covariáveis-chave; variâncias comparáveis |
| Suporte comum | % de tratadas sem par dentro do caliper; perfil das excluídas |
| Placebos (tempo e desfecho) | Efeitos placebo próximos de zero e menores que o efeito principal |
| Estabilidade entre especificações | Sinal e ordem de grandeza consistentes entre DiD, DiD+covariáveis, DiD pareado, ponderado |
| Atrito diferencial | Saída de escolas/participação na avaliação por grupo e ano; se diferencial, limites de sensibilidade para atrito |
| Composição | Matrículas e perfil do alunado por grupo ao longo do tempo (a política atraiu alunos diferentes?) |

## 6. Tratamento de viés — mapa de ameaças

| Ameaça | Direção provável | Mitigação/sensibilidade |
|---|---|---|
| Focalização em escolas em queda (regressão à média) | Superestima efeito | Parear em nível **e** tendência; pré-tendências; placebo temporal |
| Choque local correlacionado à adoção (outro programa simultâneo) | Ambígua | Inventário de políticas concomitantes; excluir municípios com co-intervenção em sensibilidade; efeitos fixos de região × ano quando houver graus de liberdade |
| Antecipação | Atenua o salto no ano de adoção | Excluir/deslocar ano de anúncio; coeficientes $k=-2,-1$ inspecionados |
| Transbordamento para controles vizinhas | Atenua efeito | Sensibilidade excluindo controles no mesmo município/rede próxima |
| Mudança de composição do alunado | Ambígua | Checar matrículas/perfil; Y padronizado; sensibilidade com painel balanceado |
| Erro de medida na data de adoção | Atenua e borra dinâmica | Validar data administrativa vs. início efetivo; sensibilidade ±1 ano |
| Violação moderada de tendências paralelas | Proporcional à violação | Análise de sensibilidade: quanto de tendência diferencial pós (DP/ano) anularia o efeito; reportar o ponto de ruptura |

## 7. Sensibilidade e robustez (pacote mínimo)

1. Janelas alternativas (excluir ano de transição; pós de 2 vs. 4 anos).
2. Grupo de controle alternativo (nunca tratadas vs. ainda não tratadas, se escalonado).
3. Com/sem ponderação por matrículas; painel balanceado vs. desbalanceado.
4. Caliper e razão de pareamento alternativos; ponderação em vez de pareamento.
5. Sensibilidade a tendências não paralelas: recalcular o ATT subtraindo tendências diferenciais hipotéticas de magnitude calibrada pelas pré-tendências observadas.
6. Heterogeneidade apenas pré-especificada (2–4 cortes), com IC e leitura de multiplicidade; qualquer outro subgrupo é exploratório e rotulado como tal.

## 8. Reprodutibilidade

Semente fixa em qualquer etapa aleatória (pareamento com desempate, bootstrap); versões de pacotes registradas; base analítica congelada com hash/contagem de linhas por etapa de filtragem (fluxograma de inclusão); script único de ponta a ponta (`04_roteiro_analise.py`) que regenera tabelas e figuras em `saidas/`. Nenhum número do texto deve existir sem uma célula de saída correspondente.
