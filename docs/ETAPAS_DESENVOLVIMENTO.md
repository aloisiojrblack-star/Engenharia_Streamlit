# Etapas de desenvolvimento

O projeto segue incrementos pequenos, demonstráveis e reversíveis. Cada etapa tem entregáveis, critérios de saída e um risco principal.

## Etapa 0 — enquadramento e segurança

**Objetivo:** definir o problema sem tocar em dados reais.

Entregáveis:

- atividades atendidas e decisões prioritárias;
- classificação inicial dos dados;
- regra de que o portfólio usa somente dados sintéticos;
- fontes oficiais para requisitos tributários e trabalhistas;
- limites: não emitir nota, não pagar, não substituir sistemas oficiais.

Critério de saída: escopo aprovado e nenhum conector de produção configurado.

## Etapa 1 — fundação técnica

**Objetivo:** tornar a execução reproduzível.

Entregáveis:

- Python 3.11 e ambiente virtual;
- dependências fixadas;
- estrutura `src`, `app_pages`, `tests`, `docs`, `outputs`;
- tema Streamlit nativo, sem CSS injetado;
- cache da leitura do Excel invalidado por data de modificação;
- `.gitignore`, secrets de exemplo e workflow de CI.

Critério de saída: todos os módulos compilam.

## Etapa 2 — modelo e base fictícia

**Objetivo:** representar 18 meses de operação sem usar informação real.

Entregáveis:

- Excel de 01/01/2027 a 30/06/2028;
- chaves estáveis para equipes, pessoas, contratos, OS, fornecedores e compras;
- tabelas de fatos para apontamentos, faturamento, folha e escala;
- parâmetros e fontes em aba própria;
- auditoria interna e validação em Python;
- dicionário de dados.

Critério de saída: todas as verificações retornam `OK` e os 18 meses estão presentes.

Risco principal: uma base sintética parecer real. Mitigação: nomes, documentos, e-mails e avisos explicitamente fictícios.

## Etapa 3 — Parte 1 executiva

**Objetivo:** implementar os dez primeiros prompts em uma experiência compacta e demonstrável.

Entregáveis:

- P001–P010 selecionáveis em uma única tela;
- filtros de período preservados entre as etapas;
- indicadores e visual principal adequados a cada decisão;
- modo alternativo de registros, seleção de linha e exportação CSV;
- premissas e fontes internas disponíveis na própria tela;
- quebra responsiva de controles e cartões.

Critério de saída: todas as etapas são reconciliáveis com a base fictícia e renderizam sem exceção nos testes.

## Etapa 3.1 — Parte 2 de manutenção industrial

**Objetivo:** sustentar decisões de backlog, preventiva, confiabilidade e custo sem derivar indicadores apenas da OS.

Entregáveis:

- cadastro de 36 ativos fictícios;
- 360 eventos preventivos/corretivos e 648 leituras mensais;
- P011–P020 em uma única tela compacta;
- MTBF com controle de leituras ausentes;
- MTTR com espera e deslocamento separados;
- disponibilidade com consolidação de sobreposições;
- vínculo entre reincidência e OS original;
- testes de intervalos, denominadores, chaves e interface.

Critério de saída: os indicadores de manutenção podem ser reconciliados com ativos, eventos e leituras, e as vinte primeiras etapas do roadmap ficam implementadas.

## Etapa 3.2 — Parte 3 de instalações e comissionamento

**Objetivo:** acompanhar prontidão, montagem, elétrica, testes e entrega com entidades próprias e regras auditáveis.

Entregáveis:

- 24 instalações fictícias e seus requisitos de prontidão;
- janelas de parada com autorização, materiais e duração;
- avanço ponderado de montagem com quantidades instaladas e aceitas;
- 72 ativos elétricos e 108 inspeções;
- testes de aceitação e pendências de comissionamento;
- horas orçadas e apontadas por etapa;
- checklist de entrega técnica;
- P021–P030 em uma única tela compacta e responsiva;
- testes das regras, relações e renderização das dez etapas.

Critério de saída: P001–P030 constam como implementados, a planilha passa na auditoria e todas as etapas da Parte 3 renderizam sem exceção.

## Etapa 4 — transições de 2027

**Objetivo:** separar cenário regulatório de regra fixa.

Entregáveis:

- simulador fiscal com datas, taxas, regimes demonstrativos, créditos e comparativo;
- simulador de jornada com 6x1/5x2, 42h/40h, divisores e cobertura;
- fontes oficiais, data de consulta e alertas de limitação;
- testes exatos nas datas de corte.

Critério de saída: cada número exibido pode ser explicado por parâmetros e memória de cálculo.

Risco principal: regra desatualizada. Mitigação: vigências explícitas, changelog e revisão profissional antes de uso real.

## Etapa 5 — validação com usuários

**Objetivo:** confirmar que o painel muda decisões, não apenas apresenta gráficos.

Roteiro:

1. entrevistar operação, contratos, financeiro, fiscal e RH;
2. validar definição, dono e frequência de cada KPI;
3. medir tempo para encontrar uma exceção;
4. registrar dúvidas e decisões em backlog;
5. retirar métricas sem ação associada;
6. aprovar faixas de alerta e níveis de acesso.

Critério de saída: aceite por papel e lista priorizada de melhorias.

## Etapa 6 — integração controlada

**Objetivo:** conectar fontes homologadas somente quando a governança estiver pronta.

Pré-requisitos:

- autenticação e autorização por perfil;
- contrato de dados, classificação e responsável;
- ambientes separados;
- conta de serviço com menor privilégio;
- mascaramento e logs de acesso;
- qualidade e reconciliação com o sistema fonte;
- plano de rollback e continuidade.

Critério de saída: homologação de segurança, negócio e responsável pelos dados.

## Etapa 7 — publicação do portfólio

**Objetivo:** mostrar competência sem expor empresa ou pessoa.

Checklist:

- testes e validação verdes;
- histórico sem segredos;
- somente Excel fictício versionado;
- capturas revisadas;
- README com problema, arquitetura, resultados e limites;
- licença escolhida pelo proprietário;
- repositório remoto e visibilidade confirmados;
- demonstração publicada em ambiente separado, se desejado.

Critério de saída: outra pessoa consegue clonar, instalar, executar e compreender o projeto.

## Parte 4 — Administração de obras, pintura e engenharia

P031–P040 entregam o planejamento, as medições, a produtividade, o diário, as mudanças de escopo e a projeção de custos. O aceite inclui cobertura de 77 domingos por canteiro, alternância de folga e testes de referência para compras apropriadas e rendimento de tinta. [Parte 4](PARTE_4_OBRAS_PINTURA_ENGENHARIA.md)

## Parte 5 — Equipes de campo, segurança, qualidade e limpeza

P041–P050 entregam agenda, capacidade, competências, horas de campo, segurança, não conformidades, retrabalho, limpeza e aceite. A validação cruza os eventos por data, os custos por contrato e as reclamações com a frequência cumprida. [Parte 5](PARTE_5_CAMPO_QUALIDADE_LIMPEZA.md)

## Parte 6 — Comercial, representação e intermediação

P051–P060 entregam o funil, a simulação de orçamento e as análises de conversão, execução, comissões, honorários, renovações, venda cruzada e previsão. O aceite confere a posição no corte e a reconciliação do valor do negócio com a receita própria. [Parte 6](PARTE_6_COMERCIAL_REPRESENTACAO.md)

## Parte 7 — Compras, estoque, ferramentas e varejo

P061–P070 entregam análises de varejo, reposição, giro, custos de materiais, custódia, cotações, OTIF e inventário. O aceite confere o saldo por data, os movimentos de origem e o registro de ajuste aprovado. [Parte 7](PARTE_7_COMPRAS_ESTOQUE_VAREJO.md)

## Parte 8 — Locação de equipamentos e suporte de TI

P071–P080 entregam frota, ocupação, agenda, vistorias, margem de locação, chamados, SLA, resolução no primeiro contato, recorrência e franquia. O aceite confere o conflito de agenda, a conciliação das diárias e os estados do suporte na data de posição. [Parte 8](PARTE_8_LOCACAO_SUPORTE_TI.md)

## Parte 9 — Finanças, rentabilidade e tomada de decisão

P081–P090 entregam resultado por contrato e cliente, faturamento, recebíveis, caixa semanal, margem por hora, mobilização, equilíbrio, cenários e previsto versus realizado. O aceite confere as conciliações de competência e caixa e as mudanças de premissas. [Parte 9](PARTE_9_FINANCAS_RENTABILIDADE.md)

## Parte 10 — Dados, automações e desenvolvimento

P091–P100 consolidam o modelo e as evidências, validam remessas, demonstram o reprocessamento incremental, aplicam consulta com escopo e registram alertas em rotina independente. O aceite inclui o caso de R$ 350,00 após a junção de duas origens. [Parte 10](PARTE_10_DADOS_AUTOMACOES.md)

