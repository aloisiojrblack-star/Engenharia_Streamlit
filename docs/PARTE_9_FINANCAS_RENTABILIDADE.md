# Parte 9 — Finanças, rentabilidade e tomada de decisão

Abra **Finanças e Rentabilidade** no menu lateral. Selecione a etapa e alterne entre **Gráfico**, **Registros** e a visão de detalhe disponível. Use **Baixar Excel (XLSX)** em **Registros** e **Lançamentos**. Em **2027 × 2028 → Registros**, use **Baixar comparação mensal (XLSX)**. Os arquivos acompanham os filtros aplicados. A exportação do simulador inclui as premissas.

| Código | Etapa | Regra de cálculo |
|---|---|---|
| P081 | Margem por contrato | Receita líquida é receita bruta menos deduções demonstrativas. Contribuição deduz materiais, mão de obra, terceiros, logística e despesas variáveis. A margem percentual divide a contribuição pela receita líquida. |
| P082 | Resultado por cliente | Consolida serviços, locação, vendas próprias e comissões adquiridas do cliente de referência. Compara com a janela anterior de igual duração se ela estiver inteira na base. Sinaliza aumento de receita com queda da contribuição em reais. |
| P083 | Executado a faturar | Seleciona pela data de execução do item. Liberado é aprovado menos faturado até o corte. Pendente de aprovação é executado menos aprovado. A visão **Notas** permite ligar cada parcela faturada ao item e ao título. |
| P084 | Contas a receber | Saldo aberto é o título menos pagamentos e créditos conhecidos no corte. A última renegociação atualiza o vencimento do saldo no mesmo título. O atraso usa dias corridos após esse vencimento. |
| P085 | Fluxo de caixa | Calcula a posição a partir do saldo inicial fictício, recebimentos e pagamentos realizados. Projeta títulos e compromissos conhecidos por semana, inclui vencidos em aberto no primeiro intervalo e aponta o primeiro fechamento abaixo do piso. |
| P086 | Margem por hora técnica | Divide a contribuição dos serviços pela soma das horas apontadas. O filtro de equipe permite comparar atividades que disputam o mesmo recurso. |
| P087 | Custo de mobilização | Soma transporte, diárias, hospedagem e deslocamento valorizado. Para atendimentos de mesmo contrato, equipe, região e dia, a simulação aplica uma parcela da economia de compartilhar o transporte e o tempo de trajeto. |
| P088 | Ponto de equilíbrio | Divide a despesa fixa mensal média pela margem de contribuição ponderada do mix. Em **Simular**, os pesos relativos de serviços e comissões, comércio e locação são normalizados para 100%. |
| P089 | Simulador de cenários | Aplica variações de preço, materiais, horas extras, utilização da frota e volume de vendas. A variação de caixa considera a fração recebida da receita incremental e a fração paga dos custos incrementais. |
| P090 | Previsto versus realizado | Compara despesas por competência e centro de custo. A quantidade varia ao preço previsto, e o preço varia à quantidade real. Escopo explícito e itens sem base unitária aparecem em colunas próprias. |

## Premissas financeiras

- A base cobre **01/01/2027 a 31/12/2028**. Os valores futuros da agenda de caixa são compromissos já conhecidos no corte. As semanas terminam no domingo. O cabeçalho do alerta mostra a data de fechamento da semana.
- A receita dos serviços é reconhecida na conclusão para análise gerencial. A Parte 9 tem títulos, medições e notas analíticas próprios. O módulo tributário usa a sua memória fiscal demonstrativa.
- A representação usa a comissão adquirida, conforme o evento contratual da Parte 6. O valor do bem representado fica na análise comercial. A locação usa a diária e logística contratadas, com deduções e custos diretos demonstrativos. P075 detalha a manutenção e a depreciação da frota.
- Na mobilização agrupada, a rota conjunta usa o maior custo de transporte e de tempo de trajeto do grupo. Diárias e hospedagem continuam por atendimento. O controle de agrupamento informa a parcela realizável dessa economia estimada.
- O ponto de equilíbrio usa meses de competência inteiros. A receita de equilíbrio depende de uma margem positiva, com margem conhecida para cada atividade que tenha participação no mix.
- No cenário, preço altera serviços, comércio e locação. O volume escala comércio, e a utilização escala locação. Horas extras alteram apenas a parcela de horas extras já incluída na mão de obra. A projeção de caixa divulga as frações recebida e paga. As simulações ficam na sessão e podem ser exportadas para conferência.
- A decomposição do orçamento fecha aos centavos. Quando a origem não oferece quantidade e preço comparáveis, o valor fica em **Desvio sem base unitária**.

## Roteiro para o portfólio

1. Abra **P081 → 2027 × 2028**, selecione um indicador e alterne entre **Valores dos anos**, **Variações** e **Registros**. Compare dezembro em ambos os anos. Em **P082 → Registros**, confira os clientes no terceiro trimestre de 2028.
2. Em **P083 → Notas**, identifique um item faturado em parcelas. Use **P084 → Baixas** para conferir pagamentos e créditos de um título com saldo aberto.
3. Em **P085**, selecione **31/12/2028**. Compare o saldo de posição com o primeiro fechamento projetado abaixo do piso e abra **Compromissos** para conferir os vencimentos de janeiro de 2029.
4. Em **P089 → Simular**, aumente o preço em **10%**, em seguida altere o custo de materiais. Compare os impactos na contribuição e no caixa e baixe o CSV.
5. Em **P090 → Desvios**, examine um item com mudança de escopo e a reconciliação das demais parcelas.

## Base e verificação

São nove tabelas financeiras, com 1.596 itens de resultado, 1.491 títulos e 399 linhas de orçamento. O Excel contém controles de reconciliação entre serviços e medições e entre notas e títulos. O notebook reproduz a comparação mensal, o fluxo semanal e a simulação de cenário. [Dicionário de dados](DICIONARIO_DADOS.md) · [Protocolo de validação](VALIDACAO_TESTES.md).

O comparativo usa a competência dos lançamentos de serviços, comércio, locação e comissões, incluindo operações vinculadas ao cliente de referência. Segmento e cliente são aplicados aos dois anos. A margem mensal é a contribuição total dividida pela receita líquida total quando positiva. A diferença entre margens é dada em pontos percentuais. Para os valores monetários, a variação relativa exige uma base positiva em 2027. Uma redução de custos recebe a classificação **Melhorou**.

No Windows, o Chromium conferiu gráfico e tabela em 360, 390, 768, 1024, 1366 e 1920 px. O alerta de caixa, o formulário e o CSV recalculado foram conferidos em 390, 768 e 1366 px. As larguras de celular foram emuladas. Safari e aparelhos físicos ficam para a homologação.
