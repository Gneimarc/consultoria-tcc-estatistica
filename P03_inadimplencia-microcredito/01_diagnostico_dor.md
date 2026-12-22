# P03 — Inadimplência em microcrédito regional
## 01 · Diagnóstico da dor

**Código:** P03  
**Área temática:** risco de crédito / microfinanças regionais  
**Problema estatístico-operacional:** estimar, no momento da concessão, a probabilidade de inadimplência de um contrato de microcrédito, com calibração suficiente para precificação, provisionamento e definição de ponto de corte — e detectar quando esse modelo deixa de valer por mudança temporal da carteira (*drift*).

---

## 1. A dor real

Instituições de microcrédito regional operam com tíquetes baixos, margem estreita e clientela majoritariamente informal ou de baixa comprovação de renda. Nesse contexto, dois erros têm custos assimétricos e imediatos:

| Erro | Consequência operacional |
|---|---|
| Aprovar quem inadimple (falso negativo do risco) | Perda de principal, custo de cobrança desproporcional ao tíquete, deterioração do fundo rotativo |
| Recusar quem pagaria (falso positivo do risco) | Perda de receita, exclusão financeira do público-alvo, carteira concentrada nos mesmos perfis |

A dor típica do TCC nessa área não é "falta um algoritmo". É a combinação de quatro problemas:

1. **Definição instável de inadimplência.** Sem janela de performance e sem limiar de atraso fixos, cada extração da base gera uma taxa diferente e nenhum resultado é comparável.
2. **Carteira pequena e sazonal.** Safras mensais (*vintages*) de poucas centenas de contratos, com efeito de calendário (safra agrícola, festas de fim de ano, benefícios sociais) confundido com efeito de perfil do tomador.
3. **Mudança de política e de conjuntura.** Alteração de taxa, de prazo máximo ou de critério de agente de crédito muda a composição da carteira aprovada; um modelo treinado em um regime pode estar bem discriminando e mal calibrado no regime seguinte.
4. **Decisão sem probabilidade utilizável.** Um escore que apenas ordena (bom AUC) não sustenta ponto de corte, provisão nem preço. É a calibração — probabilidade prevista ≈ frequência observada — que viabiliza a decisão econômica.

O entregável estatístico, portanto, é um **scorecard auditável**: probabilidade calibrada, validação fora do tempo (*out-of-time*), monitoramento de estabilidade populacional e de calibração por safra, e regra de corte derivada de custo, não de convenção (0,50).

## 2. Variável resposta (Y)

Definição primária recomendada, a ser congelada antes de qualquer modelagem:

> **Y = 1** se o contrato atingir atraso ≥ 90 dias em qualquer momento dentro da **janela de performance de 12 meses** após a concessão; **Y = 0** caso contrário, desde que o contrato tenha sido observado por toda a janela.

Elementos que precisam constar explicitamente:

- **Limiar de atraso:** 90 dias é o padrão regulatório de operação vencida; análises de sensibilidade com 30 e 60 dias devem ser reportadas, porque em microcrédito o atraso de 30 dias já aciona cobrança intensiva e pode ser o desfecho operacionalmente relevante.
- **Janela de performance:** contratos concedidos há menos de 12 meses estão **censurados** — ainda não tiveram tempo de inadimplir. Incluí-los como Y = 0 subestima a taxa e enviesa coeficientes a favor das safras recentes. Regra: excluir da base de modelagem ou tratar com análise de sobrevivência (ver `02_plano_estatistico.md`).
- **Unidade de Y é o contrato**, não o tomador. Tomadores recorrentes geram múltiplos contratos correlacionados (ver §3).
- **Cura e renegociação:** contrato renegociado após atraso conta como Y = 1 na definição primária; a renegociação é evento posterior à concessão e não apaga o risco realizado. Declarar a regra evita "maquiagem" involuntária da taxa.
- **Perda dado o default (LGD) e exposição (EAD)** são desfechos secundários, não substitutos de Y. Se o TCC estimar perda esperada, PD × LGD × EAD deve ser decomposta, nunca modelada como um único número opaco.

Taxa-base esperada em microcrédito regional: tipicamente entre 4% e 15% para o limiar de 90 dias, conforme segmento (urbano/rural, individual/grupo solidário). Abaixo de ~3%, o problema vira classe rara e exige desenho amostral e métricas próprios; acima de ~20%, suspeitar de definição de Y contaminada por atraso operacional (boleto, feriado, falha de baixa).

## 3. Unidade amostral e estrutura de dependência

- **Unidade de análise:** contrato concedido (linha da base).
- **Agrupamentos que induzem correlação:** tomador (contratos repetidos), grupo solidário (aval cruzado — o default de um membro altera o comportamento dos demais), agente de crédito / agência / município (política local de seleção e cobrança), safra mensal (choque macro comum).
- **Consequência:** erros-padrão ingênuos são otimistas; validação aleatória simples vaza informação entre contratos do mesmo tomador e da mesma safra. A validação principal é **temporal** (treinar em safras antigas, testar em safras recentes), com checagem complementar agrupada por tomador.

## 4. Covariáveis candidatas (X) — somente informação disponível na concessão

Regra de ouro do scorecard de concessão (*application scorecard*): **só entra variável conhecida antes da decisão**. Qualquer variável gerada depois (parcelas pagas, dias de atraso corrente, contatos de cobrança, renegociação) é vazamento (*leakage*) e invalida o modelo para uso prospectivo.

| Bloco | Exemplos | Risco específico |
|---|---|---|
| Capacidade de pagamento | renda declarada, renda comprovada, comprometimento (parcela/renda), outras dívidas | Renda declarada de informal é ruidosa e estrategicamente inflada; razão parcela/renda costuma dominar os níveis isolados |
| Histórico | contratos anteriores na instituição, maior atraso prévio, tempo de relacionamento, consultas a birôs | Histórico interno só existe para recorrentes: ausência ≠ bom histórico (ver §5) |
| Contrato | valor, prazo, taxa, frequência de parcela, garantia/aval, finalidade | Valor e prazo são **escolhidos pela instituição** em função do risco percebido: coeficiente não é efeito causal |
| Tomador/empreendimento | idade do negócio, setor, formalização, tempo de residência, escolaridade | Variáveis protegidas ou proxies (sexo, raça, bairro) exigem auditoria de equidade e justificativa; ver LGPD em `02_plano_estatistico.md` |
| Contexto regional | município, distância à agência, safra/mês de concessão, indicadores locais | Mês de concessão captura sazonalidade e conjuntura; não deve virar "perfil" permanente no escore |

## 5. Armadilhas metodológicas comuns

1. **Viés de seleção / *reject inference*.** Só se observa Y de quem foi aprovado. O modelo aprende "risco entre aprovados pela política antiga", não risco populacional. Extrapolar o corte para perfis historicamente recusados sem declarar essa limitação é o erro conceitual mais frequente. Mitigações honestas: declarar o estimando condicional à aprovação; se houver dados de recusados, análise de sensibilidade com imputação de desfecho sob hipóteses explícitas — nunca como se fosse dado observado.
2. **Censura por janela incompleta** (ver §2): safras recentes parecem artificialmente boas e o modelo "aprende" que o tempo melhora o risco.
3. **Vazamento temporal:** variável de comportamento pós-concessão, ou padronização/imputação calculada na base inteira antes da divisão treino/teste.
4. **Validação aleatória em vez de temporal:** mistura safras, infla AUC/KS e esconde o *drift* — justamente o fenômeno que a operação precisa monitorar.
5. **Balancear a classe (SMOTE, *undersampling*) e depois interpretar a saída como probabilidade.** Reamostragem destrói a calibração; se usada para discriminação, exige recalibração na prevalência real antes de qualquer uso econômico.
6. **Otimizar acurácia com corte 0,50** em base com 8% de inadimplência: prever "todos pagam" já acerta 92% e não serve para nada. Acurácia não é métrica de scorecard.
7. **WOE/IV calculado na base inteira** e seleção de variáveis pelo IV do teste: seleção também vaza.
8. **Tratar agente/agência como efeito do tomador.** Se uma agência aprova pior, o escore pune o próximo cliente dela. Efeito de canal deve ser diagnosticado separadamente (efeito fixo/aleatório) antes de decidir se entra no escore.
9. **Ignorar calibração e *drift*:** AUC estável com intercepto deslocado significa provisão errada em todas as safras novas. Monitorar PSI do escore e das principais variáveis, taxa observada vs. prevista por safra e por faixa de escore.
10. **Causalidade indevida:** coeficiente de valor/prazo/taxa reflete a política de concessão vigente. Frases do tipo "aumentar o prazo causa inadimplência" não são sustentadas por esse desenho observacional.
11. **Colinearidade disfarçada:** renda, valor aprovado e parcela são quase determinísticos entre si; sem checagem (VIF, correlação, estabilidade de sinal entre safras), o scorecard fica instável e inexplicável para o comitê de crédito.
12. **Amostra pequena com muitas variáveis:** com, por exemplo, 180 eventos, um modelo com 40 parâmetros está sobreajustado por construção. Regra prática de planejamento: ≥ 10–20 eventos por parâmetro estimado, contando dummies e bins de WOE.

## 6. Perguntas que o diagnóstico deve responder antes da modelagem

- Qual é a taxa de inadimplência por safra nos últimos 24–36 meses, com janela completa? Há tendência, quebra ou sazonalidade?
- A política de concessão mudou no período (taxa, prazo, garantia, canal)? Em que datas?
- Qual o custo relativo estimado de aprovar um inadimplente vs. recusar um pagador? (Define o corte; sem isso, o corte é arbitrário.)
- Qual a proporção de recorrentes e de grupo solidário? A dependência é material?
- Quais variáveis existem de fato no cadastro de concessão, com que completude por safra? (Variável que passou a ser coletada em 2023 não pode treinar modelo de 2021.)

## 7. Critério de sucesso do projeto

O projeto é bem-sucedido se entregar: (i) definição de Y reproduzível e auditável; (ii) probabilidade com discriminação **e** calibração avaliadas fora do tempo; (iii) quantificação do *drift* entre safras com limiares de ação (recalibrar intercepto, reestimar, redesenhar); (iv) ponto de corte justificado por custo; e (v) limitações declaradas — em especial seleção de aprovados e censura. Um AUC alto sem esses itens é um resultado incompleto para fins de consultoria.
