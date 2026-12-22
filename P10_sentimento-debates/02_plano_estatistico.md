# P10 — Plano estatístico: sentimento e polarização em debates legislativos/setoriais

## 1. Desenho do estudo

Estudo observacional de corpus longitudinal. Não há aleatorização de pauta, formato ou composição do debate; portanto, o plano separa três camadas e não permite que uma sustente conclusão da outra:

1. **Medição textual:** sentimento por documento e tópicos do corpus, com validação própria.
2. **Agregação:** índices de nível e polarização por sessão-tema-período, com incerteza por reamostragem de sessões.
3. **Comparação:** diferenças entre períodos/blocos dentro de tema, com ajuste de composição e leitura associativa — linguagem causal só com desenho adicional (por exemplo, interrupção temporal bem delimitada e controles), que deve ser justificado à parte.

### 1.1 Corpus e segmentação

- Janela temporal, instâncias (casa/comissão/consulta setorial) e tipos de documento definidos antes da coleta; critérios de inclusão/exclusão registrados com contagens em cada etapa (funil do corpus).
- Unidade de análise: intervenção/manifestação segmentada por regra declarada (mudança de turno de fala, documento de consulta, trecho de audiência). Documentos muito longos podem ser segmentados em janelas com regra fixa, registrando o documento de origem como agrupamento.
- Deduplicação exata (hash do texto normalizado) e aproximada (similaridade alta entre documentos) **antes** de qualquer divisão treino/teste e antes de contar tópicos.
- Remoção de trechos regimentais/formulários padronizados por lista versionada, com proporção removida reportada por período — remoção que varia no tempo pode fabricar tendência.

### 1.2 Anotação de referência

- Amostra estratificada por período × tema × escore preliminar do léxico, para não anotar só casos fáceis.
- Guia de rotulagem: definição de positivo/negativo/neutro **em relação ao objeto do debate** (proposta/tema), tratamento de negação, ironia, citação de terceiros, neutralidade técnica e texto misto.
- Dupla anotação independente em subamostra, com concordância reportada (percentual e kappa, por classe) e adjudicação registrada; concordância baixa na classe neutra é esperada e deve aparecer na interpretação dos limiares.
- A amostra anotada é o padrão de validação do sentimento; léxico ou modelo sem confronto com ela é apenas escore exploratório.

## 2. Hipóteses e testes

| Pergunta | Hipótese nula operacional | Procedimento | Leitura correta |
|---|---|---|---|
| Nível de sentimento mudou no período | Distribuição do escore igual entre períodos, dentro do tema | Comparação de medianas/quantis com bootstrap por sessões; modelo de regressão do escore com efeitos de tema/formato/comprimento e erro agrupado por sessão | Diferença de média sem dispersão não é polarização |
| Polarização aumentou | Dispersão/extremos/separação iguais entre períodos, dentro do tema | Diferença dos índices de polarização com intervalo por bootstrap de sessões; teste de permutação de período respeitando sessões quando o desenho permitir | Índice sem intervalo e sem n do agregado não sustenta afirmação |
| Blocos se afastaram | Distribuições de sentimento dos blocos sobrepostas na mesma medida | Distância entre medianas/quantis, sobreposição de distribuições e diferença de proporção nos extremos, com bootstrap por sessões | Afastamento pode vir de um bloco só se movendo; reportar os dois lados |
| Tópicos são estáveis | Soluções de sementes/metades distintas não se correspondem | Alinhamento de tópicos por similaridade de cosseno entre vetores de termos; similaridade média e sobreposição dos 10 termos principais | Tópico instável é descrito como estrutura exploratória, não como tema |
| Método de sentimento generaliza | Desempenho em sessões futuras/tema novo igual ao de validação interna | Validação temporal e por tema retido; degradação reportada por classe | Queda relevante exige recalibração/reanotação, não apenas troca de limiar |

Múltiplas comparações (muitos temas × períodos) exigem controle ou, no mínimo, declaração de quais comparações eram primárias e quais são exploratórias.

## 3. Pré-processamento e representação

Pipeline fixo, versionado e exportado com o vocabulário:

1. Normalização de codificação e caixa; tratamento de acentos declarado (manter ou remover muda casamento com léxico).
2. Remoção de URLs, marcações e trechos regimentais por lista auditada.
3. Tokenização para português; tratamento de números, siglas e nomes de proposições (substituir por marcador ou manter, com justificativa — códigos de proposição podem vazar tema/período).
4. Stopwords de lista declarada, revisada para não remover negações e intensificadores quando o sentimento for o alvo.
5. Lematização ou radicalização: escolher uma, registrar ferramenta/versão e efeito em amostra de termos; não aplicar as duas em sequência sem justificativa.
6. N-gramas (uni + bigramas selecionados por frequência mínima) quando expressões compostas importarem; frequência mínima e máxima de documento declaradas para cortar termos raríssimos e ubíquos.
7. Representação TF-IDF com normalização por documento, para que documentos longos não dominem tópicos nem sentimento.

## 4. Modelos

### 4.1 Sentimento

Ordem de complexidade crescente, cada etapa comparada à anterior na mesma validação:

| Método | Quando usar | Limite conhecido |
|---|---|---|
| Léxico de sentimento em português com regra de negação/intensificador | Linha de base transparente; corpus sem anotação suficiente | Fora de domínio: termo técnico/regimental com carga indevida; ironia não capturada |
| Regressão logística / máquina de vetores de suporte linear sobre TF-IDF (ou sobre componentes reduzidos) | Com amostra anotada; coeficientes inspecionáveis por termo | Saco de palavras: ordem e escopo de negação limitados aos n-gramas incluídos |
| Modelo de linguagem pré-treinado ajustado | Apenas se houver anotação e validação temporal que mostrem ganho real sobre o linear | Custo, opacidade e risco de vazamento de período; ganho sem validação por sessão/tempo não é aceito |

- Saída principal: probabilidade/escore contínuo calibrado; classe derivada por limiares declarados, com análise de sensibilidade dos limiares.
- Calibração verificada em validação (curva de calibração / erro de calibração esperado) porque o escore alimenta índices agregados: escore mal calibrado distorce extremos e polarização.
- Análise de erro obrigatória por tema, período, comprimento e classe, com leitura de exemplos de erro classificados por tipo (negação, ironia, neutralidade técnica, citação, tema novo).

### 4.2 Redução de dimensionalidade e tópicos

| Método | Papel no plano | Cuidado |
|---|---|---|
| Decomposição em valores singulares truncada sobre TF-IDF (análise semântica latente) | Redução linear auditável; variância explicada por componente; espaço para agrupamento e para classificador | Componentes têm sinais arbitrários e misturam temas; interpretação por termos extremos nos dois polos |
| Fatoração de matriz não negativa (NMF) sobre TF-IDF | Tópicos como partes aditivas de termos, leitura direta dos termos principais por tópico | Solução depende de inicialização/semente — estabilidade é parte do resultado, não detalhe |
| Modelo probabilístico de tópicos (alocação latente) | Alternativa quando a pergunta pede distribuição de tópicos por documento com incerteza | Hiperparâmetros e semente afetam a solução; coerência e estabilidade continuam obrigatórias |
| Agrupamento de documentos no espaço reduzido | Conferência cruzada dos tópicos e leitura de documentos representativos | Nº de grupos e métrica de distância declarados; grupo não é tema sem leitura |

Escolha do número de tópicos/componentes por grade (ex.: k = 4, 6, 8, 10, 12) combinando: coerência de termos principais, estabilidade entre sementes e metades, variância explicada (na redução linear), tamanho mínimo de tópico e utilidade para a pergunta (estratificar sentimento sem fragmentar agregados). Nenhum critério isolado decide.

### 4.3 Polarização (índices agregados)

Calculados por sessão-tema ou período-tema, sempre com n de documentos e de sessões:

- **Dispersão:** desvio-padrão e amplitude interquartílica do escore.
- **Extremos:** proporção de documentos com escore além de limiares simétricos declarados (ex.: |escore| > 0,5), com sensibilidade ao limiar.
- **Bimodalidade:** coeficiente baseado em assimetria e curtose, acompanhado de histograma/densidade — coeficiente sem gráfico não é interpretado.
- **Separação entre blocos:** diferença de medianas, distância entre distribuições (por exemplo, distância de transporte unidimensional) e sobreposição estimada.
- **Composição temática:** participação de cada tópico no período, para decompor mudança de sentimento em efeito de composição (mudou o assunto) versus efeito dentro do tema (mudou o tom no mesmo assunto).

### 4.4 Validação cruzada adequada à estrutura

- **Agrupada por sessão:** todas os documentos de uma sessão ficam no mesmo lado da divisão; repetições com sementes registradas.
- **Temporal:** treino em períodos anteriores, teste em período posterior (janela expansiva ou deslizante), simulando uso prospectivo e detectando deriva de vocabulário/pauta.
- **Por tema retido:** quando a afirmação for generalização para tema novo, um tema inteiro fica fora do treino.
- Pré-processamento que aprende do corpus (vocabulário, IDF, tópicos) é ajustado **dentro** de cada dobra de treino e aplicado ao teste; ajustar no corpus inteiro antes de dividir é vazamento.

## 5. Métricas de avaliação

| Objeto | Métricas | Critério de leitura |
|---|---|---|
| Sentimento (classe) | Matriz de confusão, precisão/revocação/F1 por classe, macro-F1, acurácia balanceada | Acurácia global isolada é insuficiente sob desbalanceamento |
| Sentimento (escore) | Erro de calibração, escore de Brier, correlação com anotação contínua quando houver | Escore alimenta polarização; calibração governa extremos |
| Tópicos | Coerência dos termos principais, similaridade média entre soluções alinhadas, sobreposição de termos principais, tamanho dos tópicos | Estabilidade reportada junto a qualquer interpretação temática |
| Polarização | Índices com intervalos por bootstrap de sessões, n por agregado | Comparação só dentro de tema ou com padronização declarada |
| Robustez | Sensibilidade a limiares, a k, a remoção de boilerplate e a janela temporal | Conclusão que inverte sob variação razoável é reportada como frágil |

## 6. Pressupostos e checagem

1. **Saco de palavras:** ordem importa só via n-gramas incluídos; negação de longo alcance e ironia ficam como erro conhecido e quantificado na análise de erro.
2. **Estacionariedade de vocabulário:** checada pela validação temporal e pela taxa de termos fora do vocabulário por período.
3. **Anotação como referência:** concordância entre anotadores limita o desempenho alcançável; modelo “melhor que o acordo humano” na mesma amostra indica vazamento ou sobreajuste à amostra.
4. **Independência condicional entre documentos da mesma sessão:** falsa por construção; tratada por agrupamento em validação, bootstrap e erro-padrão.
5. **Escore comparável entre temas/períodos:** checada por calibração e erro por estrato; se o erro for diferencial, comparações são ajustadas ou restringidas.

## 7. Incerteza e viés

- **Incerteza de amostragem:** bootstrap reamostrando sessões inteiras (não documentos isolados) para índices agregados e diferenças entre períodos.
- **Incerteza de medição textual:** propagar erro de classificação em análise de sensibilidade — por exemplo, recalcular polarização com escores perturbados conforme a matriz de confusão de validação, ou restringir a documentos de alta confiança e comparar.
- **Viés de seleção do corpus:** debates transcritos/publicados podem não representar o debate total; cobertura por período/instância é tabelada e a população de inferência é declarada como o corpus acessível, não “o debate” em abstrato.
- **Viés de composição:** pauta, formato e comprimento mudam no tempo; decomposição composição × dentro do tema acompanha qualquer tendência reportada.
- **Viés de anotação:** guia, exemplos e adjudicação registrados; anotadores sem acesso ao escore do modelo durante a rotulagem de validação.
- **Deriva de conceito:** o significado político/setorial de termos muda; validação temporal e reanotação periódica são o controle, não o aumento de complexidade do modelo.

## 8. Reprodutibilidade

- Sementes fixas para divisão, inicialização de tópicos/agrupamento e bootstrap; versões e parâmetros do pipeline exportados.
- Corpus bruto imutável com registro de coleta; cada etapa de limpeza gera contagem de documentos/tokens removidos.
- Vocabulário, lista de stopwords/boilerplate e guia de anotação versionados junto aos resultados.
- O roteiro `04_roteiro_analise.py` reproduz a cadeia em corpus simulado com tópicos e sentimento conhecidos por construção (TF-IDF manual, redução por decomposição em valores singulares, NMF com múltiplas sementes, classificador linear treinado por gradiente, validação agrupada por sessão e temporal), servindo de referência auditável para o corpus real.
