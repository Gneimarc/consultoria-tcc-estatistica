# P09 — Qualidade e conformidade de processos industriais

## 1. Identificação do projeto

| Item | Especificação |
|---|---|
| Código | P09 |
| Área temática | Qualidade industrial, metrologia aplicada e controle estatístico de processo (CEP) |
| Problema estatístico/operacional | Separar variação do processo, variação do sistema de medição e risco de decisão de conformidade, sem confundir estabilidade, capacidade e aceitação de itens |
| Tipo de estudo predominante | Observacional longitudinal com subgrupos racionais, estudo cruzado de medição e, quando houver intervenção, experimento de confirmação |
| Produto analítico | Diagnóstico de estabilidade, componentes de variância, índices de capacidade com incerteza, orçamento de incerteza e regra de decisão auditável |

## 2. Dor real do TCC

O problema típico não é “calcular Cp/Cpk”. A dor é responder, com evidência defensável, a três perguntas distintas que costumam ser misturadas:

1. **O processo está estável no tempo?** Há causas especiais, deriva, mudança de nível, aumento de dispersão ou autocorrelação que invalidem uma leitura única de média e desvio-padrão?
2. **O sistema de medição enxerga o processo?** Quanto da variação observada é peça/processo e quanto é repetibilidade, reprodutibilidade e interação peça × operador/condição de medição?
3. **Um item deve ser aceito como conforme?** Dada a tolerância, a incerteza de medição e o risco de aceitar item não conforme ou rejeitar item conforme, qual regra de decisão foi declarada antes da inspeção?

Quando essas perguntas são fundidas, o TCC produz conclusões frágeis: declara processo “capaz” a partir de uma amostra instável, atribui ao processo uma variação que é do instrumento, ou aceita itens encostados no limite de especificação como se a medição fosse exata. A consultoria organiza o estudo para que cada conclusão tenha denominador, janela temporal, pressuposto e incerteza próprios.

### Exemplo de formulação operacional

Característica crítica contínua — por exemplo, uma dimensão usinada, massa de enchimento, torque de aperto ou concentração — medida em itens produzidos em sequência, com limites inferior e superior de especificação (LIE e LSE), subgrupos coletados por turno/máquina/lote e um estudo de medição com peças medidas repetidamente sob condições reproduzíveis.

O exemplo é deliberadamente genérico quanto ao produto: o que se transfere entre setores é a estrutura — sequência temporal, agrupamento racional, medição repetida cruzada e decisão contra tolerância.

## 3. Variável resposta (Y)

Há três respostas, em níveis diferentes. Não devem ser substituídas uma pela outra.

| Nível | Y | Tipo | Uso |
|---|---|---|---|
| Item medido | Valor da característica crítica, na unidade física original | Contínua | CEP, capacidade, propagação de incerteza |
| Item classificado | Conforme / não conforme segundo regra de decisão declarada | Binária derivada | Taxa de não conformidade, risco de aceitação; nunca substitui o valor contínuo na análise principal |
| Processo no tempo | Média e dispersão por subgrupo racional; proporção de não conformes por janela | Contínua / proporção agregada | Estabilidade, deriva, comparação entre fases |

**Regra de ouro:** a dicotomização conforme/não conforme é etapa final de decisão. Analisar só o binário descarta distância ao limite, perde poder para detectar deriva e impede estimar capacidade e incerteza.

## 4. Covariáveis (X) e fatores de estratificação

| Grupo | Exemplos de X | Papel esperado |
|---|---|---|
| Tempo e sequência | Ordem de produção, data/hora, tempo desde setup, tempo desde troca de ferramenta | Deriva, desgaste, aquecimento, autocorrelação |
| Equipamento | Máquina/linha, cavidade/molde, instrumento, faixa de medição | Efeito fixo ou aleatório; estratificação obrigatória antes de agregar |
| Condição operacional | Turno, equipe/condição de operação codificada por função, velocidade, temperatura, pressão, receita/parâmetro de processo | Causas atribuíveis e, em experimento, fatores controláveis |
| Material | Lote de matéria-prima, fornecedor codificado, umidade/dureza do lote quando medida | Componente de variância entre lotes; confusão com tempo se lote muda junto com turno |
| Medição | Operador/condição de medição codificada, réplica, resolução, temperatura de medição, estado de calibração | Repetibilidade, reprodutibilidade e incerteza |
| Especificação | LIE, LSE, alvo nominal, tolerância total | Referência externa de conformidade; não é limite de controle |

Covariáveis de processo medidas **depois** do item ou afetadas pelo próprio resultado (retrabalho, inspeção reforçada após alarme) não entram como “explicativas” sem desenho causal explícito: geram vazamento e invertem a interpretação.

## 5. Unidade amostral e estrutura dos dados

| Unidade | Definição | Observações sobre dependência |
|---|---|---|
| Item/peça | Unidade física produzida e medida | Itens vizinhos no tempo tendem a ser correlacionados |
| Subgrupo racional | Conjunto pequeno de itens coletados sob condições tão homogêneas quanto possível (ex.: 5 itens consecutivos da mesma máquina/turno) | É a unidade da carta de médias; subgrupo que mistura máquinas ou turnos infla a variação dentro e mascara mudança entre condições |
| Medição repetida | Nova leitura da mesma peça sob condição definida | Réplicas da mesma peça não são peças novas; tratá-las como independentes infla o tamanho amostral |
| Lote/turno/dia | Agrupamento de produção | Unidade de reamostragem para intervalos e validação; itens do mesmo lote compartilham causas |
| Peça do estudo de medição | Item selecionado para cobrir a faixa do processo/tolerância | Peças escolhidas só no centro da faixa subestimam a variação entre peças e pioram artificialmente o %GRR de estudo |

Estrutura resultante: dados **hierárquicos e longitudinais** (medição dentro de peça; item dentro de subgrupo; subgrupo dentro de turno/lote/máquina) e, no estudo de medição, **cruzados** (peça × condição de medição, com réplicas). Qualquer método que pressuponha linhas independentes sem tratar essa estrutura precisa de justificativa explícita.

## 6. Perguntas e hipóteses operacionais

1. A média e/ou a dispersão mudaram entre a fase de referência e a fase de monitoramento, além do ruído esperado sob estabilidade?
2. Qual fração da variância total observada é atribuível a repetibilidade, reprodutibilidade e interação, e o sistema de medição discrimina a faixa de interesse?
3. Sob processo demonstradamente estável, qual é a capacidade em relação à tolerância, com intervalo de confiança, e qual proporção de não conformes ela implica sob o modelo adotado?
4. Para itens próximos ao limite, qual é a probabilidade de conformidade dado o valor medido e a incerteza, e qual banda de guarda equilibra risco do produtor e do consumidor?
5. Quais fatores operacionais explicam variação entre subgrupos/lotes o bastante para justificar ação, e o efeito se confirma em janela posterior ou experimento?

## 7. Armadilhas metodológicas comuns

| Armadilha | Por que invalida a conclusão | Salvaguarda |
|---|---|---|
| Confundir limite de especificação com limite de controle | Especificação é exigência externa; limite de controle descreve o comportamento do processo. Processo estável pode ser incapaz, e processo capaz em média pode estar instável | Cartas com limites estimados da fase de referência; especificação só entra em capacidade/conformidade |
| Calcular Cp/Cpk em processo instável ou com deriva | Média e desvio únicos não representam um processo que muda; o índice vira média de regimes diferentes | Demonstrar estabilidade antes; se instável, reportar desempenho por fase (Pp/Ppk descritivo) e tratar causas especiais |
| Usar desvio-padrão total no lugar do desvio dentro de subgrupo (ou o inverso) sem declarar | Cp/Cpk (curto prazo, dentro) e Pp/Ppk (longo prazo, total) respondem perguntas diferentes | Declarar estimador, janela e agrupamento de cada índice |
| Pressupor normalidade para converter Cpk em ppm sem checar caudas | A proporção fora da especificação é sensível à forma da cauda; mistura de máquinas/turnos gera multimodalidade | Diagnóstico de distribuição por estrato; métodos não normais ou transformação com validação; reportar ppm como estimativa dependente de modelo |
| Subgrupo não racional | Misturar condições dentro do subgrupo alarga limites e esconde deslocamentos entre condições | Subgrupo homogêneo e frequente; estratificar por máquina/cavidade quando houver efeito |
| Ignorar autocorrelação | Leituras consecutivas correlacionadas geram alarmes em excesso nas cartas clássicas e intervalos estreitos demais | Checar autocorrelação dos resíduos/itens; espaçar amostragem, modelar série ou usar carta de resíduos |
| Estudo de medição sem cegamento e sem ordem aleatória | Quem mede lembra leitura anterior; repetibilidade fica otimista | Ordem aleatória, peças codificadas, leitura sem acesso ao valor anterior |
| Peças do estudo de medição só no centro da faixa | Variação entre peças subestimada; %GRR de estudo e número de categorias distintas ficam pessimistas sem que o instrumento tenha piorado | Peças cobrindo a faixa real do processo; reportar também % da tolerância |
| Reportar só %GRR sem denominador | % da variação de estudo e % da tolerância podem levar a decisões opostas | Reportar os dois, com a convenção de amplitude (6σ) declarada |
| Ignorar interação peça × condição de medição | Indica que o erro de medição depende da peça (geometria, faixa, fixação); média única de GRR esconde o problema | Modelo cruzado com interação; investigar por faixa de valor |
| Propagar incerteza somando desvios em vez de variâncias, ou ignorando covariância | Superestima ou subestima a incerteza combinada; fontes compartilhadas (mesma calibração, mesma temperatura) correlacionam erros | Lei de propagação com coeficientes de sensibilidade e termos de covariância; conferência por Monte Carlo |
| Tratar resolução do instrumento como desprezível sem checar | Arredondamento grosseiro infla repetibilidade aparente ou cria valores repetidos que distorcem cartas | Registrar resolução; componente de incerteza de resolução; regra prática de discriminação frente à tolerância/variação do processo |
| Ajustar o processo a cada ponto fora do centro (“sobreajuste”) | Correção sobre ruído aumenta a variância total | Regras de ação pré-definidas ligadas a sinais de carta, não a desvios individuais dentro dos limites |
| Comparar antes/depois sem janela de referência nem controle de mistura de produtos | Mudança de mix, lote ou turno simula melhoria | Fases definidas a priori, estratificação e, quando possível, experimento de confirmação |
| Validação aleatória de modelo preditivo de não conformidade | Itens do mesmo lote/turno nos dois lados vazam informação; desempenho fica otimista | Validação por blocos temporais e por lote/máquina (ver plano estatístico) |

## 8. Critérios de aceite do diagnóstico

- Característica crítica, unidade, LIE/LSE/alvo e regra de decisão registrados antes da análise.
- Mapa de estratificação (máquina, cavidade, turno, lote) e definição de subgrupo racional aprovados.
- Janela de referência (Fase I) e janela de monitoramento (Fase II) delimitadas, com registro de intervenções conhecidas.
- Desenho do estudo de medição definido: nº de peças, condições, réplicas, cegamento, aleatorização e faixa coberta.
- Fontes de incerteza listadas com origem (calibração, resolução, repetibilidade, ambiente, modelo de medição).
- Decisão registrada sobre o que será feito se o processo estiver instável: capacidade não será apresentada como conclusão principal até estabilização ou será reportada por fase, com ressalva.
