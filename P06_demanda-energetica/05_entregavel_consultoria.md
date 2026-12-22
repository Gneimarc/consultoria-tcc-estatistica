# P06 — Entregável de consultoria: da análise aos capítulos

## 1. Sumário executivo

Este projeto entrega um sistema de previsão dia-seguinte da carga líquida horária que trata a geração distribuída (GD) como parte estrutural do alvo, e não como ruído: características admissíveis na emissão (defasagens ≥ 24 h, calendário, meteorologia prevista e estoque de GD interagido com irradiação prevista), modelo principal de regressão regularizada interpretável, referências ingênuas sazonais como piso obrigatório, ablação do bloco GD para quantificar seu valor, e intervalos conformais por faixa horária com calibração móvel. A avaliação é exclusivamente fora da amostra, por origem móvel, com seleção de hiperparâmetro na validação e teste final intocado. O roteiro executável (`04_roteiro_analise.py`) valida o protocolo em série simulada com crescimento de GD e exporta tabelas/figuras para `saidas/`.

A mensagem central a preservar na escrita: **previsão operacional é uma distribuição emitida com informação limitada no tempo, avaliada em dados futuros — não um ajuste dentro da amostra.** Qualquer métrica obtida com variável realizada contemporânea, validação embaralhada ou normalização sobre a série inteira deve ser descartada, não “ressalvada”.

## 2. O que entra em cada capítulo

### 2.1 Metodologia

| Bloco | Conteúdo obrigatório |
|---|---|
| Problema operacional e emissão | Momento de emissão, horizonte (1–24 h), uso decisório (pico, energia, rampa), nível espacial (sistema/subestação/alimentador) e unidade (MW, média horária) |
| Alvo | Definição de carga líquida = demanda bruta − GD; por que o alvo direto é a líquida (e, se houver decomposição, como os componentes são reconstruídos) |
| Informação admissível | Tabela de características com fonte e versão (prevista vs. realizada) e defasagem mínima; declaração explícita anti-vazamento |
| Dados e qualidade | Fontes, grade horária completa, fuso/horário de verão, máscaras de telemetria/desligamento, construção do estoque de GD, calendário de feriados versionado (detalhes em `03_estrutura_dados.md`) |
| Modelos | Referências ingênuas (lag 24 h e lag 168 h), ridge multivariado e sua engenharia de características, ablação sem bloco GD; modelos flexíveis adicionais apenas sob o mesmo protocolo |
| Validação | Origem móvel diária, reajuste periódico declarado, janela deslizante/expansível, partição validação → teste intocado, pré-processamento dentro do treino |
| Intervalos | Conformal por resíduos fora da amostra, por faixa horária, calibração móvel recente; níveis 80% e 95%; distinção entre quantil horário e quantil do pico |
| Métricas | MAE/RMSE/viés, MASE contra a referência sazonal, erro por faixa horária, métricas operacionais (pico, hora do pico, energia, rampa), cobertura e largura de intervalo; por que MAPE não é métrica principal |
| Reprodutibilidade | Semente, calendário versionado, script de ponta a ponta, carimbo de emissão/versão do modelo |

### 2.2 Resultados

Ordem recomendada — do fenômeno ao desempenho, e do erro médio ao erro que importa:

1. **O fenômeno:** perfil horário médio por ano mostrando o aprofundamento da queda do meio-dia com o crescimento da GD e a rampa do entardecer. Sem essa figura, o leitor não entende por que o bloco GD existe.
2. **Desempenho pontual no teste:** tabela por modelo (ingênuas, ablação sem GD, modelo principal) com MAE, RMSE, viés, sMAPE e MASE. A leitura é comparativa: ganho sobre a referência sazonal e ganho atribuível ao bloco GD, na mesma janela e nas mesmas origens.
3. **Erro estruturado:** MAE e viés por faixa horária (madrugada, manhã, horas solares, entardecer/pico, noite). Viés sistemático por hora é defeito corrigível e deve ser nomeado, não diluído na média.
4. **Métricas operacionais:** erro de pico (magnitude e hora), energia diária e rampa máxima derivados da trajetória prevista — as grandezas da decisão.
5. **Intervalos:** cobertura empírica vs. nominal (80%/95%), global e por faixa, sempre acompanhada da largura média. Figura de uma semana representativa com observado, previsto e bandas.
6. **Diagnóstico de falhas:** dias de maior erro examinados um a um (feriado, onda de calor, nebulosidade não prevista, ocorrência) e classificação da causa provável: erro meteorológico, calendário, regime atípico ou limitação do modelo.
7. **Estabilidade temporal:** erro e viés por mês do teste; degradação associada ao crescimento da GD indica necessidade de recalibração/janela mais curta.

### 2.3 Discussão

- Traduzir erro em consequência operacional: o que um MAE de pico da magnitude observada implica para contratação, reserva e risco de sobrecarga, e por que quantis (ex.: P90 do entardecer) são a entrada correta para decisões assimétricas.
- Discutir o valor do bloco GD com base na ablação: onde ele ganha (horas solares), onde não ganha, e como esse ganho deve crescer com a penetração de GD — extrapolação qualitativa declarada como tal.
- Comparar complexidade vs. ganho: se um modelo flexível adicional não superar o ridge de forma material e estável, a recomendação é o modelo simples, auditável e barato de manter.
- Plano de operação do modelo: frequência de reajuste e recalibração de intervalos, monitoramento de viés por faixa horária e de cobertura, gatilhos de revisão (mudança tarifária, salto de GD, novo feriado local) e registro de versões.
- Limites de transferência: resultados de um perímetro/nível de agregação não se transferem a alimentadores com penetração distinta sem revalidação.

## 3. Tabelas e figuras sugeridas (mapa para `saidas/`)

| Item no texto | Arquivo gerado pelo roteiro | Leitura esperada |
|---|---|---|
| Figura 1 — Perfil horário por ano | `fig1_perfil_horario_por_ano.png` (+ `01_eda_perfil_horario_por_ano.csv`) | Curva do pato aprofundando com a GD |
| Tabela 1 — Seleção de hiperparâmetro | `02_selecao_lambda_validacao.csv` | Escolha feita só na validação |
| Tabela 2 — Métricas por modelo no teste | `03_metricas_teste_por_modelo.csv` | Ganho sobre ingênuas; valor do bloco GD (ablação) |
| Tabela 3 — Erro por faixa horária | `04_metricas_por_faixa_horaria.csv` | Onde o modelo erra e com que viés |
| Tabela 4 — Métricas operacionais | `05_metricas_operacionais.csv` | Pico, energia e rampa |
| Tabela 5 — Maiores erros diários | `06_maiores_erros_dias.csv` | Diagnóstico de falhas |
| Tabela 6 — Cobertura de intervalos | `07_intervalos_cobertura.csv` | Cobertura vs. nominal e largura, por faixa |
| Figura 2 — Semana de teste com bandas | `fig2_previsao_intervalos.png` | Previsão, observado e intervalos 80%/95% |
| Figura 3 — MAE por hora | `fig3_mae_por_hora.png` | Estrutura horária do erro |
| Anexo de auditoria | `08_previsoes_teste.csv` | Previsões hora a hora do teste, rastreáveis por origem |

## 4. Frases-modelo neutras (adaptar números e contexto)

- “As previsões são emitidas às 00h do dia-alvo e utilizam exclusivamente informação disponível nesse momento: histórico de carga até a emissão, calendário, previsão meteorológica vigente e estoque de geração distribuída conhecido.”
- “O alvo é a carga líquida horária, definida como a demanda bruta menos a geração distribuída atrás do medidor. É essa grandeza, e não a demanda bruta, que a rede precisa atender.”
- “O desempenho é avaliado fora da amostra, por origem móvel diária ao longo de [período de teste], sem qualquer uso do período de teste na seleção do modelo ou de seus hiperparâmetros.”
- “No período de teste, o modelo multivariado obteve erro médio absoluto de [X] MW, contra [Y] MW da referência sazonal ingênua (mesma hora da semana anterior), correspondente a um erro escalado de [Z]. A remoção do bloco de variáveis de geração distribuída elevou o erro para [W] MW, concentrado nas horas solares.”
- “Os intervalos de 80% e 95%, calibrados por quantis de resíduos fora da amostra em janela móvel e por faixa horária, apresentaram coberturas empíricas de [a]% e [b]% no teste, com larguras médias de [c] MW e [d] MW, respectivamente.”
- “O erro não é homogêneo ao longo do dia: é maior nas horas solares e no entardecer, faixas em que a variabilidade da geração distribuída e a rampa de carga se concentram. Métricas médias globais, isoladas, subestimam o risco operacional nessas faixas.”
- “Os maiores erros diários concentraram-se em [tipo de dia/evento], o que indica [limitação específica] e motiva [ajuste proposto], a ser validado em janela posterior antes de qualquer adoção.”

Frases a evitar: “o modelo tem 97% de acurácia” (sem definir métrica, horizonte e janela), “o intervalo garante que a carga ficará entre…” (cobertura é propriedade média sob condições semelhantes, não garantia por dia), e qualquer métrica calculada dentro da amostra apresentada como desempenho de previsão.

## 5. Limitações a declarar

1. Se a meteorologia de entrada for a realizada (por ausência de arquivo de previsões), o desempenho é um limite superior; o erro operacional incluirá o erro da previsão meteorológica.
2. A calibração conformal pressupõe resíduos recentes representativos do futuro próximo; crescimento acelerado de GD, mudança tarifária ou regime climático atípico degradam a cobertura até a recalibração.
3. O estoque de GD por perímetro pode ser aproximado (registro defasado, perímetro administrativo ≠ elétrico), o que limita o bloco GD.
4. Horas mascaradas por falha/desligamento são excluídas da avaliação; em operação, o modelo ainda precisará emitir previsão nesses dias, com incerteza maior.
5. Resultados valem para o nível de agregação e a penetração de GD estudados; alimentadores menores são mais voláteis e exigem validação própria.
6. Eventos raros (ondas de calor extremas, feriados atípicos) têm poucas observações; o desempenho médio não descreve o desempenho nesses dias, daí o diagnóstico dos maiores erros.
7. O modelo é preditivo, não causal: coeficientes de temperatura/irradiação não devem ser lidos como efeitos de intervenções sobre essas variáveis.

## 6. Checklist de entrega

- [ ] Emissão, horizonte, alvo e nível espacial definidos antes dos resultados.
- [ ] Tabela de informação admissível sem nenhuma variável realizada contemporânea.
- [ ] Referências ingênuas e ablação do bloco GD sob o mesmo protocolo de origem móvel.
- [ ] Teste intocado pela seleção; hiperparâmetro escolhido na validação.
- [ ] Métricas por faixa horária e operacionais, além das globais; sem MAPE como métrica principal.
- [ ] Cobertura e largura de intervalos juntas, por nível e por faixa.
- [ ] Maiores erros diagnosticados e estabilidade mensal examinada.
- [ ] Plano de reajuste/recalibração e monitoramento descrito como parte do método.
- [ ] Todos os números do texto rastreáveis a arquivos em `saidas/` gerados pelo script.
