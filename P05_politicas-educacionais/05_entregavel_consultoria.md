# P05 — Entregável de consultoria: da análise aos capítulos

## 1. Sumário executivo

Este projeto entrega uma avaliação de efetividade com desenho quase-experimental: painel escola–ano, diferença em diferenças (DiD) com efeitos fixos como estimador principal, estudo de evento para pré-tendências e dinâmica, e pareamento por escore de propensão (1:2, com caliper) seguido de DiD pareado como camada de robustez sobre o suporte comum. A inferência usa erros-padrão agrupados no nível de atribuição do tratamento. O roteiro executável (`04_roteiro_analise.py`) valida o protocolo em dados simulados com efeito verdadeiro conhecido e exporta todas as tabelas e figuras para `saidas/`; na aplicação empírica, troca-se apenas a camada de leitura dos dados.

A mensagem central a preservar na escrita: **o resultado é um efeito estimado sob pressupostos declarados, com intervalo de confiança e diagnósticos — não uma prova causal incondicional.** A comparação ingênua entre tratadas e controle no período pós deve aparecer apenas como evidência do viés de seleção que o desenho corrige, nunca como resultado.

## 2. O que entra em cada capítulo

### 2.1 Metodologia

| Bloco | Conteúdo obrigatório |
|---|---|
| Pergunta e estimando | ATT sobre proficiência padronizada (Y primário) e aprovação (Y secundário); população elegível; definição de tratamento (adesão vs. início efetivo vs. dose) e data de adoção |
| Fontes e construção do painel | Bases utilizadas, chaves de ligação, taxa de casamento, harmonização de códigos, fluxograma de inclusão (universo → elegíveis → com dados pré/pós → suporte comum), tratamento de anos sem avaliação |
| Variáveis | Dicionário resumido (versão completa em `03_estrutura_dados.md`); padronização de Y por ano × etapa × componente e sua implicação interpretativa; regra “só covariáveis pré-tratamento no ajuste” |
| Estratégia de identificação | Equação do DiD com efeitos fixos; pressuposto de tendências paralelas em linguagem substantiva; ausência de antecipação e de transbordamento; estrutura de adoção (simultânea ou escalonada) e estimador correspondente |
| Pareamento | Modelo do escore, covariáveis basais (incluindo nível e tendência prévia), razão 1:2, caliper, reposição, critério de balanceamento (SMD) e destino das tratadas sem par |
| Inferência | Agrupamento dos erros-padrão e justificativa pelo nível de atribuição; ponderação por matrículas e o alvo correspondente (efeito por escola vs. por aluno); menor efeito detectável |
| Robustez pré-especificada | Placebo temporal, janelas alternativas, controle alternativo, sensibilidade a tendências não paralelas, heterogeneidade limitada e declarada |
| Reprodutibilidade | Semente, versões, base congelada, script de ponta a ponta |

### 2.2 Resultados

Ordem recomendada — diagnóstico antes do coeficiente:

1. **Seleção e comparabilidade:** tabela de balanceamento basal (SMD antes/depois do pareamento) e figura de suporte comum do escore. Frase de leitura: quão diferentes eram tratadas e controle antes, e o que o pareamento conseguiu igualar.
2. **Trajetórias e pré-tendências:** figura de médias por grupo ao longo dos anos e gráfico do estudo de evento com IC 95%. Leitura explícita dos coeficientes pré-adoção em magnitude (DP/ano), não apenas “não significativos”.
3. **Efeito principal:** tabela com DiD principal, DiD pareado e placebo temporal lado a lado (coeficiente, EP agrupado, IC 95%), mais a comparação ingênua rotulada como enviesada, se for mostrada. Convergência entre especificações é o argumento; divergência deve ser explicada.
4. **Dinâmica:** coeficientes por ano desde a adoção — efeito imediato, crescimento, estabilização ou dissipação — com cautela sobre anos de transição e choques comuns.
5. **Desfecho secundário e mecanismo:** efeito sobre aprovação lido em conjunto com proficiência (ganho de fluxo sem ganho de aprendizagem, ou vice-versa, muda a interpretação de política).
6. **Heterogeneidade pré-especificada:** poucos cortes, com IC, sem caça a subgrupo significativo.
7. **Sensibilidade:** ponto de ruptura — que tendência diferencial sustentada anularia o efeito — comparado às pré-tendências observadas.

### 2.3 Discussão

- Interpretar a magnitude em unidades educacionais: DP de proficiência, equivalência aproximada em fração de ano letivo típico (com fonte e cautela), e relevância frente ao custo por aluno, se houver dado de custo.
- Confrontar o mecanismo: o desenho da política (formação, material, tempo integral, gestão) previa efeito por qual canal, e os resultados de proficiência vs. fluxo são coerentes com esse canal?
- Discutir validade externa: efeito sobre tratadas no suporte comum não é automaticamente o efeito de expandir para escolas diferentes das tratadas atuais.
- Implicações de gestão proporcionais à evidência: manter, ajustar dose/focalização, pilotar expansão com avaliação embutida — sem recomendação mais forte do que o desenho sustenta.
- Agenda de monitoramento: indicadores anuais, regra de decisão futura e o que seria necessário para uma avaliação mais forte (ex.: entrada escalonada sorteada entre elegíveis em expansão futura).

## 3. Tabelas e figuras sugeridas (mapa para `saidas/`)

| Item no texto | Arquivo gerado pelo roteiro | Leitura esperada |
|---|---|---|
| Tabela 1 — Amostra e médias por ano/grupo | `01_eda_por_ano_grupo.csv` | Tamanho do painel, desequilíbrio basal visível |
| Tabela 2 — Balanceamento | `02_balanceamento.csv` | SMD antes/depois; meta \|SMD\| < 0,1 |
| Tabela 3 — Efeitos estimados | `03_resultados_did.csv` | Ingênua (enviesada), DiD principal, aprovação, DiD pareado, placebo |
| Figura 1 — Trajetórias por grupo | `fig1_trajetorias_por_grupo.png` | Nível basal distinto, choques comuns, divergência pós |
| Figura 2 — Estudo de evento | `fig2_estudo_de_evento.png` | Pré-tendências e perfil dinâmico com IC |
| Figura 3 — Suporte comum | `fig3_suporte_comum.png` | Sobreposição dos escores; extrapolação evitada |
| Tabela 4 — Estudo de evento (valores) | `04_estudo_de_evento.csv` | Coeficientes e IC por tempo relativo |
| Quadro de sensibilidade | `05_sensibilidade_tendencias.csv` | Tendência diferencial que anularia o efeito |

Na versão empírica, acrescentar: fluxograma de inclusão de escolas e tabela de atrito/participação na avaliação por grupo e ano.

## 4. Frases-modelo neutras (adaptar números e contexto)

- “O estimando de interesse é o efeito médio da política sobre as escolas tratadas, em relação ao cenário contrafactual de não exposição no mesmo período.”
- “A identificação repousa no pressuposto de que, na ausência da política, escolas tratadas e de controle teriam seguido trajetórias médias paralelas de proficiência, condicional às características basais. Esse pressuposto não é testável no período pós-intervenção; sua plausibilidade é examinada por meio das pré-tendências, do balanceamento basal e de exercícios de placebo.”
- “Antes da intervenção, as escolas tratadas apresentavam proficiência média inferior à das escolas de controle, padrão consistente com a focalização do programa. Por essa razão, comparações de nível no período pós-intervenção não são interpretadas como efeito da política.”
- “Estima-se efeito médio de [X] desvios-padrão sobre a proficiência (IC 95%: [a; b]), com erros-padrão agrupados por [escola/município]. A estimativa obtida no conjunto pareado, restrito ao suporte comum, foi de [Y] desvios-padrão (IC 95%: [c; d]).”
- “Os coeficientes anteriores à adoção são pequenos em magnitude e sem padrão monotônico, o que é compatível com — embora não prove — o pressuposto de tendências paralelas.”
- “Seria necessária uma tendência diferencial favorável às escolas tratadas de aproximadamente [Z] desvios-padrão ao ano, sustentada durante todo o período pós-intervenção, para explicar integralmente o efeito estimado na ausência de efeito real.”
- “Os resultados referem-se às escolas tratadas com pares comparáveis no grupo de controle e não devem ser extrapolados, sem análise adicional, para escolas com perfil distinto do observado entre as tratadas.”

Frases a evitar: “a política comprovou…”, “o efeito é significativo, logo relevante”, “não houve efeito” quando o IC é largo (o correto é “os dados são compatíveis com efeitos entre [a] e [b]”), e qualquer leitura causal de coeficiente de covariável de controle.

## 5. Limitações a declarar

1. Desenho observacional: tendências paralelas contrafactuais são pressuposto, não fato; confundimento por choques locais correlacionados à adoção não pode ser excluído por completo.
2. Definição administrativa de tratamento pode divergir da exposição efetiva (dose, fidelidade de implementação não observadas); o efeito estimado é o da oferta/adesão conforme definida.
3. Proficiência padronizada por edição mede posição relativa; ganhos absolutos comuns a toda a rede são removidos pela padronização e pelos efeitos de ano.
4. Atrito de escolas e participação diferencial na avaliação podem enviesar resultados se relacionados ao tratamento; reportar as checagens realizadas.
5. Transbordamento para escolas de controle próximas atenuaria o efeito estimado; declarar a sensibilidade adotada.
6. Validade externa limitada ao perfil das tratadas no suporte comum e ao período analisado, que pode incluir choques atípicos de calendário/escala.
7. Heterogeneidade além dos cortes pré-especificados é exploratória e sujeita a multiplicidade.

## 6. Checklist de entrega

- [ ] Estimando, definição de tratamento e população-alvo escritos antes dos resultados.
- [ ] Fluxograma de inclusão e taxas de casamento entre bases reportados.
- [ ] Balanceamento e suporte comum apresentados; tratadas sem par quantificadas e caracterizadas.
- [ ] Estudo de evento com IC como figura central; pré-tendências lidas em magnitude.
- [ ] Efeito principal com IC agrupado, em DP e em leitura substantiva; especificações de robustez na mesma tabela.
- [ ] Placebo e sensibilidade a tendências não paralelas reportados, mesmo se desfavoráveis.
- [ ] Limitações declaradas e recomendações proporcionais à força do desenho.
- [ ] Todos os números do texto rastreáveis a arquivos em `saidas/` gerados pelo script.
