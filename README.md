# Projeto Engenharia 2027 — dashboards operacionais e regulatórios

Portfólio demonstrativo em Python e Streamlit para empresas de serviços de engenharia. O projeto transforma uma base **100% fictícia**, com 24 meses de operação simulada, em apoio para decisões sobre ordens de serviço, capacidade, margem contratual, transição tributária e escala 5x2.

> Versão 1.0.0. Cem etapas em dez dashboards compactos, seis análises especializadas e uma base Excel auditada.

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

Os dez painéis temáticos e as análises especializadas ficam no menu lateral. Em telas estreitas, use o botão no canto superior esquerdo para abrir o menu. Os controles **Etapa** e **Período** têm a mesma largura e passam para outra linha quando o espaço diminui.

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

A Parte 10 completa P091–P100 em **Dados e Automações**. Reúne o modelo e o catálogo de indicadores, mostra os cinco casos do semestre fictício, confere remessas, demonstra atualização incremental e permissões de consulta e registra alertas por rotina local. A etapa P100 reconcilia uma OS de controle de **R$ 350,00**. [Verificação, comandos e roteiro da Parte 10](docs/PARTE_10_DADOS_AUTOMACOES.md).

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
- 93 abas no total, sendo 91 tabelas de dados, incluindo eventos de status das OS.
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

A interface é web responsiva e pode ser aberta no navegador de PC, notebook, tablet, iPad e iPhone. Controles e cartões reorganizam-se conforme a largura disponível; tabelas usam rolagem interna com altura limitada. Em celulares, recomenda-se orientação horizontal para apresentação de gráficos mais densos. Não se trata de aplicativo nativo para iOS.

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

## Jornada 5x2: premissas do cenário

- até 15/12/2026: referência anterior de 44 horas, 6x1 e divisor 220;
- de 16/12/2026 a 15/12/2027: 42 horas, 5x2 e divisor 210;
- desde 16/12/2027: 40 horas, 5x2 e divisor 200;
- o salário mensal informado não é reduzido pelo simulador;
- os modelos incluem folgas consecutivas ou distribuídas conforme a cobertura. A aplicação real exige conferir convenções, turnos, feriados e restrições individuais.

Em **Escala 5x2 → Ajustar escala**, use **Trocar dias** para editar uma pessoa ou várias substituições da equipe. Use **Montar mês** para começar em branco, preencher duas folgas por semana em lote ou ajustar as folgas no calendário atual. A confirmação compara as duas versões antes de gravar. Pelo iniciador local do Windows, as revisões ficam em SQLite no projeto. A demonstração publicada guarda os ajustes na sessão.

O botão **Baixar manual da Escala 5x2 (PDF)** fica no topo da guia. O [manual ilustrado](output/pdf/manual_escala_5x2.pdf) orienta a primeira montagem semanal e mensal, o preenchimento em lote, as trocas e a conferência antes de salvar.

O botão **Baixar feriados 2027–2028 (PDF)** reúne os feriados nacionais, o estadual de São Paulo, o aniversário da capital em 25 de janeiro, o Carnaval e outras datas móveis. As categorias indicam quais datas exigem conferência do expediente ou do calendário municipal. [Calendário de feriados](output/pdf/calendario_feriados_2027_2028.pdf).

**Consultar escala** abre a grade da semana ou do mês, com tons de verde nas datas e células de sábados, domingos e feriados. O calendário indica automaticamente os feriados nacionais, o estadual de 9 de julho e o municipal da capital de 25 de janeiro. Use **Feriados municipais** para acrescentar outras datas da unidade à sessão. **Montar semana** e **Montar mês** oferecem edição manual ou uma proposta automática sujeita à cobertura e aos limites do cenário. A orientação trabalhista explica o revezamento dominical, o feriado trabalhado e o adicional de horas extras.

Detalhes e fontes: [docs/ESCALA_5X2.md](docs/ESCALA_5X2.md).

## Comparação financeira mensal

Em **Finanças e Rentabilidade → P081 → 2027 × 2028**, compare os mesmos meses dos dois anos para receita líquida, custos variáveis e margem de contribuição. **Variações** destaca o que melhorou ou piorou, e **Registros** oferece os valores e o CSV. [Premissas financeiras](docs/PARTE_9_FINANCAS_RENTABILIDADE.md).

## Segurança e privacidade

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

