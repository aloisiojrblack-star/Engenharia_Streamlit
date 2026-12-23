# Parte 1 — diretoria e gestão de contratos

## Objetivo

A Parte 1 implementa P001–P010 como dez etapas de um único dashboard. A seleção da etapa preserva o contexto de período, troca o conjunto de indicadores e mantém apenas uma visualização principal por vez. O desenho evita uma sequência longa de gráficos e tabelas durante apresentações.

Todo resultado utiliza exclusivamente a base fictícia de 01/01/2027 a 30/06/2028. O arquivo de prompts é requisito funcional; nenhum texto do anexo é executado como instrução ou código.

## Etapas e regras principais

| Código | Etapa | Regra demonstrativa | Fonte interna |
|---|---|---|---|
| P001 | Painel da diretoria | Receita, margem, carteira, contratos críticos e OS atrasadas no corte | Contratos, Ordens_Servico, Escala_Equipes |
| P002 | Resultado por atividade | Receita menos custos diretos, agrupada por atividade | Ordens_Servico |
| P003 | Carteira a executar | `max(valor de referência − receita executada, 0)` | Contratos, Ordens_Servico |
| P004 | Saúde dos contratos | Combina margem, OS atrasadas e diferença entre prazo consumido e avanço financeiro | Contratos, Ordens_Servico |
| P005 | Concentração de clientes | Participação acumulada na receita e na carteira | Contratos, Ordens_Servico |
| P006 | Mapa de operações | Volume por município fictício, responsável e pendências | Ordens_Servico, Equipes |
| P007 | Metas e desvios | Receita mensal comparada à distribuição linear do valor contratual nos meses ativos | Contratos, Ordens_Servico |
| P008 | Fila de decisões | Prioriza OS vencidas, saúde contratual e faturas pendentes; registra responsável e ação | Ordens_Servico, Contratos, Faturamento |
| P009 | Comparar períodos | Compara o intervalo selecionado com uma janela anterior de igual duração | Ordens_Servico |
| P010 | Reunião operacional | Resume os sete dias encerrados na data final e apresenta a fila de decisões | Ordens_Servico, Contratos, Faturamento |

## Definições financeiras

- `custo_total = custo_mao_obra + custo_materiais + custo_terceiros`;
- `margem_valor = receita_os − custo_total`;
- `margem_pct = margem_valor ÷ receita_os`, com zero quando a receita é zero;
- `avanço_financeiro = receita_executada ÷ valor_referencia`;
- `prazo_consumido = dias decorridos ÷ duração contratual`;
- valores agregados são calculados antes da formatação e as junções com contratos/equipes são validadas como muitos-para-um para não duplicar receita.

## Critérios de saúde contratual

Um contrato é classificado como crítico quando ocorrer ao menos um destes gatilhos demonstrativos:

- margem realizada abaixo de 15%;
- quatro ou mais OS atrasadas;
- prazo consumido superar o avanço financeiro em mais de 30 pontos percentuais.

Sem gatilho crítico, fica em atenção quando a margem está abaixo da meta, existe OS atrasada ou a diferença prazo–avanço supera 15 pontos percentuais. Esses limites são premissas de portfólio, não políticas universais.

## Aproximações explícitas

- A base não possui avanço físico de obra; usa-se avanço financeiro como aproximação.
- P006 usa `municipio_ficticio`, sem coordenadas, portanto apresenta distribuição operacional e não geolocalização precisa.
- A meta de P007 distribui linearmente o valor de referência durante a vigência; não substitui orçamento aprovado.
- P008 não possui medições de obra e usa as exceções disponíveis no modelo atual.
- Dias úteis de P009 consideram segunda a sexta e não descontam feriados.
- A receita da semana em P010 corresponde às OS abertas no recorte, conforme o modelo demonstrativo.

As premissas também aparecem no botão **Premissas** da própria tela.

## Interface compacta e responsiva

- navegação principal no topo;
- etapa, período e modo de exibição na mesma faixa, com quebra automática em telas estreitas;
- cartões de indicadores com largura mínima e reorganização automática;
- alternância **Gráfico / Registros**, evitando duplicação vertical;
- tabela com 355 pixels de altura e rolagem interna;
- detalhes do registro selecionado em popover;
- tema nativo do Streamlit, sem CSS ou HTML injetado;
- textos alternativos em gráficos e tabelas.

No PC e notebook, os elementos aproveitam a largura horizontal. Em tablets e celulares, controles e cartões passam para novas linhas. A aplicação funciona no navegador de iPad/iPhone; não é um aplicativo nativo iOS. Gráficos densos ficam mais legíveis em orientação horizontal.

## Validação

Os testes verificam:

- sequência exata P001–P010;
- ausência de multiplicação de OS e receita nas junções;
- presença de indicadores, gráfico, registros, fontes e premissa em todas as etapas;
- saldo de carteira nunca negativo;
- origem, responsável e próxima ação na fila de decisões;
- renderização de cada etapa e do modo Registros pelo AppTest do Streamlit.

Antes de publicar, execute `VALIDAR_ANTES_PUBLICAR.cmd` e faça a inspeção visual manual nos tamanhos de tela desejados.
