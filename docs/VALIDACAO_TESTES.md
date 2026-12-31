# Validação e testes

## Suíte automatizada

Executar:

```powershell
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider
```

Cobertura funcional atual:

- catálogo com os 100 códigos P001–P100 implementados.
- Parte 1: regras, integridade das junções e as dez etapas executivas;
- Parte 2: ativos, intervalos de parada, MTBF, MTTR, disponibilidade e reincidência;
- Parte 3: prontidão, janelas, avanço ponderado, elétrica, testes, pendências, horas e entrega;
- Parte 4: Gantt, Curva S, pedidos sem dupla contagem, medições, rendimento de tinta, revisões e duas escalas 7 dias;
- Parte 5: conflito e deslocamento na agenda, validade de competência, reconciliação de exposição, custo de retrabalho, qualidade da limpeza e data de corte de aceite;
- Parte 6: conversão de propostas decididas, arredondamento de orçamento, conciliação das comissões, aquisição e pagamento no corte, honorários pendentes, histórico de renovação, evidências de venda cruzada e separação das séries da previsão. AppTest percorre P051–P060 e recalcula uma proposta no formulário;
- Parte 7: devolução por data de ocorrência, saldo e reserva no corte, ruptura antes da entrega, giro, ciclo de custódia, custo por contrato, embalagens e frete, OTIF e registro de ajuste aprovado. AppTest percorre P061–P070 e calcula uma contagem simulada;
- Parte 8: disponibilidade, ocupação, reserva contígua e sobreposta, vistoria por data, margem mensal, SLA com exceções e pausas, janela de reabertura e excedentes de franquia. AppTest percorre P071–P080 e confere uma simulação com conflito;
- Parte 9 — margem por contrato, variação por cliente, faturamento por item, crédito e renegociação, caixa semanal, produtividade, mobilização, mix, cenário e decomposição de desvios. AppTest percorre P081–P090 e recalcula o formulário de cenário.
- Parte 10 verifica os cinco casos do semestre, remessas CSV e XLSX, reprocessamento e revisão, cache por escopo e versão, fechamento de alertas e a conciliação de R$ 350,00. AppTest percorre P091–P100 e confere rejeição, filtros e projeção autorizada.
- tributação: corte em 01/03/2027, taxas, cálculo por fora, créditos e entradas inválidas;
- jornada: datas de corte, divisores, salário-hora, troca em dia útil e domingo, devolução, cota entre meses, repouso quinzenal, montagem mensal, cobertura e gravação por revisão;
- dados: abas, chaves, período, e-mails fictícios e integridade referencial;
- métricas: coerência de OS, margem, capacidade e visão executiva;
- interface: entrada, execução de todas as páginas e correspondência dos dez títulos com o menu em `streamlit.testing.v1.AppTest`.
- acessos: emissor e vigência da identidade OIDC, menu por perfil, bloqueio de páginas, acesso do desenvolvedor à auditoria e vínculo administrado em teste;
- consolidação financeira: filtro por segmento em P081 reflete o mesmo conjunto de contratos nos totais e nos lançamentos.

Na versão 0.4.1, o aceite inclui formato em reais nos registros, comparação tributária com base anterior zero e cobertura de sábado sem um sexto dia de trabalho por pessoa.

## Auditoria do Excel

A aba `Auditoria` deve mostrar `OK` para:

- 960 ordens em 24 competências mensais;
- 100 dashboards;
- primeira data em 01/01/2027;
- última data em 31/12/2028;
- 40 pessoas;
- 18 contratos;
- 36 ativos industriais;
- 480 eventos de manutenção;
- 864 leituras mensais de ativos;
- 24 instalações e 144 requisitos de prontidão;
- 48 janelas de parada e 96 registros de avanço;
- 72 ativos elétricos e 108 inspeções;
- 96 testes, 72 pendências, 96 registros de horas e 96 itens de entrega;
- 2 obras e equipes dedicadas, 16 membros e volumes das tabelas operacionais calculados pelo gerador;
- 288 oportunidades e 576 vendas fictícias;
- 12 equipamentos de locação, 7 calendários de SLA, 28 ativos de TI e 1.512 chamados;
- 1.596 itens de resultado, 1.491 títulos, 399 linhas de orçamento e conciliações financeiras;
- histórico de status de OS e 100 etapas implementadas;
- marcador de base fictícia.

A validação Python adiciona chaves únicas, relações e domínio de e-mail.

## Checklist manual da interface

1. Executar `ABRIR_APLICATIVO.bat` e confirmar a abertura automática do navegador.
2. Abrir cada item do menu lateral e conferir o título do painel.
3. Selecionar um mês e **Todos os meses**. Trocar o ano e conferir os dados da seleção. Nas telas de posição, conferir o fechamento do mês ou de dezembro.
4. Selecionar filtros que produzam conjunto vazio.
5. Conferir rótulos, unidades e datas.
6. Comparar um KPI com o detalhe da tabela.
7. Exportar CSV e abrir no Excel.
8. Simular 28/02/2027 e 01/03/2027 na página tributária.
9. Simular 15/12/2026, 16/12/2026, 15/12/2027 e 16/12/2027 na escala.
10. Confirmar que avisos jurídicos aparecem.
11. Redimensionar o navegador e verificar leitura dos gráficos.
12. Em perfis de iPhone, Android e tablet, abrir e recolher o menu pelo botão no topo. Conferir os filtros, os cartões em duas colunas no celular e a rolagem interna das tabelas. No calendário da escala, deslizar até o fim do mês, conferir os nomes fixos e baixar o arquivo.
13. Em **Ajustar escala**, cancelar uma prévia, confirmar outra e conferir a folha mensal e a semana de devolução. Montar o mês em branco, preencher as folgas em lote e verificar o bloqueio de uma grade incompleta.
14. Como visitante, conferir a ausência de Dados e Automações, Integridade da Base e Acessos inclusive ao abrir os endereços diretos. Na Escala 5x2, baixar e abrir o manual em PDF.

A validação local da navegação lateral em Chrome percorreu os dez painéis em 1366 × 768 e confirmou 310 px para cada filtro principal de etapa e período. Nos perfis emulados de iPad Mini e iPhone 13, foi possível abrir o menu, acessar **Dados e Automações** e voltar a recolhê-lo. Os testes em aparelhos físicos e após publicação são etapas distintas.

Na escala 5x2, a validação local em Chrome conferiu a troca dominical com cancelamento e salvamento. Também montou fevereiro de 2027 em branco, preencheu as folgas em lote e confirmou a revisão. Em perfil de iPhone 13 emulado, conferiu seleção, prévia e cancelamento em largura de 390 px. A persistência local foi verificada por testes de revisão em SQLite com dados fictícios.

A validação do novo menu em Chrome conferiu as três rotas restritas como visitante, o filtro de segmentos e a dispersão em P081 e o download integral do manual de sete páginas. O botão do manual apareceu no perfil emulado de iPhone 13. A migração foi executada em PostgreSQL embarcado com vínculos fictícios para verificar concessão, suspensão, bloqueios e histórico. A validação do login com o provedor e o banco da empresa depende da configuração de homologação.

Na revisão do calendário 5x2, a suíte passou com 149 testes. Em Chrome, a consulta e o CSV sinalizaram 01/05/2027 como feriado em um sábado. O teste confirmou geração mensal, salvamento e consulta da revisão, além de geração semanal seguida de cancelamento da prévia. O manual de 11 páginas foi renderizado e o arquivo baixado correspondeu ao PDF revisado. A consulta semanal e o botão do manual foram conferidos em iPhone emulado.

Na inclusão do calendário paulista, a suíte passou com 151 testes. Em Chrome, foram conferidas as cores no cabeçalho e nas células da consulta para sábado, domingo, 1º de maio e 9 de julho, além da inclusão de 8 de dezembro como feriado municipal de Guarulhos na sessão. A consulta semanal com rolagem interna foi verificada em perfil emulado de iPhone 13.

Na ampliação para 2027 e 2028 completos, a planilha foi reaberta com 93 abas e 90 verificações `OK` na aba Auditoria. A validação Python da base passou em 157 verificações e a suíte teve 154 testes aprovados. O notebook foi executado do início ao fim. Em Chrome, foram conferidos o PDF de duas páginas, o Carnaval em 29/02/2028, a consulta até 31/12/2028, os gráficos e o CSV financeiro. A comparação foi aberta também em perfil emulado de iPhone 13. A validação ocorreu no ambiente local.

Na inclusão do aniversário da capital, 15 testes da Escala 5x2 passaram. Em Chrome, foram conferidos o destaque verde e o rótulo municipal em 25/01/2027 e 25/01/2028, além do download dos dois PDFs atualizados.

Na revisão dos subtítulos e dos horários da Escala 5x2, a suíte passou com 156 testes. A validação dirigida da escala passou com 22 testes após o ajuste do rótulo do botão de CSV. Em Chrome, foram conferidos os subtítulos de manutenção e locação, os horários nos CSVs de escritório e obras e a consulta após confirmar uma troca. A consulta diária foi aberta em iPhone 13 emulado. O notebook foi executado integralmente e o manual atualizado foi renderizado.

Na revisão da jornada dos canteiros, os 156 testes passaram. A suíte conferiu os cinco dias de trabalho e as duas folgas, as jornadas de 42 e 40 horas e os cabeçalhos por data na semana de 13/12/2027. Em Chrome local, a grade de obras mostrou 07:00–16:24 por turma e por pessoa em janeiro de 2027, com saída às 16:00 em janeiro de 2028. O CSV da semana, a prévia de troca e o CSV após confirmação também foram conferidos. O notebook foi executado integralmente, a página 2 do manual foi conferida após renderização e o PDF baixado correspondeu ao arquivo atualizado.

Na revisão dos filtros e downloads da Escala 5x2, os 159 testes passaram. Em Chrome local, os filtros exibiram 04/01/2027 a 10/01/2027 e a semana que cruza fevereiro e março de 2028. Os destaques de sábado, domingo e feriado foram comparados na grade. Os PDFs de obras e de maio foram baixados e renderizados, e as planilhas de semana, mês e horários foram reabertas. Os três filtros foram exibidos em perfis emulados de iPhone 13 e iPad Mini. O manual de 11 páginas foi revisado com imagens dos controles atualizados.

Na inclusão das ocorrências de RH, a planilha foi reaberta com 95 abas e as 92 verificações da aba Auditoria em `OK`. A validação Python da base passou em 158 verificações. Os 163 testes incluíram distribuição das férias por equipe, fechamento de 110 ciclos, datas de admissão, treinamento, início e fim da licença, bloqueio de troca e cobertura na geração da escala. Com a base instalada, foram conferidos a montagem de fevereiro, o filtro de licença-maternidade, a consulta de maio com pré-admissão e treinamento, a exportação para Excel e a exibição do painel em iPhone 13 emulado. Os dados utilizados são fictícios.

Na entrega da skill Escala 5x2, o validador de skills aprovou a estrutura, os links locais foram conferidos e o perfil TOML foi lido e verificado quanto a horários, carga semanal e faixas de cobertura. Os 25 testes locais de escala, ajustes, ocorrências e exportação passaram. Os cenários comerciais da skill são exemplos de configuração para a futura implantação em cada cliente.

Na inclusão de **Folgas por semana**, os 166 testes locais passaram. Em Chrome, foi conferida a consulta de dezembro de 2027 para uma equipe, com cinco blocos semanais, incluindo o de 27/12 a 02/01. O PDF baixado foi renderizado e o XLSX foi reaberto. A visão semanal foi conferida também em iPhone 13 emulado.

Na inclusão do **Calendário individual**, da **distribuição automática de folgas** e da **Apresentação mensal**, a suíte local passou com 174 testes. Em Chrome, foram conferidos o calendário de maio de 2027 da Mecânica Alfa, o antes e depois da geração de 04/01 a 10/01/2027 do Vale do Cedro e os downloads do fechamento de dezembro de 2028. O Excel do calendário reconciliou 55 folgas em 42 datas. Os PDFs foram renderizados e o arquivo de cinco slides foi reaberto no PowerPoint. A coluna de colaboradores do calendário e as decisões do fechamento foram conferidas em iPhone 13 emulado. A validação foi local.

Na revisão anual da Escala 5x2, a geração e o ciclo de referência foram conferidos nas 104 semanas de cada canteiro. A verificação abrangeu a distribuição nominal `2, 2, 2, 2, 2, 2, 4`, as cinco jornadas planejadas por semana, as funções e a alternância dominical. Em Chrome, a Mecânica Alfa apareceu com cinco registros **F** no dia 25/01/2027 antes da revisão, e com quatro **F** e um **PF** após confirmar um plantão. O PDF foi renderizado e o Excel reaberto para conferir os códigos. Um iPhone 13 emulado em sessão separada mostrou o feriado fechado, de acordo com o isolamento da demonstração.

Na correção do Vale do Cedro, a consulta local leu a Revisão 1 e restringiu seus ajustes à semana de 04 a 10/01/2027. Conferimos as 104 semanas da equipe, com `2, 2, 2, 2, 2, 2, 4` nas folgas do ciclo e sem sequência de sete dias de trabalho no ciclo nominal. No Chrome, verificamos os períodos de 22 a 28/02/2027, 29/03 a 04/04/2027, 29/05 a 04/06/2028 e 30/10 a 05/11/2028. O PDF e o Excel baixados para o último período reproduziram a linha de folgas do ciclo e preservaram o feriado no dia 02/11. Com as ocorrências ativas, o gerador encontrou a distribuição alvo em três desses períodos e identificou a falta de cobertura para a função Auxiliar de obra de 29/03 a 04/04/2027. A confirmação da primeira semana permanece na Revisão 1 do SQLite.

Na reorganização da Escala 5x2 e inclusão do remanejamento, 183 testes passaram. Em Chrome, conferimos a ordem dos botões, as ajudas, o bloqueio para a semana de 29/03 a 04/04/2027 e a confirmação de um turno de apoio em 02/06/2027 em sessão de demonstração. A consulta exibiu o remanejamento na origem e o apoio no destino. O menu foi conferido também em iPhone 13 emulado. Os testes com SQLite verificaram a gravação conjunta das duas revisões e o bloqueio de uma prévia desatualizada.

Na revisão responsiva, as 13 guias públicas foram abertas no Chrome em perfis emulados de iPhone 13 e Pixel 7. As principais guias também foram conferidas em larguras de PC e notebook, no perfil de iPad Mini e em 320 px. Nos dois perfis de celular, foram verificados o acesso pelo menu, a rolagem do calendário mensal com a coluna de nomes fixa e o download em XLSX. Os 183 testes Python passaram em duas execuções complementares. A conferência em aparelhos físicos e na versão publicada é feita separadamente.

Na revisão dos filtros de Ano e Mês, os 186 testes passaram. Em Chrome local, a seleção de um mês e do ano completo foi verificada nas 12 guias atualizadas. Na Diretoria, a troca entre Gráfico, Registros e Apresentação preservou o recorte. Gráfico e Registros couberam sem rolagem da página em 1280 × 720, 1366 × 768 e 1920 × 1080. As dez etapas da Diretoria também foram conferidas em uma janela de 1366 × 680. A navegação mensal foi conferida em iPhone 13 emulado.

Na revisão dos painéis compactos, 56 testes passaram. Em Chrome local, as visões Gráfico e Registros de Ordens de Serviço Gerais e Capacidade das Equipes couberam sem rolagem da página em 1280 × 720, 1366 × 680 e 1920 × 1080. Os controles também foram conferidos em iPhone emulado. A validação reabriu os cinco arquivos XLSX baixados, incluindo Registros, Lançamentos e Comparação mensal de Finanças.

## Antes de publicar

Com o ambiente virtual instalado, execute o comando abaixo no PowerShell, na raiz do projeto.

```powershell
.\VALIDAR_ANTES_PUBLICAR.cmd
```

O atalho verifica a sintaxe dos módulos Python, executa a suíte de testes e audita a base fictícia. Depois, confira as mudanças no Git.

```powershell
git status --short
git diff --check
git diff -- . ':!outputs/projeto_engenharia_v1/*.xlsx'
```

Pesquise padrões sensíveis sem exibir valores:

```powershell
rg -n "password|secret|token|api[_-]?key|BEGIN .*PRIVATE KEY" . \
  -g "!.venv/**" -g "!node_modules/**" -g "!outputs/**"
```

Toda ocorrência deve ser explicada como placeholder/documentação ou removida.

## Critério de aceite

- todos os testes passam;
- compilação passa;
- base é válida;
- Excel abre sem reparo e Auditoria fica verde;
- nenhuma exceção aparece nas páginas;
- documentos refletem as premissas da versão;
- não há segredos nem dados reais.

