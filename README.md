# Consultoria de Ciência de Dados e Estatística Aplicada a TCCs

Estrutura de trabalho para consultoria estatística em trabalhos de conclusão de
curso e pesquisas aplicadas: diagnóstico do problema, plano estatístico
auditável, estrutura de dados documentada, roteiro de análise reproduzível e
entregável traduzido para a redação acadêmica.

Cada projeto é identificado apenas por código, área temática e problema
estatístico/operacional. Nenhum projeto referencia pessoas.

## Princípios de trabalho

1. **Pergunta antes do modelo.** A variável resposta (Y), a unidade amostral e
   o desenho (observacional ou experimental) são definidos antes de qualquer
   técnica.
2. **Reprodutibilidade.** Semente fixa, versões registradas, dados simuláveis
   quando a base real não pode ser compartilhada, e roteiro executável de
   ponta a ponta.
3. **Validação adequada à estrutura.** Validação cruzada estratificada,
   agrupada ou temporal conforme a dependência dos dados — nunca divisão
   aleatória por padrão.
4. **Incerteza declarada.** Intervalos de confiança/previsão, pressupostos
   verificados e limitações escritas no entregável.
5. **Interpretação substantiva.** Efeito, magnitude e relevância prática
   acompanham qualquer métrica de desempenho; acurácia isolada não conclui.

## Padrão de nomenclatura

- Pasta do projeto: `PNN_<tema-em-kebab-case>/` (ex.: `P01_evasao-stem/`).
- Arquivos numerados na ordem do fluxo de consultoria:
  - `01_diagnostico_dor.md` — dor, Y, X, unidade amostral, armadilhas.
  - `02_plano_estatistico.md` — desenho, hipóteses, modelos, métricas,
    pressupostos, incerteza/viés.
  - `03_estrutura_dados.md` — dicionário de variáveis, fontes, limpeza,
    imputação, auditoria de qualidade.
  - `04_roteiro_analise.py` — esqueleto executável (EDA, pressupostos,
    modelagem, exportação de tabelas/figuras em `saidas/`).
  - `05_entregavel_consultoria.md` — tradução para Metodologia, Resultados e
    Discussão.
- Saídas geradas pelo roteiro ficam em `saidas/` dentro de cada projeto e não
  são versionadas como fonte.

## Árvore de diretórios

```
consultoria-tcc-estatistica/
├── README.md
├── matriz_projetos.csv
├── P01_evasao-stem/
│   ├── 01_diagnostico_dor.md
│   ├── 02_plano_estatistico.md
│   ├── 03_estrutura_dados.md
│   ├── 04_roteiro_analise.py
│   └── 05_entregavel_consultoria.md
├── P02_triagem-hospitalar/
│   └── (mesmos 5 arquivos)
├── P03_inadimplencia-microcredito/
│   └── (mesmos 5 arquivos)
├── P04_logistica-ultima-milha/
│   └── (mesmos 5 arquivos)
├── P05_politicas-educacionais/
│   └── (mesmos 5 arquivos)
├── P06_demanda-energetica/
│   └── (mesmos 5 arquivos)
├── P07_churn-assinaturas/
│   └── (mesmos 5 arquivos)
├── P08_fraudes-ecommerce/
│   └── (mesmos 5 arquivos)
├── P09_qualidade-industrial/
│   └── (mesmos 5 arquivos)
└── P10_sentimento-debates/
    └── (mesmos 5 arquivos)
```

## Matriz de projetos

A tabela consolidada está em `matriz_projetos.csv`, com as colunas
`id_projeto`, `area`, `dor_principal`, `tipo_problema`,
`abordagem_estatistica` e `risco_metodologico`.

| ID | Área | Tipo de problema |
|----|------|------------------|
| P01 | Educação superior | Classificação / sobrevivência |
| P02 | Saúde hospitalar | Regressão quantílica / filas |
| P03 | Finanças / microcrédito | Classificação / scorecard |
| P04 | Logística urbana | Regressão / modelos mistos |
| P05 | Políticas públicas educacionais | Inferência causal |
| P06 | Energia | Séries temporais |
| P07 | Assinaturas digitais | Sobrevivência |
| P08 | E-commerce | Classificação / anomalia |
| P09 | Indústria / qualidade | CEP / ANOVA |
| P10 | NLP / debates públicos | NLP / clusterização |

## Checklist de reprodutibilidade

- [ ] Semente aleatória fixa e registrada no roteiro.
- [ ] Versões de Python e bibliotecas registradas (`pip freeze` ou equivalente).
- [ ] Origem dos dados documentada em `03_estrutura_dados.md` (fonte pública,
      base institucional anonimizada ou simulação com parâmetros declarados).
- [ ] Roteiro executável de ponta a ponta sem intervenção manual.
- [ ] Tabelas e figuras exportadas por código para `saidas/`, nunca editadas
      manualmente.
- [ ] Decisões de limpeza e exclusão registradas com critério e contagem.

## Checklist de auditoria de dados

- [ ] Dicionário de variáveis conferido contra a base (nome, tipo, domínio).
- [ ] Duplicidades verificadas na chave da unidade amostral.
- [ ] Valores fora do domínio e códigos de ausência (ex.: 999, -1) tratados
      explicitamente.
- [ ] Faltantes quantificados por variável e mecanismo avaliado antes da
      imputação.
- [ ] Vazamento temporal/de desfecho verificado: nenhuma covariável usa
      informação posterior ao evento estudado.
- [ ] Desbalanceamento, censura e agrupamento (turma, rota, unidade)
      identificados e refletidos na validação.
- [ ] Dados pessoais removidos ou anonimizados antes da análise.
