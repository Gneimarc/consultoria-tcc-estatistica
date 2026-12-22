# P09 — Plano estatístico: qualidade e conformidade de processos industriais

## 1. Desenho do estudo

O plano combina três desenhos com finalidades distintas. Misturá-los é a principal fonte de conclusão inválida neste tema.

### 1.1 Monitoramento de processo (observacional longitudinal)

- **Fase I (referência):** janela histórica ou inicial sob condições documentadas, usada para estimar centro e variação e estabelecer limites de controle tentativos. Causas especiais identificadas e documentadas podem ser excluídas da estimativa, com registro ponto a ponto; exclusão sem causa registrada é proibida.
- **Fase II (monitoramento):** limites da Fase I congelados; novos subgrupos são avaliados contra eles. Recalcular limites a cada novo ponto destrói a capacidade de detectar mudança.
- **Subgrupo racional:** itens consecutivos sob mesma máquina/cavidade/turno/lote sempre que possível. Tamanho típico de 4–5 para carta de médias e amplitude; itens individuais (carta de individuais e amplitude móvel) quando a medição é destrutiva, lenta ou o processo é homogêneo entre itens vizinhos.
- **Frequência:** definida pelo risco e pela velocidade esperada de deriva (desgaste, aquecimento), não por conveniência de coleta. Registrar intervenções (setup, troca de ferramenta, mudança de lote) como marcos na série.

### 1.2 Estudo do sistema de medição (experimental cruzado)

- Desenho cruzado balanceado: **p peças × o condições de medição (operadores/estações codificados) × r réplicas**. Faixa de referência: 10 peças × 3 condições × 3 réplicas = 90 medições, ajustável por precisão desejada dos componentes.
- Peças selecionadas para cobrir a faixa real do processo (incluindo proximidade dos limites de especificação, quando seguro), codificadas e apresentadas em **ordem aleatória**, sem acesso à leitura anterior (cegamento).
- Mesma peça, mesmo instrumento e procedimento do uso rotineiro; estudo em condição idealizada subestima o erro de campo.
- Se houver suspeita de efeito de faixa/fixação, estratificar peças por faixa de valor para examinar interação.

### 1.3 Experimento de confirmação (quando houver fator controlável)

- Se a análise observacional apontar fator operacional (temperatura, velocidade, parâmetro de receita), confirmar com experimento planejado: fatorial completo ou fracionado com aleatorização, replicação e blocos por turno/lote, resposta contínua e análise de resíduos.
- Sem aleatorização, efeito de fator confundido com tempo/lote não sustenta recomendação de ajuste. Nesse caso, o resultado é apresentado como associação e hipótese para confirmação.

## 2. Hipóteses e testes

| Pergunta | Hipótese nula operacional | Procedimento | Leitura correta |
|---|---|---|---|
| Mudança de nível entre fases | Média da Fase II = média da Fase I, dada a variação entre subgrupos | Carta de médias com limites da Fase I; teste de diferença de médias com erro-padrão que respeite agrupamento/autocorrelação; carta de soma acumulada ou de média móvel ponderada para deslocamentos pequenos persistentes | Sinal de carta é decisão sequencial com taxa de alarme falso; não é p-valor isolado por ponto |
| Mudança de dispersão | Variação dentro de subgrupo constante | Carta de amplitude/desvio; comparação de variâncias entre fases com método robusto a não normalidade (desvios absolutos) | Aumento de dispersão invalida limites e capacidade estimados antes |
| Sequências e tendências | Pontos independentes em torno do centro sob estabilidade | Regras de sequência/tendência/zona pré-declaradas, com custo de alarme falso reconhecido | Aplicar muitas regras sem declarar infla alarmes; conjunto de regras é fixado antes da Fase II |
| Normalidade aproximada | Distribuição compatível com modelo normal no estrato analisado | Gráfico quantil-quantil, assimetria/curtose e teste baseado nelas; avaliação por estrato, não só no agregado | O que importa é a cauda perto da especificação; teste global não absolve cauda mal ajustada |
| Homogeneidade entre estratos | Mesma média/dispersão entre máquinas, cavidades, turnos | Análise de variância com efeitos fixos/aleatórios conforme o caso; comparação de dispersões por desvios absolutos | Estrato com efeito relevante exige carta e capacidade separados |
| Componentes de medição | Variâncias de repetibilidade/reprodutibilidade/interação = 0 | Análise de variância de efeitos aleatórios cruzados; intervalos por reamostragem de peças | Componente estimado em zero por truncamento não prova ausência; reportar estimativa e incerteza |
| Capacidade mínima | Índice de capacidade ≤ limiar contratual/operacional (ex.: 1,33) | Estimativa com intervalo de confiança (aproximação analítica ou bootstrap por subgrupo/lote) | Decisão pelo limite inferior do intervalo, não só pela estimativa pontual |

Nível de significância e regras de alarme são declarados antes da Fase II. Em monitoramento contínuo, reportar também o **comprimento médio de sequência até o alarme** sob estabilidade e sob deslocamentos de interesse, quando o desenho permitir, em vez de apenas “significativo/não significativo”.

## 3. Modelos

### 3.1 Cartas de controle

| Situação | Carta | Estimador de variação | Observação |
|---|---|---|---|
| Subgrupos n = 2–9 | Médias e amplitude (X̄–R) | R̄/d₂ | Simples e auditável; sensível a não normalidade da amplitude em n pequeno |
| Subgrupos n ≥ 10 ou variação precisa | Médias e desvio-padrão (X̄–S) | S̄/c₄ | Preferível quando o desvio dentro é a quantidade de interesse |
| Itens individuais | Individuais e amplitude móvel (I–AM) | AM̄/d₂ | Exige checagem forte de autocorrelação e normalidade |
| Deslocamento pequeno e persistente | Soma acumulada (CUSUM) ou média móvel exponencialmente ponderada (EWMA) | Definido na Fase I | Parâmetros (k, h ou λ, L) declarados; não ajustar após ver o sinal |
| Proporção de não conformes | Carta p / np com limites por tamanho de amostra | Binomial sob independência | Só como complemento; perde informação frente à variável contínua e sofre com agrupamento |

Limites de controle de X̄: X̿ ± A₂R̄ (para n = 5, A₂ = 0,577; D₃ = 0; D₄ = 2,114; d₂ = 2,326). Constantes e tamanho de subgrupo são registrados junto à carta.

### 3.2 Componentes de variância e Gage R&R

Modelo cruzado de efeitos aleatórios para a medição *k* da peça *i* sob condição *j*:

`Y_ijk = μ + P_i + O_j + (PO)_ij + ε_ijk`, com variâncias σ²_P (peça), σ²_O (condição), σ²_PO (interação) e σ²_ε (repetibilidade).

- Estimação por método dos momentos a partir dos quadrados médios da análise de variância (transparente e reproduzível em planilha/código simples) ou por máxima verossimilhança restrita quando houver desbalanceamento; o método é declarado e os dois não são misturados na mesma tabela.
- **Repetibilidade:** σ_ε. **Reprodutibilidade:** combinação de σ_O e σ_PO, com a convenção declarada. **GRR:** raiz da soma das variâncias de repetibilidade e reprodutibilidade.
- Indicadores reportados em conjunto:
  - `%GRR (estudo) = 100 × σ_GRR / σ_total`, onde σ_total inclui variação entre peças;
  - `%tolerância = 100 × 6σ_GRR / (LSE − LIE)`, com a convenção 6σ declarada (não misturar com 5,15σ);
  - **número de categorias distintas** `ndc = trunc(1,41 × σ_P / σ_GRR)`;
  - viés e linearidade quando houver padrão de referência em várias faixas; estabilidade do sistema de medição ao longo do tempo quando houver medições repetidas de padrão.
- Faixas de interpretação usuais (%GRR abaixo de 10% confortável; 10–30% condicional ao risco/custo; acima de 30% inadequado para a decisão pretendida) são tratadas como referência operacional, não como lei: a decisão final considera risco de classificação errada perto dos limites e custo de melhorar medição versus processo.

### 3.3 Capacidade e desempenho

- **Cp = (LSE − LIE) / 6σ_dentro**; **Cpk = min[(LSE − μ)/3σ_dentro, (μ − LIE)/3σ_dentro]** — curto prazo, σ dentro de subgrupo, processo estável.
- **Pp/Ppk:** mesma forma com σ_total da janela — desempenho de longo prazo, descritivo mesmo sob instabilidade, sempre rotulado como tal.
- **Cpm** quando o alvo nominal importa e desvio do alvo é perda, não só sair da tolerância.
- Intervalo de confiança para Cpk e tradução para proporção fora da especificação **somente sob modelo distributivo validado**; com mistura de estratos ou cauda pesada, usar quantis empíricos/modelo não normal ajustado e declarar a dependência de modelo.
- Se o sistema de medição contribui parcela relevante da variância observada, apresentar também capacidade **corrigida** para variação do processo (σ²_processo ≈ σ²_observada − σ²_GRR, quando a decomposição for defensável), deixando claro que a conformidade do item continua decidida com a medição real e sua incerteza.

### 3.4 Modelo explicativo/preditivo complementar

- Regressão linear/mista da característica sobre fatores operacionais, com efeitos aleatórios de lote/turno/máquina e estrutura de correlação temporal quando necessária; resíduos diagnosticados.
- Classificação de risco de não conformidade apenas como apoio à inspeção/ajuste, nunca como substituto da regra de conformidade: modelo simples e calibrado (regressão logística) antes de qualquer método de caixa-preta; desempenho reportado por calibração e por custo de erro, não só por acurácia.
- **Validação cruzada adequada à estrutura:** blocos temporais (treino no passado, teste no futuro) e agrupamento por lote/máquina/turno — itens do mesmo lote ou subgrupos vizinhos não ficam em lados opostos. Validação aleatória por item é inválida neste desenho e, se apresentada por terceiros, é sinalizada como otimista.

## 4. Métricas de avaliação

| Objeto | Métricas | Critério de leitura |
|---|---|---|
| Estabilidade | Nº e tipo de sinais por regra, posição temporal dos sinais, comprimento de sequência até sinal | Sinal concentrado após marco conhecido (setup/lote) tem leitura diferente de sinal disperso |
| Medição | σ por componente, %GRR estudo, %tolerância, ndc, viés/linearidade | Decisão conjunta; %tolerância governa aceitação, %estudo governa discriminação do processo |
| Capacidade | Cp, Cpk, Pp, Ppk, Cpm quando aplicável, intervalos, proporção estimada fora da especificação | Limite inferior do intervalo e estabilidade prévia governam a conclusão |
| Conformidade | Taxa de não conformes com intervalo, risco de aceitação indevida perto dos limites, largura da banda de guarda | Regra de decisão declarada; itens na banda de guarda têm destino definido |
| Modelo preditivo | Erro médio absoluto/raiz do erro quadrático médio (contínuo); calibração, sensibilidade/especificidade no limiar operacional e custo esperado (binário) | Comparado a linha de base simples (média histórica / regra atual) em validação por blocos |

## 5. Pressupostos e checagem

1. **Subgrupo racional e homogeneidade interna** — checada por estratificação e pela comparação entre variação dentro e entre subgrupos.
2. **Independência aproximada entre subgrupos** — autocorrelação dos itens e das médias; se presente, espaçar amostragem, agregar em janela maior ou modelar a série e usar carta de resíduos.
3. **Distribuição** — gráfico quantil-quantil e assimetria/curtose por estrato; mistura de máquinas/cavidades é investigada antes de qualquer transformação. Transformação (ex.: logarítmica para grandeza positiva assimétrica) exige reexpressar limites e capacidade na escala transformada com interpretação declarada.
4. **Homogeneidade de variância entre estratos/fases** — desvios absolutos e cartas de dispersão por estrato.
5. **Balanceamento e aleatorização do estudo de medição** — conferência do plano executado contra o planejado; medições faltantes e peças danificadas registradas.
6. **Estabilidade do instrumento durante o estudo** — padrão de checagem antes/depois quando aplicável; deriva do instrumento confunde reprodutibilidade.

## 6. Incerteza, viés e regra de decisão

### 6.1 Orçamento de incerteza (propagação)

Modelo de medição explícito: `Y = f(X₁, …, X_m)` (por exemplo, leitura corrigida por calibração, temperatura e resolução). Incerteza combinada pela lei de propagação:

`u²_c(Y) = Σ (∂f/∂X_i)² u²(X_i) + 2 Σ_{i<j} (∂f/∂X_i)(∂f/∂X_j) u(X_i, X_j)`

- Fontes típicas: repetibilidade (tipo A), certificado de calibração, resolução, deriva entre calibrações, efeito de temperatura/ambiente, fixação/posicionamento e modelo de correção (tipo B, com distribuição e divisor declarados: retangular ÷√3, triangular ÷√6, normal conforme certificado).
- Incerteza expandida `U = k·u_c`, com k e nível de abrangência aproximado declarados (k = 2 ≈ 95% sob normalidade aproximada).
- **Conferência por Monte Carlo:** propagar distribuições das entradas pelo modelo de medição com semente fixa e comparar desvio-padrão e intervalo com o cálculo analítico; divergência relevante indica não linearidade ou assimetria a reportar.
- Covariância não é ignorada quando fontes são compartilhadas (mesmo padrão, mesma correção): ou entra o termo, ou a independência é justificada.

### 6.2 Regra de decisão de conformidade

- Declarar antes da inspeção: aceitação simples (valor medido dentro da tolerância, risco compartilhado) ou **banda de guarda** (aceitar apenas se o valor medido estiver dentro da tolerância reduzida por fração de U), com destino definido para itens na zona de guarda (remedir com método de menor incerteza, inspeção reforçada, disposição documentada).
- Reportar risco específico: para valor medido próximo ao limite, probabilidade de o valor verdadeiro estar fora da especificação dado U e modelo adotado.
- Viés de medição conhecido é corrigido no valor, não “absorvido” na banda de guarda sem registro.

### 6.3 Vieses do estudo

- **Seleção de janela:** Fase I escolhida após ver os dados para “limpar” limites — mitigada por critério prévio e registro de exclusões.
- **Confusão tempo × lote/turno:** mudanças simultâneas impedem atribuição; desenho de coleta deve cruzar fatores quando a pergunta for causal.
- **Sobrevivência de itens:** itens retrabalhados/descartados fora da base subestimam não conformidade — fluxo de itens reconciliado (produzidos = aceitos + retrabalho + refugo + pendentes).
- **Arredondamento e truncamento de registro:** valores gravados com menos casas que a resolução do instrumento; auditoria de dígitos terminais e de valores repetidos.

## 7. Reprodutibilidade

- Semente fixa, versões de pacotes e parâmetros de carta/modelo registrados; dados brutos imutáveis, limpeza em código.
- Toda exclusão de ponto da Fase I e todo sinal da Fase II têm registro com motivo.
- Tabelas exportadas em formato tabular aberto e figuras com limites, fases e marcos de intervenção anotados.
- O roteiro `04_roteiro_analise.py` reproduz a cadeia completa em dados simulados com estrutura equivalente (subgrupos, estudo cruzado, orçamento de incerteza), servindo de referência auditável para a base real.
