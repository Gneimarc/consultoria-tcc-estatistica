# P02 — Tempo de espera e gargalos em triagem hospitalar

## 1. Identificação do projeto

| Item | Definição |
|---|---|
| Código | P02 |
| Área temática | Gestão hospitalar / fluxo de urgência e emergência |
| Problema estatístico central | Distribuição fortemente assimétrica do tempo de espera, dinâmica de filas e efeitos concentrados na cauda (quantis altos) |
| Desenho recomendado | Estudo observacional de episódios consecutivos com análise por quantis e por estratos de prioridade |
| Unidade primária | Episódio de atendimento (chegada à triagem) |
| Unidade de agrupamento | Dia-turno (episódios do mesmo turno compartilham escala, ocupação e demanda) |

## 2. Dor real do TCC

A pergunta típica — "qual é o tempo médio de espera e o que o influencia?" — conduz quase sempre a três erros que uma banca de gestão/estatística identifica de imediato:

1. **A média não descreve a experiência de ninguém.** Tempos de espera têm distribuição assimétrica à direita: a maioria é atendida em dezenas de minutos, mas uma minoria espera muitas horas. A média é arrastada pela cauda, o desvio-padrão pode superar a própria média e um teste baseado em normalidade sobre o tempo bruto responde à pergunta errada. Quem gerencia o serviço precisa saber o tempo típico (mediana), o tempo dos casos mal atendidos (percentis 90/95) e a fração que estoura a meta por nível de prioridade.
2. **Prioridade inverte a leitura ingênua.** Pacientes mais graves esperam **menos** por desenho do sistema. Uma regressão que ignore o nível de triagem pode concluir que "pacientes graves são atendidos rápido, logo não há gargalo", ou atribuir à gravidade um efeito que é da regra de priorização. Qualquer comparação sem estratificar/ajustar por prioridade é inválida, e o gargalo relevante costuma estar nos níveis intermediários e baixos, onde a espera explode nos picos de demanda.
3. **Espera é fenômeno de fila, não soma de características individuais.** O tempo de um paciente depende de quantos chegaram antes, de quantos profissionais estão escalados, de leitos ocupados por pacientes aguardando internação (*boarding*) e da hora do dia. Tratar episódios como independentes e regredir espera apenas em idade/sexo/queixa ignora o mecanismo gerador, subestima a incerteza e produz recomendações inúteis ("atender mais rápido") em vez de identificar onde a fila se forma: chegada, classificação, primeira avaliação médica, exames ou saída para leito.

A dor, portanto, é transformar carimbos de tempo operacionais — ruidosos, com registros faltantes e desistências — em evidência sobre **onde** está o gargalo, **quando** ele aparece, **quem** é atingido pela cauda longa e **quanta capacidade** seria necessária para trazer o percentil 90 para dentro da meta.

## 3. Perguntas que o projeto deve responder

- Qual é a distribuição do tempo entre chegada, classificação de risco e primeiro atendimento médico, por nível de prioridade — mediana, percentis 75/90/95 e proporção acima da meta institucional?
- Em que horas, dias da semana e condições de ocupação a cauda longa (percentil 90) se degrada, ainda que a mediana permaneça aceitável?
- Qual etapa do fluxo concentra a espera: chegada→triagem, triagem→médico ou médico→destino (alta, observação, internação)?
- Qual é a relação entre demanda (chegadas por hora), capacidade (profissionais por turno, leitos disponíveis) e espera, e o sistema opera perto da saturação nos picos?
- Que fração dos pacientes desiste antes do atendimento, após quanto tempo de espera, e como isso distorce as estatísticas de quem ficou?

## 4. Variável resposta (Y)

Definições primárias, sempre por etapa do fluxo e por nível de prioridade:

| Componente | Definição operacional |
|---|---|
| `espera_triagem_min` | Minutos entre registro de chegada e conclusão da classificação de risco |
| `espera_medico_min` | Minutos entre conclusão da classificação e primeiro atendimento médico — **Y principal** |
| `espera_total_min` | Minutos entre chegada e primeiro atendimento médico (soma das etapas anteriores, quando ambas existem) |
| `acima_da_meta` | Indicador de `espera_medico_min` maior que a meta do nível de prioridade correspondente |
| `desistencia` | Saída antes do primeiro atendimento médico, com tempo de espera até a desistência registrado quando disponível |

Pontos de atenção:

- **Metas dependem da prioridade.** Não existe um único "tempo ideal"; cada nível tem meta própria. Comparar tempos brutos entre prioridades sem referência à meta é erro de interpretação.
- **Desistência é censura informativa.** Quem desiste após três horas não é um atendimento de três horas nem um dado faltante neutro: é o pior desfecho da fila. Excluir desistências das estatísticas embeleza artificialmente a cauda. O mínimo é reportar taxa e tempo até desistência ao lado dos tempos de atendidos; o ideal é tratá-la como evento concorrente.
- **Carimbos de tempo têm erro de registro.** Horários digitados retroativamente, relógios dessincronizados e registros em lote geram tempos negativos, zeros em massa e picos artificiais em minutos redondos. Isso é problema de medição a auditar, não "outlier para deletar".
- **Cauda longa não é erro.** Esperas de muitas horas em níveis baixos de prioridade durante picos são o fenômeno de interesse. Remover valores extremos por regra estatística genérica apaga exatamente o gargalo que o TCC deveria revelar.

## 5. Covariáveis (X) candidatas

Organizadas pelo mecanismo que representam. A regra de ouro: só entram como explicação variáveis conhecidas **no momento da chegada/triagem** ou condições do sistema naquele momento — nunca informações geradas durante a espera ou depois do atendimento.

| Bloco | Exemplos | Momento de disponibilidade |
|---|---|---|
| Prioridade e clínica inicial | Nível de classificação de risco, grupo de queixa principal, faixa etária, modo de chegada (ambulância, demanda espontânea, encaminhamento) | Triagem |
| Demanda | Chegadas na hora anterior, chegadas acumuladas no turno até o momento, fila de espera no momento da chegada | Chegada |
| Capacidade | Profissionais médicos e de enfermagem escalados no turno, boxes/salas de atendimento abertos | Início do turno |
| Ocupação e saída | Taxa de ocupação de leitos de observação/internação, pacientes em *boarding* aguardando leito, altas previstas no turno | Chegada (foto do sistema) |
| Calendário | Hora de chegada (faixas), dia da semana, fim de semana/feriado, período do mês | Chegada |
| Contexto | Turno (manhã/tarde/noite), unidade/setor de destino provável quando definido na triagem | Triagem |

Proibidas como preditoras da espera: tempo total de permanência, exames realizados, diagnóstico final, destino após atendimento e qualquer variável registrada após o primeiro atendimento médico. Usá-las é vazamento: elas são consequência do fluxo, não causa da espera. Idade e queixa entram como ajuste de caso-mix, com leitura descritiva; o foco gerencial está nos blocos de demanda, capacidade e ocupação, que são os alavancáveis.

## 6. Unidade amostral e estrutura dos dados

- **População-alvo:** todos os episódios de chegada ao serviço de urgência/emergência em janela definida (por exemplo, 8 a 12 semanas consecutivas, cobrindo dias úteis, fins de semana e variação de demanda), sem amostragem por conveniência de dias "tranquilos".
- **Unidade amostral:** o episódio. O mesmo paciente pode gerar episódios distintos em dias diferentes; reapresentações em curto prazo são sinalizadas, não fundidas silenciosamente.
- **Dependência:** episódios do mesmo dia-turno compartilham escala, ocupação e surtos de demanda — são correlacionados. Há ainda autocorrelação temporal: uma hora congestionada contamina a seguinte. Erros-padrão que ignoram isso são otimistas.
- **Não estacionariedade:** a fila das 10h de segunda-feira não é a fila das 3h de domingo. Médias globais sem estratificação por hora/turno misturam regimes distintos e escondem o pico, que é onde o sistema falha.
- **Assimetria esperada:** mediana bem abaixo da média; percentil 95 podendo ser várias vezes a mediana nos níveis de menor prioridade. Qualquer resumo com média ± desvio-padrão como estatística principal está inadequado por construção.

## 7. Armadilhas metodológicas comuns

| Armadilha | Como aparece | Consequência | Antídoto neste projeto |
|---|---|---|---|
| Média como resumo | "Espera média de 87 ± 120 minutos" | Número sem interpretação; comparações dominadas por poucos casos extremos | Mediana, percentis 75/90/95 e proporção acima da meta, por prioridade |
| Normalidade presumida | Teste t / ANOVA sobre minutos brutos | *p*-valores inválidos; conclusões sobre médias que ninguém experimenta | Métodos por quantis, transformação logarítmica com leitura correta, reamostragem agrupada |
| Confundimento por prioridade | Comparar tempos entre grupos sem ajustar nível de triagem | Paradoxo: grupos mais graves "esperam menos"; efeito da regra lido como efeito clínico | Estratificação por prioridade em toda análise; meta específica por nível |
| Desistências excluídas | Estatísticas só de atendidos | Cauda subestimada; serviço parece melhor justamente quando falha | Taxa e tempo de desistência reportados; sensibilidade tratando desistência como acima da meta |
| Outliers deletados | Remover esperas > X por regra de caixa (*boxplot*) | Apaga o gargalo; percentil 90 artificialmente bom | Só remover erro de registro comprovado (tempo negativo, duplicidade), com log; cauda legítima permanece |
| Vazamento | Predizer espera com tempo total de permanência ou exames | Modelo "preciso" e inútil para gestão | Covariáveis restritas ao momento da chegada/triagem e ao estado do sistema |
| Independência presumida | Erros-padrão clássicos com milhares de episódios | Intervalos estreitos demais; tudo "significativo" | Reamostragem/erros agrupados por dia-turno; validação em blocos temporais |
| Agregação temporal | Um número para o mês inteiro | Pico de segunda de manhã diluído; gargalo invisível | Perfis por hora e dia da semana; análise do percentil 90 por faixa horária |
| Causalidade indevida | "Mais profissionais causam menos espera" a partir de correlação turno a turno | Escala maior justamente nos horários de maior demanda inverte o sinal | Ajuste por demanda simultânea; linguagem associativa; leitura via teoria de filas |
| Meta única | Um limiar para todas as prioridades | Níveis graves parecem ótimos e baixos parecem péssimos por construção | Excedência sempre contra a meta do próprio nível |

## 8. O que uma banca provavelmente vai perguntar

- Por que mediana e percentil 90, e não a média?
- Como foram tratados desistências, tempos negativos e registros faltantes?
- O gargalo está antes ou depois da triagem? Como o desenho separa as etapas?
- A espera longa é problema de demanda, de capacidade ou de saída (leitos)? Que evidência separa essas hipóteses?
- Os resultados se mantêm em semanas diferentes das usadas para ajustar o modelo?
- Que mudança operacional concreta os números sustentam, e com que incerteza?

O plano estatístico (`02_plano_estatistico.md`) pré-registra as respostas metodológicas a essas perguntas.
