# P04 — Atrasos e sinistralidade em logística urbana / última milha
## 01 · Diagnóstico da dor

**Código:** P04  
**Área temática:** operações logísticas urbanas / entrega de última milha  
**Problema estatístico-operacional:** explicar e prever (i) atraso de entrega e (ii) ocorrência de sinistro (avaria, extravio, roubo, devolução por falha operacional) separando o que é efeito sistemático de rota, condutor, centro de distribuição (CD), calendário e clima do que é ruído e evento extremo — sem deixar que meia dúzia de entregas catastróficas distorça todas as conclusões.

---

## 1. A dor real

A última milha concentra a maior parcela do custo por entrega e quase toda a percepção do cliente final. A operação típica que motiva o TCC tem três sintomas simultâneos:

1. **Atraso crônico com cauda longa.** A mediana do atraso pode ser aceitável enquanto o percentil 95 destrói a promessa de janela de entrega. Média e desvio-padrão escondem exatamente a parte que gera reclamação, reentrega e multa contratual.
2. **Sinistralidade rara, cara e agrupada.** Avaria/extravio/roubo ocorrem em 0,5–3% das entregas, mas se concentram em rotas, horários, CDs e tipos de carga específicos. Taxa global de sinistro não orienta nenhuma ação; taxa por exposição (por mil entregas, por km, por valor transportado) segmentada, sim.
3. **Atribuição injusta de culpa.** Sem separar efeito de condutor, de rota, de CD, de dia da semana e de chuva, a gestão pune quem roda a rota difícil e premia quem roda a rota fácil. O problema estatístico central é **decomposição de variância sob agrupamento**, não regressão com dummies para tudo.

Somam-se sazonalidade forte (picos de varejo, feriados, período chuvoso), dependência entre entregas da mesma rota-dia (um congestionamento atrasa 30 entregas de uma vez) e outliers de naturezas distintas: erro de registro (entrega "em 3 dias"), evento operacional real (veículo quebrado) e evento extremo de segurança. Tratar os três da mesma forma — apagar tudo acima de 3 desvios — é apagar justamente o fenômeno estudado.

## 2. Variáveis resposta (Y)

Dois desfechos, modelados separadamente e depois lidos em conjunto:

### Y1 — Atraso de entrega (primário, contínuo com cauda)

> **Y1 = minutos entre o fim da janela prometida e a entrega efetiva**, podendo ser negativo (antecipação) ou, na versão truncada operacional, `max(0, atraso)`.

- Registrar também a versão binária **entrega no prazo (on-time)** e o **atraso > limiar contratual** (ex.: > 60 min além da janela), porque SLA é binário mesmo quando o fenômeno é contínuo.
- Entregas **não realizadas** (ausência do destinatário, endereço incorreto, recusa) não são "atraso infinito" nem devem ser apagadas: são desfecho concorrente, com taxa própria por rota/CD. Apagá-las infla o desempenho aparente das rotas difíceis.
- Reentregas: a unidade é a **tentativa** ou o **pedido**? Definir uma e declarar; misturar as duas contamina taxa de sucesso e atraso.

### Y2 — Sinistro (secundário, raro)

> **Y2 = 1** se a entrega gerou ocorrência de avaria, extravio, roubo/furto ou dano com custo registrado; **0** caso contrário. Severidade (custo do sinistro dado que ocorreu) é desfecho separado.

- Separar **frequência** (probabilidade/contagem por exposição) de **severidade** (custo | sinistro): os determinantes são diferentes — roubo depende de rota/horário/valor; avaria depende de embalagem/manuseio/tipo de carga.
- Subnotificação é a regra: sinistro só existe se registrado e indenizado. Taxa de sinistro mede operação **e** processo de registro; mudança de política de indenização cria quebra artificial na série.

## 3. Unidade amostral e estrutura de dependência

- **Unidade de análise:** tentativa de entrega (ou pedido entregue — declarar).
- **Agrupamentos cruzados e aninhados:** entregas dentro de **rota-dia** (mesmo veículo, mesma sequência — correlação fortíssima), condutor (repete em vários dias e rotas), rota fixa/zona (repete com condutores diferentes), CD de origem, cliente/embarcador, data (choque comum: chuva, greve, feriado, pico de demanda).
- **Consequência:** n = 50.000 entregas não são 50.000 observações independentes. O tamanho efetivo de amostra é muito menor; erros-padrão ingênuos declaram "significativo" qualquer efeito trivial, e validação aleatória vaza a rota-dia entre treino e teste.
- **Exposição:** rotas diferem em nº de paradas, km e valor transportado. Comparações de sinistralidade sem denominador de exposição são inválidas.

## 4. Covariáveis candidatas (X) — informação disponível antes/durante o planejamento

Regra: para **explicar** atraso, pode-se usar o realizado (chuva do dia); para **prever** antes da saída do veículo, só o conhecido no planejamento (previsão do tempo, não chuva realizada; trânsito previsto, não realizado). Declarar o instante de predição e não misturar os dois conjuntos.

| Bloco | Exemplos | Risco específico |
|---|---|---|
| Rota/geografia | distância CD–zona, km planejados, nº de paradas, densidade de paradas/km, tipo de zona (centro, periferia, condomínio, comércio) | Paradas e km são resultado do planejamento; coeficiente não é "efeito de adicionar uma parada" sem desenho apropriado |
| Janela e horário | largura da janela prometida, turno, horário de saída, posição da parada na sequência | Janela estreita "causa" atraso por construção; comparar CDs sem ajustar janela é injusto |
| Carga | peso, volume, fragilidade, valor declarado, tipo de mercadoria | Valor alto atrai roubo e também recebe escolta/seguro: confundimento por proteção |
| Calendário | dia da semana, feriado, semana do mês, mês, pico de varejo (ex.: grandes campanhas), dia de pagamento | Sazonalidade confundida com tendência de crescimento da operação |
| Clima/trânsito | chuva (mm) na zona-dia, temperatura extrema, índice de congestionamento | Medido na cidade, não na rota: erro de medição atenua coeficiente |
| Operação | CD, tipo de veículo, condutor (efeito aleatório), terceirizado vs. próprio, tempo de carregamento | Condutor não é variável fixa de 200 dummies; é efeito aleatório com encolhimento (*shrinkage*) |
| Histórico | taxa de insucesso prévia do endereço/zona, reentrega (2ª/3ª tentativa) | Histórico do endereço pode virar profecia autorrealizável se usado para depriorizar a entrega |

Variáveis **proibidas** como X por vazamento: horário real de chegada das paradas anteriores da mesma rota (se a predição é antes da saída), motivo de insucesso registrado após a tentativa, custo de sinistro (para prever sinistro), avaliação do cliente pós-entrega.

## 5. Armadilhas metodológicas comuns

1. **Média como resumo de atraso.** Distribuição assimétrica com cauda: reportar mediana, p80/p90/p95, % no prazo e % acima do limiar contratual. Modelo para a média pode melhorar enquanto a cauda piora.
2. **Apagar outliers por regra automática.** Primeiro classificar: erro de registro (corrigir/excluir com registro), evento operacional real (manter e modelar com robustez), evento extremo (manter; é o risco). Excluir a cauda e concluir que "a operação é estável" é circular.
3. **Ignorar o agrupamento rota-dia/condutor/CD.** Efeitos fixos para centenas de condutores sobreajustam e ranqueiam por ruído; o correto é efeito aleatório com encolhimento proporcional à exposição de cada condutor.
4. **Sazonalidade tratada como ruído ou como tendência.** Sem termos de calendário (dia da semana, feriado, harmônicos anuais), o efeito de qualquer intervenção implantada em novembro é confundido com o pico de fim de ano.
5. **Validação aleatória.** Entregas da mesma rota-dia em treino e teste vazam clima, trânsito e condutor. Validação principal: **temporal** (meses finais) e complementar **agrupada** (rotas/condutores não vistos), conforme a pergunta.
6. **Sinistro raro modelado como regressão comum** ou com acurácia como métrica: prever "nunca há sinistro" acerta 98%. Frequência exige modelo de contagem/binário com exposição (offset) e métricas de calibração; severidade exige distribuição de cauda (gama/lognormal), não normal.
7. **Zeros estruturais ignorados:** zonas/rotas sem sinistro por não transportarem carga de risco não são "rotas seguras" comparáveis; modelos hurdle/zero-inflado ou segmentação prévia podem ser necessários.
8. **Comparar CDs/condutores sem ajuste de mix** (janela, zona, carga, calendário): ranking bruto mede carteira de rotas, não desempenho. Ranking justo exige resíduo/efeito ajustado com incerteza — e mesmo assim, com cautela gerencial.
9. **Causalidade indevida:** chuva, pico de demanda e escolha de rota são observacionais; coeficientes sustentam associação ajustada e previsão, não o efeito garantido de uma intervenção (ex.: "trocar o veículo reduz atraso em X min").
10. **Definição móvel de "no prazo":** mudança de janela prometida ou de regra de baixa no aplicativo cria quebra na série que parece melhora operacional. Congelar definições e registrar mudanças de processo com datas.
11. **Timestamps não confiáveis:** baixa de entrega feita em lote no fim da rota, GPS sem sinal em subsolo/condomínio, fuso e relógio de aparelho. A qualidade do carimbo de tempo é parte do diagnóstico, não detalhe de TI.
12. **Sobrevivência seletiva da base:** só entregas concluídas exportadas do sistema; insucessos e cancelamentos fora da base enviesam todas as taxas para baixo.

## 6. Perguntas que o diagnóstico deve responder antes da modelagem

- Qual a distribuição completa do atraso (quantis) e da taxa de insucesso, por CD, turno e tipo de zona?
- Quanto da variância do atraso está entre rota-dias, entre condutores, entre rotas e dentro da rota? (ICC — define onde a intervenção pode atuar.)
- Há sazonalidade semanal/anual e efeito de feriado/chuva visíveis nas séries diárias agregadas?
- Qual a taxa de sinistro por mil entregas e por valor transportado, por tipo de ocorrência, e como evolui no tempo? Houve mudança de registro/indenização?
- Quais outliers são erro de registro e quais são evento real? Qual a regra auditável de classificação?
- O objetivo é explicar, prever antes da saída, dimensionar janela/promessa, ou ranquear unidades com justiça? Cada objetivo pede validação e métrica diferentes.

## 7. Critério de sucesso do projeto

Entregar: (i) definições congeladas de atraso, insucesso e sinistro com exposição explícita; (ii) decomposição de variância entre rota-dia, condutor, rota e resíduo; (iii) modelo de atraso com sazonalidade e tratamento robusto de outliers, validado no tempo e avaliado também na cauda (quantis/SLA), não só no erro médio; (iv) modelo de frequência de sinistro calibrado por exposição, com severidade separada; e (v) recomendações operacionais proporcionais à evidência observacional, com incerteza declarada. Um R² alto em validação aleatória, sem agrupamento nem sazonalidade, é resultado inválido para esta operação.
