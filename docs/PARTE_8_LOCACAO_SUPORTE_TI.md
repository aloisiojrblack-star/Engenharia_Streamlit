# Parte 8 — Locação de equipamentos e suporte de TI

Abra **Locação e suporte de TI** no menu do aplicativo. Em telas menores, use o menu lateral ou **more** na barra superior. Selecione uma etapa, ajuste o período ou a data de posição e alterne entre **Gráfico** e **Registros**. As tabelas têm rolagem interna e o CSV acompanha o recorte exibido.

| Código | Etapa | Regra de cálculo |
|---|---|---|
| P071 | Frota para locação | Mostra condição disponível, reservada, locada, em transporte ou em manutenção. A próxima data livre avança sobre compromissos consecutivos conhecidos na data de posição. |
| P072 | Ocupação da locação | Ocupação divide dias locados por dias aptos à locação. Aptos são os dias da frota ativa menos manutenção e incluem preparo e transporte. A participação de manutenção divide dias em manutenção por todos os dias da frota ativa. |
| P073 | Calendário de reservas | Cruza propostas, confirmações e manutenções por equipamento, do preparo à data de liberação. Exibe entrega e retirada. **Simular** permite testar uma janela com preparo, ida, retirada e retorno. |
| P074 | Vistoria de devolução | Compara condição, acessórios e horímetro entre saída e devolução. **Avarias** lista a ficha de evidência fictícia, o custo estimado e a decisão conhecida no corte. |
| P075 | Rentabilidade da locação | Receita usa diárias. Logística entra na entrega e retirada. Manutenção é rateada pelos dias da parada e depreciação pelos dias ativos do mês. Mostra componentes, margem e ocupação por equipamento e mês. |
| P076 | Central de chamados de TI | Mostra cliente, ativo, categoria, impacto e situação. Separa interrupções, degradações e solicitações de rotina. A posição considera os eventos observados até o fim do recorte. |
| P077 | SLA de atendimento | Apura minutos úteis de primeira resposta e resolução conforme o expediente e as datas de exceção do contrato. A resolução desconta pausas autorizadas após a primeira resposta. **Alertas** lista vencidos e próximos do limite. |
| P078 | Resolução no primeiro contato | Denominador são os elegíveis cuja janela de reabertura após a resolução inicial já fechou. Numerador são os resolvidos no momento da primeira resposta e sem reabertura nessa janela. Mostra as duas contagens e os chamados ainda em observação. |
| P079 | Incidentes recorrentes de TI | Agrupa dois ou mais incidentes de mesma categoria por ativo, sistema e unidade do cliente. Ordena por usuários afetados por ocorrência e indisponibilidade acumulada. A duração usa a união dos intervalos dentro de cada grupo. |
| P080 | Franquia de suporte | Seleciona a competência e a data de posição. Extrapola o consumo até o fechamento pelo ritmo de dias corridos. Atribui o excedente a cada atendimento em ordem de registro e mostra os que aguardam aprovação. |

## Premissas

- O calendário da frota usa o dia de início inclusive e o dia de liberação exclusivo. A data final da locação é o dia da retirada. A receita da diária vai até a véspera. Uma reserva confirmada e a manutenção bloqueiam a frota. Uma proposta em análise aparece nos conflitos e pode ser avaliada antes da confirmação.
- O prazo de SLA é contado em horário local fictício. Contratos em dias úteis têm faixa horária própria e podem ter datas de exceção. No atendimento reaberto, o tempo de resolução é apurado desde a abertura até a solução final ou o corte.
- Para prazo aberto, a faixa de alerta vai de 80% até o limite contratado. No limite, o chamado aberto é vencido. Uma resposta ou resolução concluída exatamente no limite cumpre a meta.
- Usuários afetados em P079 são somados por ocorrência. O indicador representa episódios de impacto. Indisponibilidade conta uma vez por intervalo sobreposto dentro do mesmo grupo.
- A projeção de P080 multiplica o consumo até a posição pela razão entre dias do mês e dias decorridos. Os lançamentos de suporte têm duração registrada. A aprovação de excedente é tratada pela data informada no atendimento.
- A base cobre 01/01/2027 a 30/06/2028. As reservas podem incluir entregas futuras em julho. A simulação de agenda é temporária, e as evidências de vistoria são descrições sintéticas dentro da planilha.

## Roteiro de demonstração

1. Em **P071 → Registros**, use **30/06/2028** e compare a condição dos equipamentos com a próxima data livre.
2. Em **P073 → Simular**, escolha **Plataforma tesoura de 10 m**. Use **08/07/2028** como primeiro e último dia locado, com zero dias de preparo e ida. Teste primeiro com zero dias de retirada e retorno e depois com um dia. A segunda simulação mostra a sobreposição.
3. Em **P077 → Alertas**, use o período até **30/06/2028** e compare os minutos consumidos com a meta. Em **P078 → Por cliente**, confira numerador, denominador e reaberturas.
4. Em **P080**, selecione **06/2028**, antecipe a data de posição para observar o saldo projetado e volte para **30/06/2028 → Excedentes** para ver os atendimentos a aprovar.

## Base e verificação

A Parte 8 acrescenta 11 tabelas. A frota tem 12 equipamentos e o suporte de TI tem sete contratos de demonstração, 28 ativos e 1.134 chamados. As regras ficam em `src/parte8_locacao.py` e `src/parte8_suporte.py`. O notebook reproduz ocupação e os tempos de SLA. [Dicionário de dados](DICIONARIO_DADOS.md) · [Protocolo de validação](VALIDACAO_TESTES.md).

No Windows, o Chromium conferiu o gráfico da frota, os registros, a simulação de reservas, a exportação CSV e os alertas de SLA em 390, 768 e 1366 px. A largura de celular foi emulada. A conferência em Safari e em aparelhos físicos fica para a homologação.
