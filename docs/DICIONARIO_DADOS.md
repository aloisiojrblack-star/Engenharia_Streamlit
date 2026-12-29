# Dicionário de dados

## Convenções gerais

- IDs são textos estáveis (`OS00001`, `CTR001`, `EQ001`).
- Datas são gravadas como datas no Excel e convertidas com `pandas.to_datetime`.
- Valores monetários são números, sem símbolo na célula; a formatação é aplicada separadamente.
- Percentuais são decimais: `0,25` representa 25%.
- Campos ausentes permanecem vazios; não são convertidos em zero sem regra explícita.
- Toda identidade é fictícia. `example.com` é o único domínio aceito para e-mails.

## Abas

### LEIA-ME

Resumo humano da finalidade, período, segurança, limites e versão. Não é carregada pela aplicação.

### Parametros

| Campo | Tipo | Descrição |
|---|---|---|
| `parametro` | texto | chave estável da premissa |
| `valor` | texto/número | valor versionado |
| `descricao` | texto | interpretação e limite |
| `fonte` | texto | origem da premissa |

Contém datas de corte, taxas gerais, URLs oficiais e o marcador de dados fictícios.

### Equipes

Chave: `equipe_id`.

Principais campos: `equipe`, `especialidade`, `gestor_ficticio`, `centro_custo`, `ativa`.

### Colaboradores

`cargo` identifica a ocupação fictícia e `data_admissao` registra o início do contrato. Os dois campos também constam em `Membros_Obras`. Use a `funcao` dos membros para verificar a cobertura técnica do canteiro.

Chave: `colaborador_id`. Relaciona-se a `Equipes.equipe_id`.

Principais campos: `nome_ficticio`, `cargo`, `funcao`, `data_admissao`, `salario_mensal`, `grupo_escala`, `turno`, `email_ficticio`, `ativo`.

`grupo_escala` varia de 0 a 6 e define o par rotativo de folgas na demonstração.

### Ferias_5x2

Uma linha por parcela gozada. `pessoa_id` referencia `Colaboradores` ou `Membros_Obras`. `inicio_aquisitivo`, `fim_aquisitivo`, `disponivel_desde` e `prazo_concessivo` descrevem o ciclo. `dias_direito`, `dias_gozo`, `dias_abono`, `parcela` e `fracionamento_aceito` detalham o cenário. `data_inicio` e `data_fim` são inclusivas.

### Ocorrencias_5x2

Usa o mesmo vínculo e registra `tipo`, `data_inicio` e `data_fim`, com as duas datas inclusivas. Os registros fictícios demonstram licença-maternidade, afastamento por doença, afastamento por acidente e treinamento admissional.

### Contratos

Chave: `contrato_id`.

Principais campos: `cliente_ficticio`, `segmento`, `objeto`, `data_inicio`, `data_fim`, `gestor_contrato`, `tipo_contrato`, `valor_referencia`, `margem_meta_pct`, `status`.

### Ativos

Chave: `ativo_id`. Relaciona-se a `Contratos.contrato_id`.

| Grupo | Campos |
|---|---|
| identificação | `equipamento_ficticio`, `familia`, `fabricante_ficticio`, `modelo_ficticio` |
| localização | `unidade_ficticia`, `municipio_ficticio` |
| criticidade | `impacto_falha`, `redundancia`, `tempo_reposicao_dias`, `pontuacao_criticidade`, `criticidade` |
| operação | `horas_programadas_dia`, `horimetro_atual`, `status` |
| preventiva | `intervalo_preventivo_horas`, `proxima_preventiva_data`, `proxima_janela_parada` |

Todos os nomes, fabricantes, modelos e locais são fictícios.

### Ordens_Servico

Chave: `os_id`. Relaciona-se a `Contratos.contrato_id` e `Equipes.equipe_id`.

| Grupo | Campos |
|---|---|
| identificação | `os_id`, `contrato_id`, `equipe_id`, `ativo_id` |
| classificação | `atividade`, `status`, `prioridade`, `origem` |
| prazo | `data_abertura`, `data_prevista`, `data_conclusao` |
| esforço | `horas_planejadas`, `horas_realizadas` |
| financeiro | `custo_mao_obra`, `custo_materiais`, `custo_terceiros`, `receita_os` |
| qualidade | `retrabalho`, `municipio_ficticio` |
| execução e aceite | `tecnico_ficticio`, `motivo_bloqueio`, `aceite_status`, `data_aceite` |

Margem da OS = `receita_os - custo_mao_obra - custo_materiais - custo_terceiros`.

### Eventos_Manutencao

Chave: `evento_id`. Relaciona-se a `Ativos.ativo_id` e `Ordens_Servico.os_id`.

Cada linha representa uma intervenção preventiva ou corretiva. Campos principais:

- falha: `componente`, `modo_falha`, `os_origem_reincidencia`;
- planejamento: `gatilho_preventivo`, `data_prevista`, `horimetro_previsto`, `ciclos_previstos`;
- execução: `data_inicio`, `data_fim`, `horimetro_evento`, `ciclos_evento`, `status`;
- tempo: `horas_parada`, `horas_reparo_ativo`, `horas_espera_peca`, `horas_liberacao_cliente`, `horas_deslocamento`;
- custo: `custo_mao_obra`, `custo_pecas`, `custo_externo`.

### Eventos_Status_OS

Chave `evento_status_id`. Cada linha registra uma mudança de status ou a última situação observada de uma OS fictícia. Os campos são `os_id`, `data_status`, `status` e `evento`.

A abertura e a conclusão vêm da OS. O último dia da base contém a posição dos casos ainda em andamento. A OS de demonstração P093 acrescenta primeira conclusão e reabertura antes da conclusão final.

### Leituras_Ativos

Chave: `leitura_id`. Uma linha por ativo e mês.

Campos: `mes_referencia`, `horas_programadas`, `horas_operadas`, `ciclos_realizados`, `leitura_valida`, `origem_leitura`, `observacao`.

Leituras ausentes são mantidas como ausentes e contabilizadas nos indicadores; não são convertidas em zero de operação.

### Instalacoes

Chave: `instalacao_id`. Relaciona-se a `Contratos.contrato_id` e `Ativos.ativo_id`.

Principais campos: `projeto_ficticio`, `unidade_ficticia`, `data_inicio_prevista`, `data_inicio_real`, `data_fim_prevista`, `data_fim_real`, `etapa_atual`, `status`, `requisito_bloqueador`, `responsavel_ficticio`.

### Prontidao_Instalacoes

Chave: `prontidao_id`. Relaciona-se a `Instalacoes.instalacao_id`.

Principais campos: `requisito`, `status_item`, `data_limite`, `data_verificacao`, `evidencia_ficticia`, `responsavel_ficticio`.

### Janelas_Parada

Chave: `janela_id`. Relaciona instalação e equipe.

Principais campos: `data_inicio_autorizada`, `data_fim_autorizada`, `horas_autorizadas`, `duracao_prevista_horas`, `materiais_disponiveis`, `autorizada_cliente`, `ultrapassa_janela`, `situacao`.

Uma janela é apta somente com autorização, materiais e duração prevista dentro das horas concedidas.

### Avanco_Montagem

Chave: `avanco_id`. Relaciona-se a uma instalação.

Principais campos: `etapa`, `quantidade_prevista`, `quantidade_instalada`, `quantidade_aceita`, `peso_planejamento`, `data_corte`.

Os pesos somam 100% por instalação e as quantidades obedecem `aceita ≤ instalada ≤ prevista`.

### Ativos_Eletricos

Chave: `ativo_eletrico_id`. Relaciona instalação e ativo industrial.

Principais campos: `tag_ficticia`, `tipo_ativo`, `tensao_nominal`, `unidade_ficticia`, `localizacao_ficticia`, `status`, `data_energizacao`, `responsavel_tecnico`.

### Inspecoes_Eletricas

Chave: `inspecao_id`. Relaciona-se a `Ativos_Eletricos.ativo_eletrico_id`.

Principais campos: `data_inspecao`, `tipo_inspecao`, `anomalia`, `gravidade_atribuida`, `status`, `prazo_correcao`, `responsavel_ficticio`.

### Testes_Aceitacao

Chave: `teste_id`. Relaciona-se a uma instalação.

Principais campos: `tipo_teste`, `data_prevista`, `data_execucao`, `resultado`, `tentativa`, `primeira_aprovacao`, `aprovacao_apos_correcao`, `criterio_ficticio`, `responsavel_ficticio`.

Os dois marcadores de aprovação são mutuamente exclusivos.

### Pendencias_Comissionamento

Chave: `pendencia_id`. Relaciona-se a uma instalação.

Principais campos: `disciplina`, `descricao_ficticia`, `impacto_entrega`, `status`, `data_registro`, `prazo`, `data_encerramento`, `responsavel_ficticio`.

### Horas_Instalacao

Chave: `horas_instalacao_id`. Relaciona instalação e equipe.

Principais campos: `etapa`, `data_referencia`, `horas_orcadas`, `horas_apontadas`, `tipo_hora`, `observacao`.

### Entregas_Tecnicas

Chave: `entrega_item_id`. Relaciona-se a uma instalação.

Principais campos: `item_entrega`, `status_item`, `data_entrega`, `responsavel_ficticio`, `evidencia_ficticia`.

Uma entrega é completa somente quando todos os itens previstos estão entregues.

### Apontamentos

Chave: `apontamento_id`. Relaciona OS, pessoa e equipe.

Principais campos: `data_apontamento`, `horas_trabalhadas`, `horas_faturaveis`, `tipo_hora`, `observacao`.

### Faturamento

Chave: `fatura_id`. Relaciona-se a OS e contrato.

Principais campos: `data_emissao`, `data_recebimento`, `numero_documento_ficticio`, `valor_base`, `pis`, `cofins`, `cbs`, `ibs`, `iss`, `valor_documento`, `status_recebimento`, `ambiente`.

`valor_documento` adiciona CBS e IBS por fora no cenário pós-corte. O ISS demonstrativo permanece na memória tributária e não é somado novamente ao total da operação.

### Fornecedores

Chave: `fornecedor_id`.

Principais campos: `razao_social_ficticia`, `categoria`, `documento_ficticio`, `email_ficticio`, `prazo_medio_dias`, `nota_qualidade`, `ativo`.

### Compras

Chave: `compra_id`. Relaciona-se a fornecedor e contrato.

Principais campos: `data_compra`, `data_pagamento`, `descricao`, `valor_base`, `documento_idoneo`, `tributo_extinto_pago`, `uso_empresarial`, `credito_cbs_potencial`, `credito_ibs_potencial`, `status`.

Os campos de elegibilidade são simplificações para treinamento. A apropriação real exige validação fiscal e documental.

### Folha

Chave: `folha_id`. Relaciona competência, pessoa e equipe.

Principais campos: `salario_mensal`, `divisor_salario_hora`, `salario_hora`, `horas_extras`, `valor_horas_extras`, `beneficios`, `descontos_demonstrativos`, `liquido_demonstrativo`, `regra_jornada`, `observacao`.

Não é uma folha legal: encargos, bases, incidências e eventos foram intencionalmente simplificados.

### Escala_Equipes

Chave: `escala_id`. Uma linha por equipe e início de semana.

Principais campos: `colaboradores_ativos`, `horas_teoricas`, `horas_disponiveis`, `dias_trabalho`, `dias_folga`, `regra_jornada`.

Utilização = horas trabalhadas / horas disponíveis. Faturabilidade = horas faturáveis / horas trabalhadas.

### Obras, pintura e engenharia

| Aba | Chave | Campos e vínculos principais |
|---|---|---|
| `Obras` | `obra_id` | Contrato, equipe, porte, unidade, vigência do plano, corte da simulação, orçamento e efetivo mínimo |
| `Membros_Obras` | `membro_id` | Obra, pessoa fictícia, função e turma; cadastro dedicado ao canteiro |
| `Ciclos_Obra` | `ciclo_id` | Uma regra de folga por turma e fase. `horas_por_dia` é um campo histórico da base. A duração do turno é derivada da vigência da data no aplicativo. |
| `Etapas_Obras` | `etapa_id` | Obra, predecessora, marco, peso, orçamento e datas de base, previsão e execução |
| `Acompanhamento_Obras` | `acompanhamento_id` | Etapa e competência. Percentuais físicos, incorrido, pedidos, parcela apropriada e estimativa restante acumulados |
| `Medicoes_Obras` | `medicao_id` | Posição acumulada por etapa e data, item, unidade, valor unitário e quantidades nas cinco situações |
| `Pintura_Obras` | `pintura_id` | Etapa, frente, superfície, preparação, altura, demãos, áreas, horas, produto, rendimento, perdas e litros |
| `Diario_Obras` | `diario_id` | Obra e etapa, data, efetivo, clima, serviço, material, impedimento e referência de evidência |
| `Aditivos_Obras` | `aditivo_id` | Etapa, escopo, impacto de custo e prazo, situação, datas de solicitação, decisão e execução |
| `Documentos_Obras` | `revisao_id` | Etapa, código do documento, tipo, revisão, emissão, aprovação, vínculo e responsável |

Os registros mensais pós-corte têm valores planejados e deixam o realizado vazio. O plano semanal é calculado com `Obras`, `Membros_Obras` e `Ciclos_Obra`.

### Equipes de campo, segurança e limpeza

| Aba | Chave | Campos e vínculos principais |
|---|---|---|
| `Agenda_Campo` | `agenda_id` | OS, equipe, técnico opcional, início e fim com horário, serviço, especialidade, local e região |
| `Capacidade_Campo` | `capacidade_id` | Equipe, competência, especialidade, horas brutas, férias, afastamentos, compromissos e demanda |
| `Requisitos_Campo` | `requisito_id` | Serviço e competência exigida |
| `Qualificacoes_Campo` | `qualificacao_id` | Colaborador, competência, emissão, validade e evidência fictícia |
| `Horas_Campo` | `hora_campo_id` | Agenda, data, execução, deslocamento, espera e retrabalho em horas |
| `Seguranca_Campo` | `evento_campo_id` | Agenda, tipo, referência, prazo, conclusão e responsável |
| `Nao_Conformidades` | `nc_id` | Agenda, desvio anterior, causa, gravidade, prazo, correção e eficácia |
| `Retrabalho_Campo` | `retrabalho_id` | Desvio, data da correção, horas, custo-hora, materiais e deslocamento |
| `Ambientes_Limpeza` | `ambiente_id` | Contrato, equipe, ambiente, frequência, turno e área |
| `Visitas_Limpeza` | `visita_id` | Ambiente, datas planejada, executada e de inspeção, tarefas e reserva |
| `Reclamacoes_Limpeza` | `reclamacao_id` | Visita, data e motivo |
| `Aceites_Campo` | `aceite_id` | OS concluída, equipe, vistoria, correção, assinatura e valor faturável |

Os resultados de inspeção ficam vazios quando não houve inspeção. Horas de exposição e custos agregados são calculados no painel sobre suas respectivas tabelas de origem.

### Comercial, representação e intermediação

| Aba | Chave | Campos e vínculos principais |
|---|---|---|
| `Clientes_Comerciais` | `cliente_id` | Nome fictício, segmento e contrato de referência |
| `Representadas` | `representada_id` | Fabricante fictício, categoria do bem e evento de aquisição da comissão |
| `Probabilidades_Funil` | `etapa` | Probabilidade de fechamento de cada etapa aberta |
| `Oportunidades_Comerciais` | `oportunidade_id` | Cliente, representada quando aplicável, modalidade, datas, resultado, valor do negócio, receita da empresa, taxa e evento de comissão |
| `Orcamentos_Comerciais` | `orcamento_id` | Oportunidade, emissão, preço bruto, desconto, parcelas e prazo da primeira parcela |
| `Itens_Orcamentos` | `item_orcamento_id` | Orçamento, categoria de custo, insumo ou especialidade, unidade, quantidade e custo unitário |
| `Execucao_Propostas` | `execucao_proposta_id` | Orçamento ganho, data de medição, horas, material em kg, viagens e custo real |
| `Parcelas_Comissao` | `parcela_comissao_id` | Oportunidade ganha, número da parcela, base, previsão, faturamento, recebimento e pagamento de comissão |
| `Negocios_Intermediados` | `intermediacao_id` | Oportunidade, prestador, objeto, conclusão, honorário e recebimento |
| `Ciclos_Renovacao` | `renovacao_id` | Contrato, serviço, vencimento, dias de aviso, contato, receita e margem mensal de referência |
| `Coberturas_Comerciais` | `cobertura_id` | Cliente, ativo quando aplicável, tipo de cobertura, vigência e referência |
| `Carteira_Comercial` | `carteira_id` | Oportunidade ganha, número da parcela, receita contratada, data programada e faturamento |

Taxas e percentuais são armazenados como frações. Datas em branco representam eventos sem registro. As projeções de fechamento e parcelas podem ter datas futuras além do período histórico. Os clientes comerciais são ligados às instalações e às OS pelo contrato de referência.

### Compras, estoque, ferramentas e varejo

| Aba | Chave | Campos e vínculos principais |
|---|---|---|
| `Itens_Estoque` | `item_id` | Descrição, família, unidade, finalidade, custo padrão e criticidade |
| `Depositos` | `deposito_id` | Nome fictício e tipo de local |
| `Posicoes_Estoque` | `posicao_id` | Par item e depósito, saldo de abertura, segurança e prazo de reposição |
| `Movimentos_Estoque` | `movimento_id` | Posição, dia, tipo, quantidade com sinal e referência ao fato |
| `Vendas_Varejo` | `venda_estoque_id` | Posição, data e quantidade da venda, preço unitário, desconto, devolução e data |
| `Reservas_Estoque` | `reserva_id` | Posição, quantidade, início, liberação, referência e data de necessidade quando vinculada ao próximo serviço |
| `Pedidos_Estoque` | `pedido_estoque_id` | Posição, fornecedor, datas de pedido, promessa, recebimento e devolução, quantidades e preço unitário |
| `Requisicoes_OS` | `requisicao_id` | Posição, OS, quantidades e datas de solicitação, separação, consumo e devolução |
| `Custodia_Ferramentas` | `custodia_id` | Posição, pessoa, obra, OS, retirada, retorno previsto, devolução, condição e liberação técnica |
| `Cotacoes_Compra` | `cotacao_id` | Solicitação agrupadora, item via posição, fornecedor, demanda, embalagem, mínimo, preço, frete, entrega e pagamento |
| `Contagens_Estoque` | `contagem_id` | Posição, quantidade física contada, data de contagem, referência de pessoa, decisão e data da decisão |

A quantidade positiva no diário representa entrada e a negativa representa saída. Cada ajuste aprovado usa o ID da contagem como referência no diário. Reservas e bloqueios reduzem o disponível na data de posição. Os custos das saídas usam o custo padrão do cadastro.

### Locação e suporte de TI

| Aba | Chave | Campos e vínculos principais |
|---|---|---|
| `Frota_Locacao` | `frota_id` | Equipamento, família, pátio, data de entrada, diária e depreciação mensal |
| `Reservas_Locacao` | `locacao_id` | Equipamento e contrato, solicitação, confirmação, preparo, entrega, início, retirada, liberação, diária e logística de ida e volta |
| `Paradas_Frota` | `parada_frota_id` | Equipamento, registro, datas da parada, motivo e manutenção estimada |
| `Vistorias_Locacao` | `vistoria_frota_id` | Reserva, data, condição, acessórios, horímetro, evidência fictícia, estimativa e decisão sobre avaria |
| `Contratos_SLA_TI` | `sla_ti_id` | Contrato, calendário, horas de abertura e fechamento, metas em minutos, permissão de pausa, alerta e janela de reabertura |
| `Excecoes_SLA_TI` | `excecao_sla_id` | Regra contratual, dia fora do calendário e motivo |
| `Ativos_Suporte_TI` | `ativo_ti_id` | Regra do contrato, ativo, sistema e unidade |
| `Chamados_TI` | `chamado_id` | Ativo de TI, natureza, categoria, impacto, usuários afetados, abertura, resposta, resoluções, reabertura e restabelecimento |
| `Pausas_Chamados_TI` | `pausa_ti_id` | Chamado, intervalo de pausa, motivo e autorização |
| `Franquias_Suporte_TI` | `franquia_ti_id` | Contrato via regra de SLA, competência e minutos contratados |
| `Atendimentos_TI` | `atendimento_ti_id` | Chamado, instante de registro, minutos consumidos e aprovação do excedente |

Vigências da frota usam início inclusivo e término exclusivo. Horários de suporte estão no horário local demonstrativo e os limites de SLA são armazenados em minutos. No Excel, datas de chamados, pausas e atendimentos preservam horas e minutos.

### Finanças e rentabilidade

| Aba | Chave | Campos e vínculos principais |
|---|---|---|
| `Itens_Resultado_Fin` | `resultado_fin_id` | Origem, referência, cliente, contrato quando aplicável, equipe, competência, receita bruta, deduções, custos variáveis e horas técnicas |
| `Medicoes_Fin` | `medicao_fin_id` | OS, contrato, item, data e valor de execução, data e valor de aprovação |
| `Itens_Notas_Fin` | `nota_item_id` | Medição, título e valor faturado |
| `Titulos_Receber` | `titulo_id` | Origem, referência, cliente, contraparte, emissão, vencimento original e valor |
| `Eventos_Receber` | `evento_receber_id` | Título, data, tipo, valor da baixa ou novo vencimento |
| `Saidas_Fin` | `saida_fin_id` | Categoria, compromisso, vencimento, pagamento observado e valor |
| `Mobilizacoes_Fin` | `mobilizacao_fin_id` | OS, contrato, equipe, região, dia, distância, transporte, diárias, hospedagem e tempo de trajeto |
| `Orcamento_Fin_CC` | `orcamento_fin_id` | Competência, centro de custo, rubrica, natureza do desvio, quantidades comparáveis, previsto e realizado |
| `Parametros_Fin` | `parametro_fin` | Saldo de abertura, piso semanal e frações padrão que afetam o caixa no simulador |

Valores de competência usam deduções simuladas e custos atribuídos. Notas e títulos analíticos têm suas próprias referências de faturamento. Uma renegociação guarda o novo vencimento e valor de baixa zero. Créditos reduzem o saldo aberto. Pagamentos de clientes entram no caixa.

### Catalogo_100

Chave: `codigo`, de P001 a P100.

Campos: `titulo`, `categoria`, `decisao_apoiada`, `indicadores_chave`, `prioridade`, `status`, `rota`.

P001–P100 têm status `Implementado`.

### Auditoria

Verificações por fórmula sobre volume, catálogo, período, pessoas, contratos e marcador de dados fictícios. A aplicação executa validações adicionais de integridade referencial.

## Relacionamentos principais

```text
Contratos ──< Ativos ──< Leituras_Ativos
    │            ├─────< Eventos_Manutencao >──── Ordens_Servico
    │            └─────< Instalacoes ──< Ativos_Eletricos ──< Inspecoes_Eletricas
    │                         ├────< Prontidao_Instalacoes
    │                         ├────< Janelas_Parada >──── Equipes
    │                         ├────< Avanco_Montagem
    │                         ├────< Testes_Aceitacao
    │                         ├────< Pendencias_Comissionamento
    │                         ├────< Horas_Instalacao >── Equipes
    │                         └────< Entregas_Tecnicas
    ├───────────────────────────────────────────────┤
    ├──< Compras >── Fornecedores                  ├──< Apontamentos
    └──< Faturamento                               └──< Faturamento

Equipes ──< Colaboradores
   ├──────< Ordens_Servico
   ├──────< Escala_Equipes
   └──────< Folha

Contratos ──< Ciclos_Renovacao
  └── Clientes_Comerciais ──< Coberturas_Comerciais >── Ativos
            └──< Oportunidades_Comerciais >── Representadas
                    ├── Orcamentos_Comerciais ──< Itens_Orcamentos
                    │        └── Execucao_Propostas
                    ├──< Parcelas_Comissao
                    ├── Negocios_Intermediados
                    └──< Carteira_Comercial

Frota_Locacao ──< Reservas_Locacao >── Contratos
     │                    └── Vistorias_Locacao
     └──< Paradas_Frota

Contratos ── Contratos_SLA_TI ──< Ativos_Suporte_TI ──< Chamados_TI
                   ├──< Excecoes_SLA_TI                   ├──< Pausas_Chamados_TI
                   └──< Franquias_Suporte_TI              └──< Atendimentos_TI

Ordens_Servico ──< Medicoes_Fin ──< Itens_Notas_Fin >── Titulos_Receber ──< Eventos_Receber
       └── Mobilizacoes_Fin
Contratos ──< Itens_Resultado_Fin
```

## Regras automáticas de qualidade

- presença das 91 abas de dados obrigatórias.
- unicidade e preenchimento das chaves principais;
- período exatamente entre janeiro/2027 e junho/2028;
- referências de OS para equipes, contratos e apontamentos válidas;
- referências entre ativos, OS, eventos e leituras válidas;
- referências entre instalações, ativos elétricos, inspeções, equipes e contratos válidas;
- obras com etapas e orçamento reconciliados, medições em ordem e cobertura planejada 5x2 com domingos alternados;
- equipes, OS, requisitos, visita, desvio e custo de correção com vínculos válidos;
- datas de avanço comercial em ordem, vínculos de propostas e conciliação dos valores de comissões, honorários e carteira assinada;
- unicidade por item e depósito, saldo físico diário válido e conciliação dos movimentos com vendas, compras, custódia, OS e contagens aprovadas;
- reservas confirmadas e paradas compatíveis, vistorias ligadas às devoluções e chamados ligados ao calendário e à franquia do contrato;
- execução e notas conciliadas por item, saldo de títulos após baixas, custos de mobilização por OS e ponte de desvios de orçamento.
- histórico de status vinculado à OS, com abertura, posição final e reabertura após uma conclusão.
- catálogo com 100 códigos únicos;
- e-mails restritos a `example.com`.

