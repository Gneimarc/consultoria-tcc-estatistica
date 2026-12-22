# P01 — Plano estatístico: evasão em cursos STEM

## 1. Desenho

- **Tipo:** coorte retrospectiva observacional, com seguimento discreto por semestre letivo.
- **Coortes:** ingressantes de cursos STEM em anos consecutivos definidos antes da extração; cada coorte contribui com os semestres efetivamente observáveis até o fechamento da base.
- **Seguimento:** do semestre de ingresso até o primeiro dos eventos: evasão (definição em `01_diagnostico_dor.md`), formatura, transferência formal documentada ou fim da janela de observação.
- **Estrutura analítica:** formato pessoa-período — uma linha por estudante-semestre em risco, com indicador de evento naquele semestre e covariáveis medidas antes dele.
- **Estimando principal:** risco condicional de evasão em cada semestre (hazard discreto) e probabilidade acumulada de evasão até os semestres 2, 4 e 6, ajustados por bloco de covariáveis pré-especificado.
- **Estimando secundário:** probabilidade de evasão até o 4º semestre nas coortes com seguimento completo, para comunicação e comparação com modelos de classificação.

Não há intervenção nem aleatorização: todas as leituras são de **associação ajustada**, não de efeito causal, salvo se um desenho adicional (por exemplo, comparação antes/depois de uma política de apoio com grupo de controle plausível) for explicitamente construído e defendido.

## 2. Hipóteses pré-especificadas

Hipóteses são registradas antes da modelagem, com direção esperada e bloco de ajuste, para evitar pesca de significância entre dezenas de variáveis:

| # | Hipótese | Direção esperada | Ajuste mínimo |
|---|---|---|---|
| H1 | Maior número de reprovações no 1º ano está associado a maior risco de evasão nos semestres seguintes | Positiva | Curso, coorte, turno |
| H2 | Maior carga de trabalho remunerado está associada a maior risco, com efeito mais forte no turno noturno | Positiva; interação trabalho × turno | Curso, coorte, desempenho inicial |
| H3 | Participação em apoio acadêmico (monitoria/tutoria) no semestre anterior está associada a menor risco no semestre seguinte | Negativa | Desempenho prévio (confundimento por indicação: quem procura apoio tende a estar em maior risco) |
| H4 | O hazard é maior nos semestres 2 a 4 do que nos semestres iniciais e finais | Forma não monotônica no tempo | — (componente temporal do modelo) |
| H5 | Distância residência–campus está associada a maior risco, de forma não linear (efeito concentrado acima de um patamar) | Positiva, saturante | Turno, trabalho |

Cada hipótese é testada no modelo principal; análises fora desta lista são rotuladas como exploratórias no texto final.

## 3. Modelos

### 3.1 Modelo principal — hazard discreto (logístico pessoa-período)

Para o estudante *i* em risco no semestre *t*:

```
logit P(evasão em t | em risco no início de t) = α_t + β·X_i + γ·Z_i,t-1
```

- `α_t`: interceptos por semestre (efeito do tempo flexível, sem impor forma paramétrica); é o que permite enxergar o pico de risco dos semestres 2–4.
- `X_i`: covariáveis fixas de ingresso e desempenho inicial.
- `Z_i,t-1`: covariáveis variáveis no tempo, sempre defasadas em um semestre (reprovações acumuladas até *t−1*, trabalho e apoio reportados no início de *t*).
- Estimação por máxima verossimilhança penalizada (penalidade quadrática tipo *ridge* com intensidade escolhida por validação temporal), o que estabiliza coeficientes sob multicolinearidade sem zerar variáveis de forma arbitrária.
- Erros-padrão robustos agrupados por estudante (e, em sensibilidade, por curso), porque linhas do mesmo estudante não são independentes.

Vantagens sobre alternativas: trata censura naturalmente, aceita covariáveis variáveis no tempo, produz probabilidades acumuladas por produto dos complementos dos hazards e é estimável com regressão logística comum — sem caixa-preta.

### 3.2 Modelos de apoio e comparação

| Modelo | Papel | Observação |
|---|---|---|
| Curva de sobrevivência produto-limite por curso/coorte | Descrição não paramétrica do risco acumulado | Sempre acompanhar de tabela de números em risco |
| Regressão de riscos proporcionais em tempo contínuo (se houver datas exatas) | Sensibilidade ao agrupamento semestral | Exige checar proporcionalidade dos riscos no tempo |
| Logístico binário até o 4º semestre (coortes completas) | Comunicação; ponte com literatura de classificação | Nunca misturar coortes sem seguimento completo |
| Árvores impulsionadas / floresta aleatória (se houver biblioteca disponível) | Teto preditivo e detecção de não linearidades/interações | Só entra no texto se superar o modelo principal em validação temporal **e** mantiver calibração aceitável; importância de variáveis não é interpretada como efeito |
| Modelo com índice composto de desempenho inicial | Sensibilidade à multicolinearidade | Índice definido conceitualmente (média padronizada de notas do ciclo básico), não por busca de melhor ajuste |

### 3.3 Multicolinearidade — protocolo

1. Matriz de correlações (linear e por postos) entre indicadores de desempenho antes de qualquer modelo.
2. Fator de inflação de variância (VIF) e número de condição da matriz de desenho padronizada. VIF acima de 5 dispara investigação; acima de 10, ação obrigatória (penalização mais forte, índice composto ou remoção conceitual justificada — nunca remoção silenciosa por *p*-valor).
3. Comparar coeficientes do bloco de desempenho entre: modelo só com reprovações, só com coeficiente, completo sem penalidade e completo penalizado. Instabilidade entre essas versões é resultado a reportar, não a esconder.
4. Interpretar o bloco de desempenho em conjunto (teste conjunto / variação de risco predito), e não coeficiente a coeficiente, quando os indicadores forem redundantes.

## 4. Métricas de avaliação

Acurácia é proibida como métrica principal (ver `01_diagnostico_dor.md`, seção 6). O conjunto mínimo:

| Dimensão | Métrica | Leitura |
|---|---|---|
| Discriminação | Área sob a curva ROC | Capacidade de ordenação; insuficiente sozinha com evento raro |
| Discriminação em evento raro | Área sob a curva precisão–revocação (precisão média) | Sensível à classe minoritária; comparar com a prevalência como linha de base |
| Calibração | Curva de calibração por decis de risco previsto; intercepto e inclinação de calibração | Probabilidade prevista ≈ frequência observada; essencial se o número vai orientar capacidade de atendimento |
| Erro probabilístico global | Escore de Brier e sua decomposição | Resume calibração + discriminação em um número comparável entre modelos |
| Utilidade operacional | Sensibilidade e precisão no limiar correspondente à capacidade real de acompanhamento (por exemplo, sinalizar os 15% de maior risco) | Traduz o modelo para a decisão: quantos futuros evadidos são alcançados e quantos sinalizados não evadiriam |
| Estabilidade temporal | Todas as métricas acima recalculadas na coorte de teste mais recente | Detecta degradação por mudança de grade, de perfil de ingresso ou de política |

Limiares não são escolhidos por maximização estatística abstrata (por exemplo, índice que iguala sensibilidade e especificidade) sem justificativa operacional: o limiar defensável é o que a instituição consegue atender.

## 5. Validação

- **Partição temporal por coorte:** treino nas coortes mais antigas, teste na(s) mais recente(s) com seguimento comparável. Partição aleatória de estudantes é apenas diagnóstico complementar, nunca a evidência principal, porque mistura contextos e superestima desempenho futuro.
- **Agrupamento respeitado:** nenhum estudante aparece em treino e teste; em validação cruzada, os folds são por coorte ou por curso, não por linha pessoa-período.
- **Pré-processamento dentro do treino:** padronização, imputação, seleção de variáveis e intensidade de penalidade são estimados só no treino e aplicados ao teste. Qualquer balanceamento de classes, se usado, ocorre só no treino — e a calibração final é sempre avaliada na prevalência real do teste.
- **Incerteza das métricas:** intervalos por reamostragem (bootstrap) agrupada por estudante, com semente fixa registrada.

## 6. Pressupostos e checagens

| Pressuposto | Checagem | Ação se violado |
|---|---|---|
| Censura não informativa condicional às covariáveis | Comparar perfil de censurados por fim de janela vs. demais; sensibilidade tratando trancamento prolongado como evento | Declarar como limitação; apresentar faixa de resultados entre definições |
| Forma funcional adequada (logit linear nas contínuas) | Resíduos parciais / comparação com termos quadráticos ou faixas categóricas pré-definidas para distância, idade e horas de trabalho | Adotar forma flexível parcimoniosa (por exemplo, spline com poucos nós ou patamares substantivos) |
| Efeito constante no tempo das covariáveis | Interações covariável × período (semestres 1–2, 3–4, 5+) testadas em bloco | Reportar efeitos por período quando a heterogeneidade for substantiva (esperado para desempenho inicial, cujo sinal enfraquece com o tempo) |
| Ausência de separação perfeita | Células vazias em cruzamentos curso × evento; coeficientes divergentes | Penalização; agrupar categorias raras com regra declarada |
| Independência condicional | Erros-padrão agrupados; comparação com modelo com intercepto aleatório por curso | Reportar a versão agrupada como principal |
| Dados faltantes ao acaso condicional ao observado | Comparar respondentes/não respondentes; padrão de ausência por coorte e curso | Imputação múltipla ou, no mínimo, análise completa + sensibilidade com indicador de ausência (ver `03_estrutura_dados.md`) |

## 7. Incerteza, viés e sensibilidade

- **Intervalos de confiança** de 95% para todos os efeitos reportados; *p*-valores nunca sozinhos e nunca como critério de inclusão de variável.
- **Tradução para escala substantiva:** além de razões de chances do hazard, apresentar diferença de probabilidade acumulada de evasão até o 4º semestre entre perfis concretos (por exemplo, com vs. sem reprovação no 1º ano, mantendo o restante na mediana), com intervalo.
- **Confundimento não medido:** motivação, saúde, renda detalhada e qualidade da experiência em sala não estão na base administrativa. O texto declara isso e evita verbos causais. Para H3 (apoio), o confundimento por indicação é discutido explicitamente: associação nula ou positiva não significa que apoio prejudique.
- **Viés de seleção na entrada:** só ingressantes são observados; nada se conclui sobre quem não ingressou.
- **Análises de sensibilidade pré-listadas:** (a) transferência como evento; (b) trancamento > 2 semestres como evento; (c) exclusão do primeiro semestre (evasão imediata pode ter mecanismo distinto); (d) índice composto de desempenho no lugar dos indicadores separados; (e) modelo sem covariáveis variáveis no tempo (só informação de ingresso), que é o modelo utilizável já na matrícula.
- **Multiplicidade:** hipóteses H1–H5 são o conjunto confirmatório; demais coeficientes são descritivos/exploratórios e interpretados com cautela proporcional ao número de comparações.

## 8. Reprodutibilidade

- Semente fixa, versões de bibliotecas e data de extração registradas no roteiro (`04_roteiro_analise.py`).
- Definição de Y e regras de limpeza versionadas em `03_estrutura_dados.md`; qualquer mudança gera nova versão do dicionário, não edição silenciosa.
- Tabelas e figuras do TCC são exportadas pelo script para `saidas/`, nunca copiadas à mão de saída de console.
- O script roda de ponta a ponta com dados simulados; trocar a fonte simulada pela base real não exige mudar a lógica de análise, apenas o bloco de leitura e o mapeamento de colunas.
