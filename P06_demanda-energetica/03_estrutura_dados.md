# P06 — Estrutura de dados, fontes e auditoria de qualidade

## 1. Grão e chaves

- **Grão da base analítica:** uma linha por hora (carimbo de início da hora, com fuso horário declarado e regra para horário de verão registrada).
- **Chave:** `timestamp` único e monotônico; grade horária completa gerada explicitamente (horas faltantes aparecem como linhas com ausências, não como buracos invisíveis).
- **Nível espacial declarado:** sistema, subestação ou alimentador — um nível por base; misturar níveis sem identificador de série invalida lags e métricas.
- **Versões de previsão meteorológica:** guardar, para cada hora-alvo, a previsão que estava disponível na emissão (arquivo de previsões), separada da meteorologia realizada. Sobrescrever previsão com realizado destrói a honestidade do exercício.

## 2. Dicionário de variáveis sugerido

| Variável | Tipo | Descrição | Papel |
|---|---|---|---|
| `timestamp` | Data-hora | Início da hora de referência (fuso declarado) | Chave; origem/horizonte |
| `carga_liquida_mw` | Contínua | Demanda média da hora vista pela rede (MW); pode ser ≤ 0 com alta GD | **Y primário** |
| `demanda_bruta_mw` | Contínua | Carga líquida + geração GD estimada (quando reconstruível) | Y alternativo; decomposição |
| `geracao_gd_mw` | Contínua | Geração distribuída estimada/realizada na hora | Diagnóstico; **não** é entrada contemporânea |
| `capacidade_gd_mw` | Contínua | Capacidade instalada acumulada de GD no perímetro (estoque) | Covariável de tendência; interação com irradiação |
| `temperatura_prev_c` | Contínua | Temperatura prevista para a hora, na versão da emissão | Covariável admissível |
| `temperatura_real_c` | Contínua | Temperatura realizada | Auditoria do erro meteorológico; não é entrada |
| `irradiacao_prev` | Contínua | Irradiação solar prevista (unidade declarada) | Covariável admissível (bloco GD) |
| `umidade_prev_pct` | Contínua | Umidade relativa prevista | Covariável admissível |
| `hora` | Inteiro 0–23 | Hora do dia | Sazonalidade; faixa horária |
| `dia_semana` | Inteiro 0–6 | Dia da semana | Sazonalidade semanal |
| `feriado` | Binária | Feriado nacional/local aplicável | Calendário |
| `ponte` | Binária | Dia útil entre feriado e fim de semana (regra declarada) | Calendário |
| `vespera_feriado` | Binária | Véspera de feriado | Calendário |
| `mes` / `dia_ano` | Inteiro | Posição no ano | Sazonalidade anual (harmônicos) |
| `lag24`, `lag48`, `lag168` | Contínua | Carga líquida defasada em 24/48/168 h | Características admissíveis (defasagem ≥ horizonte) |
| `media_movel_7d_mesma_hora` | Contínua | Média da mesma hora nos 7 dias anteriores à emissão | Característica admissível |
| `graus_resfriamento_prev` | Contínua | max(temperatura_prev − limiar, 0), limiar declarado | Não linearidade térmica |
| `irradiacao_x_capacidade` | Contínua | `irradiacao_prev` × `capacidade_gd_mw` | Bloco GD (curva do pato) |
| `qualidade_telemetria` | Categórica | ok / falha / travado / interpolado / desligamento | Máscara de treino e avaliação |
| `origem_previsao` | Data-hora | Momento de emissão ao qual a linha pertence como alvo | Protocolo de origem móvel |
| `horizonte_h` | Inteiro 1–24 | Horas entre emissão e alvo | Avaliação por horizonte |

Regra de nomenclatura: sufixo `_prev` = versão prevista admissível na emissão; `_real` = realizada, proibida como entrada. Qualquer característica derivada herda a admissibilidade da sua fonte mais restritiva.

## 3. Fontes públicas ou simuláveis

| Fonte | Conteúdo típico | Cuidados |
|---|---|---|
| Operador/concessionária de distribuição | Carga horária por subestação/alimentador, ocorrências e desligamentos | Acesso frequentemente restrito; agregados públicos podem ter grão diário/mensal — declarar o que foi efetivamente obtido |
| Registro de geração distribuída | Capacidade instalada por município/perímetro ao longo do tempo | Estoque acumulado exige reconstruir a série histórica, não usar o valor final para todo o passado |
| Meteorologia | Observações de estações e, idealmente, arquivo de previsões emitidas | Sem arquivo de previsões, declarar o uso de realizadas como limite superior e fazer sensibilidade com ruído |
| Calendário oficial | Feriados nacionais, estaduais e municipais; pontes decretadas | Feriado municipal relevante para o perímetro; versionar a tabela usada |
| **Simulação** (roteiro executável) | Série horária sintética com sazonalidades múltiplas, efeito térmico, crescimento de GD, feriados e ruído heterocedástico por hora, com verdade conhecida | Valida protocolo, métricas e calibração; nenhum número simulado é resultado operacional |

## 4. Regras de limpeza e construção

1. **Grade temporal completa:** reindexar para todas as horas do período; lacunas viram ausências explícitas com `qualidade_telemetria = falha`.
2. **Fuso e horário de verão:** converter tudo para um fuso único declarado antes de derivar hora/dia da semana; dias de 23/25 horas tratados por regra escrita, não por acidente de biblioteca.
3. **Valores travados (flatline):** sequências longas de valor idêntico em telemetria são falha de medição, não demanda estável; mascarar a partir de um comprimento mínimo declarado.
4. **Picos espúrios:** saltos isolados incompatíveis com a dinâmica (ex.: desvio extremo em relação às horas vizinhas e ao mesmo horário da semana anterior) são sinalizados e mascarados após inspeção; onda de calor real não é outlier — a regra deve distinguir duração e contexto meteorológico.
5. **Desligamentos/manobras:** horas afetadas por ocorrência são contaminação do alvo: mascarar no treino e na avaliação, contando quantas horas foram removidas por mês.
6. **Capacidade de GD:** série em degraus (estoque) alinhada ao perímetro da carga; interpolar apenas entre registros do estoque, nunca extrapolar o valor final para trás.
7. **Características:** lags e médias móveis calculados sobre a série mascarada com defasagem mínima do horizonte; qualquer janela que toque o período-alvo invalida a característica.

## 5. Ausências e imputação

| Situação | Tratamento |
|---|---|
| Falha curta de telemetria (1–3 h) | Interpolação linear permitida para continuidade visual; horas interpoladas ficam mascaradas na avaliação e, preferencialmente, fora do treino |
| Falha longa (> 3 h) ou dia inteiro | Não imputar para treino/avaliação; a origem de previsão que depende dessas horas usa lags alternativos declarados ou é descartada e contada |
| Meteorologia prevista ausente em uma emissão | Regra de contingência declarada (última previsão disponível); registrar a ocorrência — em produção isso também acontece |
| Capacidade de GD com registro irregular | Carregar o último estoque conhecido (forward-fill do estoque é correto; do fluxo, não) |
| Feriado local não catalogado | Detectar via resíduos grandes recorrentes e corrigir a tabela de calendário com registro da correção |

Princípio: **imputação serve para não quebrar o pipeline, não para fabricar alvo de avaliação.** Toda hora imputada carrega a máscara até a métrica final.

## 6. Auditoria de qualidade (checklist executável)

- [ ] Grade horária completa: nº de horas esperado vs. observado por mês; mapa de ausências por hora do dia.
- [ ] Duplicidades de `timestamp` e monotonicidade após conversão de fuso.
- [ ] % de horas mascaradas por motivo (falha, travado, desligamento, interpolado) e por mês.
- [ ] Perfil médio por hora em dias úteis vs. fim de semana vs. feriado, por ano — a curva do pato deve aprofundar com a capacidade de GD; se não aprofunda, investigar perímetro/estoque.
- [ ] Relação carga líquida × temperatura por faixa horária (forma em V/U esperada) e × irradiação nas horas solares (relação negativa crescente com a GD).
- [ ] Distribuição da carga líquida por hora: mínimo próximo/abaixo de zero ao meio-dia sinaliza penetração solar alta e proíbe MAPE.
- [ ] Estabilidade do estoque de GD: saltos implausíveis indicam erro de perímetro ou de unidade (kW vs. MW é o erro clássico — conferir ordem de grandeza contra o pico de carga).
- [ ] Consistência de unidades em todas as fontes (MW vs. kW, média horária vs. energia da hora) registrada no dicionário.
- [ ] Reprodutibilidade: calendário versionado, semente fixa, script regenera tabelas/figuras em `saidas/` a partir da base congelada.

## 7. Governança

Dados de carga em grão fino podem ser operacionalmente sensíveis; trabalhar com o nível de agregação autorizado e reportar apenas agregados e métricas. Previsões e intervalos devem carregar carimbo de emissão e versão do modelo, para que qualquer número possa ser rastreado à informação que o gerou.
