# P04 — Atrasos e sinistralidade em logística urbana / última milha
## 03 · Estrutura de dados

Granularidade principal: **uma linha por tentativa de entrega**. Tabelas auxiliares (rota-dia, calendário/clima, ocorrências) ligam-se por chaves pseudonimizadas. Endereço exato e documento do destinatário não pertencem à base analítica — zona/CEP agregado basta.

---

## 1. Dicionário de variáveis sugerido

Papel: **Y** = resposta · **X** = preditora (pré-saída, salvo declaração) · **ID** = chave/agrupamento · **EXP** = exposição · **POS** = pós-entrega (proibida como X no modelo pré-saída).

| Variável | Tipo | Descrição | Papel |
|---|---|---|---|
| `id_tentativa` | texto (hash) | Identificador da tentativa de entrega | ID |
| `id_pedido` | texto (hash) | Pedido (liga reentregas do mesmo pedido) | ID |
| `id_rota_dia` | texto (hash) | Rota executada em um dia por um veículo (agrupamento-chave) | ID |
| `id_rota` | texto (hash) | Rota fixa/zona de entrega recorrente | ID |
| `id_condutor` | texto (hash) | Condutor/entregador pseudonimizado | ID |
| `id_cd` | categórica | Centro de distribuição de origem | ID/X |
| `data_entrega` | data | Data da tentativa | ID |
| `atraso_min` | contínua (com sinal) | Minutos após o fim da janela prometida; negativo = antecipação | **Y1** |
| `atraso_pos_min` | contínua ≥ 0 | `max(0, atraso_min)` para modelos de magnitude | Y1 |
| `fora_sla` | binária | 1 se atraso acima do limiar contratual (declarar o limiar) | Y1 bin. |
| `entrega_realizada` | binária | 1 se entregue na tentativa; 0 = insucesso | Y conc. |
| `motivo_insucesso` | categórica | Ausente, endereço incorreto, recusa, acesso negado, outro | POS/AUD |
| `n_tentativa` | inteira ≥ 1 | 1ª, 2ª, 3ª tentativa do pedido | X |
| `sinistro` | binária | 1 se avaria/extravio/roubo/dano com registro | **Y2** |
| `tipo_sinistro` | categórica | Avaria, extravio, roubo/furto, dano, outro | Y2/AUD |
| `custo_sinistro_brl` | contínua ≥ 0 | Custo/indenização dado sinistro (severidade) | Y2 sev. |
| `janela_inicio` / `janela_fim` | hora | Janela prometida ao cliente | X |
| `largura_janela_min` | inteira > 0 | Largura da janela prometida | X |
| `turno` | categórica | Manhã, tarde, noite | X |
| `hora_saida_cd` | hora | Saída do veículo do CD | X |
| `posicao_parada` | inteira ≥ 1 | Ordem da parada na sequência planejada | X |
| `n_paradas_rota` | inteira | Paradas planejadas da rota-dia | X/EXP |
| `km_planejados_rota` | contínua > 0 | Distância planejada da rota | X/EXP |
| `distancia_cd_zona_km` | contínua ≥ 0 | Distância do CD à zona de entrega | X |
| `densidade_paradas_km` | contínua | n_paradas / km planejados (derivada) | X |
| `tipo_zona` | categórica | Centro, residencial, periferia, condomínio, comercial/industrial | X |
| `peso_kg` / `volume_l` | contínua > 0 | Peso e volume do volume entregue | X |
| `fragil` | binária | Carga classificada como frágil | X |
| `valor_declarado_brl` | contínua ≥ 0 | Valor da mercadoria (risco de roubo/severidade) | X |
| `tipo_veiculo` | categórica | Moto, utilitário, caminhão leve, bicicleta etc. | X |
| `terceirizado` | binária | Execução por parceiro terceirizado | X |
| `dia_semana` | categórica | Segunda–domingo | X |
| `feriado` | binária | Feriado local/nacional na data | X |
| `semana_pico` | binária | Semana de pico de varejo pré-definida no calendário | X |
| `chuva_mm_dia_zona` | contínua ≥ 0 | Precipitação do dia na zona/cidade | X* |
| `indice_congestionamento` | contínua | Indicador de trânsito do turno/zona | X* |
| `taxa_insucesso_previa_zona` | contínua [0,1] | Histórico passado da zona (só dados anteriores à data) | X |
| `tempo_carregamento_min` | contínua ≥ 0 | Tempo de carregamento/separação no CD | X |
| `hora_entrega_real` | hora | Carimbo da baixa de entrega | POS |
| `avaliacao_cliente` | ordinal | Avaliação pós-entrega | POS |
| `km_realizados_rota` | contínua | Distância efetivamente percorrida | POS |

\* Clima/trânsito **realizados** servem ao modelo explicativo; no modelo preditivo pré-saída, usar previsão disponível no planejamento e declarar a troca.

## 2. Fontes de dados

**Primárias (esperadas no TCC):** TMS/roteirizador (planejado: rota, sequência, janela, paradas), aplicativo de entrega/prova de entrega (realizado: carimbos, insucesso, foto/assinatura como metadado), WMS do CD (separação/carregamento), sistema de ocorrências/seguradora (sinistro e custo). A ligação planejado × realizado por `id_tentativa`/`id_rota_dia` é o coração da base; taxa de ligação deve ser reportada.

**Públicas complementares:**

- INMET / estações meteorológicas municipais — precipitação diária/horária por estação; ligar pela estação mais próxima da zona, registrando distância e falhas.
- Calendário oficial de feriados (nacional/estadual/municipal) e datas de pico do varejo definidas a priori.
- IBGE — malha e indicadores por setor/bairro para caracterizar tipo de zona, sem endereço individual.
- Dados abertos de trânsito/transporte municipal, quando existirem, para índice de congestionamento por corredor/turno.
- Referências setoriais públicas de custo de última milha e sinistralidade apenas como ordem de grandeza na Discussão, com definição comparada — nunca como substituto da taxa própria.

**Simulação (sem acesso à base real):** gerar entregas com efeitos conhecidos de condutor, rota, CD, sazonalidade semanal/anual, chuva, janela e carga; cauda lognormal e contaminação por outliers operacionais; sinistro raro dependente de zona/horário/valor. O roteiro `04_roteiro_analise.py` implementa esse processo com semente fixa para validar método (recuperação de componentes de variância, robustez, validação temporal/agrupada) — sem sustentar conclusão sobre operação real alguma.

## 3. Regras de limpeza

1. **Carimbos de tempo:** entrega antes da saída do CD, atraso < −12 h ou > 72 h, baixas em lote (dezenas de entregas no mesmo minuto pelo mesmo condutor) → flag de qualidade; classificar como erro provável vs. evento real com regra escrita e contagens.
2. **Duplicidades:** `id_tentativa` único; mesmo pedido/endereço/minuto repetido é duplicidade de sincronização até prova em contrário.
3. **Domínios:** peso/volume/valor negativos ou zero em carga física, janela com fim ≤ início, km planejados = 0 com paradas > 0 → quarentena registrada.
4. **Insucessos:** nunca apagar; `atraso_min` de insucesso é ausente por definição (não zero, não máximo) e a taxa de insucesso é analisada em paralelo.
5. **Sinistro sem custo / custo sem sinistro:** inconsistência de registro; severidade ausente não é custo zero.
6. **Categorias:** padronizar motivos de insucesso e tipos de zona; agregar categorias raras com tabela versionada; CD/rota/condutor com exposição mínima para qualquer comparação (ex.: ≥ 200 entregas no período).
7. **Outliers contínuos:** flag por regra robusta dentro de segmento (ex.: MAD por tipo de zona/turno), classificação erro × evento, e análise de sensibilidade — exclusão automática global é proibida neste projeto.

## 4. Imputação e dados faltantes

- Completude reportada **por CD e por mês**: ausência concentrada é problema de processo/registro, e imputar por cima esconde a quebra.
- `valor_declarado_brl` ausente pode significar embarcar sem declaração (risco diferente): indicador de ausência + imputação mediana do treino por tipo de carga, ou categoria "não declarado" em versão segmentada.
- Clima ausente por falha de estação: interpolar da estação vizinha/dia adjacente com flag; se a falha coincide com temporal (ausência informativa), declarar e testar sensibilidade sem a variável.
- Histórico de zona para zona nova: ausência estrutural → valor neutro do treino + indicador "zona nova"; nunca usar histórico calculado com dados futuros.
- Toda imputação ajustada no treino (ou só com passado) e reaplicada ao teste.

## 5. Auditoria de qualidade (checklist de entrega)

| Checagem | Critério de aceite |
|---|---|
| Ligação planejado × realizado | % de tentativas ligadas por CD/mês; perdas investigadas |
| Fluxo de inclusão | Tentativas extraídas → analisadas, com motivos (insucesso mantido e contado) |
| Qualidade de timestamp | % de baixas em lote e de carimbos impossíveis, por CD |
| Definições congeladas | Janela, SLA, insucesso, sinistro e exposição idênticos em código e texto; mudanças de processo datadas |
| Exposição | Denominadores (entregas, km, valor) disponíveis para toda taxa comparada |
| Agrupamento | Nº de rota-dias, condutores, rotas e entregas por grupo reportados |
| Vazamento | Nenhuma variável POS como X pré-saída; históricos só com passado |
| Privacidade | Sem endereço/documento; condutor pseudonimizado; ranking interno com finalidade declarada |
| Reprodutibilidade | Script único regenera `saidas/` com semente fixa |

## 6. Formato e versionamento

Base analítica tabular (CSV/Parquet), uma linha por tentativa, variáveis em `snake_case` conforme o dicionário, mais tabelas auxiliares de calendário/clima e de rota-dia quando necessário. Mudança de definição ou de regra de limpeza gera nova versão do dicionário e rerun completo; números de versões distintas não se misturam no texto.
