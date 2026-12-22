# P10 — Entregável de consultoria: sentimento e polarização em debates legislativos/setoriais

## 1. Sumário executivo

O entregável separa três afirmações que costumam ser fundidas em uma só — **sobre o que se fala** (tópicos), **com que tom se fala** (sentimento) e **quão afastadas estão as posições nos textos** (polarização) — e exige evidência própria para cada uma:

1. Tópico só é interpretado como tema com estabilidade demonstrada entre sementes e metades do corpus, mais leitura de documentos representativos.
2. Sentimento só é interpretado com validação que respeita a estrutura do corpus (sessões e tempo) e com erro conhecido por classe e por estrato.
3. Polarização é afirmação sobre a distribuição (dispersão, extremos, distância entre blocos), reportada dentro de tema, com intervalo por bootstrap de sessões e n do agregado ao lado. Média de sentimento, isolada, não sustenta afirmação de polarização.

### Leitura do exemplo simulado que acompanha o projeto

Os valores abaixo vêm de `04_roteiro_analise.py` sobre corpus **simulado** com polarização crescente embutida e média aproximadamente estável; demonstram o formato de leitura e são otimistas em relação a corpus real (vocabulário controlado, sem ironia nem erro de transcrição).

| Objeto | Resultado do exemplo simulado | Leitura de consultoria |
|---|---|---|
| Corpus | 720 documentos, 72 sessões, 6 períodos, 4 temas de pauta | Agregados por período têm 120 documentos/12 sessões: base mínima para bootstrap por sessões |
| Tópicos | k = 4 recupera os quatro temas simulados; coerência semelhante entre k = 3, 4 e 5, com queda do erro de reconstrução até k = 4 | Coerência isolada não escolhe k: a decisão combina coerência, reconstrução, estabilidade e utilidade para estratificar |
| Estabilidade de tópicos | Similaridade média de cosseno ≈ 1,00 entre sementes e 0,996 entre metades por sessão; sobreposição de termos principais 0,70 entre metades | Em corpus real, valores menores são esperados; tópico instável seria descrito como estrutura exploratória, não como tema |
| Sentimento: léxico | Macro-F1 = 0,67; F1 da classe neutra = 0,49 | Linha de base transparente, mas a classe neutra é o elo fraco — padrão típico que a matriz de confusão precisa mostrar |
| Sentimento: modelo linear | Macro-F1 = 0,77 na validação agrupada por sessão e 0,76 na validação temporal; 0,69–0,81 com tema retido | Desempenho se mantém em sessões futuras, mas degrada em tema não visto: generalização temática é a afirmação mais frágil |
| Calibração | Erro de calibração esperado = 0,023 para a classe positiva | Escore utilizável nos índices agregados, com sensibilidade a limiares ainda obrigatória |
| Polarização | Média do escore: 0,03 (período 1) → 0,02 (período 6); desvio-padrão: 0,61 → 0,71; proporção nos extremos: 0,48 → 0,65; distância entre medianas dos blocos: 0,06 → 1,30 | Caso clássico: média estável escondendo afastamento. Quem reportasse só a média concluiria “nada mudou” |

## 2. O que entra em cada capítulo

### 2.1 Metodologia

- Fontes do corpus, janela temporal, instâncias e tipos de documento; critérios de inclusão/exclusão e funil do corpus com contagens.
- Regra de segmentação do documento, deduplicação exata/aproximada e remoção de trechos regimentais padronizados, com lista versionada.
- Codificação agregada de tema de pauta, formato e bloco institucional; declaração de que a análise é sobre textos e agregados, não sobre pessoas.
- Anotação de referência: estratificação da amostra, guia de rotulagem (objeto do sentimento, negação, ironia, citação, neutralidade técnica), dupla anotação e concordância por classe.
- Pipeline de pré-processamento completo e versionado: normalização, stopwords (com atenção a negações), lematização/radicalização, n-gramas, cortes de frequência e TF-IDF.
- Métodos de sentimento em ordem de complexidade (léxico como linha de base; modelo linear supervisionado) e saída contínua calibrada com limiares declarados.
- Redução de dimensionalidade e tópicos: método, grade de k, critérios combinados de escolha e protocolo de estabilidade (sementes, metades por sessão, alinhamento por similaridade).
- Definição prévia dos índices de polarização, limiares de extremo, n mínimo por agregado e bootstrap por sessões.
- Validação cruzada agrupada por sessão, temporal e por tema retido, com pré-processamento ajustado dentro das dobras; declaração explícita de que validação aleatória por documento não é usada e por quê.
- Reprodutibilidade: sementes, versões, vocabulário e parâmetros exportados.

### 2.2 Resultados

Ordem sugerida, espelhando medição → validação → agregação → comparação:

1. Funil e auditoria do corpus: cobertura por período/instância/tema, duplicatas, comprimento, boilerplate removido.
2. Composição temática por período (para o leitor ver mudança de pauta antes de ler mudança de tom).
3. Tópicos: termos principais, grade de k, estabilidade entre sementes/metades e leitura de documentos representativos por tópico.
4. Sentimento: concordância de anotação, desempenho do léxico e do modelo por esquema de validação, matriz de confusão, métricas por classe, calibração e análise de erro por tipo (negação, ironia, neutralidade técnica, tema novo).
5. Nível e polarização por período e por período-tema: média/mediana acompanhadas de dispersão, extremos, bimodalidade e distância entre blocos, com intervalos e n.
6. Decomposição da mudança: quanto é composição de pauta e quanto é mudança dentro do tema.
7. Robustez: sensibilidade a limiares de extremo/classe, a k, à remoção de boilerplate e à janela temporal.

### 2.3 Discussão

- Interpretação substantiva separando tema, tom e afastamento: o debate mudou de assunto, de tom médio, de dispersão, ou de distância entre blocos — são conclusões diferentes com implicações diferentes.
- Leitura dos tópicos à luz da pauta oficial e de documentos representativos, incluindo tópicos que não correspondem a tema reconhecível e o que isso revela sobre o corpus/método.
- Onde o método de sentimento erra e como esse erro pode enviesar a comparação entre períodos/temas (erro diferencial), com a análise de sensibilidade correspondente.
- Confronto com literatura apenas sob comparabilidade de corpus, unidade e validação; acurácia reportada sem validação agrupada/temporal em outros trabalhos não é parâmetro de comparação direto.
- Implicações práticas proporcionais à evidência: monitoramento de pauta e tom, necessidade de reanotação periódica, e o que seria necessário para afirmação causal (desenho adicional), sem extrapolar o observacional.
- Agenda de manutenção: deriva de vocabulário/pauta, revalidação temporal programada e critério para recalibrar ou retreinar.

## 3. Tabelas e figuras sugeridas

| Nº | Elemento | Conteúdo mínimo | Arquivo de origem no roteiro |
|---|---|---|---|
| Tabela 1 | Funil e auditoria do corpus | Coletado → deduplicado → filtrado → analisado; cobertura por período/tema | `saidas/auditoria_corpus.csv` |
| Tabela 2 | Composição temática por período | Participação média dos tópicos por período | `saidas/composicao_topicos_periodo.csv` |
| Figura 1 | Variância explicada da redução | Componentes e acumulada | `saidas/fig_svd_variancia.png`, `saidas/svd_variancia.csv` |
| Tabela 3 | Grade de k e tópicos | Coerência, erro de reconstrução, termos principais por tópico | `saidas/selecao_k_topicos.csv`, `saidas/topicos_termos.csv` |
| Figura 2 / Tabela 4 | Estabilidade de tópicos | Similaridade e sobreposição de termos entre sementes e metades por sessão | `saidas/fig_estabilidade_topicos.png`, `saidas/estabilidade_topicos.csv` |
| Tabela 5 | Validação do sentimento | Macro-F1, F1 por classe, acurácia balanceada e Brier por esquema (sessão, temporal, tema retido) e linha de base de léxico | `saidas/validacao_modelos.csv` |
| Figura 3 | Matriz de confusão | Validação agrupada por sessão, com destaque para a classe neutra | `saidas/fig_matriz_confusao.png`, `saidas/matriz_confusao_oof.csv` |
| Tabela 6 | Calibração | Probabilidade prevista vs. frequência real por faixa; erro de calibração | `saidas/calibracao.csv` |
| Figura 4 / Tabela 7 | Nível vs. polarização por período | Distribuição do escore, média, desvio com IC, extremos e distância entre blocos | `saidas/fig_polarizacao_periodo.png`, `saidas/polarizacao_periodo.csv` |
| Tabela 8 | Polarização por período-tema | Índices dentro de tema com n de documentos/sessões | `saidas/polarizacao_periodo_tema.csv` |

Toda figura de corpus simulado, se usada como ilustração metodológica, é legendada como simulada; figura de resultado do TCC usa exclusivamente o corpus real auditado.

## 4. Frases-modelo neutras (adaptar números e contexto)

- “A unidade de análise é o documento/intervenção, agrupado em sessões; todas as validações e reamostragens respeitam esse agrupamento, e nenhuma conclusão é formulada sobre pessoas.”
- “Os tópicos foram obtidos por [método] com k = [k], escolhido pela combinação de coerência, erro de reconstrução, estabilidade e utilidade para estratificação; a similaridade média entre soluções de metades do corpus divididas por sessão foi de [s], com sobreposição média de [j] entre os dez termos principais.”
- “O sentimento foi medido como escore contínuo calibrado e só depois convertido em classes por limiares declarados; o desempenho na validação agrupada por sessão foi macro-F1 = [x], com F1 de [a], [b] e [c] para as classes negativo, neutro e positivo.”
- “Na validação temporal (treino em períodos anteriores, teste em período posterior), o macro-F1 foi de [x], indicando [manutenção/degradação] do desempenho sob deriva de pauta e vocabulário.”
- “A média do escore de sentimento permaneceu aproximadamente estável entre [períodos] ([m1] para [m2]), enquanto o desvio-padrão passou de [d1] para [d2], a proporção de documentos nos extremos de [e1] para [e2] e a distância entre as medianas dos blocos de [b1] para [b2], padrão compatível com aumento de polarização sem mudança de nível médio.”
- “As comparações entre períodos são apresentadas dentro de tema de pauta; sem esse ajuste, parte da variação aparente decorre de mudança de composição temática, estimada em [p] da variação total.”
- “Os resultados descrevem o tom e a estrutura dos textos do corpus acessível no período; não medem intenção, convicção ou atributo de participantes, nem sustentam, isoladamente, afirmação causal sobre eventos do período.”

## 5. Limitações a declarar

- Corpus acessível não é necessariamente o debate completo: cobertura por período/instância e mudanças de formato de publicação limitam a população de inferência.
- Saco de palavras e n-gramas limitados não capturam ironia, escopo longo de negação nem citação de terceiros; a análise de erro quantifica, mas não elimina, esse limite.
- Anotação de referência carrega discordância humana, sobretudo na classe neutra, que limita o desempenho alcançável e a nitidez dos limiares.
- Tópicos são estruturas de coocorrência dependentes de pré-processamento, k e inicialização; estabilidade demonstrada reduz, mas não elimina, o risco de reificação temática.
- Erro de classificação pode ser diferencial por tema/período e simular tendência; calibração e sensibilidade são controles parciais.
- Índices de polarização dependem de limiares de extremo, do n do agregado e da definição de bloco; conclusões frágeis a essas escolhas são reportadas como frágeis.
- Desenho observacional: associação entre período/evento e tom não é efeito causal sem desenho adicional.
- Resultados de simulação demonstram o pipeline em condições controladas e otimistas; não são evidência sobre debates reais.

## 6. Checklist de entrega da consultoria

- [ ] Funil do corpus, lista de boilerplate, stopwords e vocabulário versionados.
- [ ] Guia de anotação, concordância por classe e adjudicações registrados.
- [ ] Validação agrupada por sessão, temporal e por tema retido reportadas lado a lado com a linha de base de léxico.
- [ ] Estabilidade de tópicos (sementes e metades) junto a qualquer interpretação temática.
- [ ] Polarização reportada dentro de tema, com intervalos por bootstrap de sessões e n por agregado.
- [ ] Decomposição composição × dentro do tema acompanhando qualquer tendência afirmada.
- [ ] Limitações, sensibilidade a limiares/k/janela e plano de revalidação escritos na Discussão.
