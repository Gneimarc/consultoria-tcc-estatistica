# P01 — Entregável de consultoria: da análise aos capítulos do TCC

## 1. Sumário executivo

Este projeto entrega uma análise de evasão em cursos STEM que trata o problema como ele é: um evento no tempo, com censura, desbalanceamento por período e indicadores de desempenho fortemente correlacionados. O produto central não é um escore de classificação, e sim três respostas auditáveis: (i) quando o risco de evasão se concentra ao longo dos semestres; (ii) quais condições anteriores a cada semestre estão associadas a esse risco, com incerteza quantificada; e (iii) se as probabilidades estimadas são calibradas e estáveis em coortes não usadas no ajuste, a ponto de apoiar uma política de acompanhamento com capacidade limitada.

Toda a cadeia — definição do evento, dicionário de variáveis, limpeza, modelagem, validação temporal e exportação de tabelas/figuras — é reproduzível a partir de `04_roteiro_analise.py`. Os números gerados com dados simulados servem para validar o pipeline; conclusões substantivas só são redigidas após a rodada com a base real autorizada.

## 2. O que entra em cada capítulo

### 2.1 Metodologia

| Elemento | Conteúdo esperado |
|---|---|
| Desenho | Coorte retrospectiva; coortes e cursos incluídos; janela de observação e data de fechamento da base |
| Definição do desfecho | Regra operacional completa de evasão, trancamento, transferência, formatura e censura (reproduzir a tabela de `01_diagnostico_dor.md`, seção 4) |
| Covariáveis | Blocos conceituais, momento de medição e regra de defasagem; justificativa de cada bloco, não lista solta de variáveis |
| Modelo | Hazard discreto logístico em formato pessoa-período, interceptos por semestre, penalização e erros-padrão agrupados; modelos de apoio e seu papel |
| Multicolinearidade | Protocolo de diagnóstico (correlações, VIF) e decisão adotada, registrada antes dos resultados |
| Validação | Partição temporal por coorte; métricas (calibração, precisão–revocação, Brier, sensibilidade em limiar operacional) e por que acurácia não é usada |
| Dados faltantes | Quantificação, mecanismo assumido, método de imputação e sensibilidade de casos completos |
| Sensibilidades | Lista pré-registrada (transferência como evento, trancamento prolongado, índice composto, modelo só de ingresso) |
| Ética e privacidade | Anonimização, supressão de células pequenas, finalidade de apoio e não de punição/rotulagem |
| Reprodutibilidade | Semente, versões, script único que gera tabelas e figuras |

### 2.2 Resultados

Ordem recomendada, do descritivo ao modelado:

1. **Fluxo da coorte:** ingressantes por coorte/curso, eventos, censuras e formaturas (tabela de fluxo; nenhum número aparece sem denominador).
2. **Risco ao longo do tempo:** curva de sobrevivência/probabilidade acumulada de evasão com tabela de números em risco; hazard por semestre destacando o período de maior risco.
3. **Perfil por desfecho:** comparação descritiva entre quem evadiu, permaneceu e foi censurado — com tamanhos de efeito e intervalos, não só *p*-valores.
4. **Diagnóstico de colinearidade:** matriz de correlações do bloco de desempenho e VIF, com a decisão tomada.
5. **Modelo principal:** coeficientes traduzidos em razões de chances do hazard **e** em diferenças de probabilidade acumulada entre perfis concretos, com intervalos de 95%.
6. **Desempenho preditivo honesto:** métricas na coorte de teste temporal, curva de calibração e tabela de utilidade no limiar de capacidade (sinalizados, alcançados, falsos alarmes).
7. **Sensibilidades:** tabela-resumo mostrando se as conclusões mudam sob definições alternativas de evasão e de bloco de desempenho.

### 2.3 Discussão

- **Interpretação substantiva:** o que o pico de hazard nos semestres intermediários sugere sobre grade, pré-requisitos e transição do ciclo básico; o que a associação com trabalho/turno sugere sobre oferta de turmas e horários; o que a associação com apoio sugere — e o que ela **não** prova, dado o confundimento por indicação.
- **Comparação com a literatura:** convergências e divergências explicadas por definição de evasão, janela e contexto, não por "o modelo foi melhor".
- **Implicações práticas:** em que semestre concentrar acompanhamento, que capacidade seria necessária para alcançar determinada fração dos futuros evadidos e qual o custo de falsos alarmes em termos de equipe.
- **Limitações declaradas** (seção 5) e trabalhos futuros que as atacam de fato (por exemplo, coleta prospectiva de motivos de saída, desenho de avaliação de uma intervenção de apoio).

## 3. Tabelas e figuras sugeridas

| # | Item | Origem no script |
|---|---|---|
| Tabela 1 | Fluxo e desfecho por coorte (ingressantes, evasões, formaturas, censurados) | `saidas/tabela_fluxo_coorte.csv` |
| Tabela 2 | Hazard e probabilidade acumulada de evasão por semestre, com números em risco | `saidas/tabela_risco_semestre.csv` |
| Tabela 3 | Correlações e VIF do bloco de desempenho | `saidas/tabela_vif.csv` |
| Tabela 4 | Modelo principal: coeficientes, razões de chances e intervalos | `saidas/tabela_modelo.csv` |
| Tabela 5 | Métricas de validação temporal e utilidade no limiar operacional | `saidas/tabela_validacao.csv` |
| Figura 1 | Probabilidade acumulada de evasão por semestre (com faixa de incerteza quando houver base real) | `saidas/fig_sobrevivencia.png` |
| Figura 2 | Curva de calibração na coorte de teste | `saidas/fig_calibracao.png` |

Regras de apresentação: toda figura com eixo rotulado em português, unidade explícita (semestres, probabilidade), legenda que permita leitura sem o texto e nota de rodapé com definição de evasão e coortes incluídas. Nenhuma tabela com células de menos de 5 estudantes.

## 4. Frases-modelo neutras (adaptar aos números reais)

- "A evasão foi definida como o primeiro semestre sem matrícula ativa e sem formatura, sem retorno nos dois semestres seguintes; estudantes ainda matriculados ao fim da janela de observação foram tratados como censurados à direita."
- "O risco de evasão concentrou-se entre o [X]º e o [Y]º semestres, período em que o hazard semestral atingiu [valor]% (IC95% [limites]), contra [valor]% no primeiro semestre."
- "Ajustando por curso, coorte e turno, cada reprovação adicional no primeiro ano esteve associada a uma razão de chances de [valor] (IC95% [limites]) para a evasão nos semestres seguintes, o que corresponde a uma probabilidade acumulada de evasão até o quarto semestre de [valor]% versus [valor]% no perfil de referência."
- "Os indicadores de desempenho inicial apresentaram correlações entre [valor] e [valor]; por isso, seus efeitos são interpretados em conjunto e o modelo principal usa penalização para estabilizar as estimativas."
- "Na coorte mais recente, não utilizada no ajuste, a calibração foi [adequada/limitada]: nos grupos de maior risco previsto, a frequência observada de evasão foi de [valor]% frente a [valor]% previstos."
- "Sinalizando os [valor]% de ingressantes com maior risco estimado — capacidade compatível com a equipe de acompanhamento —, seriam alcançados [valor]% dos estudantes que efetivamente evadiram até o quarto semestre, ao custo de [valor] sinalizações para cada evasão alcançada."
- "Os resultados descrevem associações ajustadas em dados observacionais e não devem ser lidos como efeitos causais das condições analisadas."

## 5. Limitações a declarar

1. **Confundimento não medido:** motivação, saúde, renda detalhada e experiência em sala não constam da base administrativa; associações podem refletir esses fatores.
2. **Definição operacional:** evasão do curso e evasão da instituição são fenômenos distintos; transferências externas sem registro podem ser classificadas como abandono.
3. **Censura potencialmente informativa:** trancamentos prolongados e saídas por motivos administrativos podem estar ligados ao risco futuro de evasão.
4. **Generalização:** resultados valem para os cursos e coortes estudados; mudanças de grade, de processo seletivo ou de política de apoio podem alterar tanto o nível quanto os preditores do risco — daí a validação temporal como evidência mínima de estabilidade.
5. **Uso preditivo:** o modelo ordena risco médio de grupos com características semelhantes; não determina o destino de nenhum estudante individual e não deve fundamentar decisões punitivas ou de desligamento.
6. **Dados faltantes:** se a ausência em variáveis de permanência (trabalho, distância) for concentrada em subgrupos, mesmo a imputação múltipla pode não remover o viés; a sensibilidade de casos completos delimita essa incerteza.

## 6. Critérios de aceite do entregável

- [ ] Definição de evasão única, escrita e aplicada por código.
- [ ] Nenhuma covariável usa informação posterior ao semestre de risco.
- [ ] Diagnóstico de multicolinearidade reportado com decisão justificada.
- [ ] Validação temporal executada; calibração e utilidade operacional reportadas, sem acurácia como métrica principal.
- [ ] Efeitos traduzidos para probabilidade acumulada com intervalos.
- [ ] Sensibilidades pré-listadas executadas e resumidas em tabela.
- [ ] Script roda de ponta a ponta e regenera tabelas/figuras de `saidas/`.
- [ ] Limitações e leitura não causal declaradas no texto final.
