# P01 — Evasão universitária em cursos STEM

## 1. Identificação do projeto

| Item | Definição |
|---|---|
| Código | P01 |
| Área temática | Educação superior / permanência estudantil |
| Problema estatístico central | Tempo até a evasão com censura à direita, desfecho desbalanceado e multicolinearidade entre indicadores de desempenho |
| Desenho recomendado | Coorte retrospectiva com seguimento por semestre |
| Unidade primária | Estudante ingressante |
| Unidade de análise longitudinal | Estudante-semestre (formato pessoa-período) |

## 2. Dor real do TCC

A pergunta típica — "quais fatores estão associados à evasão?" — parece simples, mas esconde quatro decisões que, se tomadas de forma implícita, invalidam o trabalho inteiro:

1. **O que conta como evasão.** Abandono sem comunicação, cancelamento formal, transferência interna, transferência externa, trancamento prolongado e desligamento por desempenho são eventos distintos, com mecanismos distintos. Agrupá-los sem declarar a regra produz uma taxa que não é comparável entre cursos nem entre coortes.
2. **Quando a evasão acontece.** Tratar o desfecho como binário ("evadiu / não evadiu") descarta o tempo de exposição: quem ingressou no último ano e ainda está matriculado não é equivalente a quem completou oito semestres sem evadir. Ignorar isso subestima o risco das coortes recentes e enviesa qualquer comparação temporal.
3. **O que era conhecido antes do desfecho.** Variáveis acumuladas ao longo do curso (coeficiente de rendimento final, total de reprovações até a saída, tempo total de matrícula) só existem porque o estudante permaneceu ou saiu. Usá-las como preditoras é vazamento de informação (*leakage*): o modelo "prevê" a evasão com dados gerados pela própria evasão.
4. **Como separar sinais redundantes.** Nota de Cálculo, nota de Física, coeficiente do primeiro ano e número de reprovações medem, em grande parte, o mesmo construto latente de desempenho inicial. Colocá-los juntos sem diagnóstico gera coeficientes instáveis, sinais invertidos e conclusões do tipo "reprovar protege contra evasão", que são artefatos numéricos, não achados.

A dor, portanto, não é "rodar um modelo de classificação". É construir uma definição operacional defensável de evasão, respeitar a censura, fixar uma janela de observação das covariáveis anterior ao risco que se quer explicar e quantificar o risco de forma calibrada para apoiar decisão (por exemplo, priorizar acompanhamento acadêmico), e não apenas ordenar estudantes por um escore.

## 3. Perguntas que o projeto deve responder

- Qual é a probabilidade acumulada de evasão até cada semestre, por coorte de ingresso e por curso?
- Em que semestre o risco instantâneo (*hazard*) é maior — isto é, onde uma intervenção de permanência teria mais alcance?
- Quais fatores medidos **antes** de cada semestre estão associados ao risco de evadir naquele semestre, ajustando pelos demais?
- O risco estimado está calibrado (probabilidades previstas próximas das frequências observadas) e é estável entre coortes, ou só funciona na coorte usada para ajustar o modelo?
- Quanta incerteza existe nas estimativas, dado que a evasão em janela curta é um evento relativamente raro?

## 4. Variável resposta (Y)

Definição primária recomendada, em formato de tempo até evento:

| Componente | Definição operacional |
|---|---|
| Origem do tempo | Semestre de ingresso (semestre 1 = primeiro semestre letivo matriculado) |
| Evento de interesse | Primeiro semestre sem matrícula ativa e sem formatura, após pelo menos um semestre matriculado, sem retorno nos dois semestres seguintes |
| Tempo até o evento | Número de semestres completos até o semestre do evento |
| Censura à direita | Estudante ainda matriculado no fim da janela de observação, ou formado sem evadir |
| Eventos concorrentes | Formatura e transferência formal documentada; tratados em análise de sensibilidade, não misturados ao evento principal sem declaração |

Definição secundária (para comunicação e para modelos de classificação, se exigidos): evasão até o fim do 4º semestre (sim/não), restrita às coortes com pelo menos quatro semestres de seguimento potencial. Coortes sem seguimento completo **não** entram como "não evadiu" nessa análise.

Pontos de atenção:

- **Trancamento** não é evasão nem permanência plena: deve ser estado próprio ou regra explícita (por exemplo, trancamentos de até dois semestres mantêm o estudante em risco ao retornar; acima disso, análise de sensibilidade o reclassifica).
- **Retorno após ausência** quebra definições ingênuas baseadas no último registro. A regra de "sem retorno em dois semestres" precisa ser aplicada antes de qualquer modelagem.
- **Mudança interna de curso** pode ser evasão do curso de origem, mas não da instituição. O TCC deve declarar qual dos dois níveis está sendo estudado; misturar os dois no mesmo Y é erro de definição.

## 5. Covariáveis (X) candidatas

Organizadas por bloco conceitual e pelo momento em que estão disponíveis. A regra de ouro: uma covariável só pode explicar o risco de um semestre se tiver sido medida **antes** dele (ou, no máximo, no seu início).

| Bloco | Exemplos | Momento de disponibilidade |
|---|---|---|
| Ingresso | Via de ingresso, turno do curso, curso, coorte, idade ao ingressar | Matrícula inicial |
| Preparação prévia | Desempenho em exame de ingresso, tipo de escola de origem (agregado), intervalo entre conclusão do ensino médio e ingresso | Matrícula inicial |
| Desempenho inicial | Notas de Cálculo I e Física I, coeficiente do 1º semestre, reprovações no 1º ano | Fim do 1º/2º semestre; só prediz risco posterior |
| Trajetória (variável no tempo) | Reprovações acumuladas até o semestre anterior, créditos concluídos no semestre anterior, trancamento prévio | Atualizada a cada semestre, sempre defasada |
| Condições de permanência | Horas semanais de trabalho remunerado, distância residência–campus, participação em apoio/monitoria, bolsa/auxílio | Início de cada semestre |
| Estrutura do curso | Carga horária do semestre, proporção de disciplinas de ciclo básico, oferta de turmas no turno | Grade do semestre |

Variáveis sensíveis (renda familiar detalhada, raça/cor, deficiência) só entram se houver base legal, finalidade declarada e leitura substantiva cuidadosa; nunca como "preditoras" soltas sem discussão de equidade e de uso do resultado. O objetivo é identificar condições modificáveis (apoio, grade, turno, trabalho), não rotular estudantes.

## 6. Unidade amostral e estrutura dos dados

- **População-alvo:** ingressantes de cursos STEM em janela de coortes definida (por exemplo, cinco coortes consecutivas), acompanhados semestre a semestre.
- **Unidade amostral:** o estudante. Semestres do mesmo estudante são observações correlacionadas, não amostras independentes.
- **Agrupamentos:** curso e coorte são estratos/clusters naturais. Estudantes do mesmo curso compartilham grade, corpo docente e regras de desligamento; ignorar isso subestima erros-padrão.
- **Desbalanceamento esperado:** em janela de quatro semestres, a evasão acumulada em STEM frequentemente fica entre 15% e 35%, mas o risco **por semestre** (unidade do modelo de hazard) pode ficar entre 3% e 12%. É esse desbalanceamento por período que torna acurácia uma métrica inútil: prever "ninguém evade" acerta mais de 90% dos estudante-semestres e não serve para nada.

## 7. Armadilhas metodológicas comuns

| Armadilha | Como aparece | Consequência | Antídoto neste projeto |
|---|---|---|---|
| Vazamento temporal | Usar coeficiente final ou total de reprovações como X | Desempenho inflado, modelo inútil para prevenção | Janela de covariáveis anterior ao semestre de risco; defasagem explícita |
| Censura ignorada | Coorte recente tratada como "não evadiu" | Risco subestimado; efeito de coorte espúrio | Tempo até evento com censura; análise binária só com seguimento completo |
| Multicolinearidade | Notas, coeficiente e reprovações no mesmo modelo sem diagnóstico | Coeficientes instáveis, sinais invertidos, *p*-valores erráticos | Diagnóstico de inflação de variância, penalização, escolha conceitual de um indicador por bloco ou índice composto declarado |
| Reamostragem antes da partição | Balancear classes (sobreamostragem sintética) antes de separar treino/teste | Vazamento entre treino e teste; métricas otimistas | Partição primeiro, qualquer reamostragem só dentro do treino; preferir ponderação e limiar por capacidade |
| Validação aleatória | Sortear estudantes ignorando coorte/curso | Modelo testado no mesmo contexto em que foi ajustado | Validação temporal (treina em coortes antigas, testa em recentes) e/ou por curso |
| Acurácia como critério | Reportar só acurácia em desfecho raro | Conclusão vazia | Calibração, curva precisão–revocação, sensibilidade a limiar operacional, erro quadrático médio probabilístico (Brier) |
| Causalidade indevida | "Trabalhar causa evasão" a partir de modelo observacional | Afirmação não sustentada; risco ético | Linguagem de associação ajustada; discussão de confundimento não medido |
| Definição móvel de Y | Cada tabela usa um critério de evasão | Resultados incomparáveis dentro do próprio TCC | Definição única registrada antes da análise; sensibilidades rotuladas |
| Tempo imortal | Classificar "participou de monitoria" usando participação em qualquer momento do curso | Quem evadiu cedo não teve chance de participar; efeito protetor espúrio | Exposição variável no tempo, contada só a partir do semestre da participação |
| Eventos concorrentes | Formatura tratada como simples censura sem comentário | Risco acumulado de evasão superestimado em horizontes longos | Declarar o tratamento e, se relevante, estimar incidência acumulada com eventos concorrentes |

## 8. O que uma banca provavelmente vai perguntar

- Por que essa definição de evasão, e o que muda se transferência contar como evasão?
- Como foram tratados estudantes ainda matriculados e trancados?
- As covariáveis estavam disponíveis antes do desfecho, ou o modelo usa informação do futuro?
- Com notas e reprovações tão correlacionadas, como interpretar cada coeficiente?
- O modelo foi testado em coortes diferentes das usadas no ajuste? As probabilidades são calibradas?
- Qual é a utilidade prática: com capacidade de acompanhar, por exemplo, 15% dos ingressantes, quantos dos futuros evadidos seriam alcançados?

O plano estatístico (`02_plano_estatistico.md`) responde a cada uma dessas perguntas de forma pré-registrada, antes de ver os resultados.
