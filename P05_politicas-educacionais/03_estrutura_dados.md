# P05 — Estrutura de dados, fontes e auditoria de qualidade

## 1. Grão e chaves

- **Grão da base analítica:** uma linha por escola × ano letivo.
- **Chaves:** `id_escola` (código administrativo estável; registrar trocas de código em tabela de correspondência), `ano`, `id_municipio`, `rede`.
- **Tabela de adoção separada:** uma linha por escola tratada, com data de adesão, data de início efetivo e dose — nunca embutir o tratamento como coluna solta sem proveniência.
- Toda junção (avaliação × censo × adoção) deve reportar: linhas antes/depois, taxa de casamento por ano e por grupo, e destino das não casadas. Junção silenciosa é a principal fonte de viés de seleção neste tipo de projeto.

## 2. Dicionário de variáveis sugerido

| Variável | Tipo | Descrição | Papel |
|---|---|---|---|
| `id_escola` | Identificador (texto) | Código administrativo da escola, harmonizado entre anos | Chave; efeito fixo; agrupamento |
| `ano` | Inteiro | Ano letivo da observação | Efeito fixo de tempo; tempo relativo |
| `id_municipio` | Identificador | Município da escola | Agrupamento alternativo; contexto |
| `rede` | Categórica | Dependência administrativa (municipal/estadual/federal/privada) | Estratificação; elegibilidade |
| `tratada` | Binária | Escola alguma vez exposta à política na janela | Definição de grupo (D) |
| `ano_adocao` | Inteiro ou ausente | Ano de início efetivo da exposição; ausente se nunca tratada | Coorte; tempo relativo k = ano − ano_adocao |
| `pos` | Binária | ano ≥ ano_adocao (para tratadas) | Interação DiD |
| `dose_cobertura` | Proporção [0,1] | Fração de turmas/alunos efetivamente cobertos no ano | Dose; sensibilidade |
| `proficiencia_media` | Contínua | Proficiência média da escola na avaliação externa (escala original) | Base do Y; arquivar sem transformar |
| `proficiencia_z` | Contínua | Escore-z da proficiência dentro de ano × etapa × componente | **Y primário** |
| `taxa_aprovacao` | Proporção [0,1] | Aprovados / matriculados na etapa | Y secundário (fluxo) |
| `taxa_abandono` | Proporção [0,1] | Abandono / matriculados | Y secundário; checagem de composição |
| `participacao_avaliacao` | Proporção [0,1] | Avaliados / matriculados na série avaliada | Qualidade/composição; atrito de medição |
| `matriculas` | Contagem | Matrículas na etapa/ano | Peso analítico; porte; composição |
| `proficiencia_pre_media` | Contínua | Média de `proficiencia_z` nos anos pré-adoção (ou pré-janela, p/ controle) | Pareamento; covariável basal |
| `proficiencia_pre_tendencia` | Contínua | Inclinação anual prévia de `proficiencia_z` (regressão por escola, ≥3 anos) | Pareamento; pré-tendência individual |
| `nivel_socioeconomico` | Contínua/ordinal | Indicador socioeconômico médio do alunado (pré) | Confundimento; pareamento |
| `pct_vulneravel` | Proporção [0,1] | % de alunos em situação de vulnerabilidade (pré) | Confundimento; focalização |
| `distorcao_idade_serie_pre` | Proporção [0,1] | Distorção idade-série basal | Confundimento |
| `alunos_por_turma_pre` | Contínua | Tamanho médio de turma basal | Estrutura; pareamento |
| `infraestrutura_pre` | Índice [0,1] | Índice de infraestrutura basal (itens declarados) | Estrutura; pareamento |
| `pct_docente_formacao_area_pre` | Proporção [0,1] | % de docentes com formação na área (pré) | Corpo docente basal |
| `rotatividade_docente_pre` | Proporção [0,1] | Rotatividade docente basal | Corpo docente basal |
| `porte_municipio` | Categórica/ordinal | Faixa populacional do município | Contexto |
| `urbana` | Binária | Localização urbana/rural | Contexto; heterogeneidade |
| `elegivel` | Binária | Atende aos critérios formais de elegibilidade do programa | Definição da população-alvo |
| `escola_ativa` | Binária | Escola em funcionamento com oferta da etapa no ano | Fluxo de inclusão/atrito |

Regra de nomenclatura: sufixo `_pre` marca variável basal admissível no ajuste causal; variável sem sufixo medida no ano corrente **não** entra no ajuste principal se puder ser afetada pela política.

## 3. Fontes públicas ou simuláveis

| Fonte | Conteúdo típico | Cuidados |
|---|---|---|
| Microdados/resultados de avaliações externas oficiais (escola–ano) | Proficiência média, participação, nível socioeconômico | Mudanças de escala/matriz entre edições; anos sem edição censitária; supressão de escolas com poucos avaliados |
| Censo escolar anual | Matrículas, turmas, docentes, infraestrutura, fluxo | Mudanças de questionário; códigos de escola; autorrelato de infraestrutura |
| Registros administrativos do programa | Lista de adesão, datas, dose/cobertura, critérios de elegibilidade | Adesão formal ≠ início efetivo; validar contra execução (formação ofertada, material entregue) |
| Indicadores territoriais oficiais | População, vulnerabilidade municipal | Defasagem censitária; não interpolar sem declarar |
| **Simulação** (roteiro executável) | Painel sintético escola–ano com seleção em observáveis, efeitos fixos, choques de ano e efeito verdadeiro conhecido | Serve para validar o estimador e os diagnósticos; nenhum número simulado pode ser apresentado como resultado empírico |

## 4. Regras de limpeza e construção

1. **Harmonização de códigos:** aplicar tabela de correspondência de `id_escola` antes de qualquer junção; escolas fundidas/desmembradas recebem regra explícita (excluir da análise principal e contar; sensibilidade incluindo).
2. **Elegibilidade e escopo:** restringir à rede/etapa-alvo e a escolas elegíveis; registrar o fluxograma: universo → elegíveis → com Y pré → com Y pós → suporte comum, por grupo.
3. **Padronização de Y:** `proficiencia_z` calculado dentro de ano × etapa × componente usando média/DP das escolas do universo elegível (declarar se ponderado por avaliados); guardar também a escala original.
4. **Variáveis basais:** calculadas apenas com anos anteriores à adoção (tratadas) ou anteriores ao ano de referência (controles, usando a mesma janela); tendência prévia exige ≥3 observações — escolas sem tendência estimável são sinalizadas, não preenchidas com zero.
5. **Proporções:** recalcular a partir de numerador/denominador quando disponíveis; proporções fora de [0,1] ou denominador zero viram ausente auditado, nunca truncadas em silêncio.
6. **Outliers:** proficiência extrema de escola pequena é, em geral, ruído de medição, não erro de digitação. Não winsorizar o Y principal sem sensibilidade; considerar peso por avaliados/matrículas e reportar influência de escolas muito pequenas.
7. **Duplicidades:** uma linha por escola–ano após a construção; duplicata é erro de junção até prova em contrário.

## 5. Ausências e imputação

| Situação | Tratamento |
|---|---|
| Ano sem avaliação censitária (todas as escolas) | Ausência estrutural: o painel simplesmente não tem esse ano; não imputar Y |
| Escola sem Y em ano com avaliação (poucos avaliados, não participação) | Investigar diferencial por grupo; análise principal com casos observados + relatório de atrito; sensibilidade com limites para atrito diferencial |
| Covariável basal ausente esporádica | Imputação múltipla ou indicador de ausência + mediana, apenas para covariáveis (nunca para Y nem para tratamento), com sensibilidade a casos completos |
| Escola fecha durante a janela | Atrito potencialmente relacionado ao tratamento: contar por grupo/ano; não tratar como ausência aleatória sem evidência |
| Data de adoção imprecisa | Regra documentada (primeiro ano com execução comprovada) + sensibilidade ±1 ano |

Princípio: **imputar covariável é aceitável com método declarado; inventar desfecho ou tratamento, não.**

## 6. Auditoria de qualidade (checklist executável)

- [ ] Contagem de escolas e linhas por ano × grupo; painel balanceado vs. desbalanceado quantificado.
- [ ] Taxa de casamento entre bases por ano; perfil das escolas não casadas vs. casadas.
- [ ] Distribuição de `proficiencia_z` por ano (média ≈ 0, DP ≈ 1 por construção — desvio indica erro de padronização).
- [ ] Participação na avaliação por grupo ao longo do tempo (queda diferencial contamina Y).
- [ ] Matrículas e composição por grupo ao longo do tempo (mudança de clientela).
- [ ] Balanceamento basal tratado vs. controle (SMD) antes do pareamento — a foto da seleção.
- [ ] Pré-tendências gráficas por grupo (médias anuais com IC) antes de qualquer regressão.
- [ ] Valores impossíveis: proporções fora de [0,1], matrículas negativas/zero com Y presente, adoção anterior à existência do programa.
- [ ] Reprodutibilidade: base analítica congelada, contagens por etapa de filtro e semente registrados; script regenera todas as saídas.

## 7. Privacidade e governança

Trabalhar no nível escola–ano agregado; nenhum dado identificável de estudante é necessário para este desenho. Se microdados de alunos forem usados em extensão futura, aplicar supressão de células pequenas e guardar apenas agregados na base analítica. Identificadores de escolas em relatórios públicos apenas quando já forem públicos e necessários à auditoria; o padrão é reportar agregados por grupo.
