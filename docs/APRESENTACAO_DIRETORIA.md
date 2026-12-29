# Fechamento executivo mensal da Diretoria

1. Abra **Diretoria e Contratos → Apresentação**. Selecione o mês entre janeiro de 2027 e dezembro de 2028. A apresentação começa no último mês disponível da base de demonstração.
2. Em **Indicadores**, compare o mês escolhido com o anterior. Em **Tendências**, veja até três meses, com destaque para o mês de fechamento. No primeiro mês, a tabela informa **Sem comparação**.
3. Em **Decisões**, confira até três prioridades sugeridas, a área responsável e a ação para investigar ou corrigir o desvio. Use **Baixar apresentação** em PDF ou PowerPoint. No PowerPoint, textos, tabelas e barras são elementos editáveis.

## Como ler a comparação

Receita e margem seguem a data de abertura das OS como referência demonstrativa. O saldo a executar considera os contratos iniciados até o fim do mês e seu saldo após a receita acumulada. O indicador de concentração usa a participação dos três maiores clientes no mês. As entregas usam a data de conclusão, e uma OS concluída depois do mês ainda pode contar como pendente na posição histórica. Uma OS com vencimento no próprio dia do fechamento entra em atraso a partir do dia seguinte. A utilização divide as horas apontadas no mês pela capacidade cadastrada das semanas iniciadas no mês.

As taxas usam pontos percentuais. As demais variações usam a diferença dividida pelo valor absoluto do mês anterior. Quando o denominador é zero e houve mudança, a tela mostra **Base zero**. Carteira, horas livres e utilização ficam em acompanhamento porque exigem contexto para avaliar a direção desejável. Nos demais indicadores, **Piora preocupante** segue os limites demonstrativos da tabela. A ordenação das prioridades compara o desvio adverso com o limite do próprio indicador.

| Indicador | Piora preocupante |
| --- | --- |
| Receita das OS e margem de contribuição | Queda de 10% ou mais |
| Margem sobre receita | Queda de 3 pontos percentuais ou mais |
| Receita dos três maiores clientes | Aumento de 5 pontos percentuais ou mais |
| OS concluídas | Queda de 15% ou mais |
| Conclusões no prazo | Queda de 5 pontos percentuais ou mais |
| OS em atraso | Aumento de 20% ou mais, ou passagem de zero para um valor positivo |

## Referências do formato

A especificação de outubro de 2026 do Department for Infrastructure and Transport de South Australia combina resumo executivo, posição financeira, tendências e ações no relatório mensal de obras. O estudo de dezembro de 2026 do PMI reforça a ligação entre indicadores, decisões e valor. A apresentação usa essa sequência com dados fictícios. [South Australia DIT, Project Management and Reporting, seção 5](https://dit.sa.gov.au/__data/assets/pdf_file/0011/1423298/PC-PM1-to-5-PROJECT-MANAGEMENT.pdf#page=7) · [PMI, Project Success Report 2026](https://www.pmi.org/about/press-media/2026/project-success-report-2026).

Os valores são atualizados ao abrir cada fechamento. A revisão de referências de mercado é editorial. O painel indica quando a última revisão completa 90 dias. Para atualizar o formato, revise fontes de relatórios de obras e gestão de projetos dos três meses anteriores, registre as fontes e a data em `src/apresentacao_diretoria.py` e confira a consistência do relatório no navegador, no PDF e no PowerPoint.
