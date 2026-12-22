# P07 — Churn e retenção em assinaturas digitais
## 03 · Estrutura de dados

**Princípio:** uma linha por episódio de assinatura na base analítica principal (covariáveis basais), com chaves que permitam reconstruir o formato longo start–stop se covariáveis dependentes do tempo forem usadas. Datas originais preservadas; tempos derivados por script, nunca digitados.

---

## 1. Dicionário de variáveis sugerido

| Variável | Tipo | Descrição | Papel |
|---|---|---|---|
| `id_assinante` | texto (hash) | Identificador pseudonimizado do assinante | Chave de agrupamento |
| `id_episodio` | texto | Identificador do episódio contínuo de vínculo | Chave primária |
| `data_inicio` | data | Início da assinatura (origem do tempo declarada) | Construção de T |
| `data_fim_trial` | data | Fim do período de teste, se houver | Marco de risco / sensibilidade |
| `data_evento` | data | Data do cancelamento voluntário, se ocorrido | Construção de T e δ |
| `data_corte` | data | Data de extração/fim da observação | Censura administrativa |
| `tempo_dias` | numérico ≥ 0 | `min(data_evento, data_corte) − data_inicio` | Resposta (T) |
| `evento_churn` | binário | 1 = cancelamento voluntário observado; 0 = censurado | Resposta (δ) |
| `tipo_saida` | categórico | voluntário / involuntário / pausa / ativo | Risco competitivo / sensibilidade |
| `plano` | categórico | Básico / intermediário / premium (rótulos do serviço) | X basal |
| `ciclo_cobranca` | categórico | Mensal / trimestral / anual | X basal |
| `preco_mensal_eq` | numérico (R$) | Preço mensal equivalente efetivamente pago no início | X basal |
| `desconto_pct` | numérico 0–100 | Desconto promocional inicial | X basal |
| `usou_trial` | binário | Adesão via período de teste gratuito | X basal |
| `canal_aquisicao` | categórico | Orgânico / mídia paga / indicação / parceria | X basal |
| `coorte_adesao` | categórico (AAAA-MM) | Mês de adesão | Estratificação / validação temporal |
| `faixa_etaria` | categórico ordinal | Faixas pré-definidas, sem data de nascimento | X basal (minimização) |
| `regiao` | categórico | Região/UF agrupada conforme volume | X basal |
| `tipo_conta` | categórico | Individual / familiar / corporativa | X basal |
| `metodo_pagamento` | categórico | Cartão / boleto / Pix recorrente / loja de aplicativo | X basal |
| `sessoes_14d` | contagem | Sessões nos primeiros 14 dias | X janela fixa (landmark) |
| `dias_ativos_14d` | contagem 0–14 | Dias com uso nos primeiros 14 dias | X janela fixa |
| `funcionalidades_14d` | contagem | Funcionalidades distintas utilizadas em 14 dias | X janela fixa |
| `falhas_pagamento_90d` | contagem | Falhas de cobrança nos primeiros 90 dias ou até o evento/censura, o que vier primeiro | X dependente do tempo / janela truncada |
| `tickets_90d` | contagem | Tickets de suporte abertos na janela truncada equivalente | X dependente do tempo |
| `troca_plano` | binário + data | Upgrade/downgrade durante o episódio | X dependente do tempo |
| `engajamento_movel_30d` | numérico | Dias ativos nos 30 dias anteriores a cada intervalo | X dependente do tempo (start–stop) |

Notas de construção:
- Variáveis de janela fixa (14 dias) só são válidas para episódios que sobreviveram à janela, ou devem ser tratadas em análise *landmark* a partir do dia 14. Incluir quem cancelou no dia 3 com “engajamento de 14 dias” incompleto cria viés.
- Variáveis “até 90 dias” devem ser truncadas no evento/censura; caso contrário, quem permanece mais tempo acumula mais falhas/tickets por exposição, invertendo a interpretação.
- Preço deve ser o efetivamente pago, não o preço de tabela, e reajustes posteriores entram como covariável dependente do tempo.

## 2. Fontes públicas ou simuláveis

Dados reais de churn são internos e sensíveis; para TCC sem acesso a base empresarial, alternativas legítimas:

| Fonte | Conteúdo | Uso / limitação |
|---|---|---|
| Telco Customer Churn (repositório público de conjuntos de dados) | Assinantes de telecom, tempo de casa e cancelamento binário | Serve para prototipar; não traz datas de censura completas — declarar a adaptação |
| Conjuntos públicos de assinaturas de streaming/software em repositórios acadêmicos | Episódios com início, fim e plano | Verificar licença, dicionário e se há censura explícita |
| Simulação paramétrica própria | Tempos gerados por modelo de Cox/Weibull com HRs conhecidos e censura administrativa | Ideal para validar o método: sabe-se a verdade e pode-se medir viés/cobertura |
| Base interna anonimizada | Episódios reais com datas e covariáveis | Exige autorização, pseudonimização e minimização (LGPD) |

Recomendação: mesmo havendo base real, incluir um **estudo de simulação curto** mostrando que o procedimento recupera HRs conhecidos sob censura semelhante à observada. Isso fortalece a Metodologia e demonstra domínio do método.

## 3. Regras de limpeza

1. **Datas:** converter para formato ISO; rejeitar/quarentenar `data_evento < data_inicio`, tempos negativos, eventos após a data de corte e duplicidades de episódio.
2. **Duplicidades:** mesmo assinante com episódios sobrepostos indica erro de extração ou troca de plano mal registrada; resolver por regra escrita, não caso a caso silencioso.
3. **Categorias:** padronizar grafias (maiúsculas, acentos, sinônimos de plano/canal); agrupar categorias com poucos eventos (< 10) em “outros” antes de modelar, registrando o agrupamento.
4. **Valores impossíveis:** preço ≤ 0 em plano pago, desconto fora de 0–100, dias ativos > janela, contagens negativas → quarentena e contagem reportada.
5. **Outliers contínuos:** não excluir por reflexo; verificar erro de registro, considerar winsorização declarada ou transformação (log do preço) e sensibilidade sem os extremos.
6. **Episódios muito curtos:** cancelamentos no dia 0/1 podem ser erro de cadastro ou arrependimento imediato; manter na análise principal e testar sensibilidade excluindo ≤ 7 dias.
7. **Congelamento da base:** após a limpeza, gerar arquivo analítico versionado com *hash*/data; análises posteriores não alteram a base bruta.

## 4. Dados faltantes e imputação

- Quantificar faltantes por variável e por desfecho (evento vs. censurado); faltante concentrado em quem cancelou é sinal de processo de coleta dependente do desfecho.
- **Não imputar** datas de início/evento nem o indicador de evento: episódio sem data de início é inelegível; sem data de evento mas com status ativo, é censurado no corte.
- Covariáveis basais com faltantes moderados (< ~20–30%): imputação múltipla por equações encadeadas incluindo `δ` e o risco acumulado de Nelson–Aalen como preditores auxiliares (omitir o desfecho da imputação enviesa HRs para o nulo). Combinar estimativas pelas regras de Rubin.
- Categoria “não informado” apenas quando a ausência é substantiva (ex.: canal não rastreado em parceria), declarando que ela mistura mecanismos.
- Sensibilidade obrigatória: casos completos vs. imputação múltipla; divergência relevante deve ser discutida, não escolhida pelo menor valor-p.

## 5. Auditoria de qualidade (checklist executável)

| Checagem | Critério de alerta |
|---|---|
| Episódios, eventos e % censurada por coorte | Coorte recente com censura > 90% não sustenta comparações de longo prazo |
| Seguimento mediano (KM reverso) vs. janela planejada | Seguimento curto demais para o horizonte prometido |
| Distribuição de `tempo_dias` e picos em marcos (7, 30, 365 dias) | Pico artificial sugere regra de sistema, não comportamento |
| Eventos por categoria de cada X | Categoria sem eventos → HR não estimável |
| Consistência `tipo_saida` × `evento_churn` | Involuntário codificado como voluntário contamina o desfecho |
| Sobreposição de episódios por assinante | Indica erro de chave ou de regra de reativação |
| Faltantes por variável e por δ | Faltante diferencial exige imputação cuidadosa |
| Preço/desconto por plano e coorte | Mudança de tabela não registrada vira confundimento temporal |
| Número em risco ao longo do tempo | Curvas além do suporte dos dados devem ser truncadas |

Registrar cada checagem com resultado numérico em tabela de auditoria (mesmo quando “sem anomalias”), para que a banca/recrutador veja o processo, não só o modelo final.

## 6. Privacidade e governança

- Pseudonimizar identificadores com hash e chave fora da base analítica; não coletar nome, documento, e-mail ou data de nascimento para este problema.
- Faixa etária e região agrupadas bastam; granularidade maior aumenta risco de reidentificação sem ganho analítico proporcional.
- Declarar base legal/autorização de uso quando houver dados reais e o período de retenção do arquivo analítico.
