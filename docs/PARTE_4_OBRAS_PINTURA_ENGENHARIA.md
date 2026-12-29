# Parte 4 — Obras, pintura e engenharia

Abra **Obras, pintura e engenharia** no menu. Escolha a etapa P031–P040, a obra e o período. **Gráfico** e **Registros** alternam o conteúdo na mesma tela. Os registros podem ser baixados em CSV com seus valores numéricos. Em P037, **Escala 7 dias** abre a semana por turma ou por pessoa.

| Etapa | Regra de leitura |
|---|---|
| P031 · Cronograma de obras | Gantt com linha de base, previsão atual, datas reais observadas, marcos e atrasos com sucessora. O intervalo visual é recortado pelo período e mantém as datas originais nos registros. |
| P032 · Curva S | Avanço acumulado = soma do percentual físico de cada etapa multiplicado pelo seu orçamento, dividida pelo orçamento total. A série financeira é custo incorrido acumulado dividido pelo orçamento total. Realizado após a data de corte fica ausente. |
| P033 · Orçado, comprometido e realizado | Saldo de pedidos = total dos pedidos menos parcela apropriada. Exposição = custo incorrido + saldo. O gráfico compara exposição, orçamento e custo incorrido. |
| P034 · Medições de obra | Última posição de cada item no fim do filtro, com quantidades contratadas, executadas, medidas, aprovadas e faturadas. O gráfico usa o valor unitário para comparar os saldos em unidades diferentes. |
| P035 · Produtividade de pintura | Área aceita ÷ horas de equipe. O seletor agrupa mesmas superfície, preparação, altura e demãos. |
| P036 · Consumo de tinta | Área aplicada × fator de demãos ÷ rendimento × (1 + perda). Para rendimento por sistema completo, o fator é 1. |
| P037 · Diário de obra | Efetivo planejado e registrado, clima, serviços, entregas, impedimentos e evidência ilustrativa. Frente parada indica um trecho interrompido, com outra frente disponível no cenário. |
| P038 · Aditivos e escopo | Pedidos de mudança, impacto de custo e prazo, situação na data final e valor já executado sem aprovação. |
| P039 · Documentos de engenharia | Maior revisão aprovada até o fim do filtro é a revisão vigente. O alerta cruza a revisão substituída e o vínculo da frente. |
| P040 · Previsão do custo final | Custo incorrido + estimativa para concluir, que inclui o saldo de pedidos. Compara ao orçamento e ordena os registros pelo impacto na mudança da projeção. |

## Cobertura de segunda a domingo

| Obra fictícia | Equipe | Composição |
|---|---|---|
| Ampliação do Centro Logístico Vale do Cedro | Obras Horizonte | Turmas A e B, quatro pessoas em cada |
| Modernização da Planta Industrial Serra Clara | Obras Serra | Turmas A e B, quatro pessoas em cada |

O planejamento cobre 104 semanas por canteiro, de 04/01/2027 a 31/12/2028. A data de corte dos dados realizados das obras é 30/04/2028. O modelo simula um turno diário, com pelo menos quatro pessoas por obra em todos os dias. Cada pessoa trabalha cinco dias por semana e folga dois. O turno inicia às 07:00 e tem 8h24 líquidas até 15/12/2027 e 8h a partir de 16/12/2027. Com o intervalo de uma hora, o fim é às 16:24 na transição e às 16:00 na jornada de 40 horas. [Cenário da Escala 5x2](ESCALA_5X2.md).

| Fase | Folgas da turma A | Folgas da turma B | Turma de domingo |
|---|---|---|---|
| Semana 1 | Quarta e domingo | Terça e sábado | B |
| Semana 2 | Terça e sábado | Quarta e domingo | A |

A sequência se repete durante o plano. A escala está em **Diário de obra → Escala 7 dias** e em **Escala 5x2 → Obras 7 dias**. O arquivo PDF ou Excel inclui canteiro, equipe, função, turma, dias e horas por pessoa. A cobertura do canteiro é uma simulação operacional. A aplicação real depende da autorização aplicável ao trabalho dominical, da convenção, dos intervalos e dos descansos exigidos. [Orientações do MTE](https://www.gov.br/trabalho-e-emprego/pt-br/assuntos/fim-da-escala-6-x-1)

## Dados e evidências

A base usa 10 abas novas com 2 obras, 16 membros, 4 regras de ciclo, 12 etapas, 216 posições mensais, 74 medições, 24 registros de pintura, 966 diários, 8 aditivos e 36 revisões documentais. A base geral de colaboradores e folha segue separada das equipes dedicadas às obras. Os dois cenários usam contratos e equipes referenciados por chave.

A evidência `FOTO-OB001` fica no registro de 30/04/2028 da obra Vale do Cedro. A imagem ilustrativa foi gerada com a ferramenta de imagem integrada, em vista ampla de um galpão logístico industrial fictício em obra, vazio, com estrutura metálica, paredes em acabamento, paletes e luz natural, sem pessoas ou marcas. [Arquivo para o diário](../assets/diario_obras/obra-logistica.webp)

A entrega segue a separação entre dados, regras e interface e o roteiro de aceite registrado no README. Os cenários testados incluem domingos alternados, duas folgas por pessoa, previsão sem duplicar pedidos e a renderização das dez etapas.
