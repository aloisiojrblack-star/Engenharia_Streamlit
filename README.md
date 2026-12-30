# Engenharia e Gestão Estratégica

Portfólio demonstrativo em Python e Streamlit para empresas de serviços de engenharia. O projeto transforma uma base **100% fictícia**, com 24 meses de operação simulada, em apoio para decisões sobre ordens de serviço, capacidade, margem contratual, transição tributária e escala 5x2.

A página inicial exibe o banner em até 52,5% da largura disponível, preservando a imagem inteira e as proporções originais.

> Versão 1.0.0. Cem etapas em dez dashboards temáticos, visões operacionais complementares e uma base Excel auditada.

## O problema de negócio

Empresas que combinam manutenção industrial, instalações, obras, engenharia, locação, comércio técnico e suporte precisam reconciliar decisões que normalmente ficam separadas:

- demanda e backlog de ordens de serviço;
- disponibilidade e faturabilidade das equipes;
- receita, custo direto e margem por contrato;
- adequação de documentos, fornecedores e créditos à transição CBS/IBS;
- cobertura de turnos e custo-hora após a substituição da escala 6x1 pela 5x2;
- governança para que dados sensíveis não acabem no código ou no portfólio público.

Este repositório cria uma base segura para esse desenvolvimento sem usar dados reais.

## Entregas funcionais

O menu lateral organiza os painéis por processo. **Ordens de Serviço Gerais** inclui serviços sem ativo cadastrado. **Capacidade das Equipes** compara horas disponíveis, trabalhadas e faturáveis. A análise de margem por contrato está em **Finanças e Rentabilidade → P081**, com filtro de segmentos. Em telas estreitas, abra o menu pelo botão no canto superior esquerdo.

Nos painéis operacionais e financeiros, selecione **Ano** e **Mês**. **Todos os meses** inclui janeiro a dezembro do ano escolhido. Nas telas de posição, como Estoque e Frota, o corte usa o último dia do mês ou 31 de dezembro. O comparativo **2027 × 2028** de Finanças mantém os dois anos lado a lado.

Em **Diretoria e Contratos**, **Apresentação** fica ao lado de **Exibição**. Em computador, o banner divide a faixa superior com o título e a grade ou o gráfico usa o espaço disponível abaixo dos indicadores. Em **Reforma tributária 2027**, a simulação por ano mostra uma operação com a mesma base em cada mês.

A Parte 1 transforma os dez primeiros prompts enviados em etapas selecionáveis da mesma tela. Apenas um gráfico ou uma tabela compacta é mostrado por vez, facilitando navegação e gravação do vídeo de portfólio.

| Código | Etapa da Parte 1 | Decisão apoiada |
|---|---|---|
| P001 | Painel da diretoria | Consolidar receita, margem, carteira, atrasos e horas |
| P002 | Resultado por atividade | Comparar as linhas de serviço com a mesma regra financeira |
| P003 | Carteira a executar | Distribuir o saldo contratado ainda não executado |
| P004 | Saúde dos contratos | Explicar prazo, avanço, custo, margem e alertas |
| P005 | Concentração de clientes | Medir dependência de receita e carteira |
| P006 | Mapa de operações | Identificar local, responsável e pendências operacionais |
| P007 | Metas e desvios | Comparar realizado e referência mensal |
| P008 | Fila de decisões | Priorizar exceções, responsáveis e próximas ações |
| P009 | Comparar períodos | Comparar janelas equivalentes e seus dias úteis |
| P010 | Reunião operacional | Preparar uma pauta semanal reconciliável |

### Apresentação mensal da Diretoria

Em **Diretoria e Contratos → Apresentação**, escolha o **Mês de fechamento**. A tela reúne dez indicadores financeiros e operacionais, compara com o mês anterior e mostra a tendência dos últimos três meses disponíveis. Em **Decisões**, veja até três prioridades com a área sugerida e a próxima ação. Escolha **PDF** ou **PowerPoint** para baixar cinco páginas com resumo, gráficos, indicadores, ações e método. O primeiro mês da base aparece como referência inicial.

Os indicadores são recalculados a cada fechamento a partir da base fictícia. Os limites de atenção e as referências do formato estão em [Como interpretar o fechamento executivo](docs/APRESENTACAO_DIRETORIA.md).

A Parte 2 implementa P011–P020 no mesmo padrão compacto:

| Código | Etapa da Parte 2 | Decisão apoiada |
|---|---|---|
| P011 | Painel de ordens de serviço | Acompanhar a OS da abertura ao aceite |
| P012 | Backlog de manutenção | Converter horas restantes em semanas de capacidade |
| P013 | Plano preventivo | Comparar intervenções previstas e realizadas |
| P014 | Falhas recorrentes | Priorizar ativo, componente e modo de falha |
| P015 | Tempo entre falhas | Calcular MTBF e explicitar leituras ausentes |
| P016 | Tempo médio de reparo | Calcular MTTR separando esperas e deslocamento |
| P017 | Disponibilidade dos ativos | Descontar paradas sem duplicar sobreposições |
| P018 | Custo por equipamento | Comparar custo total e custo por hora operada |
| P019 | Criticidade dos ativos | Cruzar impacto, redundância, reposição e preventiva |
| P020 | Eficácia do reparo | Relacionar retorno pelo mesmo defeito à OS original |

A Parte 3 implementa P021–P030 com dados próprios de instalações e comissionamento:

| Código | Etapa da Parte 3 | Decisão apoiada |
|---|---|---|
| P021 | Carteira de instalações | Priorizar projetos, etapas, bloqueios e prazos |
| P022 | Prontidão do local | Verificar requisitos antes da mobilização |
| P023 | Janelas de parada | Confirmar duração, materiais e autorização |
| P024 | Avanço de montagem | Medir avanço instalado e aceito com pesos |
| P025 | Ativos elétricos | Consolidar situação, inspeções e intervenções |
| P026 | Inspeções elétricas | Priorizar anomalias por gravidade e prazo |
| P027 | Testes de aceitação | Distinguir primeira aprovação e correção |
| P028 | Pendências de comissionamento | Tratar bloqueios, vencimentos e impacto |
| P029 | Horas de instalação | Comparar orçamento e apontamento por etapa |
| P030 | Entrega técnica | Conferir documentação, testes, treinamento e aceite |

A Parte 4 implementa P031–P040 em **Obras, Pintura e Engenharia**, com Gantt, Curva S, orçamento, medições, pintura, diário, aditivos, revisões e previsão de custo final. [Escopo e regras da Parte 4](docs/PARTE_4_OBRAS_PINTURA_ENGENHARIA.md).

A Parte 5 implementa P041–P050 em **Campo, Qualidade e Limpeza**, com agenda, capacidade por especialidade, competências, horas, segurança, desvios, retrabalho, limpeza e aceite. [Escopo e regras da Parte 5](docs/PARTE_5_CAMPO_QUALIDADE_LIMPEZA.md).

Para demonstrar a Parte 5, abra **P041 · Agenda de campo → Registros** e localize atendimentos em conflito. Depois, use **P049 · Qualidade da limpeza** para conferir a reincidência com frequência cumprida e **P050 · Aceite do cliente** para localizar o faturamento condicionado.

A Parte 6 implementa P051–P060 em **Comercial e Intermediação**, com funil, conversão, orçamento editável, precisão da execução, representação, comissões, honorários, renovações, venda cruzada e previsão. Em **P053 → Simular**, altere os custos ou o desconto e recalcule a margem. Em **P060 → Carteira assinada**, confira as parcelas contratadas do horizonte. [Escopo e regras da Parte 6](docs/PARTE_6_COMERCIAL_REPRESENTACAO.md).

A Parte 7 implementa P061–P070 em **Compras, Estoque e Varejo**, com vendas, saldos por depósito, rupturas, curva ABC, giro, custódia, requisições, cotações, desempenho de fornecedores e inventário. Para demonstrar, compare a previsão de ruptura em **P063 → Registros** e simule uma divergência em **P070 → Simular**. [Escopo e regras da Parte 7](docs/PARTE_7_COMPRAS_ESTOQUE_VAREJO.md).

A Parte 8 implementa P071–P080 em **Locação e Suporte de TI**, com disponibilidade, ocupação, reservas, vistorias, margem da frota, chamados, SLA, resolução no primeiro contato, recorrência e franquia. Para demonstrar, abra **P073 → Simular** e compare um conflito de agenda. Depois, use **P077 → Alertas** e **P080 → Excedentes**. [Escopo e regras da Parte 8](docs/PARTE_8_LOCACAO_SUPORTE_TI.md).

A Parte 9 implementa P081–P090 em **Finanças e Rentabilidade**, com contribuição por contrato e cliente, executado a faturar, contas a receber, caixa semanal, margem por hora, mobilização, ponto de equilíbrio, cenários e previsto versus realizado. Para demonstrar, confira o primeiro fechamento insuficiente em **P085** e altere o preço em **P089 → Simular**. [Escopo e roteiro da Parte 9](docs/PARTE_9_FINANCAS_RENTABILIDADE.md).

A Parte 10 completa P091–P100 em **Dados e Automações**, disponível ao perfil Admin. Reúne modelo de dados, catálogo, validação de remessas, atualização incremental e alertas locais. A etapa P100 reconcilia uma OS de controle de **R$ 350,00**. [Verificação, comandos e roteiro da Parte 10](docs/PARTE_10_DADOS_AUTOMACOES.md).

O catálogo registra **100 etapas implementadas**. [Catálogo P001–P100](docs/CATALOGO_100_DASHBOARDS.md).

O relacionamento entre o catálogo e as 16 atividades empresariais informadas está em [docs/COBERTURA_ATIVIDADES.md](docs/COBERTURA_ATIVIDADES.md).

## Base fictícia de 24 meses

Arquivo entregue: `outputs/projeto_engenharia_v1/base_dados_engenharia_24_meses.xlsx`.

- período: 01/01/2027 a 31/12/2028;
- 960 ordens de serviço;
- 8 equipes gerais, 40 pessoas fictícias no cadastro geral e 2 equipes dedicadas a obras com 16 membros;
- 18 contratos e 24 fornecedores fictícios;
- 36 ativos industriais, 480 eventos de manutenção e 864 leituras mensais;
- 24 instalações, 144 requisitos de prontidão e 48 janelas de parada;
- 72 ativos elétricos, 108 inspeções, 96 testes e 72 pendências de comissionamento;
- 96 registros de montagem, 96 de horas e 96 itens de entrega técnica;
- faturamento, compras, apontamentos, folha e capacidade semanal;
- 2 obras grandes com 104 semanas de cobertura planejada por canteiro, incluindo domingos;
- agendamentos, apontamentos de campo, visitas de limpeza e posições de aceite;
- 288 oportunidades, além de orçamentos, comissões e intermediações;
- 4 depósitos, 24 itens, 576 vendas e movimentações de estoque fictícias;
- 12 equipamentos de locação, 7 contratos de SLA, 28 ativos de TI e 1.512 chamados fictícios;
- 1.596 itens de resultado e 1.491 títulos fictícios, com orçamento por centro de custo;
- 100 prompts organizados em dez partes, com P001–P100 implementados.
- 95 abas no total, sendo 93 tabelas de dados, incluindo eventos de status das OS, férias e ocorrências da Escala 5x2.
- aba de parâmetros com fontes e premissas;
- aba de auditoria com verificações automáticas;
- nomes de pessoas, clientes, projetos e unidades inventados para a demonstração, descrições de tipos de equipamentos e e-mails no domínio reservado `example.com`.

Consulte o [dicionário de dados](docs/DICIONARIO_DADOS.md) antes de alterar as abas ou chaves.
O processo determinístico de construção e inspeção está em [docs/GERACAO_BASE.md](docs/GERACAO_BASE.md).

## Como executar no Windows

### Caminho rápido

1. Execute `ABRIR_APLICATIVO.bat` para iniciar o servidor e abrir o navegador.
2. Se a pasta `.venv` ainda não existir ou houver dependência ausente, execute `INSTALAR_AMBIENTE.bat` uma única vez.
3. Não feche a janela do terminal enquanto estiver usando o aplicativo.

### Instalação manual

Compatibilidade-alvo: Python 3.11 e 3.12; a validação local desta versão foi feita em Python 3.12.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
python -m streamlit run streamlit_app.py
```

O aplicativo usa a planilha fictícia versionada como fonte. P094 confere remessas sintéticas na sessão, e as rotinas locais usam SQLite para armazenar a auditoria de demonstração.

### Uso em telas diferentes

Abra o aplicativo pelo navegador no PC, notebook, tablet, iPad, iPhone ou celular Android. Em telas estreitas, use o botão no topo para abrir o menu lateral. Os filtros quebram em novas linhas e os indicadores ficam em duas colunas no celular.

Deslize dentro das tabelas para ver as demais colunas. No **Calendário individual** da Escala 5x2, os nomes permanecem visíveis enquanto você desliza pelos dias. Os downloads continuam disponíveis nos formatos indicados em cada tela.

Para acessar de outro aparelho, use o endereço da versão publicada no Streamlit. O atalho do Windows abre a versão local no computador que executa o aplicativo.

### Notebook de exploração

```powershell
python -m jupyterlab Projeto_Engenharia.ipynb
```

Ou execute `ABRIR_NOTEBOOK.cmd`.

## Como validar

```powershell
python -m pytest -q -p no:cacheprovider
python -m compileall -q streamlit_app.py app_pages src
```

O atalho `VALIDAR_ANTES_PUBLICAR.cmd` executa essas verificações e a auditoria da base. O protocolo está em [docs/VALIDACAO_TESTES.md](docs/VALIDACAO_TESTES.md).

## Estrutura

```text
Projeto_Engenharia/
├── app_pages/                 # páginas diretas do Streamlit
├── docs/                      # regras, dados, segurança e publicação
├── outputs/projeto_engenharia_v1/
│   └── base_dados_engenharia_24_meses.xlsx
├── scripts/                   # construtor auditável da planilha
├── src/                       # domínio, leitura, métricas e componentes
├── tests/                     # testes unitários, integração e AppTest
├── .streamlit/config.toml     # tema nativo e telemetria desativada
├── Projeto_Engenharia.ipynb   # exploração reproduzível
└── streamlit_app.py           # navegação multipágina
```

### Fluxo de dados

```text
Excel fictício → validação de chaves/tipos → funções de domínio → métricas → páginas Streamlit
                                        ↘ testes unitários e AppTest ↗
```

As regras ficam em `src/`, não escondidas nos gráficos. Isso permite testar datas de corte, divisores e cálculos sem abrir a interface.

## Reforma tributária: premissas do cenário

O cenário está congelado em 23/12/2026 e deve ser revisto sempre que houver nova regulamentação.

- até 28/02/2027, a demonstração conserva o regime vigente em 31/12/2026 e usa PIS 0,65% + Cofins 3,00% apenas como **premissa representativa**, não universal;
- desde 01/03/2027, usa CBS padrão de 10,4% e IBS transitório de 0,1%;
- CBS e IBS são mostrados “por fora”; ISS permanece como parâmetro separado;
- créditos de compras exigem, no mínimo, documento idôneo, tributo extinto/pago e uso empresarial na simulação;
- Simples tradicional e híbrido são cenários educativos, não apuração fiscal;
- folha salarial não é tratada como base de CBS; o impacto trabalhista da jornada é calculado em módulo separado.

O corte excepcional para 01/03/2027 decorre do acordo homologado em 21/12/2026. Consulte [docs/REFORMA_TRIBUTARIA_2027.md](docs/REFORMA_TRIBUTARIA_2027.md) e as fontes oficiais nele registradas.

## Escala de Trabalho 5x2

Abra **Simulações 2027 → Escala 5x2** no menu lateral. A base de 2027 a 2028 tem **56 pessoas fictícias** entre equipes gerais e dois canteiros. A guia permite montar, revisar e consultar escalas, incluindo ausências e impacto na cobertura.

No topo, **Organizar Escalas** oferece **Consultar Escala**, **Ajustar Escala**, **Pessoas e Ocorrências** e **Salário-hora**, nessa ordem. **Ação** aparece logo abaixo em Ajustar Escala. Cada botão tem uma orientação ao passar o mouse ou receber foco. As três visões complementares podem ser reativadas com `EXIBIR_VISOES_COMPLEMENTARES_ESCALA` em `src/configuracao.py`.

| Visão | O que permite fazer |
| --- | --- |
| **Consultar escala** | Consultar a semana ou o mês em **Grade**, **Horários por dia**, **Folgas por semana** ou **Calendário individual**, com as alterações confirmadas da equipe. |
| **Ajustar escala** | Trocar dias, montar uma semana ou um mês, registrar plantões e remanejar turnos entre obras. Preencher folgas manualmente, em lote ou com proposta automática. |
| **Pessoas e ocorrências** | Consultar o cadastro por lotação e filtrar ocorrências por tipo, lotação e mês. Os exemplos incluem férias, licença-maternidade, afastamento por doença ou acidente e treinamento admissional. |
| **Salário-hora** | Simular o divisor aplicável, o valor da hora e a hora extra de 50% com salário mensal preservado. |

### Montar, revisar e baixar

1. Escolha a equipe ou o canteiro, o modelo quando disponível, **Ano**, **Mês** e **Semana de referência**. A semana vai de segunda a domingo, como **04/01/2027 a 10/01/2027**. Um intervalo que cruza dois meses aparece inteiro nos dois meses. A visão mensal usa **Ano** e **Mês**.
2. Em **Ajustar escala**, escolha duas folgas por semana ou revise a proposta automática. A validação considera cobertura, dias consecutivos, repousos, função no canteiro e limites de domingos. Na troca dominical do cenário, confira a devolução no domingo seguinte e as folgas de compensação. A montagem preserva as datas com ocorrências e informa quando o preenchimento em lote deixa linhas protegidas intactas.
3. Clique em **Revisar** para comparar como estava e como fica, com horários e saldo de domingos quando aplicável. Use **Confirmar e salvar** para registrar a revisão. O iniciador local do Windows guarda as revisões em SQLite, por versão da base. A demonstração em rede ou publicada guarda as alterações na sessão do navegador.
4. Selecione **PDF** ou **Excel (XLSX)** e baixe a escala da semana, a grade ou os horários do período, ou o calendário mensal em **Calendário e cotas**. Os arquivos usam a visão selecionada. O PDF mensal divide a grade em blocos semanais para facilitar a leitura.

Para compartilhar apenas os descansos, abra **Consultar escala**, selecione a **Equipe** e o período e clique em **Folgas por semana**. Cada bloco lista os colaboradores e suas folgas com o dia da semana e a data. Um feriado que coincide com uma folga aparece pelo nome. Na consulta mensal, os blocos incluem as semanas que cruzam a virada do mês, conforme a disponibilidade de dados. Escolha **PDF** ou **Excel (XLSX)** e clique em **Baixar folgas do período**.

Para ver a escala completa, escolha **Calendário individual** na mesma consulta. A matriz apresenta uma linha por colaborador, dias agrupados por semana e o total de folgas por pessoa e por dia. A legenda distingue trabalho, folgas e ocorrências, e o asterisco na data identifica um feriado. O calendário inclui as semanas que cruzam a virada do mês. Use **Baixar calendário do período** para exportar essa matriz em PDF ou Excel.

Nos canteiros, confira a linha **Folgas do ciclo/dia** para ver a distribuição planejada. A linha **Folgas X por dia** conta os descansos visíveis na grade, com **FE** para férias e **F** para feriados. Uma revisão salva no ciclo anterior conserva a escala das semanas que receberam alterações. As outras semanas usam o ciclo equilibrado. A consulta e os arquivos mostram o número da revisão quando o período inclui alterações salvas.

Em **Ajustar escala → Montar semana** ou **Montar mês → Geração automática**, abra **Distribuição diária da proposta automática** para comparar folgas e efetivo. Nos canteiros de oito pessoas, a referência semanal de 2027 e 2028 usa **2, 2, 2, 2, 2, 2 e 4 folgas** de segunda a domingo. Nas equipes gerais, o equilíbrio considera o tamanho da equipe e o expediente escolhido. O gerador preserva mínimos, funções, indisponibilidades e revezamento. Em mês com cinco domingos, a alternância de quatro pessoas pode exigir uma cota de três domingos para parte da equipe. A proposta fica em rascunho até a confirmação.

Os feriados confirmados têm expediente fechado no cenário e aparecem com **F** no calendário, inclusive 25 de janeiro. Para abrir uma exceção, vá a **Ajustar escala → Plantão em feriado**, confira a autorização, escolha as pessoas disponíveis, informe o tratamento do feriado e revise antes de salvar. **PF** identifica o plantão confirmado e **CF** a respectiva folga compensatória. O total de folgas da matriz usa as células **X**. A consulta diária registra o tratamento do plantão e a data de compensação, quando aplicável.

Para cobrir férias com apoio de outro canteiro, abra **Ajustar Escala → Remanejar entre obras**. Escolha destino, origem, semana, função, colaborador e dias. A prévia mostra o efetivo e a cobertura da função antes e depois nas duas obras. O remanejamento utiliza turnos já previstos para a pessoa e preserva suas folgas. Após a confirmação, **RM** identifica a saída na origem e **AP** a entrada no destino. [Procedimento detalhado e exemplo do Vale do Cedro](docs/ESCALA_5X2.md#remanejar-entre-obras).

### Calendário, horários e disponibilidade

- Sábados e domingos usam o mesmo verde-claro. Um feriado que cai no fim de semana recebe o destaque de feriado. O calendário inclui feriados nacionais, 9 de julho no estado de São Paulo e 25 de janeiro na capital. Carnaval e outras datas móveis são classificados para conferência. Em **Feriados municipais**, acrescente datas da unidade à sessão.
- Antes de 16/12/2026, a comparação histórica usa a referência 6x1 de 44 h e divisor 220. De 16/12/2026 a 15/12/2027, o cenário 5x2 usa 42 h, divisor 210 e cinco dias de 8h24. A partir de 16/12/2027, usa 40 h, divisor 200 e cinco dias de 8 h. A semana que atravessa uma mudança aplica a vigência de cada data. [MTE, vigência da escala 5x2](https://www.gov.br/trabalho-e-emprego/pt-br/acesso-a-informacao/perguntas-frequentes/escala-5x2/ja-esta-valendo).
- Com uma hora de intervalo, o turno de obra vai de 07:00 a 16:24 na fase de 42 h e de 07:00 a 16:00 na de 40 h. O modelo de escritório usa 08:00–17:24 e 08:00–17:00, respectivamente. Outros modelos gerais usam os horários de entrada cadastrados, conforme as regras do cenário.
- A base cadastra cargos, funções, datas de admissão e ciclos de férias com exemplos de 30 dias, 20 de gozo com 10 de abono e 15 + 15 dias. Licença, afastamentos, férias e pré-admissão retiram a pessoa do efetivo. O treinamento mantém o horário do turno e fica fora da cobertura produtiva. Para demonstrar, filtre **Licença-maternidade** ou consulte **Obras Serra · Serra Clara** em maio de 2027.

Depois do painel estão o [manual ilustrado da Escala 5x2](output/pdf/manual_escala_5x2.pdf), o [calendário de feriados 2027–2028](output/pdf/calendario_feriados_2027_2028.pdf), o cadastro de feriados municipais e as orientações. As premissas e as fontes de jornada, repousos, trabalho em feriados e horas extras estão no [guia do cenário do Projeto Engenharia](docs/ESCALA_5X2.md).

### Reutilizar em outro projeto ou cliente

A skill **`escala-5x2`** reúne o procedimento para adaptar a guia ou planejar um aplicativo separado. A versão deste projeto trabalha com cobertura por dia e, nos canteiros, por função. O roteiro técnico orienta a adaptação para cobertura por horário em supermercados, lojas e padarias, com dados, permissões, vigências e homologação por cliente.

- [Arquivo principal da skill](skills/escala-5x2/SKILL.md)
- [Implantação técnica passo a passo](skills/escala-5x2/references/implantacao.md)
- [Contrato de dados, regras e permissões](skills/escala-5x2/references/dados-e-regras.md)
- [Cenários por segmento e testes de aceite](skills/escala-5x2/references/cenarios-e-testes.md)
- [Modelo de perfil da empresa em TOML](skills/escala-5x2/assets/perfil-empresa.exemplo.toml)

Para usar a skill em outro ambiente Codex, copie a pasta `skills/escala-5x2` inteira para a pasta de skills do ambiente, normalmente `~/.codex/skills`. Abra uma nova sessão com o projeto de destino e invoque, por exemplo, `Use $escala-5x2 para montar uma escala mensal de uma loja de segunda a sexta, com dados fictícios e relatório em Excel.`

## Comparação financeira mensal

Em **Finanças e Rentabilidade → P081 → 2027 × 2028**, compare os mesmos meses dos dois anos para receita líquida, custos variáveis e margem de contribuição. **Variações** destaca o que melhorou ou piorou, e **Registros** oferece os valores e o CSV. [Premissas financeiras](docs/PARTE_9_FINANCAS_RENTABILIDADE.md).

## Segurança e privacidade

**Dados e Automações** e **Acessos** são exclusivos do Admin. **Integridade da Base** também atende o Desenvolvedor. O login usa um provedor OIDC e os vínculos são armazenados no PostgreSQL do Supabase quando configurado. [Matriz de permissões, configuração e auditoria de duplicidade](docs/ACESSOS_E_NAVEGACAO.md).

Este repositório foi preparado para portfólio público, mas a publicação deve seguir estas regras:

- nunca substituir a planilha fictícia por uma planilha real no mesmo caminho;
- não versionar `.streamlit/secrets.toml`, `.env`, tokens, chaves, exports de produção ou logs;
- não usar nomes, CPF/CNPJ, salários, notas, contratos, fotos ou e-mails reais;
- separar conectores de produção em camada privada, com conta de serviço de menor privilégio;
- validar autorização por perfil antes de mostrar dados pessoais, financeiros ou contratuais;
- registrar a origem, finalidade, retenção e responsável por cada dado;
- aplicar anonimização e revisão humana antes de qualquer publicação.

Leia [SECURITY.md](SECURITY.md) e [docs/SEGURANCA_DADOS.md](docs/SEGURANCA_DADOS.md).

## Etapas recomendadas

1. **Fundação** — ambiente, dependências, tema, estrutura e critérios de segurança.
2. **Base demonstrativa** — esquema, dados sintéticos, auditoria e dicionário.
3. **Parte 1** — P001–P010 em um dashboard único, compacto e reconciliável.
4. **Parte 2** — P011–P020 com ativos, manutenção, confiabilidade e custos.
5. **Parte 3** — P021–P030 com instalações, elétrica e comissionamento.
6. **Parte 4** — P031–P040 com obras, pintura, engenharia e escala de canteiro.
7. **Parte 5** — P041–P050 com equipes de campo, segurança, qualidade, limpeza e aceite.
8. **Parte 6** — P051–P060 com comercial, representação e intermediação.
9. **Parte 7** — P061–P070 com compras, estoque, ferramentas e varejo.
10. **Parte 8** — P071–P080 com locação sem operador e suporte de TI.
11. **Parte 9** — P081–P090 com finanças, rentabilidade e cenários.
12. **Parte 10** — P091–P100 com dados, automações e desenvolvimento em Python/Streamlit.
13. **Integração controlada** — somente depois de autenticação, perfis e contratos de dados.
14. **Publicação do portfólio** — base fictícia, testes verdes, capturas revisadas e histórico limpo.

O detalhamento, critérios de saída e riscos estão em [docs/ETAPAS_DESENVOLVIMENTO.md](docs/ETAPAS_DESENVOLVIMENTO.md).

## Referências de desenvolvimento

Os dois documentos do Projeto Precificação orientam cada incremento do Projeto Engenharia. Consulte o `PADRAO_INICIAL_PROJETOS_PYTHON_JUPYTER_STREAMLIT_V3.md` para a sequência de trabalho e os critérios de aceite. Use o `README.md` da Precificação como exemplo de instalação, organização, demonstração e conferência após publicação.

- **Dados e cálculos.** Dados sintéticos reproduzíveis, regras em `src/`, chaves estáveis, valores de referência e testes de fronteira.
- **Experiência.** Páginas Streamlit nativas, tabelas compactas com rótulos claros e checagem de navegação em computador, tablet e celular segundo o escopo da entrega.
- **Entrega local.** Ambiente virtual próprio, iniciadores Windows, notebook reproduzível, auditoria, pytest, AppTest, README e histórico de versão.
- **Ambientes e publicação.** A demonstração local lê o Excel sintético. Uma etapa de produção com dados reais deve prever ambiente isolado, acesso individual, autorização de menor privilégio, segredos fora do Git e restauração testada. Para publicação, registre branch, versão, cenários e evidências do ambiente publicado. [Guia de publicação](docs/GITHUB_PUBLICACAO.md).

## Publicação no GitHub

O repositório remoto não é criado automaticamente: nome, conta, visibilidade e licença precisam de decisão do proprietário. O projeto já inclui `.gitignore`, workflow de CI, template de pull request e checklist. Siga [docs/GITHUB_PUBLICACAO.md](docs/GITHUB_PUBLICACAO.md).

## Limitações explícitas

- Não é ERP, CMMS, folha, emissor fiscal ou sistema de ponto.
- Não transmite notas, recibos, pagamentos ou dados para terceiros.
- Não substitui contador, advogado, especialista trabalhista ou fiscal.
- Não cobre todas as exceções de regime, classificação, crédito, benefício ou município.
- Os dados foram desenhados para demonstração e não devem orientar metas reais.

## Uso no portfólio

Sugestão de apresentação:

> Desenvolvi um produto analítico responsivo em Streamlit para serviços de engenharia, com 24 meses de dados sintéticos e cem etapas. A demonstração cobre engenharia operacional, comercial, estoque, locação, suporte de TI, finanças, qualidade de dados e automações.

Para contribuições, consulte [CONTRIBUTING.md](CONTRIBUTING.md). Alterações relevantes são registradas em [CHANGELOG.md](CHANGELOG.md).

