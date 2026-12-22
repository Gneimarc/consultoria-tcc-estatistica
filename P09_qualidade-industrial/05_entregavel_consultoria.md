# P09 — Entregável de consultoria: qualidade e conformidade de processos industriais

## 1. Sumário executivo

O entregável traduz a análise em três conclusões separadas e auditáveis — **estabilidade**, **capacidade/medição** e **decisão de conformidade** — em vez de um índice único de “qualidade”. A ordem de leitura é obrigatória:

1. Se o processo não está estável, capacidade é reportada por fase como desempenho descritivo e a recomendação principal é tratar a causa especial, não “melhorar o Cpk”.
2. Se o sistema de medição consome parcela relevante da tolerância, parte do problema é metrológico: apertar o processo sem melhorar a medição produz decisão de conformidade ruidosa.
3. Conformidade de item próximo ao limite é decisão sob incerteza, com regra declarada e risco quantificado — não leitura direta do instrumento.

### Leitura do exemplo simulado que acompanha o projeto

Os valores abaixo vêm de `04_roteiro_analise.py` sobre dados **simulados** com causa especial embutida; servem para demonstrar o formato de leitura, não como evidência sobre processo real.

| Objeto | Resultado do exemplo simulado | Leitura de consultoria |
|---|---|---|
| Estabilidade | 10 de 20 subgrupos da Fase II com sinal; sinais concentrados a partir do subgrupo 29 | Mudança de nível sustentada, não ruído: investigar o que mudou nesse marco (lote, setup, ferramenta) antes de qualquer recálculo de limites |
| Capacidade Fase I | Cpk = 1,38, IC95% por bootstrap de subgrupos [1,17; 1,61] | Estimativa pontual acima de 1,33, mas o limite inferior do intervalo fica abaixo: a afirmação “capaz” depende do critério (pontual vs. limite inferior) declarado |
| Desempenho Fase II | Cpk = 1,04; Ppk = 0,78 | A divergência Cpk × Ppk denuncia variação entre subgrupos/fases: o problema é deslocamento do processo, não só dispersão curta |
| Sistema de medição | %GRR estudo = 15,68%; %tolerância (6σ) = 22,45%; ndc = 8 | Faixa condicional: discrimina o processo (ndc adequado), mas consome parcela relevante da tolerância para decisão de aceitação |
| Incerteza | u combinada = 0,088 mm; U (k = 2) = 0,177 mm; Monte Carlo confere (0,088 mm) | Repetibilidade responde por cerca de 79% da variância do orçamento: é a alavanca prioritária de melhoria metrológica |
| Regra de decisão | Banda de guarda U desloca o limite de aceitação superior de 51,20 para 51,02 mm; item medido em 51,15 mm tem risco específico estimado de 28,6% de estar acima do LSE | Aceitação simples no limite compartilha risco de forma invisível; a banda torna o risco explícito e exige destino definido para itens retidos |

## 2. O que entra em cada capítulo

### 2.1 Metodologia

- Característica crítica, unidade, LIE/LSE/alvo, origem da especificação e regra de decisão de conformidade declarada.
- Definição de subgrupo racional (tamanho, frequência, homogeneidade de máquina/turno/lote) e justificativa operacional.
- Delimitação Fase I/Fase II, critério de exclusão de pontos da Fase I e conjunto de regras de sinal adotado, com o custo de alarme falso reconhecido.
- Desenho do estudo de medição: nº de peças/condições/réplicas, cobertura da faixa, cegamento, aleatorização da ordem e convenções (%GRR de estudo, %tolerância com 6σ, inclusão da interação na reprodutibilidade).
- Modelo de medição e orçamento de incerteza: fontes, tipo A/B, distribuições, divisores, coeficientes de sensibilidade e tratamento de covariância.
- Métodos de estimação (componentes de variância por momentos ou máxima verossimilhança restrita), intervalo para capacidade por bootstrap de subgrupos/lotes e validação por blocos temporais/agrupamento para qualquer modelo preditivo.
- Reprodutibilidade: semente, versões, parâmetros de carta e registro de exclusões/sinais.

### 2.2 Resultados

Ordem sugerida, espelhando a lógica estabilidade → medição → capacidade → decisão:

1. Auditoria de dados e fluxo de itens (completude, resolução efetiva, reconciliação produzidos × destinos).
2. Descrição estratificada por máquina/cavidade/turno/lote antes de qualquer agregado.
3. Cartas de controle com fases e marcos de intervenção; tabela de sinais por regra e subgrupo.
4. Checagem de pressupostos (distribuição por estrato, autocorrelação, homogeneidade de variância) e consequências adotadas.
5. Estudo de medição: tabela de análise de variância, componentes de variância, %GRR estudo, %tolerância, ndc e leitura da interação.
6. Capacidade/desempenho por fase com intervalos; proporção fora da especificação observada e estimada sob modelo, rotuladas separadamente.
7. Orçamento de incerteza com contribuição percentual por fonte e conferência por Monte Carlo.
8. Regra de decisão: limites de aceitação com/sem banda de guarda e risco específico perto dos limites.

### 2.3 Discussão

- Interpretação substantiva dos sinais: o que mudou, quando, e quais causas são compatíveis/incompatíveis com o padrão (nível vs. dispersão vs. estrato específico).
- Separação entre problema de processo, problema de medição e problema de especificação: cada um tem dono, custo e prazo diferentes.
- Priorização de ações pela decomposição de variância e pelo orçamento de incerteza (maior componente primeiro), com efeito esperado quantificado quando possível.
- Confronto com a literatura/normas do setor apenas onde o desenho for comparável (mesmo tipo de subgrupo, mesma convenção de %GRR); divergência de convenção é declarada, não escondida.
- Recomendação de confirmação: experimento planejado para fator operacional suspeito, nova Fase I após intervenção, ou reestudo de medição após melhoria do instrumento/fixação.
- Implicação operacional da regra de decisão: quantos itens caem na banda de guarda, custo de reter/remedir versus risco de aceitação indevida.

## 3. Tabelas e figuras sugeridas

| Nº | Elemento | Conteúdo mínimo | Arquivo de origem no roteiro |
|---|---|---|---|
| Tabela 1 | Auditoria e descrição estratificada | n, média, desvio, quantis e % fora da especificação por fase/máquina/lote/turno | `saidas/resumo_eda.csv` |
| Figura 1 | Cartas X̄ e R | Limites da Fase I, divisão de fases, marcos de intervenção; sem limites de especificação | `saidas/fig_carta_xbar_r.png`, `saidas/carta_subgrupos.csv` |
| Figura 2 | Distribuição por fase | Histograma com LIE/LSE/alvo | `saidas/fig_histograma_fases.png` |
| Tabela 2 | Pressupostos | Normalidade de resíduos, homogeneidade, autocorrelação e decisão adotada | `saidas/pressupostos.csv` |
| Tabela 3 | Análise de variância do estudo de medição | Fontes, gl, SQ, QM, F, p | `saidas/anova_grr.csv` |
| Figura 3 / Tabela 4 | Componentes de variância | Desvio por componente, %GRR estudo, %tolerância, ndc | `saidas/fig_componentes_grr.png`, `saidas/componentes_variancia.csv` |
| Tabela 5 | Capacidade/desempenho | Cp, Cpk com IC, Pp, Ppk, % fora observado vs. estimado, por fase | `saidas/capacidade.csv` |
| Figura 4 / Tabela 6 | Orçamento de incerteza | Contribuição % por fonte, u combinada, U e conferência Monte Carlo | `saidas/fig_orcamento_incerteza.png`, `saidas/orcamento_incerteza.csv` |
| Tabela 7 | Regra de decisão | Risco específico e aceitação com/sem banda de guarda perto dos limites | `saidas/regra_decisao_risco.csv` |

Toda figura de dados simulados, se usada como ilustração metodológica, é legendada como simulada; figura de resultado do TCC usa exclusivamente a base real auditada.

## 4. Frases-modelo neutras (adaptar números e contexto)

- “Os limites de controle foram estimados exclusivamente na janela de referência (Fase I) e aplicados sem recálculo à janela de monitoramento (Fase II), de modo que sinais na Fase II indicam mudança em relação ao comportamento de referência.”
- “Foram observados sinais de causa especial em [x] de [n] subgrupos da Fase II, concentrados a partir de [marco], padrão compatível com deslocamento de nível e incompatível com variação de causa comum sob os limites adotados.”
- “Como o processo não se manteve estável na janela completa, os índices calculados sobre essa janela são reportados como desempenho descritivo (Pp/Ppk) e não como capacidade.”
- “O sistema de medição apresentou %GRR de estudo de [x]% e %tolerância de [y]% (convenção 6σ), com [z] categorias distintas, situando-se na faixa condicional: discrimina a variação do processo, mas consome parcela relevante da tolerância na decisão de aceitação.”
- “A incerteza combinada foi de [u] [unidade] e a incerteza expandida (k = 2) de [U] [unidade]; a maior contribuição para a variância combinada foi [fonte], com [p]% do total.”
- “Adotou-se banda de guarda de [fração] de U, deslocando o limite de aceitação para [valor]; itens na zona de guarda são [destino definido]. Sob aceitação simples, um item medido em [valor] teria risco específico estimado de [r]% de não conformidade.”
- “A associação entre [fator operacional] e a característica é observacional e pode refletir confusão com [lote/turno/tempo]; sua confirmação requer experimento planejado com aleatorização.”

## 5. Limitações a declarar

- Janela de referência finita: limites de controle e Cpk carregam incerteza de estimação; intervalos acompanham as estimativas.
- Capacidade e proporção fora da especificação dependem do modelo distributivo adotado, sobretudo nas caudas; mistura de estratos não resolvida invalida a tradução para ppm.
- Estudo de medição vale para as condições, faixa de peças e instrumento avaliados; mudança de fixação, faixa ou procedimento exige reestudo.
- Orçamento de incerteza depende das fontes incluídas e das distribuições assumidas; fonte omitida não é fonte zero, e independência entre fontes é uma hipótese declarada.
- Análise observacional de fatores operacionais não sustenta recomendação causal de ajuste sem experimento de confirmação.
- Resultados de simulação demonstram o método e não constituem evidência sobre o processo estudado.
- Regra de decisão equilibra riscos do produtor e do consumidor segundo critério declarado; outro critério de risco produziria outra banda de guarda.

## 6. Checklist de entrega da consultoria

- [ ] Base analítica versionada + dicionário de variáveis conferido contra os arquivos.
- [ ] Registro de exclusões da Fase I e de sinais da Fase II com motivo/marco.
- [ ] Tabelas e figuras regeneráveis pelo roteiro, com sementes e parâmetros registrados.
- [ ] Convenções declaradas: estimador de σ de cada índice, 6σ no %tolerância, interação na reprodutibilidade, k da incerteza expandida.
- [ ] Regra de decisão e destino de itens na banda de guarda definidos antes da inspeção.
- [ ] Limitações e próximos passos (confirmação experimental, nova Fase I, melhoria de medição) escritos na Discussão.
