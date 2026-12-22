# P09 — Estrutura de dados: qualidade e conformidade de processos industriais

## 1. Princípios da base analítica

- Uma linha por **medição** na tabela principal; subgrupo, lote e fase são colunas, não planilhas separadas. Tabelas de estudo de medição e de orçamento de incerteza são arquivos próprios, ligados por códigos.
- Valores brutos nunca são sobrescritos: correções (calibração, temperatura) geram coluna nova com fórmula registrada.
- Unidade física, resolução do instrumento e limites de especificação acompanham a base em tabela de metadados; número sem unidade não entra na análise.
- Códigos de máquina, turno, equipe e condição de medição são categóricos operacionais, sem identificação pessoal nos arquivos analíticos nem nos resultados.

## 2. Dicionário de variáveis — monitoramento de processo

| Variável | Tipo | Descrição | Papel |
|---|---|---|---|
| `id_medicao` | Texto/código | Identificador único da linha de medição | Chave; auditoria de duplicidade |
| `id_item` | Texto/código | Item/peça produzido | Agrupamento de medições repetidas do mesmo item |
| `ordem_producao` | Inteiro | Sequência de produção dentro da linha/máquina | Ordem temporal real; base das cartas e da autocorrelação |
| `data_hora` | Data-hora | Momento da produção/medição, com fuso registrado | Janelas, fases, cruzamento com turnos e intervenções |
| `fase` | Categórica | `I_referencia` ou `II_monitoramento` | Define onde limites são estimados e onde são aplicados |
| `id_subgrupo` | Texto/código | Subgrupo racional ao qual o item pertence | Unidade da carta de médias/amplitude |
| `posicao_subgrupo` | Inteiro | Posição do item dentro do subgrupo (1..n) | Conferência de tamanho e ordem |
| `caracteristica` | Texto | Nome operacional da característica crítica | Metadado; uma característica por base ou filtro explícito |
| `unidade` | Texto | Unidade física (ex.: mm, g, N·m) | Metadado obrigatório |
| `valor_medido` | Numérica contínua | Leitura registrada do instrumento, sem arredondamento adicional | Y bruto |
| `valor_corrigido` | Numérica contínua | Valor após correções documentadas (calibração/temperatura), quando houver | Y analítico; igual ao bruto se não houver correção |
| `lie` / `lse` | Numérica contínua | Limites inferior/superior de especificação vigentes na data | Referência de conformidade e capacidade |
| `alvo_nominal` | Numérica contínua | Valor alvo do projeto/processo | Cpm e leitura de centramento |
| `maquina_linha` | Categórica codificada | Máquina ou linha de produção | Estratificação; efeito fixo/aleatório |
| `cavidade_molde` | Categórica codificada | Cavidade/molde/posição, quando aplicável | Estratificação; mistura de cavidades é causa clássica de multimodalidade |
| `turno` | Categórica codificada | Turno de produção | Estratificação e bloco |
| `equipe_operacao` | Categórica codificada por função | Equipe/condição de operação, sem identificação pessoal | Estratificação |
| `lote_materia_prima` | Texto/código | Lote do material de entrada | Componente de variância; agrupamento de validação |
| `tempo_desde_setup_min` | Numérica contínua | Minutos desde o último setup/troca relevante | Deriva e aquecimento |
| `tempo_desde_troca_ferramenta` | Numérica contínua | Tempo ou nº de itens desde troca de ferramenta/consumível | Desgaste |
| `parametro_processo_1..k` | Numéricas contínuas | Temperatura, velocidade, pressão etc., nomeadas por grandeza e unidade | Covariáveis explicativas/experimento |
| `instrumento` | Categórica codificada | Instrumento usado na medição | Estratificação de medição |
| `resolucao_instrumento` | Numérica contínua | Menor incremento legível, na unidade da característica | Auditoria de discriminação e incerteza de resolução |
| `temperatura_medicao_c` | Numérica contínua | Temperatura no ato da medição, quando relevante | Correção e incerteza |
| `intervencao_registrada` | Categórica/texto curto | Setup, troca de ferramenta, mudança de lote, manutenção, nenhuma | Marcos nas cartas; exclusões justificadas da Fase I |
| `destino_item` | Categórica | Aceito, retrabalho, refugo, pendente | Reconciliação de fluxo; evita viés de sobrevivência |
| `conforme_regra` | Binária derivada | Conformidade segundo a regra de decisão declarada | Y de decisão; derivada em código, nunca digitada |
| `flag_exclusao_fase1` | Binária + motivo | Exclusão da estimativa de limites, com causa documentada | Auditoria da Fase I |

## 3. Dicionário de variáveis — estudo de medição (Gage R&R)

| Variável | Tipo | Descrição | Papel |
|---|---|---|---|
| `id_medicao_grr` | Texto/código | Linha do estudo de medição | Chave |
| `peca_codigo` | Categórica codificada | Peça do estudo (código cego durante a medição) | Efeito aleatório peça |
| `faixa_peca` | Categórica | Faixa de valor da peça (baixa/central/alta) | Exame de interação por faixa |
| `condicao_medicao` | Categórica codificada | Operador/estação de medição, sem identificação pessoal | Efeito aleatório condição (reprodutibilidade) |
| `replica` | Inteiro | Réplica dentro de peça × condição | Repetibilidade |
| `ordem_apresentacao` | Inteiro | Ordem aleatória de apresentação das peças | Conferência de aleatorização e efeito de ordem |
| `valor_medido` | Numérica contínua | Leitura do estudo, mesma unidade/resolução do uso rotineiro | Y do modelo cruzado |
| `valor_referencia` | Numérica contínua (opcional) | Valor de padrão/referência da peça, quando houver | Viés e linearidade |
| `instrumento` / `resolucao_instrumento` | Categórica / numérica | Instrumento e resolução do estudo | Comparabilidade com a rotina |

## 4. Dicionário de variáveis — orçamento de incerteza

| Variável | Tipo | Descrição | Papel |
|---|---|---|---|
| `fonte_incerteza` | Texto | Calibração, resolução, repetibilidade, temperatura, fixação, deriva, modelo de correção | Linha do orçamento |
| `tipo_avaliacao` | Categórica | Tipo A (estatística) ou tipo B (outra informação) | Rastreabilidade do método |
| `valor_entrada` | Numérica | Estimativa da grandeza de entrada ou meia-largura do intervalo | Entrada do cálculo |
| `distribuicao_assumida` | Categórica | Normal, retangular, triangular | Define o divisor |
| `divisor` | Numérica | k do certificado, √3, √6 etc. | Conversão para incerteza-padrão |
| `incerteza_padrao` | Numérica | u(x_i) na unidade da entrada | Propagação |
| `coeficiente_sensibilidade` | Numérica | ∂f/∂x_i no ponto de avaliação | Propagação |
| `contribuicao_variancia_pct` | Numérica derivada | Parcela de cada fonte em u²_c | Priorização de melhoria |
| `correlacao_com` | Texto/numérica | Fonte com a qual há covariância e coeficiente adotado | Termo de covariância ou justificativa de independência |

## 5. Fontes públicas ou simuláveis

| Fonte | O que fornece | Uso no projeto |
|---|---|---|
| Registros internos de produção/inspeção (quando o TCC é em ambiente real) | Série de medições, subgrupos, lotes, intervenções | Base principal; acesso e anonimização operacional registrados |
| Conjuntos públicos de manufatura e qualidade (repositórios abertos de dados industriais) | Séries de processo, sensores e defeitos | Estrutura equivalente para desenvolver e testar o pipeline quando não há planta acessível; declarar que não representam o processo do TCC |
| Normas e guias metrológicos públicos | Convenções de capacidade, estudo de medição, incerteza e regra de decisão | Referência metodológica citada por documento, sem copiar tabelas proprietárias |
| Simulação com estrutura conhecida | Processo com deriva/mudança de nível, estudo cruzado com componentes conhecidos, modelo de medição com fontes conhecidas | Validação do código: o método deve recuperar aproximadamente os parâmetros usados na geração — é o papel de `04_roteiro_analise.py` |

Dados simulados são rotulados como simulados em toda tabela/figura exportada; nenhum resultado de simulação é apresentado como evidência sobre processo real.

## 6. Regras de limpeza

1. **Imutabilidade do bruto:** arquivo original somente leitura; limpeza gera base analítica versionada com registro de linhas removidas/alteradas e motivo.
2. **Duplicidade:** `id_medicao` repetido ou mesma combinação item × instante × instrumento é investigada; duplicata de digitação não vira réplica.
3. **Unidades e escala:** valores fora de faixa fisicamente plausível são sinalizados e conferidos contra a fonte (troca de unidade é erro comum); correção só com evidência documental, nunca por “parecer outlier”.
4. **Ordem temporal:** ordenar por `ordem_producao` dentro de máquina/linha; relógio de coleta e sequência de produção podem divergir após retrabalho — a carta usa a ordem do processo.
5. **Arredondamento:** preservar casas registradas; auditoria de dígitos terminais para detectar arredondamento manual e resolução efetiva pior que a nominal.
6. **Códigos categóricos:** dicionário de códigos fechado; categoria nova no meio da série é sinalizada (pode ser máquina/turno novo ou erro de digitação).
7. **Limites de especificação vigentes:** se LIE/LSE mudaram no período, cada linha carrega o limite da sua data; capacidade é calculada por regime de especificação.
8. **Fluxo de itens:** reconciliar produzidos × destinos; item sem destino é pendência de auditoria, não exclusão silenciosa.

## 7. Imputação e dados faltantes

- **Valor da característica faltante não é imputado** para carta, capacidade ou conformidade: imputar o Y fabrica estabilidade. Item sem medição entra na contagem de fluxo e na taxa de faltantes por estrato.
- Faltante concentrado em turno/máquina/período é achado de qualidade de dados e possível viés; reportar taxa por estrato antes de qualquer análise.
- Covariável de processo faltante em modelo explicativo: primeiro investigar mecanismo (sensor fora do ar em manutenção não é falta aleatória); imputação simples só com justificativa e análise de sensibilidade, e nunca usando informação posterior ao item.
- No estudo de medição, célula peça × condição faltante quebra o balanceamento: preferir remediar a medição; se impossível, usar estimação que admita desbalanceamento e declarar a mudança de método.
- Réplica faltante não é substituída pela média das outras réplicas: isso subestima repetibilidade.

## 8. Auditoria de qualidade dos dados

| Checagem | Critério/saída |
|---|---|
| Completude por variável e estrato | Tabela de % faltantes por máquina/turno/período |
| Faixa e plausibilidade física | Lista de valores sinalizados com disposição (mantido/corrigido com evidência/excluído com motivo) |
| Resolução efetiva | Nº de valores distintos e menor diferença observada vs. resolução declarada |
| Consistência de subgrupo | Tamanhos de subgrupo, mistura de máquina/turno/lote dentro do subgrupo |
| Cobertura temporal | Lacunas de coleta, mudanças de frequência de amostragem entre fases |
| Estudo de medição | Balanceamento p × o × r, ordem aleatória executada, faixa das peças vs. faixa do processo/tolerância |
| Reconciliação de fluxo | Produzidos = aceitos + retrabalho + refugo + pendentes, por período |
| Rastreabilidade | Versão da base, código de limpeza, sementes e parâmetros registrados; qualquer número do relatório pode ser regenerado |

Falha em checagem crítica (subgrupo misturado, especificação trocada, fluxo não reconciliado) interrompe a análise até disposição documentada; não é contornada por escolha de modelo.
