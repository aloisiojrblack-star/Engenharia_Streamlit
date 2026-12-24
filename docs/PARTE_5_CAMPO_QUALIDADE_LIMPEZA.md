# Parte 5 — Campo, qualidade e limpeza

Abra **Campo, qualidade e limpeza** no menu. Escolha a etapa, equipe e período e alterne entre **Gráfico** e **Registros**. As opções **Eventos** (P045), **Por contrato** (P047) e **Reclamações** (P049) dão acesso ao detalhamento correspondente. Cada tabela permite baixar o CSV da seleção.

| Código | Painel | Regra de cálculo |
|---|---|---|
| P041 | Agenda de campo | Detecta intervalos sobrepostos por técnico. Compara a janela entre visitas no mesmo dia com a premissa de 0 min no mesmo local, 25 min na mesma região e 65 min entre regiões. Sinaliza visitas sem técnico. |
| P042 | Capacidade por especialidade | Horas brutas menos férias, afastamentos e compromissos assumidos. Os descontos são independentes na base sintética. A soma dos déficits por mês e especialidade preserva faltas pontuais. |
| P043 | Matriz de competências | Cruza cada visita com os requisitos do serviço e a validade inclusiva dos registros emitidos até esse dia. Identifica qualificação vencida, ausente ou atendimento sem técnico. |
| P044 | Horas de campo | Soma execução, deslocamento, espera e retrabalho. Calcula a participação da espera sobre horas apontadas. O gráfico agrupa por cliente ou região. |
| P045 | Segurança operacional | Mostra inspeções, ocorrências, ações vencidas e exposição. Horas de exposição somam execução e retrabalho. A proporção por 1.000 horas é interna e fica ausente quando a exposição é zero. |
| P046 | Não conformidades | Agrupa por causa, serviço ou reincidência, com separação por gravidade. A reincidência usa referência a ocorrência anterior do mesmo serviço e causa. Ações ficam vencidas no dia seguinte ao prazo se a correção ainda estiver aberta. A eficácia só aparece após verificação registrada. |
| P047 | Custo do retrabalho | Soma horas de correção × custo-hora, materiais e deslocamento. O percentual divide o custo pela margem de referência (valor do contrato × meta de margem), uma vez por contrato. |
| P048 | Escalas de limpeza | Consolida visitas planejadas, perdidas e atendidas por reserva. O total de m² soma a área por visita executada, inclusive em visitas repetidas ao mesmo ambiente. |
| P049 | Qualidade da limpeza | Compara tarefas previstas, executadas e aprovadas. A taxa divide tarefas aprovadas pelas inspecionadas. Um ambiente fica em alerta se teve 100% das visitas no dia previsto e pelo menos duas reclamações pelo mesmo motivo no período. |
| P050 | Aceite do cliente | Classifica vistoria, assinatura, correção e aceite na data final. O prazo dos aceitos é a diferença em dias corridos. O faturamento condicionado soma o valor dos serviços concluídos ainda sem aceite. |

## Filtros e datas de referência

- P041 calcula conflitos e deslocamentos antes dos filtros de equipe, técnico, cliente e local. Dessa forma, selecionar um cliente preserva a sinalização de conflitos com outros clientes. Os intervalos de visita incluem o início e excluem o instante do término.
- P042 usa a competência mensal inteira quando a seleção toca qualquer dia do mês. P041 e P043 usam o dia de início da visita e P044 usa o dia do apontamento.
- P045 e P046 filtram a data do registro e apuram o estado até o fim do período. P047 usa a data da correção.
- P048 e P049 usam o dia planejado para as visitas. Em P049, inspeções só entram no cálculo até o fim do período e reclamações usam a própria data. P050 seleciona pela conclusão da OS e avalia a posição na data final.

## Roteiro de demonstração

1. Em **P041**, abra **Registros** para localizar visitas sobrepostas. Filtre um cliente e reconfira os alertas.
2. Em **P045**, compare as equipes com as horas de exposição e abra **Eventos** para ver prazos e responsáveis.
3. Em **P049**, localize a **Recepção Vale Âmbar** na seleção completa. Ela tem frequência cumprida e reclamação repetida. Use **Reclamações** para conferir as datas.
4. Em **P050**, altere o fim do período para observar o efeito dos aceites sobre o faturamento condicionado.

## Dados e validação

Foram adicionados 450 agendamentos, 90 linhas de capacidade, 10 requisitos, 50 qualificações, 320 apontamentos, 150 eventos de segurança, 60 não conformidades, 47 correções com custo, 6 ambientes, 782 visitas, 86 reclamações e 159 posições de aceite. As planilhas usam identificadores sintéticos e preservam os vínculos com as OS, equipes e contratos existentes. Os números de segurança e qualificações são exemplos para demonstrar o fluxo de conferência.

A entrega aplica o padrão V3 com cálculos em `src/`, tela compacta com visuais nativos, CSV reconciliável, base determinística, testes de negócio e de interface, documentação e notebook executável. As evidências desta versão correspondem à execução local.
