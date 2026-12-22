# P05 — Efetividade de políticas públicas educacionais

## 1. Identificação do projeto

| Item | Descrição |
|---|---|
| Código | P05 |
| Área temática | Políticas públicas educacionais |
| Problema estatístico/operacional | Estimar o efeito causal de uma intervenção educacional sobre desempenho e fluxo escolar, separando o efeito da política de diferenças pré-existentes entre escolas e de choques comuns no tempo |
| Desenho de referência | Painel observacional escola–ano, com diferença em diferenças (DiD) e pareamento por escore de propensão como estratégia complementar |
| Estimando primário | Efeito médio do tratamento sobre os tratados (ATT) no período pós-intervenção |

## 2. A dor real

O problema típico não é “rodar uma regressão”. É responder, com defensibilidade perante banca e gestão pública, à pergunta: **as escolas que receberam a política melhoraram por causa dela, ou já eram diferentes e teriam melhorado de qualquer forma?**

Na prática, a dor aparece em quatro frentes simultâneas:

1. **Seleção não aleatória.** Programas educacionais costumam ser focalizados: escolas com pior desempenho prévio, maior vulnerabilidade socioeconômica ou pior infraestrutura têm maior probabilidade de adesão. Comparar médias pós-intervenção entre tratadas e não tratadas mistura efeito da política com desvantagem inicial — e pode até inverter o sinal da conclusão.
2. **Choques comuns e tendências.** Avaliações externas mudam de escala, há anos de disruption de calendário letivo, mudanças curriculares e recuperação pós-choque. Uma comparação antes–depois apenas nas tratadas atribui à política tudo o que mudou no tempo.
3. **Dados administrativos heterogêneos.** Bases de avaliação, censo escolar e registros de adesão têm chaves distintas, escolas que abrem, fecham, fundem-se ou mudam de código, anos sem avaliação censitária e indicadores compostos cuja fórmula muda entre edições. Sem auditoria de ligação (record linkage) e de comparabilidade temporal, o painel nasce enviesado.
4. **Pressão por um número único.** A gestão pede “quantos pontos a política gerou”. A resposta tecnicamente correta é um intervalo, condicionado a pressupostos não testáveis diretamente (tendências paralelas contrafactuais), com heterogeneidade por porte, rede e nível socioeconômico. Entregar só o coeficiente, sem diagnóstico, é indefensável.

O produto da consultoria, portanto, não é um coeficiente: é uma **cadeia auditável** — definição do estimando, construção do contrafactual, diagnósticos de pressupostos, estimativa com incerteza agrupada e análise de sensibilidade — que permite afirmar o que os dados sustentam e o que não sustentam.

## 3. Pergunta de pesquisa operacionalizada

> Entre escolas elegíveis, qual foi o efeito médio, sobre as escolas efetivamente tratadas, da exposição à política a partir do ano de implantação sobre (a) proficiência média padronizada e (b) taxa de aprovação, em relação ao cenário contrafactual de não exposição no mesmo período?

Desdobramentos obrigatórios antes de qualquer modelagem:

- **Definição de tratamento:** adesão formal, início efetivo das atividades ou dose (carga horária, cobertura de turmas)? As três definições geram estimandos distintos (intenção de tratar vs. efeito da exposição efetiva). Registrar a escolhida e a data de início por escola; se a entrada for escalonada entre anos, isso muda o estimador adequado (ver `02_plano_estatistico.md`).
- **Janela de análise:** quantos anos pré e pós? Mínimo recomendável de 3 períodos pré-tratamento para examinar pré-tendências; período de transição (ano de implantação parcial) deve ser tratado explicitamente — incluído, excluído ou modelado como exposição parcial — nunca silenciosamente.
- **População-alvo:** todas as escolas da rede, apenas elegíveis, apenas com oferta da etapa avaliada? Escolas sem turma na série avaliada não são “zero”; são fora do escopo.

## 4. Variável resposta (Y)

| Y | Natureza | Observações críticas |
|---|---|---|
| Proficiência média da escola na avaliação externa, padronizada (escore-z dentro de ano × etapa × componente) | Contínua | Padronizar dentro de cada edição remove mudanças de escala, mas também remove ganho absoluto comum; declarar que o efeito é em desvios-padrão relativos. Preferível à nota bruta quando há troca de matriz/escala. |
| Taxa de aprovação / distorção idade-série / abandono | Proporção em [0,1] | Denominador importa: escolas pequenas têm proporções ruidosas. Ponderar por matrículas ou modelar contagens; nunca tratar 3/4 e 300/400 como igualmente precisos. |
| Indicador composto tipo fluxo × desempenho | Contínua, fórmula administrativa | Só usar se a fórmula for estável na janela; decompor nos componentes, pois a política pode mover fluxo sem mover aprendizagem (ou vice-versa) e o composto esconde o mecanismo. |

Regra: **um Y primário pré-especificado** (recomendado: proficiência padronizada) e Y secundários declarados. Testar dezenas de desfechos e reportar só o significativo é multiplicidade não declarada.

## 5. Covariáveis (X) — e o que não controlar

Covariáveis entram por três motivos distintos, que não devem ser confundidos: (i) construir comparabilidade pré-tratamento (pareamento/ponderação); (ii) melhorar precisão; (iii) explorar heterogeneidade. Em todos os casos, **apenas variáveis pré-tratamento ou invariantes no tempo** podem entrar no ajuste causal principal.

| Bloco | Exemplos | Papel |
|---|---|---|
| Trajetória prévia | Proficiência média nos anos pré, tendência prévia (inclinação), taxa de aprovação pré | Mais importante preditor de seleção e de tendência futura; base do pareamento |
| Composição do alunado | Nível socioeconômico médio, % de alunos em vulnerabilidade, distorção idade-série prévia | Confundimento clássico de focalização |
| Porte e estrutura | Matrículas, alunos por turma, infraestrutura (biblioteca, laboratório, conectividade), turno integral prévio | Seleção e capacidade de implementação |
| Corpo docente prévio | % com formação na área, rotatividade prévia, vínculo | Confundimento e heterogeneidade |
| Contexto territorial | Porte do município, rede (municipal/estadual), região, urbanidade | Choques locais e regras de adesão |
| **Não controlar (pós-tratamento)** | Frequência após a política, formação docente ofertada pelo programa, gasto executado do programa, evasão pós | São mediadores ou consequências do tratamento; controlar bloqueia parte do efeito (“viés do mau controle”) ou abre colisão |

## 6. Unidade amostral e estrutura dos dados

- **Unidade de análise:** escola × ano (painel). Se a política é municipal, a unidade de atribuição é o município, mesmo que a observação seja a escola — isso determina o nível de agrupamento dos erros-padrão.
- **Unidade de atribuição vs. observação:** declarar ambas. Inferência agrupada no nível da atribuição; agrupar só na escola quando a adesão é municipal subestima a incerteza.
- **Painel desbalanceado:** escolas entram/saem por abertura, fechamento, mudança de oferta. Distinguir atrito (fechamento, que pode ser efeito da política ou da focalização) de ausência estrutural (sem a etapa). Reportar fluxo de escolas por ano e por grupo.
- **Dependência:** observações da mesma escola ao longo do tempo são correlacionadas; escolas do mesmo município compartilham choques. Independência entre linhas da planilha é uma ficção que invalida p-valores ingênuos.

## 7. Armadilhas metodológicas comuns

| Armadilha | Consequência | Antídoto |
|---|---|---|
| Comparar só o pós entre tratadas e controle | Viés de seleção; sinal pode inverter | DiD/pareamento sobre trajetória prévia |
| Antes–depois só nas tratadas | Atribui choques comuns à política | Grupo de comparação contemporâneo |
| Regressão à média: focalizar piores escolas e celebrar a “recuperação” | Ganho espúrio mesmo sem efeito | Contrafactual com escolas igualmente baixas no pré; examinar pré-tendências |
| Controlar mediadores pós-tratamento | Efeito subestimado ou distorcido | Ajuste só com pré-tratamento |
| DiD de dois períodos com entrada escalonada e efeitos heterogêneos, via efeitos fixos bidirecionais ingênuos | Média ponderada com pesos negativos; estimativa pode ter sinal errado | Estimadores robustos a escalonamento / coortes de adoção; declarar a estrutura de adoção |
| Parear só em nível, ignorando tendência prévia | Grupos parecidos no nível, divergentes na trajetória | Incluir nível **e** inclinação prévia no pareamento; balanceamento reportado |
| Extrapolação fora do suporte comum | Comparação com escolas sem par comparável | Restringir ao suporte comum e declarar quantas tratadas foram excluídas (o estimando muda) |
| Transbordamento (spillover): controle vizinha adota práticas da tratada | Efeito atenuado | Definir exposição geográfica/rede; sensibilidade excluindo controles próximas |
| Mudança de escala da avaliação tratada como ganho real | Efeito fictício de ano | Padronização por edição; efeitos fixos de ano |
| Ponderação ignorada: escola de 30 alunos = escola de 1.500 | Estimando ambíguo (efeito por escola vs. por aluno) | Declarar o alvo; reportar com e sem peso por matrículas |
| “Significativo” sem magnitude educacional | Decisão pública baseada em p-valor | Efeito em DP e em pontos da escala, com IC, comparado a referências de ganho anual típico |
| Multiplicidade de desfechos/subgrupos sem declaração | Falsos positivos | Pré-especificação; ajuste ou leitura exploratória explícita |

## 8. Critério de sucesso do projeto

O trabalho está pronto quando um leitor externo consegue, sem perguntar a ninguém: (1) reconstruir quem foi tratado, quando e segundo qual definição; (2) ver o contrafactual construído e seus diagnósticos (pré-tendências, balanceamento, suporte comum); (3) ler o efeito com intervalo de confiança agrupado e sua interpretação em unidades substantivas; e (4) saber sob quais violações plausíveis a conclusão mudaria.
