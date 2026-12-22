# P02 — Entregável de consultoria: da análise aos capítulos do TCC

## 1. Sumário executivo

Este projeto entrega uma leitura de gargalo de triagem hospitalar baseada na distribuição completa do tempo de espera — mediana, percentis 90/95 e excedência da meta por nível de prioridade — e não em médias que a assimetria torna enganosas. O produto central são quatro respostas auditáveis: (i) em qual etapa do fluxo a espera se concentra; (ii) em quais horários e condições de demanda/ocupação a cauda longa se degrada; (iii) quanto da espera está associado a demanda, capacidade e bloqueio de saída (*boarding*), separadamente na mediana e no percentil 90; e (iv) qual a magnitude da desistência e como ela altera a leitura dos tempos de quem foi atendido.

Toda a cadeia — auditoria de carimbos de tempo, dicionário de variáveis, descrição por quantis, regressão quantílica com inferência agrupada por dia, validação temporal em blocos e exportação de tabelas/figuras — é reproduzível a partir de `04_roteiro_analise.py`. Números de dados simulados validam o pipeline; conclusões sobre um serviço real só são redigidas após a rodada com a base autorizada e auditada.

## 2. O que entra em cada capítulo

### 2.1 Metodologia

| Elemento | Conteúdo esperado |
|---|---|
| Desenho e janela | Episódios consecutivos, período coberto, critérios de inclusão/exclusão e tratamento da borda final da janela |
| Etapas e desfechos | Definição de cada carimbo de tempo, tempos por etapa, metas por prioridade e definição de desistência |
| Auditoria de medição | Regras para tempos negativos, zeros em massa, duplicidades e carimbos ausentes, com quantidades afetadas |
| Covariáveis | Blocos demanda/capacidade/ocupação/calendário/caso-mix, momento de medição e proibição de vazamento (nada posterior ao primeiro atendimento) |
| Análise descritiva | Quantis e excedência de meta por prioridade, etapa, hora e dia da semana; perfis temporais de demanda e espera |
| Modelo principal | Regressão quantílica do log da espera nos quantis 0,50/0,80/0,90/0,95 (escala multiplicativa, para não descalibrar os níveis urgentes), efeitos em percentual convertidos para minutos no perfil de referência, bootstrap agrupado por dia |
| Modelos de apoio | Log-linear/gama, logístico de excedência, contagem de chegadas e aproximação de fila com lei de Little — cada um com papel declarado |
| Validação | Partição temporal em blocos; perda pinball, cobertura de quantil e calibração por estrato |
| Sensibilidades | Lista pré-registrada (desistência como acima da meta, exclusão de carimbos suspeitos, dias úteis, percentil 95) |
| Ética e privacidade | Anonimização, escala como contagem, foco em processo e não em profissionais individuais |

### 2.2 Resultados

Ordem recomendada, do fluxo ao modelo:

1. **Volume e caso-mix:** episódios por dia/turno/prioridade, perfil horário e semanal da demanda.
2. **Distribuição da espera:** mediana, percentis 75/90/95 e excedência da meta por prioridade e por etapa — a tabela que substitui qualquer "tempo médio".
3. **Onde está o gargalo:** decomposição por etapa (chegada→triagem vs. triagem→médico) em mediana e percentil 90.
4. **Quando o sistema falha:** percentil 90 por hora de chegada e dia da semana; relação visual entre chegadas/hora, ocupação e cauda da espera.
5. **Desistência:** taxa e tempo até desistir por prioridade e faixa horária, ao lado dos tempos de atendidos.
6. **Modelo quantílico:** efeitos percentuais na mediana e no percentil 90, lado a lado, com intervalos e conversão para minutos no perfil de referência — destacando se o efeito da demanda/ocupação cresce na cauda.
7. **Validação temporal:** cobertura e perda pinball nas semanas de teste, por prioridade e pico/fora de pico.
8. **Cenários de capacidade:** utilização implícita nos picos e ordem de grandeza de servidores adicionais para trazer o percentil 90 à meta, com pressupostos e faixa de sensibilidade.
9. **Sensibilidades:** tabela-resumo do que muda sob definições alternativas.

### 2.3 Discussão

- **Interpretação gerencial:** se o gargalo é de entrada (demanda concentrada), de processo (etapa específica lenta mesmo fora do pico) ou de saída (*boarding* bloqueando boxes) — cada diagnóstico pede intervenção distinta, e o texto deve amarrar a recomendação à evidência que a sustenta.
- **Mediana vs. cauda:** um serviço pode cumprir a meta no paciente típico e falhar sistematicamente em 10% dos casos; discutir quem são esses 10% (prioridade, horário, modo de chegada) e o risco associado (desistência, deterioração, retorno).
- **Comparação com a literatura/metas:** sempre por nível de prioridade e por quantil comparável; médias de outros serviços não são comparáveis sem a distribuição.
- **Limitações declaradas** (seção 5) e próximos passos que as atacam: melhoria de registro de carimbos, coleta de motivo de desistência, avaliação prospectiva de uma mudança de escala com desenho antes/depois controlado.

## 3. Tabelas e figuras sugeridas

| # | Item | Origem no script |
|---|---|---|
| Tabela 1 | Episódios, desistências e caso-mix por prioridade | `saidas/tabela_fluxo_prioridade.csv` |
| Tabela 2 | Quantis da espera e excedência da meta por prioridade e etapa | `saidas/tabela_quantis_prioridade.csv` |
| Tabela 3 | Mediana e percentil 90 por faixa horária de chegada | `saidas/tabela_espera_hora.csv` |
| Tabela 4 | Regressão quantílica do log da espera: efeitos percentuais (mediana e percentil 90) com intervalos e conversão para minutos na referência | `saidas/tabela_regressao_quantilica.csv` |
| Tabela 5 | Validação temporal: cobertura e perda pinball por quantil | `saidas/tabela_validacao.csv` |
| Figura 1 | Distribuição da espera por prioridade (escala logarítmica ou quantis) | `saidas/fig_distribuicao_espera.png` |
| Figura 2 | Perfil horário: chegadas, mediana e percentil 90 da espera | `saidas/fig_perfil_horario.png` |

Regras de apresentação: tempos sempre em minutos com quantil identificado; metas por prioridade visíveis nas tabelas/figuras; nenhum gráfico de barras de médias com desvio-padrão como evidência principal; legendas autossuficientes com janela, denominadores e tratamento de desistências.

## 4. Frases-modelo neutras (adaptar aos números reais)

- "O tempo entre o fim da triagem e o primeiro atendimento médico apresentou distribuição fortemente assimétrica: mediana de [valor] minutos e percentil 90 de [valor] minutos no nível de prioridade [X], contra uma meta de [valor] minutos."
- "A etapa triagem→médico concentrou [valor]% da espera total no percentil 90, indicando que o gargalo principal se localiza após a classificação de risco, e não na recepção."
- "Nos horários de pico ([faixa]), o percentil 90 da espera atingiu [valor] minutos, enquanto a mediana permaneceu em [valor] minutos, padrão compatível com saturação temporária da capacidade e não com lentidão uniforme do processo."
- "Ajustando por prioridade, escala do turno e ocupação, um desvio-padrão a mais de chegadas na hora anterior esteve associado a [valor]% a mais de espera na mediana (IC95% [limites]) e a [valor]% no percentil 90 (IC95% [limites]), equivalente a [valor] minutos sobre o percentil 90 de referência, evidenciando efeito concentrado na cauda."
- "A ocupação de leitos no momento da chegada esteve associada à espera sobretudo nos níveis intermediários de prioridade, resultado compatível com bloqueio de saída por pacientes aguardando internação."
- "[Valor]% dos episódios resultaram em desistência antes do primeiro atendimento, após mediana de [valor] minutos de espera; excluí-los subestimaria o percentil 90 em aproximadamente [valor] minutos."
- "Nas semanas reservadas para validação, o percentil 90 previsto cobriu [valor]% dos episódios, próximo dos 90% nominais, com pior calibração em [estrato], o que delimita onde o modelo deve ser usado com cautela."
- "Os resultados descrevem associações em dados observacionais de fluxo e cenários de capacidade sob pressupostos declarados; não estimam o efeito causal isolado de mudanças de escala."

## 5. Limitações a declarar

1. **Qualidade dos carimbos de tempo:** registros retroativos ou em lote, especialmente nos picos, podem subestimar a espera justamente nos piores momentos; a auditoria quantifica, mas não elimina esse viés.
2. **Desistência parcialmente observada:** saídas sem registro de horário limitam a análise do tempo até desistir e podem subestimar a taxa real.
3. **Confundimento operacional:** escala maior nos horários de maior demanda esperada e adiantamentos informais dentro do mesmo nível de prioridade não são totalmente observáveis; associações de capacidade e de caso-mix devem ser lidas com esse cuidado.
4. **Janela e sazonalidade:** semanas estudadas podem não representar surtos sazonais, feriados prolongados ou mudanças de protocolo; a validação temporal mede estabilidade de curto prazo, não generalização anual.
5. **Pressupostos dos cenários de fila:** aproximações estacionárias por faixa horária e tempos de serviço médios geram ordens de grandeza para dimensionamento, não previsões pontuais de espera futura.
6. **Um serviço, um contexto:** metas, mix de prioridades e estrutura física são locais; comparações externas exigem harmonização de definições e quantis.

## 6. Critérios de aceite do entregável

- [ ] Nenhuma conclusão baseada em média de espera sem quantis e excedência de meta por prioridade.
- [ ] Auditoria de carimbos executada e quantificada antes da modelagem.
- [ ] Desistências reportadas ao lado dos tempos de atendidos, com sensibilidade correspondente.
- [ ] Nenhuma covariável posterior ao primeiro atendimento usada como preditora.
- [ ] Efeitos quantílicos em percentual e em minutos na referência, com intervalos agrupados por dia, na mediana e na cauda; cobertura por prioridade verificada.
- [ ] Validação temporal em blocos com cobertura de quantil por estrato.
- [ ] Cenários de capacidade com pressupostos e faixa de sensibilidade declarados.
- [ ] Script roda de ponta a ponta e regenera tabelas/figuras de `saidas/`.
