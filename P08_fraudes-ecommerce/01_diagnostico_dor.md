# P08 — Detecção de fraudes em transações de e-commerce
## 01 · Diagnóstico da dor

**Área temática:** detecção de fraude transacional, detecção de anomalias, alta dimensionalidade e decisão sob custo assimétrico.
**Problema estatístico/operacional:** pontuar cada transação em tempo de autorização para decidir entre aprovar, revisar manualmente ou bloquear, minimizando o custo total esperado — não maximizando acurácia — em um problema com fraude rara, rótulos atrasados e comportamento adversário que muda.

---

## 1. Dor real do TCC

Uma operação de e-commerce convive com dois erros de naturezas opostas:

- **Fraude aprovada (falso negativo):** perda do valor da transação, estorno/chargeback, taxas, penalidades das bandeiras e risco de entrar em programas de monitoramento.
- **Cliente legítimo bloqueado (falso positivo):** venda perdida, atrito, abandono de carrinho, contato com suporte e dano reputacional — multiplicado pelo fato de que transações legítimas são a imensa maioria.

Como a fraude costuma representar uma fração pequena das transações (frequentemente abaixo de 1%), um classificador trivial que aprova tudo pode exibir “acurácia” acima de 99% e ser operacionalmente inútil. A dor do TCC, portanto, é tripla:

1. **Estatística:** aprender um sinal raro e heterogêneo (cartão clonado, conta invadida, fraude amigável, teste de cartão) a partir de poucos exemplos rotulados, em meio a centenas de variáveis comportamentais, de dispositivo e de rede.
2. **Temporal:** o rótulo de fraude chega com atraso (contestação semanas depois), e o padrão de ataque muda quando o sistema bloqueia uma rota — deriva de conceito e adversário adaptativo.
3. **Decisional:** o limiar de bloqueio é uma decisão econômica. Sem declarar custos de cada erro e capacidade de revisão manual, “melhor modelo” é uma frase sem significado.

O TCC forte não promete “detectar fraude com 99% de acurácia”; ele constrói um escore bem avaliado, escolhe limiares por custo e capacidade, e declara o que acontece quando o padrão muda.

## 2. Definição operacional do desfecho (antes de qualquer algoritmo)

| Decisão | Opções típicas | Implicação |
|---|---|---|
| Fraude confirmada | Chargeback por fraude, confirmação do emissor, investigação concluída | Rótulo primário recomendado |
| Suspeita / revisão | Transação enviada à análise manual | Não é rótulo; é decisão do sistema anterior (viés de seleção) |
| Fraude amigável | Cliente legítimo contesta compra própria | Mecanismo distinto; separar se possível |
| Janela de maturação do rótulo | Aguardar 30/60/90 dias para o chargeback chegar | Transações recentes sem contestação ainda não são “legítimas confirmadas” |
| Unidade de decisão | Transação, pedido, conta, dispositivo | Define vazamento e agrupamento na validação |

Regra crítica: **transação recente sem chargeback não é necessariamente legítima** — é um rótulo ainda não maduro. Treinar com os últimos dias rotulados como legítimos ensina o modelo a aprovar o ataque em curso. A base de treino deve respeitar uma janela de maturação declarada, e a avaliação deve usar apenas transações com rótulo maduro.

## 3. Variável resposta (Y)

- **Y binário:** `1` = fraude confirmada dentro da janela de maturação; `0` = transação sem fraude confirmada após a janela completa.
- **Prevalência π = P(Y = 1):** reportar sempre, por período e por segmento. Todas as métricas de precisão dependem dela; comparar precisão entre bases com prevalências distintas sem esse contexto é enganoso.
- **Custo associado:** cada transação carrega um valor; o custo do falso negativo escala com o valor e com taxas, enquanto o custo do falso positivo escala com margem perdida e atrito. Y, portanto, vem acompanhado de uma **matriz de custos** (seção 6 do plano estatístico), sem a qual o limiar é arbitrário.

**O que Y não é:** “foi bloqueada pelo sistema anterior”. Usar a decisão passada como rótulo treina o modelo para imitar a regra antiga, incluindo seus pontos cegos, e impossibilita descobrir fraude que o sistema antigo aprovava (viés de seleção de rótulos / *label bias*).

## 4. Covariáveis (X) candidatas

Somente informação disponível **no instante da autorização**. Qualquer variável que use o futuro da transação é vazamento.

| Bloco | Exemplos | Observação |
|---|---|---|
| Transação | Valor, parcelas, categoria do produto, itens de alto risco/revenda, horário, dia da semana | Valor interage com custo do erro |
| Conta e histórico | Idade da conta, compras anteriores, ticket médio histórico, tempo desde a última compra, trocas recentes de senha/e-mail/endereço | Histórico calculado só com passado estrito |
| Velocidade (*velocity*) | Nº de transações/cartões/contas por dispositivo, IP, e-mail ou cartão em 1h/24h; tentativas recusadas recentes | Sinal clássico de teste de cartão e ataque em lote |
| Dispositivo e rede | Dispositivo novo, impressão digital divergente, IP de risco/VPN, geolocalização vs. endereço de cobrança/entrega, distância improvável entre compras | Alta cardinalidade; cuidado com codificação |
| Pagamento | BIN do cartão, país emissor vs. país da compra, cartão recém-adicionado, divergência de dados de verificação (retorno binário) | Nunca armazenar número completo do cartão |
| Comportamento de navegação | Tempo até finalizar, caminho atípico, ausência de navegação prévia | Disponibilidade depende da instrumentação |
| Rede/grafo | Contas ligadas ao mesmo dispositivo/cartão/endereço, componentes densos recém-criados | Poderoso e vazável: construir só com arestas anteriores à transação |

Alta dimensionalidade aqui não é só “muitas colunas”: é cardinalidade alta (milhares de IPs, dispositivos, BINs), variáveis esparsas, interações e variáveis de velocidade em múltiplas janelas. Sem regularização e validação temporal, o modelo memoriza identificadores do passado e colapsa no ataque seguinte.

## 5. Unidade amostral e estrutura dos dados

- **Unidade amostral:** uma tentativa de transação autorizável (incluir recusadas por fraude? declarar; excluir recusas por saldo insuficiente do desfecho de fraude).
- **Dependência:** transações da mesma conta, cartão, dispositivo ou campanha de ataque são correlacionadas. Divisão aleatória linha a linha coloca o mesmo ataque no treino e no teste e infla o desempenho.
- **Estrutura temporal:** fluxo ordenado no tempo, com deriva de mix de produtos, campanhas promocionais (picos legítimos que imitam anomalia) e ataques em rajada.
- **Tamanho efetivo:** o que limita o aprendizado é o **número de fraudes rotuladas e maduras**, não o total de transações. Milhões de legítimas com 300 fraudes sustentam modelo parcimonioso e regularizado, não rede profunda irrestrita.

## 6. Armadilhas metodológicas comuns

1. **Acurácia como métrica.** Aprovar tudo acerta ~99% e perde todo o dinheiro da fraude. Métricas primárias: precisão–revocação, custo esperado e desempenho sob capacidade de revisão.
2. **Balancear a base e esquecer a prevalência real.** Subamostrar legítimas ou gerar fraudes sintéticas pode ajudar o treino, mas precisão, limiar e custo devem ser avaliados na prevalência operacional. SMOTE em dados transacionais ainda cria “fraudes” interpoladas sem sentido comportamental e, se aplicado antes da divisão, vaza informação do teste.
3. **Divisão aleatória treino/teste.** Mistura passado e futuro, mesmo ataque e mesma conta dos dois lados. A validação honesta é temporal (treino no passado, teste no futuro), com agrupamento por conta/cartão quando aplicável.
4. **Vazamento temporal nas variáveis.** Médias históricas incluindo a própria transação ou transações futuras; variáveis de grafo construídas com a base inteira; “número de chargebacks da conta” calculado após o desfecho.
5. **Rótulo imaturo como legítimo.** Incluir transações recentes sem tempo de contestação contamina a classe negativa justamente com o padrão de ataque mais novo.
6. **Viés de seleção pelos bloqueios antigos.** Só se observa chargeback do que foi aprovado; fraude bloqueada não gera rótulo. O modelo aprende sobre o resíduo que passou pelo filtro anterior — declarar e, se possível, amostrar revisão aleatória de aprovadas/bloqueadas para estimar o não observado.
7. **Limiar 0,5 por padrão.** Com custos assimétricos e prevalência baixa, 0,5 raramente é ótimo; o limiar sai da curva de custo e da capacidade de revisão, escolhido em validação e travado antes do teste.
8. **Otimizar ROC-AUC isoladamente.** Com negativos abundantes, ROC-AUC pode parecer excelente enquanto a precisão nos alertas gerados é inviável para a equipe de revisão. PR-AUC/precisão@k contam a história operacional.
9. **Ignorar calibração.** Se o escore alimenta decisão por custo esperado, ele precisa aproximar probabilidade real; escore bem ordenado mas descalibrado gera limiar econômico errado.
10. **Tratar anomalia como sinônimo de fraude.** Promoção, lançamento e cliente novo legítimo são anômalos sem serem fraude. Método não supervisionado gera candidatos a revisão, não veredito; sua precisão precisa ser medida contra rótulos maduros.
11. **Reajustar no teste.** Escolher variáveis, limiar ou “melhor mês” olhando o conjunto de teste transforma o teste em treino e invalida a estimativa final.

## 7. Perguntas que o diagnóstico deve deixar respondidas

- Qual é a definição de fraude confirmada e a janela de maturação do rótulo?
- Qual a prevalência por mês/segmento e quantas fraudes maduras existem para treinar?
- Quais variáveis existem no instante da autorização, com que latência e taxa de faltantes?
- Qual a capacidade diária de revisão manual e o custo declarado de cada tipo de erro?
- Há registro das decisões do sistema anterior para discutir viés de seleção?
- O objetivo é escore para revisão, bloqueio automático ou ambos, com limiares distintos?

Sem prevalência, maturação do rótulo e custos declarados, qualquer número de desempenho apresentado depois é incomparável e inauditável.
