# P02 — Plano estatístico: tempo de espera e gargalos em triagem

## 1. Desenho

- **Tipo:** estudo observacional de fluxo, com episódios consecutivos de chegada ao serviço de urgência/emergência em janela pré-definida (recomendado: 8–12 semanas, sem seleção de dias).
- **Estrutura:** episódios aninhados em dia-turnos; carimbos de tempo por etapa (chegada, fim da triagem, primeiro atendimento médico, destino/desistência).
- **Estimandos principais:** (i) mediana e percentis 90/95 do tempo triagem→médico por nível de prioridade; (ii) proporção de episódios acima da meta do nível; (iii) associação ajustada de demanda, capacidade e ocupação com a mediana e com o percentil 90 da espera; (iv) taxa e tempo até desistência.
- **Estimando operacional derivado:** utilização implícita do sistema nos picos (relação entre taxa de chegadas, tempo de atendimento e servidores), para julgar se o serviço opera perto da saturação — região em que pequenos aumentos de demanda geram explosão não linear da espera.

Não há aleatorização de escala nem de demanda: leituras são associativas e mecanisticamente informadas pela teoria de filas, não efeitos causais estimados. Recomendações de capacidade são apresentadas como cenários ("se a demanda do pico fosse atendida com X servidores, o modelo de fila sugere…"), com pressupostos declarados.

## 2. Hipóteses pré-especificadas

| # | Hipótese | Direção esperada | Ajuste mínimo |
|---|---|---|---|
| H1 | O percentil 90 da espera triagem→médico degrada-se nos picos de chegada muito mais que a mediana | Efeito da demanda crescente no quantil | Prioridade, faixa horária |
| H2 | Maior ocupação de leitos / mais pacientes em *boarding* no momento da chegada estão associados a maior espera, sobretudo nos níveis intermediários de prioridade | Positiva | Demanda da hora, escala do turno |
| H3 | A etapa triagem→médico concentra a maior parcela da espera total e da sua variabilidade, não a etapa chegada→triagem | Descritiva, por decomposição | Por prioridade |
| H4 | A taxa de desistência cresce com o tempo de espera já decorrido e concentra-se nos níveis de menor prioridade em horários de pico | Positiva | Prioridade, faixa horária |
| H5 | A relação entre chegadas por hora e espera é não linear, com aceleração acima de um patamar de utilização | Convexa | Capacidade do turno |

Análises fora desta lista são rotuladas como exploratórias.

## 3. Modelos

### 3.1 Descrição distributiva (sempre primeiro)

- Quantis empíricos (10/25/50/75/90/95/99) e proporção acima da meta, por prioridade, etapa, faixa horária e dia da semana, com intervalos por reamostragem agrupada por dia.
- Perfis temporais: chegadas por hora, mediana e percentil 90 da espera por hora de chegada, ocupação por turno — a "assinatura" do gargalo.
- Decomposição da espera total por etapa, em mediana e em percentil 90.

### 3.2 Modelo principal — regressão quantílica

Para quantis τ ∈ {0,50; 0,80; 0,90; 0,95} do **log** do tempo triagem→médico:

```
Q_τ(log espera | X) = β_0(τ) + β_1(τ)·prioridade + β_2(τ)·demanda + β_3(τ)·capacidade
                    + β_4(τ)·ocupação + β_5(τ)·calendário + ajuste de caso-mix
```

- A escala log é deliberada: o mecanismo de fila é multiplicativo e as escalas dos níveis de prioridade diferem por ordens de grandeza (minutos nos urgentes, horas nos baixos). Regressão quantílica em minutos brutos é dominada pelos níveis de espera longa e descalibra justamente os níveis urgentes — a cobertura por estrato (seção 4) expõe esse problema.
- Coeficientes têm leitura **multiplicativa**: exp(β) é a razão entre quantis associada à covariável. Para comunicação, cada efeito é também convertido para minutos no perfil de referência (por exemplo, prioridade intermediária com covariáveis na média): "no percentil 90, um desvio-padrão a mais de chegadas na hora anterior está associado a +X% de espera, equivalente a +Y minutos sobre o percentil 90 de referência de Z minutos, ajustando por prioridade, escala e ocupação".
- Comparar β(τ) entre quantis é o teste substantivo de H1: se o efeito da demanda cresce com τ, o gargalo é fenômeno de cauda, e intervenções médias (por exemplo, acelerar o atendimento típico) não o resolvem.
- Inferência por reamostragem agrupada por dia (bootstrap de blocos), respeitando a correlação dentro do dia-turno e a autocorrelação de curto prazo.
- Sem pressuposto de normalidade nem de homocedasticidade; robusto à cauda legítima, sem deletar esperas longas.

### 3.3 Modelos de apoio

| Modelo | Papel | Observação |
|---|---|---|
| Regressão sobre log(espera) | Comparação e leitura multiplicativa (razões de medianas sob log-normalidade aproximada) | Requer checar resíduos no log; retransformação para minutos exige correção e é fonte clássica de erro — reportar como razão, não como diferença de médias |
| Modelo gama com ligação log (GLM) | Sensibilidade paramétrica para distribuição assimétrica positiva | Pressupõe forma da cauda; comparar ajuste nos quantis altos com os empíricos |
| Logístico para `acima_da_meta` | Comunicação gerencial: chance de estourar a meta do nível | Perde informação ao dicotomizar; nunca substitui a análise de quantis |
| Contagem de chegadas por hora (Poisson / binomial negativa) | Caracterizar demanda e sua sobredispersão por hora/dia | Alimenta o cálculo de utilização e cenários de capacidade |
| Aproximação de fila (taxa de chegada, tempo médio de serviço, nº de servidores; lei de Little: L = λ·W) | Tradução mecanística: utilização ρ = λ/(c·μ) nos picos; número médio em espera | Pressupostos fortes (estacionariedade local por faixa horária); usar como ordem de grandeza e cenário, não como verdade pontual |
| Tempo até desistência com evento concorrente (atendimento) | Quantificar H4 sem excluir quem saiu | Se só houver flag de desistência, reportar taxa por prioridade/faixa e tempo mediano até sair |

### 3.4 Não linearidade e interações

- Demanda e ocupação entram também em forma flexível (faixas pré-definidas ou termo quadrático) para testar H5; a forma é escolhida por desempenho fora da amostra temporal, não por significância isolada.
- Interação prioridade × demanda é pré-especificada: espera-se que a cauda dos níveis baixos/intermediários absorva o choque de demanda, enquanto níveis altos são protegidos pela regra de priorização — até o ponto em que a saturação quebra também essa proteção, achado gerencialmente crítico se presente.

## 4. Métricas de avaliação

| Dimensão | Métrica | Leitura |
|---|---|---|
| Acurácia quantílica | Perda pinball média no quantil τ, fora da amostra | Critério próprio da regressão quantílica; comparar modelos no mesmo τ |
| Cobertura | Proporção de observações abaixo do quantil previsto (alvo ≈ τ) | Percentil 90 previsto deve deixar ~90% dos episódios abaixo dele; desvio indica má calibração da cauda |
| Calibração por estrato | Cobertura por prioridade e faixa horária | Um modelo pode calibrar no geral e falhar justamente no pico ou num nível de prioridade |
| Excedência de meta | Proporção prevista vs. observada acima da meta, por nível | Liga o modelo ao indicador que a gestão acompanha |
| Estabilidade temporal | Métricas recalculadas nas últimas semanas (teste) vs. semanas de ajuste | Detecta mudança de regime (escala nova, surto sazonal, obra, mudança de protocolo) |
| Utilidade | Erro em minutos no percentil 90 por faixa horária de pico | É a grandeza que dimensiona capacidade; erro médio global esconde o pico |

Erro quadrático médio sobre minutos brutos e R² clássico não são critérios principais: ambos premiam ajustar a cauda extrema à custa do comportamento típico e do percentil-alvo.

## 5. Validação

- **Partição temporal em blocos:** ajuste nas primeiras semanas, teste nas últimas; nunca sortear episódios, porque episódios vizinhos no tempo compartilham fila, escala e surtos — partição aleatória vaza o regime e superestima desempenho.
- **Pré-processamento dentro do treino:** faixas, padronizações e qualquer imputação são estimadas no treino e aplicadas ao teste.
- **Incerteza:** bootstrap agrupado por dia para coeficientes quantílicos e para quantis descritivos; semente fixa registrada.
- **Cenários de capacidade** são validados por coerência interna (lei de Little com os números observados de fila e espera) e apresentados com faixa de sensibilidade aos pressupostos, não como previsão pontual.

## 6. Pressupostos e checagens

| Pressuposto | Checagem | Ação se violado |
|---|---|---|
| Carimbos de tempo medem o fluxo real | Auditoria de tempos negativos, zeros em massa, picos em minutos redondos, registros em lote | Regras de limpeza documentadas em `03_estrutura_dados.md`; sensibilidade excluindo registros suspeitos |
| Quantil condicional aproximadamente linear nos preditores | Comparação com formas flexíveis de demanda/ocupação; cobertura por estrato | Adotar faixas/termos não lineares parcimoniosos |
| Estabilidade do regime no período | Séries diárias de demanda, mediana e percentil 90; teste nas semanas finais | Estratificar por subperíodo e declarar mudança de regime em vez de forçar um modelo único |
| Desistência não distorce a cauda dos atendidos | Taxa de desistência por prioridade/faixa; sensibilidade contando desistência como acima da meta | Reportar as duas leituras; se a taxa for alta, modelo de evento concorrente vira principal para esse desfecho |
| Dependência apenas dentro do dia-turno | Autocorrelação dos resíduos agregados por hora/dia | Bootstrap por blocos de dias consecutivos |
| Caso-mix comparável entre turnos | Distribuição de prioridade/queixa/idade por turno | Ajuste de caso-mix mantido; diferenças grandes são achado descritivo, não ruído |

## 7. Incerteza, viés e sensibilidade

- Intervalos de 95% para todos os efeitos quantílicos reportados, em percentual e convertidos para minutos no perfil de referência; ênfase em magnitude operacional (minutos no percentil 90 do pico), não em *p*-valor.
- **Confundimento por escala:** turnos com mais profissionais são justamente os de maior demanda esperada; sem ajustar demanda simultânea, capacidade parece "causar" espera. O modelo principal sempre inclui demanda e capacidade juntas, e o texto explica o sinal esperado de cada uma.
- **Confundimento por gravidade:** dentro do mesmo nível de triagem, casos percebidos como mais urgentes podem ser adiantados informalmente; isso atenua associações e é declarado como limitação.
- **Viés de registro:** se o horário de "primeiro atendimento" for lançado com atraso sistemático nos picos, a espera do pico é subestimada justamente onde importa; a auditoria de carimbos delimita esse risco.
- **Sensibilidades pré-listadas:** (a) desistência como acima da meta; (b) exclusão de registros com carimbo suspeito; (c) janela restrita a dias úteis; (d) modelo log-linear e gama como comparação de forma; (e) percentil 95 no lugar do 90 como cauda-alvo.
- **Equidade:** tempos por faixa etária e modo de chegada são reportados descritivamente para verificar se a cauda longa se concentra em algum grupo, sem transformar características do paciente em "causa" gerencial da espera.

## 8. Reprodutibilidade

- Semente fixa, versões e janela de extração registradas no roteiro (`04_roteiro_analise.py`).
- Metas por prioridade são parâmetros explícitos no topo do script, não constantes escondidas no meio do código.
- Tabelas e figuras exportadas para `saidas/` pelo script; nenhum número do texto é copiado à mão.
- O pipeline roda com dados simulados de fila (chegadas por hora, prioridades, capacidade e ocupação) e aceita a base real trocando apenas o bloco de leitura/mapeamento.
