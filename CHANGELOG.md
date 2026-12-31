# Changelog

Todas as mudanças relevantes deste projeto serão registradas aqui.

## [Não publicado]

- Centraliza Apresentação abaixo do título da Diretoria e compacta Ordens de Serviço Gerais e Capacidade das Equipes em visões de Gráfico e Registros.
- Exporta para Excel os registros de Ordens e Capacidade, os registros e lançamentos de Finanças e a comparação mensal.
- Adiciona a versão HTML do README para GitHub Pages, com o banner e as cores do aplicativo.
- Retira o atalho para o catálogo da abertura do README.
- Resume a seção de testes no README e reúne os comandos de verificação no guia técnico de validação.
- Simplifica o README para apresentação no portfólio e resume o fluxo da Escala 5x2.
- Reorganiza o README de portfólio com banner, índice navegável, roteiro de demonstração e links para a documentação técnica.
- Substitui o filtro de período por Ano e Mês nos painéis e no simulador tributário. Inclui o ano completo na opção Todos os meses e mantém a franquia de suporte apurada por competência.
- Reduz o banner da Diretoria em 25%, posiciona Apresentação ao lado de Exibição e ajusta a altura do gráfico e dos registros para a tela de computador.
- Adapta a interface para celular e tablet com alvos de toque maiores, indicadores em duas colunas no celular, filtros que quebram em novas linhas e calendário da escala com rolagem interna.
- Atualiza o nome público para **Engenharia e Gestão Estratégica**, posiciona o título acima do menu lateral e exibe o banner na página inicial.
- Reorganiza a Escala 5x2, com quatro visões principais, ajuda por botão e recursos de treinamento abaixo do painel. As visões complementares ficam disponíveis por configuração.
- Permite revisar e confirmar o remanejamento de um turno entre obras, com validação da cobertura de origem e atualização conjunta das duas escalas.
- Restringe as revisões antigas das obras às semanas efetivamente alteradas e mostra as folgas do ciclo separadas dos X visíveis no calendário e nos downloads.
- Aplica a distribuição semanal de folgas aos dois canteiros durante todo o calendário de 2027–2028, com revezamento dominical.
- Fecha o expediente nos feriados confirmados e adiciona revisão de plantão com tratamento em dobro ou folga compensatória, refletida nas consultas e nos downloads da escala.
- Adiciona o fechamento mensal em Diretoria e Contratos, com dez indicadores, tendências, prioridades e exportação em PDF e PowerPoint.
- Equilibra a distribuição de folgas na escala automática e mostra por dia o efetivo e as folgas vigentes e propostos.
- Adiciona o calendário individual da equipe com dias agrupados por semana, códigos de escala, totais de folgas e exportação em PDF e Excel.
- Adiciona a consulta de folgas por equipe em blocos semanais, com exportação do mesmo relatório em PDF e Excel.
- Consolida a documentação da Escala 5x2 no README e inclui uma skill portátil com implantação técnica, modelo de perfil, cenários por segmento e testes de aceite.
- Adiciona cargos e admissões fictícias, férias por ciclo, licença-maternidade, afastamentos e treinamento à base Excel e à Escala 5x2. Consultas, downloads, cobertura e montagem consideram a disponibilidade em cada dia.
- Inclui filtros de ano, mês e semana de segunda a domingo na Escala 5x2, downloads em PDF e Excel e verde-claro uniforme para sábados e domingos.
- Aplica a jornada diária por vigência aos canteiros da Escala 5x2, às trocas, às prévias e aos CSVs de consulta.
- Simplifica os subtítulos dos painéis e inclui horários na cobertura, na escala individual, nos canteiros, na consulta diária e nas prévias de alteração da Escala 5x2.
- Inclui o aniversário da cidade de São Paulo em 25 de janeiro de 2027 e 2028, com abrangência municipal indicada na Escala 5x2, no calendário em PDF e no manual.
- Amplia a base fictícia até dezembro de 2028 e inclui a comparação financeira de 2027 e 2028 por competência mensal, com variações e CSV.
- Adiciona o PDF de feriados 2027–2028 na Escala 5x2 e sinaliza Carnaval, Cinzas e Corpus Christi para planejar o expediente.
- A Escala 5x2 inclui automaticamente os feriados do Brasil e de São Paulo. O cadastro manual recebe feriados municipais e a grade usa tons de verde nas datas e células de fins de semana e feriados.
- A Escala 5x2 passa a destacar sábados, domingos e feriados, consultar a grade semanal ou mensal e gerar um rascunho automático editável. O manual inclui o calendário e exemplos de folgas, revezamento e remuneração.
- Restringe Dados e Automações, Integridade da Base e a gestão de Acessos por perfil. Prepara login OIDC e armazenamento das permissões no Supabase.
- Consolida as análises duplicadas no menu e inclui filtro de segmento e comparação de receita e margem em P081.
- Adiciona o manual ilustrado em PDF para montar escalas semanais e mensais, trocar dias e validar a revisão.
- Escala 5x2 com trocas individuais ou em lote em qualquer dia, devolução de domingo e montagem mensal em branco ou a partir da grade atual. A revisão compara os dias e as cotas antes da confirmação.
- Os dez painéis passam a usar o menu lateral e exibem o título temático sem numeração. Os controles de etapa e período usam a mesma largura compacta.

## [1.0.0]

- Completadas as etapas P091–P100 com reaproveitamento da navegação, validações e dados operacionais existentes.
- Acrescentados histórico de status de OS, dicionário de indicadores de referência e evidências para os cinco casos do semestre.
- Incluídas importação CSV e XLSX com rejeições por linha, atualização incremental auditada e consulta com projeção e escopo.
- Adicionada rotina local de alertas com deduplicação, resolução e agendamento opcional no Windows.
- Conferência de R$ 350,00 por OS, 93 abas no Excel e 100 etapas no catálogo.

## [0.10.0]

- Implementadas P081–P090 no painel compacto de finanças e rentabilidade, com informações por contrato, cliente e centro de custo.
- Adicionados conciliação de medições, notas e títulos, posição de pagamentos e créditos e fluxo semanal de caixa.
- Incluídos custo de mobilização, ponto de equilíbrio por mix, simulação de resultado e caixa e decomposição de desvios orçamentários.
- Acrescentadas nove tabelas fictícias, com 92 abas no Excel e 90 etapas implementadas no catálogo.

## [0.9.0]

- Implementadas as etapas P071–P080 em um painel compacto de locação e suporte de TI, com gráficos, tabelas e exportação CSV.
- Adicionados calendário de frota, simulação de conflito, vistorias, ocupação e margem mensal por equipamento.
- Incluídos calendário por contrato, pausas de SLA, janela de reabertura, incidentes recorrentes e projeção de franquia.
- Acrescentadas 11 tabelas fictícias, com 83 abas no Excel e 80 etapas implementadas no catálogo.

## [0.8.0]

- Implementadas as etapas P061–P070 no painel compacto **Compras, estoque e varejo**, com filtros, gráficos e registros exportáveis.
- Adicionados diário de estoque por depósito, projeção de ruptura, curva ABC com criticidade, custódia de ferramentas e custos de requisições por contrato.
- Incluídas cotações normalizadas, desempenho OTIF, histórico de ajustes de inventário e simulador de divergências.
- Acrescentadas 11 tabelas fictícias, com 72 abas no Excel e 70 etapas implementadas no catálogo.

## [0.7.0]

- Adicionado o painel compacto **Comercial e intermediação** com as etapas P051–P060, filtros, gráficos e exportação CSV.
- Incluído simulador de propostas com itens, preço, desconto, parcelas e margem, além da comparação com consumos executados.
- Adicionada a posição por data para o funil, as comissões, os honorários e as renovações. A previsão acompanha separadamente o fechamento ponderado e a carteira assinada.
- Base ampliada para 61 abas fictícias, com 12 tabelas comerciais e validações de vínculos e valores. Catálogo atualizado para 60 etapas implementadas.

## [0.6.0]

- Entregue a Parte 5 com P041–P050 em uma tela compacta, com dados fictícios e CSVs filtrados.
- Adicionadas análises de agenda, capacidade, competências, segurança, não conformidades, limpeza e aceite.
- Incluída a conciliação do custo de retrabalho com a margem de referência e do faturamento condicionado ao aceite.
- Base ampliada para 49 abas e catálogo atualizado para 50 etapas implementadas.

## [0.5.0]

- Entregue a Parte 4 com P031–P040, do Gantt à previsão de custo final.
- Adicionadas duas obras de grande porte e escalas 5x2 com duas turmas por canteiro, folgas alternadas e cobertura aos domingos.
- Menu rebatizado com os nomes dos painéis e Excel ampliado para 37 abas.
- Diário de obra com consulta a impedimentos, escala semanal e imagem ilustrativa de um dos canteiros.

## [0.4.1]

- Atualizados os nomes demonstrativos de clientes, pessoas, equipamentos, projetos e unidades no Excel e nos registros das Partes 1–3.
- Valores da Parte 1 passaram a exibir pontos de milhar e vírgula decimal. O catálogo do projeto passou a ser consultado na documentação, com a opção Roadmap retirada do menu.
- O comparativo tributário passou a usar os parâmetros compartilhados com o documento simulado e a mostrar diferença em reais, percentual e direção da mudança.
- A escala ganhou modelos selecionáveis de trabalho e folga, incluindo duas turmas para cobertura de segunda a sábado.
- O padrão V3 e o README da Precificação foram incorporados à orientação de desenvolvimento.

## [0.4.0] — 2026-12-23

### Adicionado

- Parte 3 com P021–P030 em um dashboard compacto de instalações e comissionamento;
- 24 instalações, 144 requisitos de prontidão e 48 janelas de parada fictícias;
- 96 registros de avanço de montagem e 96 registros de horas de instalação;
- 72 ativos elétricos, 108 inspeções e 96 testes de aceitação;
- 72 pendências de comissionamento e 96 itens de entrega técnica;
- documentação das fórmulas, fontes, limitações operacionais e regras de segurança.

### Alterado

- roadmap atualizado para 30 etapas implementadas e 70 planejadas;
- Excel expandido de 17 para 27 abas, com 20 verificações internas aprovadas;
- validação referencial ampliada para instalações, elétrica, equipes e contratos;
- indicador de intervenções conta eventos únicos por ativo industrial.

### Validação

- 50 testes automatizados aprovados;
- compilação, renderização das dez etapas, auditoria e inspeção da planilha aprovadas.

## [0.3.0] — 2026-12-23

### Adicionado

- Parte 2 com P011–P020 em um dashboard compacto de manutenção industrial;
- cadastro de 36 ativos industriais fictícios;
- 360 eventos preventivos/corretivos e 648 leituras mensais;
- cálculos de backlog, MTBF, MTTR, disponibilidade, custo, criticidade e eficácia;
- consolidação de intervalos de parada sobrepostos por ativo;
- vínculo entre reincidência e OS original com janela configurável;
- documentação das regras, fórmulas e limites da Parte 2.

### Alterado

- roadmap atualizado para 20 etapas implementadas e 80 planejadas;
- Excel expandido de 14 para 17 abas, mantendo auditoria interna;
- ordens de serviço enriquecidas com ativo, técnico, bloqueio e aceite.

### Validação

- 42 testes automatizados aprovados;
- compilação, renderização das dez novas etapas e auditoria da base aprovadas.

## [0.2.0] — 2026-12-23

### Adicionado

- Parte 1 com P001–P010 selecionáveis em uma única tela executiva;
- regras de domínio, premissas e reconciliação para as dez etapas;
- roadmap oficial P001–P100 derivado da lista de prompts fornecida;
- testes de integridade das etapas, junções, carteira e fila de decisões;
- documentação específica da Parte 1 e de comportamento responsivo.

### Validação

- 34 testes automatizados aprovados;
- compilação dos módulos e auditoria integral da planilha aprovadas.

### Alterado

- navegação movida para o topo e layout compactado para reduzir rolagem;
- gráfico e registros passaram a ser visualizações alternativas na mesma tela;
- catálogo antigo D001–D100 substituído pelo roadmap P001–P100;
- planilha demonstrativa sincronizada com 10 itens implementados e 90 planejados.

## [0.1.0] — 2026-12-23

### Adicionado

- aplicação Streamlit multipágina com seis dashboards do MVP;
- base Excel fictícia de 18 meses, 14 abas e auditoria interna;
- dashboards de ordens de serviço, capacidade e margem contratual;
- simuladores de transição tributária 2027 e escala 5x2;
- catálogo inicial versionado D001–D100, posteriormente substituído pelo roadmap P001–P100;
- 24 testes de domínio, dados, métricas e interface;
- documentação de segurança, arquitetura, etapas e GitHub.

### Premissas regulatórias

- corte demonstrativo de CBS/IBS em 01/03/2027;
- jornada 5x2 de 42 horas em 16/12/2026 e 40 horas em 16/12/2027.

