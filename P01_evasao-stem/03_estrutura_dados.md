# P01 — Estrutura de dados: evasão em cursos STEM

## 1. Formatos de trabalho

O projeto usa duas tabelas ligadas por um identificador anonimizado de estudante:

1. **`estudantes`** — uma linha por ingressante: características de ingresso, curso, coorte e desfecho resumido (tempo até evento/censura e tipo de saída).
2. **`pessoa_periodo`** — uma linha por estudante-semestre em risco: semestre, indicador de evento naquele semestre e covariáveis defasadas. É a tabela de modelagem do hazard discreto.

Nenhum identificador direto (nome, documento, matrícula real) entra nas tabelas de análise. O vínculo entre identidade e código anonimizado, se existir, fica fora do ambiente de análise, sob responsabilidade da instituição detentora dos dados.

## 2. Dicionário de variáveis sugerido

### 2.1 Tabela `estudantes`

| Variável | Tipo | Descrição | Papel |
|---|---|---|---|
| `id_estudante` | texto (código) | Identificador anonimizado, estável entre tabelas | Chave |
| `coorte` | inteiro (ano) | Ano de ingresso | Estrato / validação temporal |
| `curso_codigo` | categórica | Curso STEM de ingresso (código, sem rótulo identificável se houver poucos alunos) | Estrato / cluster |
| `turno` | categórica | Diurno / noturno | X (fixa) |
| `via_ingresso` | categórica | Ampla concorrência, cotas, transferência, outra via declarada | X (fixa) |
| `idade_ingresso` | numérica (anos) | Idade no semestre de ingresso | X (fixa) |
| `intervalo_ensino_medio` | numérica (anos) | Anos entre conclusão do ensino médio e ingresso | X (fixa) |
| `escore_ingresso` | numérica | Desempenho no processo seletivo, padronizado dentro de coorte e curso | X (fixa) |
| `distancia_km` | numérica | Distância residência–campus no ingresso | X (fixa) |
| `horas_trabalho_base` | numérica (h/semana) | Trabalho remunerado declarado no ingresso | X (fixa, versão basal) |
| `nota_calculo1` | numérica (0–10) | Nota final em Cálculo I, primeira tentativa | X (desempenho inicial) |
| `nota_fisica1` | numérica (0–10) | Nota final em Física I, primeira tentativa | X (desempenho inicial) |
| `coef_1sem` | numérica (0–10) | Coeficiente de rendimento do 1º semestre | X (desempenho inicial) |
| `reprovacoes_1ano` | contagem | Disciplinas reprovadas nos dois primeiros semestres | X (desempenho inicial) |
| `tempo_evento` | inteiro (semestres) | Semestres até evasão, formatura, transferência ou censura | Y (tempo) |
| `tipo_saida` | categórica | `evasao`, `formatura`, `transferencia`, `censurado` | Y (tipo) |
| `evasao_ate_4sem` | binária / ausente | Evasão até o 4º semestre; ausente se seguimento < 4 semestres sem evento | Y secundária |

### 2.2 Tabela `pessoa_periodo`

| Variável | Tipo | Descrição | Papel |
|---|---|---|---|
| `id_estudante` | texto (código) | Chave de ligação | Chave |
| `semestre` | inteiro (1, 2, 3, …) | Semestre de risco corrente | Tempo discreto |
| `evento` | binária | 1 se a evasão ocorre neste semestre; 0 caso contrário | Y (hazard) |
| `reprov_acum_defasada` | contagem | Reprovações acumuladas até o semestre anterior | X (variável no tempo) |
| `creditos_sem_anterior` | numérica | Créditos concluídos no semestre anterior | X (variável no tempo) |
| `horas_trabalho` | numérica (h/semana) | Trabalho declarado no início do semestre corrente | X (variável no tempo) |
| `apoio_sem_anterior` | binária | Participação em monitoria/tutoria no semestre anterior | X (variável no tempo) |
| `bolsa_auxilio` | binária | Recebimento de bolsa/auxílio vigente no início do semestre | X (variável no tempo) |
| `trancamento_previo` | binária | Já trancou alguma vez antes do semestre corrente | X (variável no tempo) |
| `carga_horaria_semestre` | numérica (h) | Carga horária matriculada no semestre corrente | X (variável no tempo) |

Regra estrutural: toda covariável variável no tempo em `pessoa_periodo` é medida **antes** do semestre de risco ou no seu início. Nenhuma coluna pode ser calculada usando informação do semestre do evento ou posterior.

## 3. Fontes públicas ou simuláveis

| Fonte | O que oferece | Limitação para este projeto |
|---|---|---|
| Microdados do Censo da Educação Superior (órgão federal de estatísticas educacionais) | Matrículas, ingressos, concluintes e situação do estudante por curso/instituição, em painéis anuais | Identificação longitudinal individual é restrita/anonimizada; granularidade anual, não semestral; poucas covariáveis de trajetória |
| Dados abertos institucionais (portal de transparência da própria instituição, quando existir) | Ingresso, matrícula por período, formatura por curso | Varia muito entre instituições; raramente traz desempenho por disciplina |
| Base administrativa interna (secretaria acadêmica), com autorização formal | Histórico semestral completo: notas, reprovações, trancamentos, apoios | Exige termo de uso, anonimização e aprovação ética quando aplicável; é a única fonte que sustenta o desenho completo |
| Simulação calibrada (usada no roteiro `04_roteiro_analise.py`) | Coortes sintéticas com censura, desbalanceamento e correlação entre indicadores de desempenho em magnitudes realistas | Não sustenta conclusão substantiva; serve para validar código, tabelas e figuras antes do acesso à base real |

Estratégia recomendada: desenvolver e testar todo o pipeline na simulação; ao receber a base real, mapear colunas para este dicionário e rodar o mesmo script. Se só houver fonte pública agregada, o escopo do TCC deve ser rebaixado explicitamente para análise ecológica por curso/coorte — sem fingir análise individual.

## 4. Regras de limpeza

1. **Unicidade:** um registro por estudante em `estudantes`; duplicidades resolvidas pela regra documentada (manter ingresso mais antigo no curso; reingressos viram nova coorte apenas se declarado).
2. **Sequência temporal:** semestres de matrícula devem ser contíguos ou explicados por trancamento; buracos sem registro são investigados antes de virarem "evasão".
3. **Definição do evento aplicada por código**, não por campo pronto da base: primeiro semestre sem matrícula ativa e sem formatura, sem retorno nos dois semestres seguintes. O campo administrativo de "situação" é conferido contra essa regra e divergências são quantificadas.
4. **Faixas plausíveis:** notas fora de 0–10, idades de ingresso fora de 15–80, horas de trabalho acima de 60/semana e distâncias negativas são sinalizadas, conferidas na origem e corrigidas ou marcadas como ausentes — nunca truncadas silenciosamente.
5. **Categorias raras:** cursos ou vias de ingresso com menos de 30 estudantes ou menos de 5 eventos são agrupados por regra prévia (afinidade de área) ou excluídos da estratificação, com registro.
6. **Consistência do desfecho:** `tempo_evento` nunca menor que 1; quem se forma não pode ter evento de evasão anterior sem retorno documentado; censura só no fim da janela ou na formatura/transferência.
7. **Sem exclusão por desfecho:** nenhum estudante é removido por ter evadido "cedo demais" ou por trajetória atípica sem regra pré-registrada e análise de sensibilidade correspondente.

## 5. Dados faltantes e imputação

- **Quantificar primeiro:** proporção de ausência por variável, coorte e curso, e comparação de perfil entre registros completos e incompletos. Ausência concentrada (por exemplo, horas de trabalho só coletadas em algumas coortes) muda o desenho, não só a técnica.
- **Ausência estrutural não é ausência comum:** nota de Física I de quem evadiu antes de cursá-la não deve ser imputada como se existisse; nesse caso, o modelo de risco dos primeiros semestres usa só informação de ingresso, e indicadores de desempenho inicial entram a partir do semestre em que existem (modelo em dois estágios de informação, declarado no texto).
- **Imputação múltipla** (quando a ausência for plausivelmente ao acaso condicional ao observado): pelo menos 20 imputações, incluindo o desfecho e o tempo de seguimento no modelo de imputação, combinando estimativas pelas regras usuais de variância entre/dentro de imputações. Imputação única pela média/mediana é proibida como análise principal.
- **Sensibilidade obrigatória:** análise de casos completos ao lado da imputada; divergência substantiva entre elas é reportada e discutida, não escolhida pelo resultado mais conveniente.
- **Variáveis com ausência acima de ~40%** ou ausência fortemente ligada ao desfecho são candidatas a sair do modelo principal e entrar apenas em sensibilidade, com justificativa registrada.

## 6. Auditoria de qualidade

Checklist executado e arquivado a cada extração da base:

| Verificação | Critério de aceite |
|---|---|
| Contagens por coorte e curso vs. totais oficiais da fonte | Divergência explicada e < 1% ou investigada |
| Taxa de evasão acumulada por coorte (curva produto-limite) | Ordens de grandeza plausíveis; saltos entre coortes vizinhas investigados (mudança de regra? de grade?) |
| Proporção de censura por coorte | Crescente nas coortes recentes, como esperado pelo desenho |
| Correlações entre indicadores de desempenho | Esperadas entre 0,4 e 0,8; valor próximo de 1 indica duplicidade de campo |
| VIF do modelo principal | Reportado; ação registrada se > 5 |
| Registros com sequência temporal impossível | Zero após limpeza, com log das correções |
| Reprodutibilidade | Script roda do zero e regenera todas as tabelas/figuras de `saidas/` com a mesma semente |

## 7. Privacidade e uso responsável

- Análise apenas com códigos anonimizados; tabelas finais suprimem células com menos de 5 estudantes.
- Resultados são reportados em nível de grupo e de condição modificável (turno, apoio, carga de trabalho), nunca como lista nominal de "prováveis evadidos".
- Se o modelo for usado para priorizar acompanhamento, o texto do TCC declara finalidade de apoio, revisão humana da sinalização e monitoramento de desempenho por subgrupos para detectar viés contra grupos específicos.
