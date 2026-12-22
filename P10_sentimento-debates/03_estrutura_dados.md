# P10 — Estrutura de dados: sentimento e polarização em debates legislativos/setoriais

## 1. Princípios da base analítica

- Uma linha por **documento/fala** na tabela principal; texto bruto, texto limpo e representações numéricas são camadas separadas e versionadas.
- Nenhum campo de identificação pessoal entra na base analítica nem nos resultados: a análise é por documento, sessão, tema, período e bloco institucional codificado de forma agregada.
- Cada etapa do funil do corpus (coletado → deduplicado → filtrado → analisado) tem contagem registrada; documento removido tem motivo codificado.
- Rótulos de anotação, escores de modelo e tópicos são colunas derivadas com método e versão registrados — nunca sobrescrevem o texto nem o metadado de origem.

## 2. Dicionário de variáveis — documento/fala

| Variável | Tipo | Descrição | Papel |
|---|---|---|---|
| `id_documento` | Texto/código | Identificador do documento no corpus | Chave; auditoria e deduplicação |
| `cod_sessao` | Texto/código | Sessão/debate de origem | Agrupamento para validação, bootstrap e erro-padrão |
| `data_documento` | Data | Data da sessão/manifestação | Ordem temporal, períodos, validação temporal |
| `periodo` | Categórica ordenada | Janela de agregação (mês/trimestre/fase) derivada da data por regra declarada | Comparações temporais |
| `instancia` | Categórica codificada | Casa/comissão/instância de consulta, em nível institucional | Estratificação |
| `formato_debate` | Categórica | Plenário, audiência, consulta escrita, nota técnica etc. | Estratificação; gênero textual |
| `tema_pauta` | Categórica | Tema oficial da pauta/proposição/consulta | Principal estratificador e confundidor |
| `tipo_proposicao` | Categórica | Tipo de matéria em debate, quando aplicável | Estratificação |
| `fase_tramitacao` | Categórica ordenada | Fase do processo legislativo/regulatório | Contexto temporal e de posição |
| `bloco_institucional` | Categórica codificada agregada | Bloco/segmento institucional da manifestação, sem identificação pessoal | Distância entre distribuições |
| `texto_bruto` | Texto | Texto como coletado | Camada imutável |
| `texto_limpo` | Texto derivado | Após normalização e remoção de trechos padronizados | Entrada do pré-processamento |
| `n_tokens_bruto` / `n_tokens_limpo` | Inteiro derivado | Comprimento antes/depois da limpeza | Viés de comprimento; auditoria de remoção |
| `prop_boilerplate_removido` | Numérica derivada | Proporção de tokens removidos como trecho padronizado | Auditoria; tendência artificial se variar no tempo |
| `hash_texto_normalizado` | Texto derivado | Hash para deduplicação exata | Controle de duplicatas |
| `grupo_duplicata` | Texto/código | Grupo de documentos quase duplicados | Manter um representante; impedir vazamento |
| `idioma_detectado` | Categórica derivada | Idioma predominante detectado | Filtro de qualidade |
| `taxa_caracteres_estranhos` | Numérica derivada | Proporção de caracteres fora do esperado (erro de transcrição/OCR) | Qualidade do texto |
| `rotulo_anotado` | Categórica ordinal (subamostra) | Negativo/neutro/positivo em relação ao objeto do debate | Padrão de validação do sentimento |
| `concordancia_anotacao` | Categórica (subamostra) | Concordância entre anotadores / adjudicado | Limite de desempenho alcançável |
| `escore_lexico` | Numérica derivada [-1, 1] | Escore do método de léxico com regra de negação | Linha de base |
| `escore_modelo` | Numérica derivada | Probabilidade/escore do modelo supervisionado, com versão registrada | Y de sentimento principal |
| `classe_sentimento` | Categórica derivada | Classe por limiares declarados sobre o escore | Comunicação; matriz de confusão |
| `topico_dominante` | Categórica derivada | Tópico de maior peso no documento, com k e método registrados | Estratificação temática |
| `pesos_topicos` | Vetor derivado (arquivo próprio) | Distribuição de tópicos do documento | Composição temática; não forçar em coluna única |
| `dobra_validacao` | Categórica derivada | Dobra agrupada por sessão / janela temporal | Reprodutibilidade da validação |

## 3. Dicionário de variáveis — agregado sessão-tema-período

| Variável | Tipo | Descrição | Papel |
|---|---|---|---|
| `cod_sessao` / `periodo` | Código / categórica | Unidade de agregação | Chave do agregado |
| `tema_pauta` | Categórica | Tema do agregado | Comparação dentro de tema |
| `n_documentos` | Inteiro | Documentos no agregado | n mínimo e ponderação |
| `n_sessoes` | Inteiro | Sessões distintas no agregado de período | Base do bootstrap |
| `sentimento_medio` / `sentimento_mediano` | Numérica derivada | Nível do escore | Contexto, nunca sozinho |
| `sentimento_q1` / `sentimento_q3` / `aiq` | Numéricas derivadas | Quantis e amplitude interquartílica | Dispersão robusta |
| `desvio_padrao_escore` | Numérica derivada | Dispersão do escore | Polarização |
| `prop_extremo_positivo` / `prop_extremo_negativo` | Numéricas derivadas [0, 1] | Proporção além dos limiares simétricos declarados | Polarização por extremos |
| `coef_bimodalidade` | Numérica derivada | Coeficiente por assimetria/curtose | Sinal de dois polos; ler com histograma |
| `distancia_entre_blocos` | Numérica derivada | Distância entre distribuições de sentimento dos blocos | Separação entre grupos |
| `participacao_topicos` | Vetor derivado | Composição temática do agregado | Decomposição composição × dentro do tema |
| `ic_inferior` / `ic_superior` | Numéricas derivadas | Intervalo por bootstrap de sessões para o índice reportado | Incerteza do agregado |

## 4. Dicionário de variáveis — vocabulário e tópicos

| Variável | Tipo | Descrição | Papel |
|---|---|---|---|
| `termo` | Texto | Termo/bigrama do vocabulário final | Auditoria do pré-processamento |
| `freq_documentos` | Inteiro | Nº de documentos contendo o termo | Cortes de frequência mínima/máxima |
| `idf` | Numérica derivada | Peso inverso de frequência documental | Representação TF-IDF |
| `topico` | Categórica derivada | Índice do tópico na solução registrada | Chave |
| `peso_termo_topico` | Numérica derivada | Peso do termo no tópico (matriz termo × tópico em arquivo próprio) | Termos principais e alinhamento entre soluções |
| `semente_solucao` | Inteiro | Semente da inicialização daquela solução | Estabilidade entre sementes |
| `similaridade_alinhamento` | Numérica derivada | Similaridade de cosseno com o tópico correspondente da solução de referência | Evidência de estabilidade |

## 5. Fontes públicas ou simuláveis

| Fonte | O que fornece | Uso e cuidado |
|---|---|---|
| Dados abertos legislativos federais (Câmara dos Deputados e Senado Federal) | Proposições, tramitação, discursos/notas de sessões e audiências, votações agregadas | Corpus principal quando o debate é legislativo; conferir cobertura por período e mudanças de formato de publicação |
| Diários e notas taquigráficas oficiais | Transcrições de sessões e audiências | Texto integral; exige segmentação e remoção de trechos regimentais |
| Consultas públicas e audiências de agências reguladoras e órgãos setoriais | Manifestações escritas, atas e contribuições por tema | Corpus setorial; manifestações podem vir em formulários — separar campo livre de campos estruturados |
| Lexicos de sentimento em português de uso público | Termos com polaridade/intensidade | Linha de base; validar no corpus anotado antes de interpretar |
| Corpora públicos anotados de sentimento em português | Documentos rotulados fora do domínio | Pré-treino/comparação apenas; não substituem anotação do próprio corpus |
| Simulação com estrutura conhecida | Documentos gerados com tópicos, sentimento e polarização conhecidos por construção | Validação do pipeline: recuperar tópicos, sentimento e aumento de polarização simulado — papel de `04_roteiro_analise.py` |

Coleta respeita termos de uso e limites das fontes; data de coleta, consulta/endpoint e versão dos arquivos são registrados. Texto simulado é rotulado como simulado em toda saída.

## 6. Regras de limpeza

1. **Funil do corpus:** contagens e motivos em cada etapa — coletado, sem texto, idioma fora do escopo, duplicado, abaixo do comprimento mínimo, boilerplate integral, analisado.
2. **Deduplicação:** exata por hash do texto normalizado e aproximada por similaridade alta; republicação do mesmo texto em datas distintas é marcada, não contada como manifestação nova sem justificativa.
3. **Boilerplate:** lista versionada de trechos regimentais/formulários; remoção registrada por documento (`prop_boilerplate_removido`) e resumida por período.
4. **Comprimento mínimo:** limiar declarado (ex.: mínimo de tokens após limpeza); documentos curtos demais têm escore instável e tópico indefinido — exclusão ou análise separada, com contagem.
5. **Normalização:** codificação, caixa, acentos, URLs, marcações e números tratados por regra única registrada; códigos de proposição substituídos por marcador quando puderem vazar tema/período.
6. **Segmentação:** regra de corte de intervenções longas registrada; segmentos do mesmo documento compartilham agrupamento de validação.
7. **Metadados:** tema, formato e bloco codificados por dicionário fechado; categoria nova ou ausente é sinalizada, não fundida silenciosamente com “outros”.

## 7. Imputação e dados faltantes

- **Texto ausente não é imputado.** Documento sem texto entra no funil e na taxa de cobertura por período/instância.
- **Tema ou bloco faltante:** documento permanece nas análises gerais e sai das estratificadas, com contagem reportada; imputar tema pelo tópico do modelo e depois “descobrir” associação tema × sentimento é circular e proibido.
- **Rótulo de anotação** existe só na subamostra por desenho; não é “faltante” a imputar — é o padrão de validação.
- **Data faltante:** documento fora das análises temporais; se a falta se concentrar em período/instância, declarar o viés de cobertura.
- Escore de sentimento não é imputado para documento excluído por qualidade; agregados declaram denominador (documentos analisados / documentos coletados).

## 8. Auditoria de qualidade dos dados

| Checagem | Critério/saída |
|---|---|
| Cobertura | Documentos por período × instância × tema; lacunas e mudanças de formato de publicação |
| Duplicidade | % de duplicatas exatas/aproximadas e disposição (representante mantido) |
| Comprimento | Distribuição de tokens por formato/período; efeito do limiar mínimo |
| Boilerplate | Proporção removida por período; lista versionada conferida em amostra |
| Qualidade de transcrição | Taxa de caracteres estranhos; amostra lida manualmente por estrato |
| Vocabulário | Tamanho final, cortes aplicados, termos mais frequentes inspecionados (caça a vazamento e a artefato) |
| Anotação | Tamanho da amostra, estratificação, concordância por classe, adjudicações |
| Vazamento | Termos que identificam período/tema por construção da coleta; ajuste de TF-IDF/tópicos dentro das dobras |
| Reprodutibilidade | Sementes, versões, parâmetros e funil regeneráveis a partir do bruto |

Falha crítica — duplicata vazando entre treino e teste, boilerplate variando sistematicamente no tempo, cobertura colapsando em um período — interrompe a interpretação até disposição documentada; não é contornada por modelo mais complexo.
