# Arquitetura e decisões

## Visão geral

O projeto usa uma arquitetura pequena porque o objetivo atual é portfólio e descoberta de produto, não operação em produção.

```text
Planilha fictícia
  └─ src/dados.py ........ leitura e validação pura
      └─ src/dados_streamlit.py ... cache por versão da fonte e escopo
          ├─ src/metricas.py ...... KPIs operacionais/financeiros
          ├─ src/parte1_diretoria.py regras dos prompts P001–P010
          ├─ src/parte2_manutencao.py regras dos prompts P011–P020
          ├─ src/parte3_instalacoes.py regras dos prompts P021–P030
          ├─ src/parte4_obras.py regras dos prompts P031–P040 e revezamento
          ├─ src/parte5_campo.py regras dos prompts P041–P050
          ├─ src/parte6_comercial.py regras dos prompts P051–P060
          ├─ src/parte7_estoque.py regras dos prompts P061–P070
          ├─ src/validacao_estoque.py conciliação de movimentos e ajustes
          ├─ src/parte8_locacao.py regras dos prompts P071–P075
          ├─ src/parte8_suporte.py regras dos prompts P076–P080
          ├─ src/validacao_locacao_ti.py chaves, calendários e eventos da Parte 8
          ├─ src/parte9_financas.py resultado, produtividade, cenários e orçamento
          ├─ src/parte9_caixa.py medições, títulos e projeção semanal
          ├─ src/validacao_financas.py conciliação por origem e lançamento
          ├─ src/consulta_os.py consulta de OS por projeção e escopo
          ├─ src/importacao_os.py validação de remessas por linha
          ├─ src/atualizacao_os.py revisões e auditoria SQLite
          ├─ src/alertas_operacionais.py situação e episódios de alerta
          ├─ src/roadmap_prompts.py registro P001–P100
          ├─ src/tributacao.py .... regras tributárias parametrizadas
          ├─ src/escala_trabalho.py regras de jornada e escala
          └─ app_pages/ ........... filtros, gráficos e explicação
```

## ADR-001 — Excel como contrato de demonstração

**Decisão:** a primeira versão lê uma única planilha versionada.

**Por quê:** é portátil, revisável por pessoas não técnicas e suficiente para os 24 meses sintéticos.

**Limite:** Excel não é banco transacional. Para produção, substituir a origem por uma camada de repositório, sem alterar funções de domínio e páginas.

## ADR-002 — cálculo fora da interface

**Decisão:** métricas, tributação e jornada ficam em módulos `src`.

**Por quê:** permite testes rápidos e reduz divergência entre telas.

**Consequência:** páginas são coordenadoras; não devem conter regras críticas escondidas em expressões de gráfico.

## ADR-003 — datas e parâmetros explícitos

**Decisão:** datas de vigência e taxas ficam nomeadas em `src/configuracao.py` e na aba `Parametros`.

**Por quê:** requisitos regulatórios mudam. Uma constante legível é mais auditável que um número perdido na UI.

**Consequência:** qualquer atualização regulatória exige teste de fronteira, documentação e changelog.

## ADR-004 — Decimal para dinheiro tributário

**Decisão:** o simulador fiscal usa `Decimal` e arredondamento `ROUND_HALF_UP` em centavos.

**Por quê:** evitar artefatos binários de ponto flutuante na memória de cálculo.

**Limite:** agregações analíticas em pandas permanecem `float`; não são escrituração contábil.

## ADR-005 — navegação multipágina nativa

**Decisão:** `st.navigation` e `st.Page`, com scripts diretos em `app_pages`.

**Por quê:** navegação clara, URL por página e compatibilidade com testes do Streamlit.

## ADR-006 — tema nativo, sem HTML/CSS injetado

**Decisão:** identidade visual somente por `.streamlit/config.toml` e componentes oficiais.

**Por quê:** acessibilidade, manutenção e compatibilidade futuras.

## ADR-007 — cache de dados baseado no arquivo

**Decisão.** `st.cache_data` recebe caminho canônico, data de modificação e tamanho do Excel. A consulta projetada inclui o escopo, com limites para quantidade de entradas e validade.

**Por quê:** evita releitura a cada interação e invalida o cache quando a planilha é trocada.

## ADR-008 — catálogo honesto

**Decisão.** P001–P100 são `Implementado`. As análises especializadas têm acesso próprio na navegação.

**Por quê:** diferenciar software executável de backlog evita uma alegação enganosa no portfólio.

## ADR-010 — uma tela compacta para a Parte 1

**Decisão:** P001–P010 são selecionados dentro de um único dashboard; gráfico e registros são modos alternativos e os controles usam quebra responsiva nativa.

**Por quê:** reduzir rolagem, preservar o contexto e facilitar apresentação em vídeo sem manter dez páginas quase idênticas.

**Limite:** a responsividade é web; não há aplicativo nativo para iOS.

## ADR-011 — confiabilidade exige eventos e leituras

**Decisão:** MTBF, MTTR e disponibilidade usam entidades específicas de ativos, eventos de manutenção e leituras mensais. Paradas sobrepostas são consolidadas antes do cálculo.

**Por quê:** derivar esses indicadores apenas da OS produziria números sem horas de operação, sem intervalo de indisponibilidade e sem separação de esperas.

**Limite:** a granularidade mensal das leituras é adequada ao portfólio, não a monitoramento em tempo real.

## ADR-012 — instalações não são derivadas apenas de ordens de serviço

**Decisão:** prontidão, janelas, avanço, ativos elétricos, inspeções, testes, pendências, horas e entregas possuem entidades próprias ligadas por `instalacao_id`.

**Por quê:** uma OS não representa adequadamente marcos, requisitos de local, pesos de montagem, tentativas de teste ou completude documental. Entidades separadas tornam cálculo, reconciliação e responsabilidades explícitos.

**Limite:** os estados e critérios são demonstrativos. Eles não autorizam parada, atividade elétrica, energização, comissionamento ou aceite contratual.

## ADR-009 — nenhum conector externo no MVP

**Decisão.** A demonstração pública usa o Excel fictício. As automações locais usam arquivos SQLite separados para remessas e alertas.

**Por quê:** reduz risco e mantém o projeto executável sem credenciais.

## ADR-013 — receita comercial e datas de posição

**Decisão.** O modelo registra valor do negócio, receita própria e eventos datados. O funil reconstrói a posição no corte. A previsão usa pesos configurados por etapa, e a carteira usa parcelas de negócios já assinados.

**Motivo.** Em representação, o valor do bem pode ser muito superior à comissão da empresa. Controlar os eventos de aquisição, pagamento e faturamento permite reconciliar valores sem antecipar fatos posteriores ao corte.

## ADR-014 — saldo de estoque na data de posição

**Decisão.** O saldo físico parte da abertura por depósito e é reconstituído pelo diário. Reservas e avarias reduzem o disponível. A contagem compara a posição no dia observado, e a decisão aprovada lança um movimento individual na data da aprovação.

**Motivo.** Reconstituir o saldo por data permite conferir divergências e localizar a venda, a requisição ou o ajuste que alterou a posição.

## ADR-015 — Calendário da frota e relógio contratual do suporte

**Decisão.** Disponibilidade, ocupação e rentabilidade usam o mesmo calendário de dias da frota. O suporte calcula o expediente por contrato e desconta a união das pausas autorizadas que intersectam o período de resolução.

**Motivo.** Uma data de posição permite reconstituir a agenda e os eventos observados. As janelas de tempo explícitas evitam duplicar pausas de SLA ou marcar conflito entre reservas consecutivas.

## ADR-016 — Grãos do resultado, faturamento e caixa

**Decisão.** Cada item de resultado tem uma competência e uma origem. A medição conecta a OS às linhas de nota e ao título. Eventos datados diminuem o saldo aberto ou alteram o vencimento. A projeção semanal parte dos compromissos conhecidos no corte.

**Motivo.** A junção direta entre uma OS, várias notas e várias baixas multiplicaria valores. A agregação por item e título torna a margem, o valor liberado e o saldo de caixa conciliáveis com suas origens.

## ADR-017 — Automação local e consulta por escopo

**Decisão.** As remessas usam origem e OS como chave, com revisão cronológica e auditada em SQLite. Alertas usam um histórico de episódios em outro arquivo SQLite. A política de leitura de OS define a projeção de colunas, os contratos autorizados e a chave de cache. A planilha é a fonte pública da demonstração.

**Motivo.** A mesma remessa pode ser retomada sem alterações duplicadas. O alerta pode ser executado por um processo independente. O CSV usa o mesmo conjunto autorizado da consulta.

## Evolução para produção

Uma arquitetura futura pode introduzir:

- interface `RepositorioDados` com implementações Excel e banco;
- autenticação OIDC e autorização por papel/contrato/equipe;
- armazenamento de parâmetros versionados e aprovados;
- pipeline de qualidade com quarentena de registros;
- observabilidade sem registrar conteúdo sensível;
- jobs para atualizações incrementais;
- trilha de auditoria de simulações e exportações;
- testes de contrato contra sistemas fonte.

Essa evolução não deve transformar o protótipo em sistema de produção apenas trocando o arquivo: segurança, governança e responsabilidade operacional precisam ser projetadas.

