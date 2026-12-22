# P06 — Previsão de demanda energética com geração distribuída

## 1. Identificação do projeto

| Item | Descrição |
|---|---|
| Código | P06 |
| Área temática | Energia elétrica — operação e planejamento de distribuição |
| Problema estatístico/operacional | Prever a carga líquida horária (demanda bruta menos geração distribuída) com intervalos de previsão calibrados, para subsidiar despacho, contratação e gestão de rampa |
| Desenho de referência | Série temporal multivariada horária, validação por origem móvel (rolling origin) com horizonte dia-seguinte (24 h), intervalos por quantis conformais de resíduos |
| Estimando primário | Distribuição preditiva da carga líquida nas próximas 24 horas, por hora do dia — não apenas a média condicional |

## 2. A dor real

Historicamente, prever demanda era prever comportamento humano agregado: padrão semanal, feriados, temperatura. A geração distribuída (GD) fotovoltaica atrás do medidor quebrou essa lógica em três pontos:

1. **A carga observada deixou de ser a demanda.** O que a rede “vê” é a carga líquida: demanda bruta − geração solar local. Ao meio-dia, a carga líquida pode cair drasticamente (curva do pato) e, ao entardecer, subir em rampa íngreme quando o sol se põe e o consumo residencial sobe. Um modelo treinado na era pré-GD, ou que ignora irradiação e capacidade instalada de GD, erra sistematicamente justamente nas horas críticas para a operação.
2. **O erro é assimétrico em custo.** Subprever o pico da noite implica compra emergencial, sobrecarga e risco de corte; sobreprever implica contratação ociosa. A média condicional (mínimo do erro quadrático) não é, sozinha, a quantidade decisória: a operação precisa de quantis (ex.: P90 do pico) e da probabilidade de exceder limites de alimentador/transformador.
3. **A série não é estacionária nem homogênea.** Capacidade de GD cresce mês a mês, tarifas e bandeiras mudam comportamento, ondas de calor deslocam o nível, e feriados/feriadões quebram o padrão semanal. Validação aleatória (embaralhando horas) produz acurácia fictícia, porque vaza o futuro para o treino e ignora a deriva.

A dor do TCC, portanto, é dupla: **modelar um alvo que é diferença de duas séries com dinâmicas opostas** e **comunicar incerteza honesta por horizonte e por hora**, em vez de um MAPE médio que esconde o erro no pico e na rampa.

## 3. Pergunta operacionalizada

> Com a informação disponível até as 00h do dia D (histórico de carga, calendário, previsão meteorológica e capacidade de GD instalada), qual é a distribuição preditiva da carga líquida horária de D (horizontes de 1 a 24 h), e como ela se compara, em erro pontual e calibração de intervalo, a referências ingênuas sazonais?

Desdobramentos obrigatórios:

- **Momento de emissão da previsão** e conjunto de informação admissível em cada horizonte. Variável conhecida só depois (temperatura realizada, geração GD realizada) não pode entrar como se fosse conhecida: entra a sua previsão, com o erro dela embutido na incerteza final.
- **Alvo:** carga líquida, demanda bruta reconstruída (líquida + GD estimada) ou ambas? Prever bruta e GD separadamente e subtrair permite diagnóstico físico; prever direto a líquida é mais simples e frequentemente mais preciso no curto prazo. Declarar a escolha e, se possível, comparar.
- **Uso decisório:** dimensionamento pelo pico, energia do dia (MWh), rampa máxima de 1 h/3 h. Cada uso tem métrica própria; o modelo “melhor no MAPE” pode ser o pior no pico.

## 4. Variável resposta (Y)

| Y | Unidade | Observações críticas |
|---|---|---|
| Carga líquida horária | MW (média da hora) | Pode ficar próxima de zero ou negativa em alimentadores com alta penetração solar ao meio-dia; MAPE explode perto de zero — usar MAE/RMSE e erro escalado |
| Energia diária e pico diário (derivados) | MWh; MW e hora do pico | Derivar da trajetória horária prevista, não de modelo separado incompatível; erro de pico ≠ erro médio horário |
| Rampa horária (Δ carga líquida) | MW/h | Grandeza operacional crítica no entardecer; avaliar erro de rampa separadamente |

Regra: um Y primário (carga líquida horária), derivados declarados, e proibição prática de MAPE como métrica única quando o denominador cruza zero.

## 5. Covariáveis (X) — admissibilidade temporal

| Bloco | Exemplos | Admissível na emissão? |
|---|---|---|
| Calendário | Hora, dia da semana, feriado, véspera/pós-feriado, mês, horário de verão quando aplicável | Sim, conhecido |
| Defasagens da carga líquida | Lag 24 h, 48 h, 168 h; médias móveis encerradas antes da emissão; mesmo dia da semana anterior | Sim, se estritamente anteriores ao horizonte |
| Meteorologia prevista | Temperatura prevista (e sua não linearidade: graus-dia de resfriamento/aquecimento), umidade, nebulosidade/irradiação prevista | Sim, na versão **prevista**; usar a realizada no treino e a prevista no teste superestima desempenho |
| GD | Capacidade instalada acumulada, irradiação prevista × capacidade, geração GD defasada | Capacidade: sim (estoque conhecido). Geração contemporânea realizada: **não** — é vazamento |
| Preço/sinal tarifário | Bandeira, tarifa horária quando houver | Sim, se publicado antes da emissão |
| Eventos | Ocorrências, desligamentos programados, grandes eventos locais | Só se conhecidos ex ante; desligamento realizado é contaminação do alvo, não covariável |

Armadilha central: **vazamento (leakage)**. Média móvel centrada, normalização usando a série inteira, imputação com valores futuros e temperatura realizada são as quatro formas mais comuns de “acurácia” que desaparece em produção.

## 6. Unidade amostral e estrutura dos dados

- **Unidade:** hora (carimbo temporal com fuso e tratamento de horário de verão explicitados). Séries horárias têm sazonalidade múltipla: diária (24 h), semanal (168 h) e anual, além de tendência por crescimento de GD e de consumo.
- **Dependência:** autocorrelação forte e heterocedasticidade por hora (meio-dia solar é mais volátil que a madrugada). Linhas não são independentes; embaralhar destrói a estrutura e invalida a validação.
- **Agregação espacial:** sistema, subestação ou alimentador? Quanto menor o agregado, maior a volatilidade relativa e mais a GD local domina. Declarar o nível e não transferir conclusões entre níveis sem revalidação.
- **Medição:** telemetria com falhas, relógios dessincronizados, valores travados (flatline) e picos espúrios. Qualidade do dado é parte do modelo, não pré-processamento invisível.

## 7. Armadilhas metodológicas comuns

| Armadilha | Consequência | Antídoto |
|---|---|---|
| Validação cruzada aleatória (k-fold embaralhado) | Vazamento temporal; erro otimista | Origem móvel com janela expansível/deslizante, respeitando o horizonte |
| Usar meteorologia/GD realizadas como entrada | Desempenho irrealizável em operação | Treinar e testar com a versão prevista, ou declarar o exercício como limite superior |
| MAPE com carga líquida perto de zero/negativa | Métrica explosiva e enganosa | MAE, RMSE, sMAPE com cautela, erro escalado pela referência sazonal |
| Intervalo = previsão ± 1,96 × RMSE global | Cobertura errada por hora: larga de madrugada, estreita no entardecer | Quantis de resíduos por faixa horária/horizonte (conformal), cobertura empírica reportada |
| Ignorar crescimento da GD (tendência na líquida) | Viés crescente ao meio-dia | Capacidade instalada como covariável; janela de treino deslizante; monitoramento de viés por mês |
| Tratar feriado como dia útil comum | Erros grandes e previsíveis | Calendário de feriados nacionais/locais e pontes; indicador dedicado |
| Modelo complexo sem referência ingênua | Não se sabe se há ganho real | Comparar sempre com lag 24 h e lag 168 h (sazonal ingênuo) |
| Otimizar só erro médio horário | Pico e rampa, que decidem a operação, ficam sem avaliação | Métricas de pico, energia e rampa; viés por hora |
| Imputar falhas longas com interpolação e treinar nelas | Modelo aprende a interpolação, não a carga | Mascarar trechos imputados longos no treino/avaliação; registrar a máscara |
| Reajustar hiperparâmetros no período de teste | Seleção enviesada | Teste final intocado; seleção só na validação por origem móvel anterior |

## 8. Critério de sucesso do projeto

O trabalho está pronto quando: (1) qualquer leitor sabe exatamente que informação era admissível em cada previsão; (2) o desempenho é reportado por horizonte e faixa horária, contra referências ingênuas, em janela de teste posterior a todo o ajuste; (3) os intervalos têm cobertura empírica próxima da nominal (80%/95%) sem largura inútil; e (4) os maiores erros são diagnosticados (onda de calor, feriado, rampa) em vez de escondidos na média.
