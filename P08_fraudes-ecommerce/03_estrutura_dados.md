# P08 — Detecção de fraudes em transações de e-commerce
## 03 · Estrutura de dados

**Princípio:** uma linha por tentativa de transação, ordenada no tempo, com variáveis construídas exclusivamente com informação anterior ao instante da autorização e rótulo acompanhado da data em que amadureceu. Se uma variável não pode ser calculada em produção no momento da decisão, ela não entra na base analítica.

---

## 1. Dicionário de variáveis sugerido

| Variável | Tipo | Descrição | Papel |
|---|---|---|---|
| `id_transacao` | texto (hash) | Identificador pseudonimizado da tentativa | Chave |
| `timestamp` | data-hora | Instante da tentativa de autorização | Ordenação / partição temporal |
| `id_conta` | texto (hash) | Conta compradora pseudonimizada | Agrupamento |
| `id_dispositivo` | texto (hash) | Impressão digital do dispositivo pseudonimizada | Agrupamento / rede |
| `fraude_confirmada` | binário | 1 = fraude confirmada na janela de maturação; 0 = sem confirmação após janela completa | Resposta (Y) |
| `data_rotulo` | data | Data da confirmação ou do fim da janela de maturação | Controle de maturação |
| `valor` | numérico (R$) | Valor total da transação | X + escala do custo FN |
| `parcelas` | contagem | Número de parcelas | X |
| `categoria_produto` | categórico | Categoria principal do carrinho | X |
| `item_alta_revenda` | binário | Contém item de alta liquidez/revenda | X |
| `hora_dia` | cíclico 0–23 | Hora local da tentativa (codificar seno/cosseno) | X |
| `idade_conta_dias` | numérico | Dias desde a criação da conta | X histórico |
| `compras_anteriores` | contagem | Compras aprovadas anteriores da conta | X histórico |
| `ticket_medio_hist` | numérico | Valor médio histórico da conta (só passado) | X histórico |
| `valor_vs_historico` | numérico | `valor / (ticket_medio_hist + epsilon)` | X derivado |
| `dias_desde_ultima_compra` | numérico | Intervalo desde a compra anterior | X histórico |
| `troca_senha_7d` | binário | Senha/e-mail alterados nos 7 dias anteriores | X risco de conta invadida |
| `dispositivo_novo` | binário | Dispositivo nunca visto para a conta | X |
| `cartao_novo` | binário | Cartão recém-adicionado à conta | X |
| `pais_emissor_divergente` | binário | País do emissor ≠ país da compra | X pagamento |
| `verificacao_endereco_falhou` | binário | Retorno de verificação de endereço divergente | X pagamento |
| `tentativas_1h_dispositivo` | contagem | Tentativas do dispositivo na hora anterior | X velocidade |
| `cartoes_distintos_24h` | contagem | Cartões distintos no dispositivo/IP em 24h | X velocidade |
| `contas_distintas_24h` | contagem | Contas distintas no dispositivo/IP em 24h | X velocidade |
| `recusas_recentes_24h` | contagem | Recusas anteriores em 24h (mesma conta/cartão) | X velocidade |
| `distancia_entrega_cobranca_km` | numérico | Distância entre endereços de entrega e cobrança | X |
| `ip_risco` | numérico 0–1 | Escore externo de risco de IP/VPN, se disponível na autorização | X rede |
| `decisao_sistema_anterior` | categórico | Aprovada / revisada / bloqueada pela regra vigente | Auditoria de seleção (não é X do modelo principal) |
| `custo_fn_estimado` | numérico (R$) | Valor + taxas estimadas em caso de fraude aprovada | Camada de decisão |

Notas de construção:
- Toda variável histórica/velocidade usa janela **estritamente anterior** a `timestamp`, excluindo a própria transação.
- Identificadores de alta cardinalidade (dispositivo, IP, BIN) não entram como categóricas brutas sem agrupamento/regularização; entram por meio de contagens, novidade e frequências históricas calculadas no passado.
- Nunca armazenar número completo de cartão, documento ou endereço exato na base analítica; usar hash com chave externa e agregações (distância, divergência binária).

## 2. Fontes públicas ou simuláveis

| Fonte | Conteúdo | Uso / limitação |
|---|---|---|
| IEEE-CIS Fraud Detection (competição pública) | Transações de e-commerce com variáveis anonimizadas e desfecho de fraude | Bom para prototipar alta dimensionalidade; variáveis anonimizadas limitam interpretação substantiva |
| Credit Card Fraud Detection (base pública europeia) | Transações com componentes PCA anonimizados, fraude ~0,17% | Útil para desbalanceamento extremo; sem semântica das variáveis nem tempo operacional completo |
| Bases públicas de chargeback/transações em repositórios acadêmicos | Variáveis transacionais com rótulo | Verificar licença, prevalência e se há carimbo temporal utilizável |
| Simulação própria com ataques injetados | Legítimas com sazonalidade + campanhas de fraude com padrões distintos | Permite testar deriva, custo e limiar com verdade conhecida |
| Base interna anonimizada | Fluxo real com decisões e chargebacks | Exige autorização, minimização e janela de maturação |

Recomendação: combinar base pública para desenvolvimento com **simulação de cenários de custo e deriva**, declarando que desempenho em base pública não se transfere automaticamente para uma operação específica.

## 3. Regras de limpeza

1. **Tempo:** ordenar por `timestamp`; remover duplicidades exatas de tentativa (reenvio técnico) por regra declarada, mantendo tentativas genuínas repetidas como sinal de velocidade.
2. **Desfecho:** excluir do treino/avaliação transações cujo rótulo ainda não amadureceu; excluir recusas por motivos não relacionados a fraude da definição de Y (declarar o destino delas).
3. **Valores impossíveis:** valor ≤ 0, parcelas fora do permitido, idade de conta negativa, distâncias absurdas → quarentena contada e reportada.
4. **Categorias:** padronizar categoria de produto e meio de pagamento; agrupar categorias raras antes da codificação, com agrupamento aprendido só no treino.
5. **Outliers de valor:** fraude e compra legítima cara coexistem na cauda; não excluir por valor. Transformar (log) e/ou winsorizar com regra declarada e sensibilidade.
6. **Vazamento estrutural:** auditar cada variável contra a pergunta “existia no instante da autorização?”; variáveis pós-decisão (resultado da revisão, chargeback, contato do cliente) são proibidas como X.
7. **Congelamento:** *snapshot* analítico versionado com período, janela de maturação e data de extração registrados.

## 4. Dados faltantes e imputação

- Faltante em e-commerce frequentemente é sinal (dispositivo sem impressão digital, verificação indisponível, conta convidada). Criar indicador de ausência quando o mecanismo for plausivelmente informativo e testar seu valor em validação.
- Numéricas: imputação por mediana do treino (ou por segmento) + indicador; categóricas: categoria “ausente” explícita. Toda estatística de imputação vem só do treino.
- Não imputar Y nem `timestamp`; transação sem carimbo temporal não entra em validação temporal.
- Variável com faltantes acima de ~40% ou disponibilidade instável entre períodos deve ser candidata a exclusão, com registro da decisão — em produção, ela falhará justamente sob ataque se depender de coleta frágil.
- Sensibilidade: modelo com e sem indicadores de ausência; divergência indica que o processo de coleta, e não o comportamento, pode estar sendo aprendido.

## 5. Auditoria de qualidade (checklist executável)

| Checagem | Critério de alerta |
|---|---|
| Transações, fraudes e prevalência por mês/semana | Salto de prevalência pode ser ataque, campanha ou mudança de rotulagem |
| Fraudes maduras por bloco temporal | Teste com poucas fraudes → ICs largos, ranking instável |
| Distribuição de valor/hora por classe | Separação perfeita sugere vazamento |
| Faltantes por variável, classe e período | Faltante diferencial ou crescente indica deriva de coleta |
| Contas/dispositivos repetidos entre blocos | Vazamento de identidade na validação |
| Velocidades máximas e rajadas | Rajada concentrada = campanha de ataque; avaliar desempenho com/sem ela |
| Consistência decisão anterior × rótulo | Fraude só observável em aprovadas quantifica seleção |
| Duplicidades e tentativas repetidas | Inflam velocidade ou duplicam o mesmo evento |
| Latência/disponibilidade de cada X | Variável tardia é inviável no escore de autorização |

## 6. Privacidade, segurança e governança

- Pseudonimização de conta, dispositivo e pagamento; minimização conforme LGPD; acesso restrito e retenção declarada.
- Não expor regras/limiares exatos de bloqueio em material público: o TCC reporta método e desempenho agregado, sem entregar manual de evasão.
- Registrar versão do modelo, limiares vigentes e período de validade; escore sem versão não é auditável após retreino.
