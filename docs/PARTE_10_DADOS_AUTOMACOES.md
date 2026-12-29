# Parte 10 — Dados, automações e desenvolvimento

Entre como Admin e abra **Administração → Dados e Automações**. Use o seletor de etapa, as visões de conferência e os CSVs do recorte exibido. [Perfis e configuração](ACESSOS_E_NAVEGACAO.md).

## Verificação do que já existia

| Etapa | Evidência encontrada | Complemento entregue |
|---|---|---|
| P091 · Modelo de dados | Dicionário, chaves de OS, ativos, materiais, horas, medições e finanças | Histórico de status de OS, visão do grão de cada entidade e exemplo de junção agregada |
| P092 · Dicionário de indicadores | Premissas nas páginas e documentos temáticos das Partes 1–9 | Consulta estruturada com um indicador de referência para cada etapa, fórmula, fonte, data, unidade, exclusões, responsável e tratamento de ausentes ou zero |
| P093 · Base demonstrativa | Excel determinístico de 24 meses com parada entre meses, medição parcial, devolução de material e conflito de reserva | Evento explícito de reabertura de OS e recorte de janeiro a junho de 2028 com referências aos cinco casos |
| P094 · Importar e validar | Leitura do Excel oficial e auditoria de integridade em Python | Importação de remessas de OS em CSV e XLSX com validação e motivo de rejeição por linha |
| P095 · Atualização incremental | Base gerada em lote | Atualização por origem, OS e revisão em SQLite, com auditoria e reprocessamento idempotente |
| P096 · App multipáginas | Navegação Streamlit e cálculos em `src/` | Consulta à configuração compartilhada do menu, com a Parte 10 incluída |
| P097 · Filtros e detalhamento | Períodos, filtros temáticos, tabelas e CSVs por página | Consulta de OS com seleção do campo de data, cliente, contrato, município e atividade em um recorte comum |
| P098 · Desempenho e acesso | Cache da base pelo arquivo e diretrizes de segurança | Consulta de OS com projeção de colunas, permissão por linha e coluna, cache por política e versão da fonte, e CSV com o mesmo escopo |
| P099 · Alertas automáticos | OS vencidas, vigência de contratos e estoque crítico disponíveis nos módulos | Rotina Python independente, deduplicação e fechamento de episódios em SQLite, com agendamento diário opcional no Windows |
| P100 · Testar e reconciliar | Suíte pytest, AppTest, notebook e auditoria da base | Caso conhecido de R$ 350,00 com dois lançamentos de mão de obra e três de material, preservado ao filtrar uma OS inteira |

O dicionário de referência complementa as memórias de indicadores secundários das páginas temáticas. Os responsáveis identificam papéis da demonstração. [Indicadores de referência](INDICADORES_REFERENCIA.csv) · [Dicionário de dados](DICIONARIO_DADOS.md).

## Roteiro de demonstração

1. Em **P093**, confira os cinco casos de janeiro a junho de 2028. Use **Baixar OS do semestre** para obter o mesmo recorte por abertura.
2. Em **P094**, use o modelo. A remessa de exemplo tem três linhas válidas e uma com contrato fora do cadastro. Alterne para **Rejeitadas**. Em **P095**, confira a entrada inicial, a correção retroativa e o reprocessamento.
3. Em **P097**, aplique um contrato ou município e passe de **Indicadores** para **Registros**. Em **P098**, escolha o escopo restrito ao **CTR001** e confira a mesma permissão no CSV.
4. Em **P099**, selecione **30/06/2028** e antecedência de **180 dias** para incluir os três tipos de condição no exemplo.
5. Em **P100**, compare **Caso R$ 350** com **Controles da base**.

## Remessas de OS

O modelo de P094 contém os campos `origem`, `os_id`, `contrato_id`, `equipe_id`, `municipio_ficticio`, `atividade`, `status`, `data_abertura`, `data_prevista`, `data_conclusao`, `horas_realizadas` e `data_alteracao`. Use CSV UTF-8 separado por ponto e vírgula ou vírgula, ou XLSX com o cabeçalho na primeira aba. Datas de negócio aceitam ISO ou dia/mês/ano. A revisão aceita data e hora ISO sem fuso. O arquivo comporta até 2 MB e 5.000 registros.

Use somente dados fictícios nos domínios do exemplo. A validação devolve o número da linha e os motivos. P094 mantém a conferência apenas na sessão da aplicação. A rotina local processa a remessa em um banco SQLite descartável de demonstração.

```powershell
.\.venv\Scripts\python.exe -m src.automacoes_dados importar "tmp\remessa_os.csv"
```

O estado padrão é `tmp/importacao_os.sqlite3`. Uma versão mais recente atualiza a chave `origem + os_id`, inclusive quando corrige uma data de execução anterior. Uma versão antiga fica na auditoria. Versões iguais com conteúdo diferente entram como conflito. O mesmo lote fica identificado pelo seu conteúdo. Recarregá-lo preserva a posição e a contagem. Os painéis usam o Excel demonstrativo versionado como fonte.

## Alertas fora do Streamlit

```powershell
.\.venv\Scripts\python.exe -m src.automacoes_dados alertas --data 2028-06-30 --antecedencia 180
```

Cada execução detecta OS abertas após o prazo, contratos ainda vigentes próximos do fim e posições de estoque disponível no nível de segurança ou abaixo. A data padrão é o último dia da base fictícia. O estado padrão é `tmp/alertas.sqlite3`, com aberturas, confirmações e resoluções. A ausência da condição numa execução posterior fecha o episódio. Uma reincidência abre outro episódio.

No Agendador de Tarefas do Windows, a instalação pode ser conferida primeiro em modo de prévia e depois registrada na conta atual. A execução da tarefa usa o log `tmp/alertas_agendamento.log`. O resultado local consiste em histórico e contagens.

```powershell
.\scripts\agendar_alertas.ps1 -Horario '08:00'
.\scripts\agendar_alertas.ps1 -Horario '08:00' -Registrar
```

## Escopo da demonstração

P098 demonstra a mesma regra de acesso na projeção da consulta, no cache e no CSV. As duas políticas ficam definidas no servidor para dados fictícios. Autenticação e autorização de usuários reais fazem parte da futura integração com banco. A verificação atual é local, com SQLite para simular as automações. [Segurança dos dados](SEGURANCA_DADOS.md) · [Protocolo de validação](VALIDACAO_TESTES.md).

## Evidências locais da versão 1.0.0

- 136 testes aprovados e 14 células do notebook executadas.
- 93 abas no Excel, com 90 checagens da planilha e 157 validações em Python.
- Em 30/06/2028, com 180 dias de antecedência, a rotina registrou 208 ocorrências e abriu zero novos episódios ao repetir o mesmo corte. A prévia do agendamento diário foi executada.
- Chromium conferiu as larguras de 360, 390, 768, 1024, 1366 e 1920 px. Importação, exportação por escopo e reconciliação foram conferidas em 390, 768 e 1366 px. A confirmação do CSV de rejeições foi repetida em 390 px. A homologação em Safari, aparelhos físicos e ambiente publicado fica para a implantação.
