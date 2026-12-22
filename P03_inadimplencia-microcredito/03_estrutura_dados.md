# P03 — Inadimplência em microcrédito regional
## 03 · Estrutura de dados

Granularidade: **uma linha por contrato concedido**. Chaves de ligação (tomador, grupo solidário, agência) devem existir como identificadores pseudonimizados (hash), nunca como documento ou nome na base analítica.

---

## 1. Dicionário de variáveis sugerido

Papel: **Y** = resposta · **X** = preditora na concessão · **ID** = chave/agrupamento · **AUD** = apenas auditoria/equidade · **POS** = pós-concessão (proibida como X; serve para construir Y e diagnósticos).

| Variável | Tipo | Descrição | Papel |
|---|---|---|---|
| `id_contrato` | texto (hash) | Identificador pseudonimizado do contrato | ID |
| `id_tomador` | texto (hash) | Identificador pseudonimizado do tomador (recorrência) | ID |
| `id_grupo_solidario` | texto (hash) | Grupo de aval cruzado, se aplicável | ID |
| `safra_concessao` | ano-mês | Mês de concessão (vintage); define divisão temporal e drift | ID/X* |
| `data_concessao` | data | Data do desembolso | ID |
| `inadimplente_90_12m` | binária 0/1 | Atraso ≥ 90 dias em até 12 meses da concessão | **Y** |
| `inadimplente_30_12m` / `_60_12m` | binária 0/1 | Definições alternativas para sensibilidade | Y (sens.) |
| `meses_observados` | inteira | Meses de seguimento disponíveis na extração | AUD |
| `janela_completa` | binária | 1 se meses_observados ≥ 12 | AUD |
| `valor_contrato_brl` | contínua > 0 | Valor desembolsado | X |
| `prazo_meses` | inteira | Prazo contratual | X |
| `taxa_juros_am` | contínua | Taxa mensal contratada | X |
| `parcela_mensal_brl` | contínua > 0 | Valor da parcela | X |
| `renda_declarada_brl` | contínua ≥ 0 | Renda mensal declarada do tomador/empreendimento | X |
| `renda_comprovada` | binária | Houve comprovação documental de renda | X |
| `comprometimento` | contínua [0, ∞) | parcela_mensal / renda_declarada (derivada, com regra para renda = 0) | X |
| `outras_dividas_brl` | contínua ≥ 0 | Saldo de outras dívidas declaradas/consultadas | X |
| `n_contratos_anteriores` | inteira ≥ 0 | Contratos anteriores na instituição | X |
| `maior_atraso_previo_dias` | inteira ≥ 0 / ausente | Maior atraso em contratos anteriores; ausente se primeiro contrato | X |
| `tempo_relacionamento_meses` | inteira ≥ 0 | Tempo desde o primeiro contrato | X |
| `idade_negocio_meses` | inteira ≥ 0 | Tempo de existência do empreendimento | X |
| `setor_atividade` | categórica | Comércio, serviços, indústria, agro, outro (agregar categorias raras) | X |
| `formalizado` | binária | Empreendimento formalizado (ex.: MEI/CNPJ ativo) | X |
| `finalidade` | categórica | Capital de giro, investimento, misto | X |
| `tipo_garantia` | categórica | Grupo solidário, aval individual, garantia real, sem garantia | X |
| `frequencia_parcela` | categórica | Mensal, quinzenal, semanal | X |
| `canal_concessao` | categórica | Agência, agente de campo, digital, correspondente | X/AUD |
| `id_agencia` / `id_agente` | texto (hash) | Unidade/agente responsável pela concessão | ID/AUD |
| `municipio` / `regiao` | categórica | Localidade do tomador (agregar municípios pequenos) | X/AUD |
| `distancia_agencia_km` | contínua ≥ 0 | Distância tomador–agência | X |
| `idade_tomador_anos` | inteira | Idade na concessão | X |
| `escolaridade` | ordinal | Faixas de escolaridade | X |
| `sexo` / outras variáveis sensíveis | categórica | Somente para auditoria de equidade, salvo justificativa formal | AUD |
| `score_biro` | contínua / ausente | Escore externo na consulta, se houver; registrar data da consulta | X |
| `dias_atraso_maximo` | inteira ≥ 0 | Maior atraso atingido na janela (constrói Y) | POS |
| `renegociado` | binária | Houve renegociação após a concessão | POS |
| `valor_recuperado_brl` | contínua ≥ 0 | Recuperação pós-default (para LGD) | POS |

\* `safra_concessao` entra como eixo temporal e diagnóstico de drift; usá-la como preditora categórica no escore aplicado prospectivamente não faz sentido (safras futuras não existem no treino). Sazonalidade, se modelada, entra via mês do ano com justificativa.

## 2. Fontes de dados

**Primária (esperada no TCC):** sistema de gestão da instituição de microcrédito — cadastro de concessão, contrato e histórico de pagamentos. A extração deve ser documentada: data, consulta/critérios, responsável, nº de linhas antes/depois de cada filtro (fluxo de inclusão auditável).

**Fontes públicas complementares (contexto e variáveis regionais, não substituem a base de contratos):**

- Banco Central do Brasil — estatísticas de crédito e SCR (agregados de inadimplência por modalidade/região, para benchmark da taxa-base).
- IBGE — Censo, PNAD Contínua e PIB municipal (contexto socioeconômico do município; ligar por código IBGE e ano, sem vazamento temporal: usar a vintage do indicador disponível na concessão).
- Cadastro de programas de microcrédito produtivo orientado e relatórios de instituições de microfinanças, quando públicos, para faixas típicas de tíquete/prazo/taxa.
- Séries macro (IPCA, desemprego regional, taxa de juros) para interpretar drift entre safras — como contexto da Discussão, não como X individual sem justificativa.

**Simulação (quando não há acesso à base real):** gerar contratos sintéticos com processo conhecido — taxa-base, efeitos de comprometimento e histórico, sazonalidade de safra e quebra de intercepto nas safras finais para exercitar detecção de drift. O roteiro `04_roteiro_analise.py` faz exatamente isso, com semente fixa, e deixa explícito que dados simulados validam o **método**, não sustentam conclusões sobre nenhuma carteira real.

## 3. Regras de limpeza

1. **Duplicidades:** `id_contrato` único; duplicidade é erro de extração, investigar antes de remover.
2. **Domínios:** valores negativos em valor/parcela/renda → erro de cadastro (marcar ausente, não truncar silenciosamente); prazo fora de [1, 60] meses e taxa fora de faixa plausível do produto → verificar contra o catálogo do produto.
3. **Datas:** concessão posterior à extração, pagamento antes do desembolso, janela negativa → quarentena e registro.
4. **Renda zero/ausente:** comum no informal; `comprometimento` fica ausente (não infinito) e cria-se indicador `renda_ausente`. Nunca substituir renda ausente por zero no denominador.
5. **Categorias:** padronizar grafias, agregar categorias com < 1% da amostra ou < 30 eventos em "outro", com tabela de agregação versionada.
6. **Outliers contínuos:** winsorizar apenas para modelagem, nos percentis 0,5/99,5 do **treino**, registrando os limites; a base bruta permanece intacta. Valor de contrato atípico pode ser produto diferente — checar antes de winsorizar.
7. **Consistência Y:** `inadimplente_90_12m = 1` exige `dias_atraso_maximo ≥ 90` dentro da janela; divergência indica erro na construção do desfecho e bloqueia a análise até correção.

## 4. Imputação e dados faltantes

- Reportar completude **por variável e por safra**: variável que surge no meio do período não é "faltante aleatório", é mudança de cadastro — restringir o período de modelagem ou tratar como bloco separado.
- **Ausência estrutural:** `maior_atraso_previo_dias` ausente em primeiro contrato → categoria "sem histórico" + indicador; imputar a média fabricaria histórico para quem não tem.
- **Ausência informativa:** renda não declarada e score de birô não consultado provavelmente correlacionam com risco; manter indicador de ausência junto à imputação.
- **Estratégia padrão:** imputação simples (mediana do treino para contínuas, categoria própria para categóricas) + indicadores de ausência, por ser auditável em scorecard. Imputação múltipla é alternativa defensável para inferência de coeficientes, mas complica a aplicação prospectiva do escore; se usada, justificar e comparar.
- Toda imputação é ajustada no treino e reaplicada no teste/produção com os mesmos parâmetros salvos.

## 5. Auditoria de qualidade (checklist de entrega)

| Checagem | Critério de aceite |
|---|---|
| Fluxo de inclusão | Contagens reconciliadas: extraídos → janela completa → base de modelagem, com motivos de exclusão |
| Taxa-base por safra | Série mensal plotada; saltos investigados (política? extração? conjuntura?) |
| Completude | Tabela variável × safra; nenhuma X com > 40% de ausência sem decisão registrada |
| Vazamento | Nenhuma variável POS na lista de X; pré-processamento só no treino |
| Recorrência | % de contratos de tomadores repetidos e de grupo solidário reportados |
| Suporte | Distribuições treino vs. teste comparadas (PSI preliminar) antes de modelar |
| Privacidade | Base analítica sem nome/documento; chaves com hash; acesso e retenção conforme LGPD |
| Reprodutibilidade | Script único regenera todas as tabelas/figuras de `saidas/` a partir da base (ou da simulação) com semente fixa |

## 6. Formato e versionamento

Base analítica em formato tabular aberto (CSV/Parquet), uma linha por contrato, nomes de variáveis em `snake_case` conforme o dicionário acima, dicionário versionado junto ao código. Qualquer mudança de definição de Y ou de regra de limpeza gera nova versão do dicionário e rerun completo — números de versões diferentes não são comparáveis no texto do TCC.
