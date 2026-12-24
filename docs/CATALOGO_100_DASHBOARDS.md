# Roadmap dos 100 prompts de engenharia

O arquivo de prompts fornecido pelo usuário foi tratado como requisito de produto, não como código executável. A fonte versionada é `src/roadmap_prompts.py`; a aplicação, os testes e a aba `Catalogo_100` do Excel derivam desse mesmo registro.

O catálogo é consultado neste documento e no Excel. A navegação do aplicativo dá acesso aos dashboards operacionais e às simulações por tema.

## Situação atual

- **Implementado:** P001–P100, reunidos nos dashboards compactos das Partes 1 a 10.

## Organização em partes

| Parte | Códigos | Tema | Situação |
|---:|---|---|---|
| 1 | P001–P010 | Visão executiva e gestão de contratos | Implementado |
| 2 | P011–P020 | Ordens de serviço e manutenção industrial | Implementado |
| 3 | P021–P030 | Instalação de máquinas, elétrica e comissionamento | Implementado |
| 4 | P031–P040 | Administração de obras, pintura e engenharia | Implementado |
| 5 | P041–P050 | Equipes de campo, qualidade, segurança e limpeza | Implementado |
| 6 | P051–P060 | Comercial, representação e intermediação | Implementado |
| 7 | P061–P070 | Compras, estoque, ferramentas e varejo | Implementado |
| 8 | P071–P080 | Locação de equipamentos e suporte de TI | Implementado |
| 9 | P081–P090 | Finanças, rentabilidade e tomada de decisão | Implementado |
| 10 | P091–P100 | Dados, automações e Python/Streamlit | Implementado |

## Parte 1 implementada

| Código | Rota | Etapa |
|---|---|---|
| P001 | `/PAINEL_DIRETORIA` | Painel da diretoria |
| P002 | `/RESULTADO_POR_ATIVIDADE` | Resultado por atividade |
| P003 | `/CARTEIRA_A_EXECUTAR` | Carteira a executar |
| P004 | `/SAUDE_DOS_CONTRATOS` | Saúde dos contratos |
| P005 | `/CONCENTRACAO_CLIENTES` | Concentração de clientes |
| P006 | `/MAPA_DE_OPERACOES` | Mapa de operações |
| P007 | `/METAS_E_DESVIOS` | Metas e desvios |
| P008 | `/FILA_DE_DECISOES` | Fila de decisões |
| P009 | `/COMPARAR_PERIODOS` | Comparar períodos |
| P010 | `/REUNIAO_OPERACIONAL` | Reunião operacional |

Os cálculos, aproximações e o desenho da interface estão descritos em [PARTE_1_DIRETORIA_CONTRATOS.md](PARTE_1_DIRETORIA_CONTRATOS.md).

## Parte 2 implementada

| Código | Rota | Etapa |
|---|---|---|
| P011 | `/PAINEL_ORDENS_SERVICO` | Painel de ordens de serviço |
| P012 | `/BACKLOG_MANUTENCAO` | Backlog de manutenção |
| P013 | `/PLANO_PREVENTIVO` | Plano preventivo |
| P014 | `/FALHAS_RECORRENTES` | Falhas recorrentes |
| P015 | `/TEMPO_ENTRE_FALHAS` | Tempo entre falhas |
| P016 | `/TEMPO_MEDIO_REPARO` | Tempo médio de reparo |
| P017 | `/DISPONIBILIDADE_ATIVOS` | Disponibilidade dos ativos |
| P018 | `/CUSTO_POR_EQUIPAMENTO` | Custo por equipamento |
| P019 | `/CRITICIDADE_DOS_ATIVOS` | Criticidade dos ativos |
| P020 | `/EFICACIA_DO_REPARO` | Eficácia do reparo |

As regras de manutenção, confiabilidade e qualidade dos dados estão em [PARTE_2_MANUTENCAO_INDUSTRIAL.md](PARTE_2_MANUTENCAO_INDUSTRIAL.md).

## Parte 3 implementada

| Código | Rota | Etapa |
|---|---|---|
| P021 | `/CARTEIRA_DE_INSTALACOES` | Carteira de instalações |
| P022 | `/PRONTIDAO_DO_LOCAL` | Prontidão do local |
| P023 | `/JANELAS_DE_PARADA` | Janelas de parada |
| P024 | `/AVANCO_MONTAGEM` | Avanço de montagem |
| P025 | `/ATIVOS_ELETRICOS` | Ativos elétricos |
| P026 | `/INSPECOES_ELETRICAS` | Inspeções elétricas |
| P027 | `/TESTES_DE_ACEITACAO` | Testes de aceitação |
| P028 | `/PENDENCIAS_COMISSIONAMENTO` | Pendências de comissionamento |
| P029 | `/HORAS_DE_INSTALACAO` | Horas de instalação |
| P030 | `/ENTREGA_TECNICA` | Entrega técnica |

As fórmulas, fontes, salvaguardas e limitações estão em [PARTE_3_INSTALACOES_COMISSIONAMENTO.md](PARTE_3_INSTALACOES_COMISSIONAMENTO.md).

## Parte 4 implementada

| Código | Rota | Etapa |
|---|---|---|
| P031 | `/CRONOGRAMA_DE_OBRAS` | Cronograma de obras |
| P032 | `/CURVA_S` | Curva S |
| P033 | `/ORCADO_COMPROMETIDO_REALIZADO` | Orçado, comprometido e realizado |
| P034 | `/MEDICOES_DE_OBRA` | Medições de obra |
| P035 | `/PRODUTIVIDADE_PINTURA` | Produtividade de pintura |
| P036 | `/CONSUMO_DE_TINTA` | Consumo de tinta |
| P037 | `/DIARIO_DE_OBRA` | Diário de obra e escala |
| P038 | `/ADITIVOS_E_ESCOPO` | Aditivos e escopo |
| P039 | `/DOCUMENTOS_DE_ENGENHARIA` | Documentos de engenharia |
| P040 | `/PREVISAO_CUSTO_FINAL` | Previsão do custo final |

As regras e o revezamento das duas equipes de obra estão na [documentação da Parte 4](PARTE_4_OBRAS_PINTURA_ENGENHARIA.md).

## Parte 5 implementada

| Código | Rota | Etapa |
|---|---|---|
| P041 | `/AGENDA_DE_CAMPO` | Agenda de campo |
| P042 | `/CAPACIDADE_POR_ESPECIALIDADE` | Capacidade por especialidade |
| P043 | `/MATRIZ_DE_COMPETENCIAS` | Matriz de competências |
| P044 | `/HORAS_DE_CAMPO` | Horas de campo |
| P045 | `/SEGURANCA_OPERACIONAL` | Segurança operacional |
| P046 | `/NAO_CONFORMIDADES` | Não conformidades |
| P047 | `/CUSTO_DO_RETRABALHO` | Custo do retrabalho |
| P048 | `/ESCALAS_DE_LIMPEZA` | Escalas de limpeza |
| P049 | `/QUALIDADE_DA_LIMPEZA` | Qualidade da limpeza |
| P050 | `/ACEITE_DO_CLIENTE` | Aceite do cliente |

As fórmulas, fontes e datas de referência estão na [documentação da Parte 5](PARTE_5_CAMPO_QUALIDADE_LIMPEZA.md).

## Parte 6 implementada

| Código | Rota do prompt | Etapa |
|---|---|---|
| P051 | `/FUNIL_COMERCIAL` | Funil comercial |
| P052 | `/CONVERSAO_DE_PROPOSTAS` | Conversão de propostas |
| P053 | `/ORCAMENTO_DE_SERVICOS` | Orçamento de serviços |
| P054 | `/PRECISAO_DOS_ORCAMENTOS` | Precisão dos orçamentos |
| P055 | `/REPRESENTACAO_COMERCIAL` | Representação comercial |
| P056 | `/COMISSOES_A_RECEBER` | Comissões a receber |
| P057 | `/INTERMEDIACAO_DE_NEGOCIOS` | Intermediação de negócios |
| P058 | `/RENOVACAO_DE_CONTRATOS` | Renovação de contratos |
| P059 | `/VENDA_CRUZADA` | Venda cruzada |
| P060 | `/PREVISAO_COMERCIAL` | Previsão comercial |

As fórmulas, fontes e datas de referência estão na [documentação da Parte 6](PARTE_6_COMERCIAL_REPRESENTACAO.md).

## Parte 7 implementada

| Código | Rota do prompt | Etapa |
|---|---|---|
| P061 | `/PAINEL_DE_VAREJO` | Painel de varejo |
| P062 | `/ESTOQUE_DISPONIVEL` | Estoque disponível |
| P063 | `/RUPTURA_E_REPOSICAO` | Ruptura e reposição |
| P064 | `/CURVA_ABC` | Curva ABC |
| P065 | `/GIRO_E_ESTOQUE_PARADO` | Giro e estoque parado |
| P066 | `/FERRAMENTAS_EM_CUSTODIA` | Ferramentas em custódia |
| P067 | `/REQUISICOES_POR_OS` | Requisições por OS |
| P068 | `/COMPARAR_COTACOES_COMPRA` | Comparar cotações de compra |
| P069 | `/DESEMPENHO_FORNECEDORES` | Desempenho de fornecedores |
| P070 | `/CONTAGEM_E_DIVERGENCIAS` | Contagem e divergências |

As fórmulas, fontes e datas de referência estão na [documentação da Parte 7](PARTE_7_COMPRAS_ESTOQUE_VAREJO.md).

## Parte 8 implementada

| Código | Rota do prompt | Etapa |
|---|---|---|
| P071 | `/FROTA_PARA_LOCACAO` | Frota para locação |
| P072 | `/OCUPACAO_DA_LOCACAO` | Ocupação da locação |
| P073 | `/CALENDARIO_DE_RESERVAS` | Calendário de reservas |
| P074 | `/VISTORIA_DE_DEVOLUCAO` | Vistoria de devolução |
| P075 | `/RENTABILIDADE_DA_LOCACAO` | Rentabilidade da locação |
| P076 | `/CENTRAL_DE_CHAMADOS_TI` | Central de chamados de TI |
| P077 | `/SLA_DE_ATENDIMENTO` | SLA de atendimento |
| P078 | `/RESOLUCAO_PRIMEIRO_CONTATO` | Resolução no primeiro contato |
| P079 | `/INCIDENTES_RECORRENTES_TI` | Incidentes recorrentes de TI |
| P080 | `/FRANQUIA_DE_SUPORTE` | Franquia de suporte |

As fórmulas, fontes e datas de referência estão na [documentação da Parte 8](PARTE_8_LOCACAO_SUPORTE_TI.md).

## Parte 9 implementada

| Código | Rota do prompt | Etapa |
|---|---|---|
| P081 | `/MARGEM_POR_CONTRATO` | Margem por contrato |
| P082 | `/RESULTADO_POR_CLIENTE` | Resultado por cliente |
| P083 | `/EXECUTADO_A_FATURAR` | Executado a faturar |
| P084 | `/CONTAS_A_RECEBER` | Contas a receber |
| P085 | `/FLUXO_DE_CAIXA` | Fluxo de caixa |
| P086 | `/MARGEM_POR_HORA_TECNICA` | Margem por hora técnica |
| P087 | `/CUSTO_DE_MOBILIZACAO` | Custo de mobilização |
| P088 | `/PONTO_DE_EQUILIBRIO` | Ponto de equilíbrio |
| P089 | `/SIMULADOR_DE_CENARIOS` | Simulador de cenários |
| P090 | `/PREVISTO_VERSUS_REALIZADO` | Previsto versus realizado |

As fórmulas, fontes e datas de referência estão na [documentação da Parte 9](PARTE_9_FINANCAS_RENTABILIDADE.md).

## Parte 10 implementada

| Código | Rota do prompt | Etapa |
|---|---|---|
| P091 | `/MODELO_DE_DADOS` | Modelo de dados |
| P092 | `/DICIONARIO_DE_INDICADORES` | Dicionário de indicadores |
| P093 | `/BASE_DEMONSTRATIVA` | Base demonstrativa |
| P094 | `/IMPORTAR_E_VALIDAR` | Importar e validar |
| P095 | `/ATUALIZACAO_INCREMENTAL` | Atualização incremental |
| P096 | `/APP_MULTIPAGINAS` | Aplicativo multipáginas |
| P097 | `/FILTROS_E_DETALHAMENTO` | Filtros e detalhamento |
| P098 | `/DESEMPENHO_E_ACESSO` | Desempenho e acesso |
| P099 | `/ALERTAS_AUTOMATICOS` | Alertas automáticos |
| P100 | `/TESTAR_E_RECONCILIAR` | Testar e reconciliar |

A matriz de reaproveitamento e as evidências das etapas estão no [guia da Parte 10](PARTE_10_DADOS_AUTOMACOES.md).

## Critério para promover uma etapa

Uma etapa só muda de `Planejado` para `Implementado` quando o mesmo incremento inclui:

1. objetivo, usuário e decisão a apoiar;
2. dados fictícios suficientes e dicionário atualizado;
3. definição dos indicadores, filtros, unidades e tratamento de nulos;
4. regra de domínio fora da interface;
5. tela acessível e responsiva;
6. testes de cálculo, integridade e renderização;
7. documentação de premissas, limitações e segurança;
8. reconciliação com a aba de origem.

## Prioridade

A sequência considera risco, impacto em caixa/prazo/margem, disponibilidade dos dados, frequência da decisão, responsável por agir e esforço de integração. A ordem pode ser revisada, mas o código e a rota de uma etapa já publicada permanecem estáveis.
