# P02 — Estrutura de dados: tempo de espera em triagem hospitalar

## 1. Formatos de trabalho

O projeto usa duas tabelas ligadas por data-hora:

1. **`episodios`** — uma linha por chegada ao serviço: carimbos de tempo por etapa, prioridade, caso-mix inicial, condições do sistema no momento da chegada e desfecho da espera (atendido/desistiu).
2. **`sistema_hora`** — uma linha por hora (ou dia-turno): chegadas, profissionais escalados, ocupação de leitos, pacientes em *boarding* e fila média. É a tabela que permite separar demanda, capacidade e saída — sem ela, só resta regredir espera em características do paciente, que é a análise errada para gargalo.

Nenhum identificador direto de paciente entra nas tabelas de análise; episódios recebem código anonimizado e datas podem ser deslocadas de forma consistente se a instituição exigir, preservando dia da semana e hora.

## 2. Dicionário de variáveis sugerido

### 2.1 Tabela `episodios`

| Variável | Tipo | Descrição | Papel |
|---|---|---|---|
| `id_episodio` | texto (código) | Identificador anonimizado do episódio | Chave |
| `data_chegada` | data | Dia da chegada | Agrupamento / validação temporal |
| `hora_chegada` | inteiro (0–23) | Hora do registro de chegada | X (calendário) |
| `dia_semana` | categórica | Dia da semana da chegada | X (calendário) |
| `turno` | categórica | Manhã / tarde / noite, conforme escala local | X / estrato |
| `prioridade` | categórica ordenada | Nível de classificação de risco (do mais ao menos urgente) | X / estrato principal |
| `meta_min` | numérica (min) | Meta de espera triagem→médico do nível de prioridade | Referência do Y |
| `faixa_etaria` | categórica | Faixa etária na chegada | X (caso-mix) |
| `modo_chegada` | categórica | Demanda espontânea, ambulância, encaminhamento, outro | X (caso-mix) |
| `grupo_queixa` | categórica | Grupo amplo da queixa principal registrada na triagem | X (caso-mix) |
| `ts_chegada` | data-hora | Carimbo de registro de chegada | Origem dos tempos |
| `ts_fim_triagem` | data-hora | Carimbo de conclusão da classificação de risco | Etapa |
| `ts_primeiro_atendimento` | data-hora / ausente | Carimbo do primeiro atendimento médico; ausente se desistiu | Etapa / Y |
| `espera_triagem_min` | numérica (min) | `ts_fim_triagem − ts_chegada` | Y (etapa 1) |
| `espera_medico_min` | numérica (min) / ausente | `ts_primeiro_atendimento − ts_fim_triagem` | **Y principal** |
| `acima_da_meta` | binária / ausente | `espera_medico_min > meta_min` | Y secundária |
| `desistiu` | binária | Saída antes do primeiro atendimento médico | Y concorrente |
| `tempo_ate_desistencia_min` | numérica (min) / ausente | Espera decorrida até a desistência, quando registrada | Y concorrente |
| `chegadas_hora_anterior` | contagem | Chegadas registradas na hora anterior à chegada | X (demanda) |
| `fila_na_chegada` | contagem | Pacientes aguardando atendimento médico no momento da chegada | X (demanda/fila) |
| `profissionais_turno` | contagem | Médicos escalados para primeiro atendimento no turno | X (capacidade) |
| `ocupacao_leitos_pct` | numérica (%) | Ocupação de leitos de observação/internação na chegada | X (saída) |
| `boarding_n` | contagem | Pacientes aguardando leito de internação na chegada | X (saída) |

### 2.2 Tabela `sistema_hora`

| Variável | Tipo | Descrição | Papel |
|---|---|---|---|
| `data` / `hora` | data / inteiro | Janela horária | Chave temporal |
| `chegadas` | contagem | Chegadas na hora | Demanda |
| `atendimentos_iniciados` | contagem | Primeiros atendimentos iniciados na hora | Vazão |
| `desistencias` | contagem | Desistências registradas na hora | Desfecho do sistema |
| `profissionais` | contagem | Médicos em primeiro atendimento na hora/turno | Capacidade |
| `ocupacao_leitos_pct` | numérica (%) | Ocupação média na hora | Saída |
| `fila_media` | numérica | Número médio aguardando atendimento (lei de Little) | Estado da fila |

Regra estrutural: toda covariável de `episodios` é conhecida na chegada/triagem ou descreve o sistema naquele instante. Tempo total de permanência, exames, diagnóstico e destino são proibidos como preditores da espera.

## 3. Fontes públicas ou simuláveis

| Fonte | O que oferece | Limitação para este projeto |
|---|---|---|
| Sistema interno de gestão hospitalar / prontuário eletrônico, com autorização formal | Carimbos de tempo por etapa, prioridade, escala e ocupação — a única fonte que sustenta o desenho completo | Exige termo de uso, anonimização e aprovação ética quando aplicável; qualidade dos carimbos varia e precisa de auditoria |
| Cadastro nacional de estabelecimentos de saúde (base pública federal) | Capacidade instalada: leitos, profissionais, equipamentos por estabelecimento | Fotografia estrutural, sem fluxo nem tempos; serve para contextualizar capacidade, não para medir espera |
| Sistema de informações hospitalares do sistema público (base pública federal) | Internações, procedimentos, tempo de permanência de internados | Não registra triagem nem espera ambulatorial de urgência; inadequado como fonte do Y |
| Painéis públicos de indicadores hospitalares (quando existirem para a instituição) | Tempos médios agregados por período | Agregação esconde distribuição, prioridade e pico; útil só como conferência de ordem de grandeza |
| Simulação de fila calibrada (usada no roteiro `04_roteiro_analise.py`) | Chegadas com perfil horário/semanal, prioridades, capacidade por turno, ocupação e esperas assimétricas com cauda e desistências | Não sustenta conclusão sobre um serviço real; valida código, tabelas e figuras antes do acesso à base |

Estratégia recomendada: desenvolver o pipeline na simulação; com a base real, mapear colunas para este dicionário e auditar carimbos antes de qualquer modelo. Se só houver dados agregados públicos, o escopo deve ser rebaixado explicitamente para descrição de capacidade instalada — sem simular análise de espera que os dados não contêm.

## 4. Regras de limpeza

1. **Ordem temporal:** exigir `ts_chegada ≤ ts_fim_triagem ≤ ts_primeiro_atendimento`. Violações são quantificadas por tipo (negativo pequeno = provável erro de relógio/digitação; negativo grande = erro de vínculo) e tratadas por regra registrada, com log de quantos registros cada regra afetou.
2. **Zeros e minutos redondos:** massa de esperas exatamente zero ou concentrada em múltiplos de 15/30 minutos indica registro em lote ou arredondamento; reportar a proporção e rodar sensibilidade sem esses registros.
3. **Duplicidades:** mesmo código de episódio repetido, ou mesmo paciente com chegadas a poucos minutos de distância, são investigados como duplicidade de registro antes de virarem dois episódios.
4. **Esperas extremas:** valores muito altos (por exemplo, acima de 24 h para primeiro atendimento) são conferidos caso a caso como provável erro de data (virada de dia/mês); esperas altas porém plausíveis **permanecem** — são a cauda de interesse.
5. **Prioridade ausente:** episódio sem classificação de risco não entra na análise estratificada principal; sua proporção e perfil são reportados, pois ausência de triagem pode ser, ela mesma, sintoma de colapso do fluxo.
6. **Desistência sem horário:** conta para a taxa de desistência, mas não para o tempo até desistir; as duas estatísticas declaram denominadores distintos.
7. **Janela de análise:** episódios cuja espera atravessa o fim da janela de extração são sinalizados; incluí-los sem o desfecho completo subestima a cauda do último dia — regra: analisar chegadas até 24 h antes do fechamento, ou tratar como censurados declarados.
8. **Sem exclusão por conveniência:** fins de semana, feriados e dias de pico permanecem; qualquer recorte vira análise de sensibilidade rotulada.

## 5. Dados faltantes e imputação

- **Carimbo faltante não se imputa como se fosse medida.** Se `ts_primeiro_atendimento` falta sem registro de desistência, o episódio é classificado em categoria própria ("desfecho da espera desconhecido"), quantificado por turno/prioridade e excluído apenas das estatísticas que exigem o tempo — com sensibilidade contando esses casos como acima da meta.
- **Covariáveis do sistema** (ocupação, *boarding*, fila) com falhas pontuais de registro podem ser preenchidas pela última observação válida dentro de janela curta pré-definida (por exemplo, até 2 h), com flag de preenchimento; falhas longas viram ausência declarada.
- **Caso-mix** (grupo de queixa, modo de chegada) com ausência moderada pode receber categoria explícita "não registrado" quando a ausência for informativa do processo; imputação múltipla é alternativa se a ausência for plausivelmente ao acaso e a variável for central — o que, neste projeto, raramente é o caso, pois o foco está em demanda/capacidade/ocupação.
- **Proibido:** imputar o Y (tempo de espera) pela média/mediana e depois analisar quantis — isso destrói exatamente a distribuição que o projeto estuda.

## 6. Auditoria de qualidade

| Verificação | Critério de aceite |
|---|---|
| Episódios por dia vs. contagem oficial do serviço | Divergência explicada; dias com queda abrupta investigados (falha de sistema ≠ queda de demanda) |
| Proporção de carimbos inválidos/ausentes por etapa e turno | Reportada; se concentrada no pico, limitação declarada com sensibilidade |
| Distribuição dos minutos dos carimbos | Sem concentração anômala em minutos redondos, ou concentração quantificada |
| Mediana e percentil 90 por prioridade | Ordenação coerente com a regra de priorização (mais urgente espera menos); inversões investigadas |
| Coerência de Little: fila média ≈ chegadas/hora × espera média (em horas) | Ordens de grandeza compatíveis por faixa horária; divergência grande indica erro de medição em alguma das três grandezas |
| Taxa de desistência por prioridade e faixa | Reportada sempre ao lado dos tempos de atendidos |
| Reprodutibilidade | Script roda do zero e regenera tabelas/figuras de `saidas/` com a mesma semente |

## 7. Privacidade e uso responsável

- Análise com códigos anonimizados; nenhuma tabela identifica paciente, profissional ou turno de forma individualizável (escala entra como contagem, nunca como nome).
- Resultados são sobre processo e capacidade, não sobre desempenho individual de profissionais; o texto evita atribuir gargalo a pessoas quando a evidência é de sistema (demanda, escala, leitos).
- Recortes por características do paciente servem para verificar equidade da cauda, com células pequenas suprimidas.
