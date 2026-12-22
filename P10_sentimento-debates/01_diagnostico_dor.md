# P10 — Sentimento e polarização em debates legislativos/setoriais

## 1. Identificação do projeto

| Item | Especificação |
|---|---|
| Código | P10 |
| Área temática | Processamento de linguagem natural (NLP) aplicado a debates legislativos e consultas/debates setoriais |
| Problema estatístico/operacional | Medir sentimento e polarização em textos de debate sem confundir tema, posição, tom e artefato de coleta; demonstrar que tópicos e escores são estáveis sob reamostragem e mudança de janela |
| Tipo de estudo predominante | Observacional, corpus longitudinal agrupado por sessão/debate e por tema de pauta |
| Produto analítico | Corpus auditado, escore de sentimento validado, índices de polarização por sessão-tema-período, tópicos com evidência de estabilidade e limites de interpretação declarados |

## 2. Dor real do TCC

A dor típica é produzir um gráfico de “sentimento ao longo do tempo” ou uma nuvem de palavras e chamar isso de polarização. Três confusões precisam ser desfeitas antes de qualquer modelo:

1. **Tema não é posição.** Falar muito de um assunto (tópico dominante) não diz se o tom é favorável ou contrário, nem se os lados se afastaram.
2. **Sentimento médio não é polarização.** Uma média próxima de zero pode significar consenso neutro ou dois polos intensos que se cancelam. Polarização é propriedade da **distribuição** (dispersão, bimodalidade, distância entre grupos, massa nos extremos), não só da média.
3. **Tópico de modelo não é tema real.** Um componente de redução de dimensionalidade é uma estrutura estatística de coocorrência de termos; só ganha interpretação temática após leitura de documentos representativos, checagem de estabilidade e confronto com a pauta.

Somam-se problemas de corpus: textos repetidos por republicação, trechos regimentais padronizados (“ordem do dia”, fórmulas de abertura), transcrições com erro, documentos de tamanhos muito diferentes e mudança de composição da pauta ao longo do tempo — que simula mudança de sentimento quando só mudou o assunto debatido.

### Exemplo de formulação operacional

Intervenções transcritas em sessões/debates sobre pautas legislativas ou setoriais (por exemplo, audiências e consultas sobre regulação, orçamento, saúde, educação ou infraestrutura), segmentadas em unidades de fala/documento, classificadas por tema de pauta e período, com sentimento estimado por método validado e polarização agregada por sessão-tema.

A análise é sobre **textos e agregados** (sessão, tema, período, bloco institucional codificado), não sobre pessoas: nenhum resultado é apresentado como atributo individual.

## 3. Variável resposta (Y)

| Nível | Y | Tipo | Uso |
|---|---|---|---|
| Documento/fala | Escore de sentimento contínuo (ex.: probabilidade ou escore em [-1, 1]) | Contínua limitada | Análise principal; preserva intensidade e incerteza |
| Documento/fala | Classe de sentimento: negativo / neutro / positivo | Ordinal derivada | Comunicação e matriz de confusão; limiares declarados e testados em sensibilidade |
| Documento/fala | Distribuição de tópicos / tópico dominante | Composicional / categórica | Estratificação temática; nunca interpretada isoladamente como posição |
| Sessão-tema-período | Índices de polarização: dispersão, proporção nos extremos, bimodalidade, distância entre distribuições de blocos | Contínua agregada | Resposta principal para a pergunta de polarização |
| Sessão-tema-período | Sentimento médio/mediano e quantis | Contínua agregada | Contexto do nível, sempre acompanhado da dispersão |

**Regra de ouro:** polarização se reporta com pelo menos um índice de dispersão/extremos e um de separação entre grupos, com tamanho do agregado (nº de documentos e de sessões) ao lado. Média sozinha não sustenta afirmação de polarização.

## 4. Covariáveis (X) e fatores de estratificação

| Grupo | Exemplos de X | Papel esperado |
|---|---|---|
| Pauta | Tema oficial da pauta, tipo de proposição/consulta, fase de tramitação, caráter deliberativo ou audiência | Principal confundidor: composição temática muda com o tempo |
| Tempo | Data, período legislativo/regulatório, proximidade de votação ou de decisão | Tendência, quebra estrutural, efeito de evento |
| Estrutura do debate | Casa/comissão/instância codificada, formato (plenário, audiência, consulta escrita), bloco institucional codificado de forma agregada | Estratificação e distância entre distribuições |
| Documento | Nº de tokens, duração da intervenção, tipo de texto (transcrição, nota, manifestação escrita), presença de citação/anexo | Viés de comprimento e de gênero textual sobre o escore |
| Qualidade do texto | Taxa de caracteres estranhos, proporção de trechos regimentais, duplicidade, idioma detectado | Filtro e auditoria; não é covariável substantiva |
| Contexto externo | Indicadores do setor no período, quando a pergunta for associativa | Covariável de período; risco de confusão ecológica declarado |

Variáveis derivadas do próprio texto que vazam o rótulo (por exemplo, termo que só aparece em manifestações de um lado por construção da coleta) devem ser identificadas na auditoria de vazamento antes da modelagem supervisionada.

## 5. Unidade amostral e estrutura dos dados

| Unidade | Definição | Observações sobre dependência |
|---|---|---|
| Token/termo | Unidade de contagem após pré-processamento | Não é unidade amostral; contagens dentro do documento são dependentes |
| Documento/fala | Intervenção ou manifestação segmentada por regra declarada | Unidade de sentimento e de tópico; documentos da mesma sessão compartilham pauta, vocabulário e dinâmica |
| Sessão/debate | Conjunto de documentos de um mesmo evento | Agrupamento (cluster) para validação, bootstrap e intervalos |
| Sessão-tema | Agregado onde a polarização é calculada | Exige n mínimo; agregados pequenos geram índices instáveis |
| Período | Janela temporal de agregação (mês, trimestre, fase) | Composição de pauta varia entre períodos; comparar sem ajustar tema confunde tendência |

Estrutura resultante: documentos **aninhados em sessões**, sessões ordenadas no tempo, temas cruzando períodos de forma desbalanceada. Aleatorizar documentos entre treino e teste mistura a mesma sessão dos dois lados e superestima o desempenho — a validação precisa respeitar sessão e tempo.

## 6. Perguntas e hipóteses operacionais

1. O sentimento médio e, separadamente, a dispersão/extremos mudaram entre períodos **dentro do mesmo tema**, além do esperado por reamostragem de sessões?
2. A distância entre distribuições de sentimento de blocos institucionais aumentou, ou apenas a média de um bloco se deslocou?
3. Os tópicos obtidos são estáveis sob mudança de semente, de metade do corpus (por sessões) e de janela temporal, a ponto de sustentar interpretação temática?
4. O método de sentimento (léxico, modelo supervisionado ou combinação) mantém desempenho e calibração em sessões futuras e em tema não visto, ou degrada a ponto de exigir revalidação?
5. Quanto da variação aparente de sentimento é explicada por composição de pauta, comprimento e gênero textual, e quanto resta como sinal substantivo?

## 7. Armadilhas metodológicas comuns

| Armadilha | Por que invalida a conclusão | Salvaguarda |
|---|---|---|
| Chamar média de sentimento de “polarização” | Polos opostos se cancelam na média | Índices de dispersão, extremos, bimodalidade e separação entre grupos |
| Interpretar tópico como posição favorável/contrária | Coocorrência de termos mistura quem defende e quem ataca o mesmo assunto | Tópico para estratificar; sentimento/posição medido separadamente, com validação própria |
| Escolher nº de tópicos só por uma métrica de coerência | Coerência favorece tópicos triviais ou em excesso; não mede estabilidade nem utilidade | Grade de k com coerência, estabilidade entre sementes/metades, leitura de documentos e sensibilidade das conclusões |
| Projetar em 2D (redução para visualização) e medir distância no gráfico | Projeções não lineares distorcem distâncias e densidades; agrupamento visual pode ser artefato | Visualização como ilustração; medidas calculadas no espaço original/reduzido linear declarado |
| Validação aleatória por documento | Mesma sessão, pauta e vocabulário nos dois lados; vazamento otimista | Validação agrupada por sessão e validação temporal (treino no passado, teste no futuro) |
| Vazamento por duplicatas e republicações | Mesmo texto em treino e teste infla acurácia e contagens de tópico | Deduplicação exata e aproximada antes de qualquer divisão |
| Trechos regimentais e fórmulas padronizadas no corpus | Criam tópico artificial e diluem sentimento | Remoção auditada de boilerplate, com lista versionada e contagem do removido |
| Léxico de sentimento fora de domínio sem validação | Termos técnicos/regimentais com carga em léxico geral geram falso sentimento; negação e ironia invertem sinal | Amostra anotada do próprio corpus; regra de negação; erro analisado por tema e por classe |
| Ignorar desbalanceamento de classes | Acurácia alta escondendo falha total na classe minoritária (geralmente o polo de interesse) | Métricas por classe, macro-F1, acurácia balanceada e matriz de confusão |
| Comparar períodos sem ajustar composição de pauta | Mudança de assunto simula mudança de tom | Comparação dentro de tema e/ou padronização por tema; decomposição composição × dentro do tema |
| Agregar polarização com n pequeno | Poucos documentos geram bimodalidade e extremos por acaso | n mínimo por agregado, intervalos por bootstrap de sessões, encolhimento/supressão de agregados frágeis |
| Tratar escore de modelo como medida exata | Erro de classificação diferencial por tema/período vira “tendência” | Calibração, análise de erro por estrato e análise de sensibilidade a limiares |
| Pré-processamento não registrado (stopwords, stemming, n-gramas) | Resultado irreproduzível; escolhas mudam tópicos e sentimento | Pipeline versionado, vocabulário e parâmetros exportados |
| Inferir intenção ou atributo de pessoas a partir do texto | Salto ecológico e ético: o dado é discurso público agregado, não medida psicológica individual | Conclusões restritas a textos/agregados; linguagem de “tom das intervenções”, não de traço pessoal |

## 8. Critérios de aceite do diagnóstico

- Regra de segmentação do documento, critérios de inclusão/exclusão e janela temporal registrados.
- Tema de pauta e bloco institucional codificados de forma agregada, sem exposição de identidade pessoal nos resultados.
- Amostra de anotação manual planejada (tamanho, dupla anotação de subamostra, guia de rotulagem com exemplos de negação/ironia/neutralidade técnica).
- Definição prévia dos índices de polarização e do n mínimo por agregado.
- Plano de validação por sessão e por tempo aprovado antes de treinar modelo supervisionado.
- Critério de estabilidade de tópicos definido antes de interpretar qualquer tópico (sementes, metades por sessão, alinhamento entre soluções).
