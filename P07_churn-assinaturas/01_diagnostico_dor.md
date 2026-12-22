# P07 — Churn e retenção em assinaturas digitais
## 01 · Diagnóstico da dor

**Área temática:** retenção de assinantes, análise de sobrevivência e curvas de risco.
**Problema estatístico/operacional:** estimar *quando* o cancelamento tende a ocorrer e *quais fatores, medidos antes do evento*, estão associados a maior ou menor risco instantâneo de churn, sem descartar assinantes ainda ativos ao fim da janela de observação.

---

## 1. Dor real do TCC

Em serviços por assinatura (streaming, software, clube de benefícios, educação on-line, academia digital), a pergunta gerencial não é apenas “quem cancela?”, mas três perguntas distintas que costumam ser confundidas:

1. **Tempo de permanência:** qual é a distribuição do tempo entre adesão e cancelamento? Em que meses o risco se concentra (fim do período de teste, primeira renovação paga, reajuste)?
2. **Fatores associados ao risco:** plano, canal de aquisição, engajamento inicial, falhas de pagamento e contato com suporte estão associados a cancelar mais cedo ou mais tarde, ajustando pelos demais fatores?
3. **Priorização de retenção:** dado um orçamento limitado de ações de retenção, quais perfis apresentam risco elevado *no próximo ciclo* e, portanto, maior retorno esperado de uma intervenção — sem confundir risco predito com efeito causal da intervenção?

A dor metodológica central é que, na data de extração dos dados, grande parte da base **ainda não cancelou**. Tratar esses assinantes como “não churn” definitivo, ou excluí-los, distorce qualquer estimativa: quem aderiu há 10 dias sem cancelar não é equivalente a quem permanece há 24 meses. Essa é a estrutura clássica de **censura à direita**, e é ela que justifica a análise de sobrevivência em vez de uma classificação binária simples.

Consequência prática de ignorar a censura: coortes recentes parecem artificialmente “fiéis”, planos lançados há pouco parecem superiores, e o efeito de variáveis ligadas ao tempo de casa é enviesado. O TCC que corrige esse ponto já se diferencia da maioria dos trabalhos descritivos sobre churn.

## 2. Definição operacional do evento (decisão anterior a qualquer modelo)

Antes de modelar, registrar por escrito, com data e regra reproduzível:

| Decisão | Opções típicas | Implicação estatística |
|---|---|---|
| Evento de interesse | Cancelamento voluntário confirmado | É o desfecho primário recomendado |
| Cancelamento involuntário | Falha de pagamento persistente / cartão expirado | Risco competitivo ou evento separado; misturar com o voluntário mistura mecanismos distintos |
| Pausa / congelamento | Suspensão temporária sem cancelamento | Não é evento nem censura automática; exige regra (ex.: retorno em até 60 dias) |
| Upgrade/downgrade | Troca de plano sem saída | Não é churn; pode ser covariável dependente do tempo |
| Reativação | Retorno após cancelamento | Episódio novo ou evento recorrente; não “apagar” o primeiro cancelamento |
| Fim da observação | Data de extração da base | Gera censura administrativa à direita |

Recomendação de consultoria: **desfecho primário = primeiro cancelamento voluntário**; cancelamento involuntário tratado em análise de sensibilidade como (a) censura na data da falha definitiva e (b) risco competitivo. Se as conclusões mudarem materialmente entre (a) e (b), isso é resultado a reportar, não detalhe a esconder.

## 3. Variável resposta (Y)

A resposta é **bivariada**, como em toda análise de sobrevivência:

- **T** — tempo até o evento ou até a censura, em dias (reportar também em meses/ciclos de cobrança). Origem do tempo (*time zero*): data de início da assinatura paga ou data de início do teste gratuito — escolher uma, justificar e manter. Misturar origens entre assinantes invalida a comparação.
- **δ (delta)** — indicador de evento: `δ = 1` se o cancelamento voluntário foi observado; `δ = 0` se censurado (ainda ativo, fim da janela, ou saída por motivo tratado como censura na análise primária).

Formalmente observa-se `T_obs = min(T_evento, T_censura)` e `δ = 1{T_evento ≤ T_censura}`. O estimando primário é a função de sobrevivência `S(t) = P(T > t)` e, no modelo de Cox, a razão de riscos instantâneos (*hazard ratio*, HR) associada a cada covariável.

**O que Y não é:** um rótulo binário “cancelou em 90 dias: sim/não” aplicado a assinantes com tempos de observação diferentes. Essa redução só é defensável como análise secundária restrita a coortes com janela completa de 90 dias, e deve ser rotulada como tal.

## 4. Covariáveis (X) candidatas

Organizar por bloco e por momento de medição. Só entram como preditoras variáveis conhecidas **antes** do tempo em que o risco é avaliado.

| Bloco | Exemplos | Natureza / observação |
|---|---|---|
| Plano e preço | Tipo de plano, ciclo (mensal/anual), preço efetivo, desconto promocional, uso de teste gratuito | Basais; preço pode mudar no reajuste (dependente do tempo) |
| Aquisição | Canal (orgânico, mídia paga, indicação, parceria), campanha, mês/coorte de adesão | Basais; coorte captura sazonalidade e mudanças de produto |
| Perfil | Faixa etária, região, tipo de conta (individual/familiar/corporativa) | Basais; minimizar dados pessoais ao necessário |
| Engajamento inicial | Sessões, dias ativos, consumo de conteúdo/uso de funcionalidades nos primeiros 7/14/30 dias | Janela fixa inicial (*landmark*) para evitar vazamento |
| Pagamento | Método, falhas de cobrança, trocas de cartão, atrasos | Dependente do tempo; forte preditor de churn involuntário |
| Suporte e experiência | Tickets abertos, tempo de resolução, reclamações, avaliações | Dependente do tempo; cuidado com causalidade reversa |
| Uso ao longo do tempo | Engajamento móvel de 30 dias, inatividade recente | Dependente do tempo; exige formato longo (start–stop) |

Regra de ouro: **nenhuma variável pode ser construída com informação posterior ao cancelamento** (ex.: “dias desde o último acesso” calculado na data de extração, motivo de cancelamento declarado, oferta de retenção aceita/recusada após o pedido de cancelamento).

## 5. Unidade amostral e estrutura dos dados

- **Unidade amostral primária:** um episódio de assinatura (um assinante em um período contínuo de vínculo). Se o mesmo assinante cancela e retorna, são dois episódios; a dependência entre episódios da mesma pessoa deve ser tratada (erros-padrão robustos agrupados por assinante) ou restringe-se a análise ao primeiro episódio, declarando a restrição.
- **Estrutura:** um registro por episódio na análise com covariáveis basais; formato longo *start–stop* (um registro por intervalo) quando houver covariáveis dependentes do tempo.
- **Janela de observação:** definir coortes de entrada (ex.: adesões entre jan/2023 e dez/2024) e data de corte (ex.: 30/06/2025), garantindo tempo potencial de seguimento mínimo declarado.
- **Tamanho efetivo:** em sobrevivência, a informação vem sobretudo do **número de eventos**, não do total de assinantes. Como referência operacional, buscar pelo menos ~10–20 eventos por parâmetro estimado; abaixo disso, reduzir o modelo ou penalizar.

## 6. Armadilhas metodológicas comuns

1. **Classificação binária sem janela completa.** Rotular como “não churn” quem ainda não teve tempo de cancelar. Gera viés a favor de coortes e planos recentes.
2. **Vazamento de informação (*leakage*).** Usar engajamento total da vida inteira da assinatura, última interação ou motivo de saída como preditor. O modelo “acerta” porque enxerga o futuro; é inútil para retenção e indefensável na banca.
3. **Viés de tempo imortal (*immortal time bias*).** Classificar assinante como “aderiu ao plano anual” usando uma troca que só ocorreu meses depois; o período até a troca é, por construção, livre de evento para esse grupo.
4. **Misturar churn voluntário e involuntário.** Preço e insatisfação movem um; cartão expirado move o outro. Um único HR médio pode não descrever nenhum dos dois mecanismos.
5. **Censura informativa ignorada.** Se assinantes de alto risco são removidos da base (ex.: expurgo de contas inativas) antes do cancelamento formal, a censura deixa de ser não informativa e `S(t)` fica otimista.
6. **Interpretar HR como razão de probabilidades.** HR = 1,50 significa risco instantâneo 50% maior em cada instante, dado que sobreviveu até ali — não “50% mais chance de cancelar” no horizonte total.
7. **Assumir riscos proporcionais sem verificar.** O efeito do teste gratuito, por exemplo, concentra-se no fim do trial; um HR único médio esconde exatamente o pico que interessa à gestão.
8. **Comparar curvas de Kaplan–Meier de grupos com seguimento muito desigual** sem mostrar número em risco e sem truncar a curva quando o conjunto em risco fica pequeno.
9. **Confundir predição com causalidade.** “Quem abre ticket cancela mais” não implica que reduzir tickets reduza churn; ticket pode ser sintoma de problema prévio. Sem desenho causal, a linguagem é de associação.
10. **Otimizar acurácia.** Em sobrevivência, acurácia de classificação não é métrica primária; importam discriminação temporal (concordância), calibração das probabilidades de sobrevivência em horizontes definidos e utilidade para priorização.

## 7. Perguntas que o diagnóstico deve deixar respondidas

- Qual é, em uma frase, o evento, a origem do tempo e a regra de censura?
- Quantos episódios, quantos eventos e qual a proporção censurada, por coorte?
- Qual o seguimento mediano (método de Kaplan–Meier reverso) e o tempo mediano até o churn, se atingido?
- Quais covariáveis são basais e quais dependem do tempo? Qual a janela de medição de cada uma?
- Há picos de risco em marcos contratuais (fim do trial, renovação, reajuste) que pedem análise por período?
- O objetivo declarado é explicativo (fatores associados), preditivo (priorização) ou ambos, com métricas distintas para cada um?

Se qualquer resposta estiver vaga, o plano estatístico ainda não deve começar: em churn, a maior parte dos erros nasce na definição do evento e do tempo, não na escolha do algoritmo.
