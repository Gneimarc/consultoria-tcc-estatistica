# P04 — Atrasos e sinistralidade em logística urbana / última milha
## 05 · Entregável de consultoria: tradução para o TCC

Regra geral: **todo número no texto nasce de tabela ou figura gerada por código** (`saidas/`), acompanhado da definição (janela, SLA, exposição) e do período sob os quais vale. Rankings de unidades sempre com ajuste de mix e incerteza — ou não entram.

---

## 1. Sumário executivo do entregável

- **Perguntas:** quanto do atraso é sistemático (rota, condutor, CD, calendário, clima) e quanto é ruído/cauda? Onde se concentra a sinistralidade por exposição, e com que severidade?
- **Método em uma frase:** modelo misto de atraso com sazonalidade e tratamento robusto de outliers, leitura da cauda por quantis/SLA, e modelo de frequência × severidade de sinistro com exposição — validados no tempo e por agrupamento.
- **Decisões que o trabalho sustenta:** largura de janela prometida por segmento, dimensionamento em pico/chuva, zonas/turnos prioritários para prevenção de sinistro e onde intervir (planejamento de rota vs. execução) conforme a decomposição de variância.

## 2. O que entra em cada capítulo

### Metodologia

1. Desenho: coorte de tentativas de entrega no período; unidade, tratamento de reentregas e de insucessos como desfecho concorrente.
2. Definições operacionais congeladas: atraso (com sinal/truncado), SLA e seu limiar, sinistro por tipo, exposição (entregas/km/valor); mudanças de processo no período com datas.
3. Estrutura de agrupamento (rota-dia, condutor, rota, CD, data) e sua consequência para erros-padrão e validação.
4. Instantâneo de predição (pré-saída vs. explicativo) e lista de X admissível em cada um; dicionário resumido em tabela.
5. Modelos: misto de atraso (efeitos aleatórios cruzados), quantílica da cauda, logístico de SLA, frequência de sinistro com offset de exposição e severidade gama/lognormal; ML apenas como referência comparável nas mesmas divisões.
6. Sazonalidade (dia da semana, feriado, harmônicos anuais, pico) e outliers (classificação erro × evento, estimação robusta, sensibilidade).
7. Validação temporal e agrupada; métricas por desfecho (MAE/RMSE/quantis, Brier/calibração, observado/esperado); IC agrupados por rota-dia.
8. Reprodutibilidade e privacidade: script único, semente, pseudonimização de condutor e endereço.

### Resultados

1. Caracterização: volume, quantis de atraso, % no prazo, taxa de insucesso e taxa de sinistro por mil entregas — no total e por CD/turno/zona, sempre com exposição.
2. Séries diárias: atraso mediano/p90 e sinistros ao longo do tempo com calendário e chuva (figura), leitura de sazonalidade e quebras.
3. Decomposição de variância: componentes e ICC de rota-dia, condutor, rota e resíduo — a tabela que orienta onde intervir.
4. Efeitos fixos ajustados do atraso (janela, paradas/km, zona, turno, chuva, pico) com IC, na escala de minutos (efeito marginal), e contraste média × p90.
5. Desempenho preditivo fora do tempo e agrupado: tabela de métricas e calibração do SLA por segmento.
6. Sinistralidade: taxas ajustadas por zona/turno/valor com IC e encolhimento, severidade por tipo de ocorrência, custo esperado por mil entregas.
7. Sensibilidades: com/sem outliers classificados como erro, definições alternativas de SLA, deixar-um-CD-de-fora.

### Discussão

1. Leitura operacional da decomposição de variância: planejamento vs. execução vs. contexto (clima/calendário).
2. Promessa de janela: trade-off entre janela estreita, % fora do SLA e custo de reentrega/multa, por segmento.
3. Prevenção de sinistro: segmentos prioritários por frequência × severidade, distinguindo avaria (manuseio/embalagem) de roubo (rota/horário/valor).
4. Comparação com literatura/referências setoriais respeitando definições e exposição.
5. Limitações (seção própria) e trabalhos futuros: roteirização dinâmica, previsão intra-rota, experimento de janela por zona, integração com seguro/precificação por risco.

## 3. Tabelas e figuras sugeridas

| # | Elemento | Conteúdo | Fonte no roteiro |
|---|---|---|---|
| T1 | Fluxo e qualidade | Tentativas, ligação planejado×realizado, flags de timestamp/outlier | Contagens do script |
| T2 | Dicionário resumido | Variável, tipo, papel | `03_estrutura_dados.md` |
| T3 | Atraso por segmento | n, mediana, p80/p90/p95, % no prazo, % insucesso | `saidas/eda_atraso_por_segmento.csv` |
| T4 | Componentes de variância | Variância e ICC: condutor, rota, resíduo | `saidas/componentes_variancia.csv` |
| T5 | Efeitos ajustados do atraso | Coeficiente em minutos, IC 95% | `saidas/coeficientes_atraso.csv` |
| T6 | Desempenho no teste temporal | MAE, RMSE, erro mediano, Brier/AUC do SLA | `saidas/metricas_teste.csv` |
| T7 | Sinistralidade por segmento | Taxa/mil entregas, IC, severidade mediana/p90 | `saidas/sinistro_por_segmento.csv` |
| T8 | Coeficientes de sinistro | Razões de chances/taxas com IC | `saidas/coeficientes_sinistro.csv` |
| F1 | Distribuição do atraso | Histograma com quantis e limiar de SLA | `saidas/fig_distribuicao_atraso.png` |
| F2 | Série diária de atraso | Mediana e p90 por dia, com pico/feriado marcados | `saidas/fig_serie_diaria_atraso.png` |
| F3 | Sazonalidade semanal | Mediana/p90 por dia da semana | `saidas/fig_sazonalidade_semanal.png` |
| F4 | Calibração do SLA | Previsto vs. observado por faixa | `saidas/fig_calibracao_sla.png` |

## 4. Limitações a declarar (não omitir)

- Desenho observacional: coeficientes são associações ajustadas; efeito de intervenções (nova janela, novo veículo, redistribuição de rotas) não é garantido sem experimento ou desenho quase-experimental.
- Efeito de condutor/rota mede desempenho na carteira alocada, com confundimento de alocação; rankings sem IC e sem ajuste de mix não devem orientar sanção ou prêmio.
- Sinistro e insucesso dependem de registro; diferenças entre CDs podem refletir processo de notificação/indenização.
- Timestamps e clima por zona têm erro de medição; baixas em lote limitam a precisão do atraso individual.
- Validade restrita à malha, mix de carga e política de janela do período; nova cidade/CD exige validação própria.
- Dados simulados, se usados em qualquer etapa, validam o método e não descrevem operação real.

## 5. Frases-modelo neutras (adaptar números, manter as condições)

- "Definiu-se atraso como os minutos decorridos após o fim da janela prometida, admitindo valores negativos para entregas antecipadas; considerou-se fora do SLA o atraso superior a … minutos. Tentativas sem entrega foram mantidas como desfecho concorrente (…% das tentativas) e não receberam valor de atraso."
- "A mediana do atraso foi de … minutos, com percentis 80, 90 e 95 de …, … e … minutos, respectivamente, indicando distribuição assimétrica cuja cauda concentra o descumprimento da promessa de entrega."
- "Na decomposição de variância do atraso ajustado, …% da variância situou-se entre condutores, …% entre rotas e …% no resíduo dentro da rota, sugerindo que [o planejamento/alocação/a execução por parada] é a alavanca prioritária, sob as condições observadas."
- "Ajustando por mix de rota, janela e calendário, dias com chuva acima de … mm associaram-se a acréscimo mediano de … minutos (IC 95%: …) e de … minutos no percentil 90, evidenciando efeito concentrado na cauda."
- "A validação foi temporal, com estimação em [período] e avaliação sem reajuste em [período]; nesse horizonte, o erro absoluto mediano foi de … minutos e a calibração do modelo de SLA apresentou probabilidade média prevista de … frente a frequência observada de …."
- "A taxa de sinistro foi de … por mil entregas (IC 95%: …), com severidade mediana de R$ … e percentil 90 de R$ … entre os sinistros registrados; as maiores taxas ajustadas concentraram-se em [segmento], após ajuste por exposição e mix."
- "Valores extremos de atraso foram classificados entre erro provável de registro (n = …, excluídos com registro) e evento operacional real (n = …, mantidos); as conclusões foram semelhantes na análise de sensibilidade."
- "Os efeitos estimados descrevem associações sob a alocação vigente de rotas e condutores e não devem ser interpretados como efeito garantido de realocações ou de mudanças de janela sem avaliação prospectiva."

## 6. Checklist de qualidade antes da entrega

- [ ] Definições de atraso/SLA/insucesso/sinistro idênticas em texto e código, com exposição explícita.
- [ ] Insucessos contados e analisados, não apagados.
- [ ] Agrupamento rota-dia/condutor/rota refletido em modelo, IC e validação.
- [ ] Sazonalidade modelada; pico de fim de ano não confundido com intervenção.
- [ ] Outliers classificados (erro × evento) com sensibilidade reportada.
- [ ] Cauda avaliada (quantis/SLA), não só erro médio.
- [ ] Sinistro em frequência × severidade, por exposição, com calibração.
- [ ] Rankings apenas ajustados, com IC e aviso de alocação.
- [ ] Todas as tabelas/figuras regeneráveis pelo script, sem número editado à mão.
