# Parte 2 — ordens de serviço e manutenção industrial

## Objetivo

A Parte 2 implementa P011–P020 em uma única tela responsiva. Cada etapa reutiliza o período selecionado, apresenta cinco indicadores e alterna entre um gráfico e os registros reconciliáveis. A base continua 100% fictícia.

Para evitar indicadores de confiabilidade sem sustentação, a versão 0.3.0 acrescenta três entidades à planilha:

- `Ativos`: 36 equipamentos fictícios, seus critérios de criticidade e agenda preventiva;
- `Eventos_Manutencao`: 360 eventos vinculados a OS, com falha, parada, reparo, esperas e custos;
- `Leituras_Ativos`: 648 leituras mensais de horas programadas e operadas, incluindo ausências intencionais para testar qualidade.

## Etapas

| Código | Etapa | Regra principal |
|---|---|---|
| P011 | Painel de ordens de serviço | OS vinculadas a ativo, acompanhadas da abertura ao aceite |
| P012 | Backlog de manutenção | Horas restantes ÷ capacidade semanal média das quatro semanas anteriores ao corte |
| P013 | Plano preventivo | Previsto versus realizado, por data, horímetro ou ciclos |
| P014 | Falhas recorrentes | Frequência, parada e reincidência por ativo, componente e modo |
| P015 | Tempo entre falhas | MTBF = horas operadas válidas ÷ falhas |
| P016 | Tempo médio de reparo | MTTR = horas de reparo ativo ÷ reparos concluídos |
| P017 | Disponibilidade dos ativos | (horas programadas − parada consolidada) ÷ horas programadas |
| P018 | Custo por equipamento | Mão de obra + peças + terceiros; custo total ÷ horas operadas válidas |
| P019 | Criticidade dos ativos | Impacto, redundância e prazo de reposição, cruzados com preventiva vencida |
| P020 | Eficácia do reparo | 1 − retornos pelo mesmo defeito ÷ reparos observados |

## Regras de qualidade

### Backlog

`horas_restantes = max(horas_planejadas − horas_realizadas, 0)`.

A capacidade semanal é calculada por especialidade a partir da média das quatro semanas encerradas na data de corte. Quando não existe capacidade, o resultado permanece ausente; não é feita divisão por zero.

### MTBF

São somadas apenas horas de operação cuja leitura mensal está marcada como válida. Ativos sem falha observada aparecem nessa condição, mas não recebem valor infinito de MTBF. Meses sem leitura são contabilizados separadamente.

### MTTR

O numerador contém apenas horas de reparo ativo em eventos corretivos concluídos. Espera por peça, liberação do cliente e deslocamento são indicadores separados e não inflam o MTTR.

### Disponibilidade

Os intervalos de parada são ordenados e unidos por ativo. Quando duas paradas se sobrepõem, a interseção é descontada uma única vez. A tela mostra horas brutas, consolidadas e sobrepostas eliminadas.

### Criticidade

A pontuação fictícia considera:

- impacto da falha multiplicado por dois;
- três pontos sem redundância ou um ponto com redundância parcial;
- um a três pontos conforme o prazo de reposição.

As faixas Crítica, Alta, Média e Baixa são premissas demonstrativas e devem ser aprovadas pelo responsável de manutenção antes de uso real.

### Eficácia

Uma reincidência exige o mesmo ativo, componente e modo de falha dentro da janela configurável de 1 a 180 dias. A OS nova é ligada à OS anterior. A relação temporal orienta investigação, mas não comprova causa raiz.

## Segurança e limitações

- equipamentos, clientes, técnicos, fabricantes, modelos e locais são fictícios;
- não há conexão com CLP, supervisório, CMMS, ERP ou telemetria real;
- horímetros, ciclos, falhas e custos foram gerados deterministicamente para portfólio;
- disponibilidade mensal usa horas programadas do cadastro demonstrativo;
- os indicadores não autorizam intervenções nem substituem análise técnica, plano de segurança ou procedimento do fabricante;
- exportações contêm apenas os dados sintéticos exibidos.

## Interface

A página mantém o padrão da Parte 1: navegação superior, filtros com quebra automática, cartões responsivos, visualização única e tabela com 355 pixels de altura e rolagem interna. P020 adiciona apenas um controle de janela de retorno. Em celular, os elementos passam para novas linhas; gráficos densos ficam mais legíveis em orientação horizontal.

## Testes

A suíte verifica sequência P011–P020, chaves e vínculos, não multiplicação nas junções, consolidação de intervalos sobrepostos, denominadores de backlog/MTBF, limites de disponibilidade, vínculo entre OS original e reincidência e renderização das dez etapas pelo AppTest do Streamlit.
