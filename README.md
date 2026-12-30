<h1 align="center">Engenharia e Gestão Estratégica</h1>

<p align="center">
  Dashboard de operações, contratos, equipes e finanças para empresas de serviços de engenharia.
</p>

<p align="center">
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776AB?logo=python&amp;logoColor=white" alt="Python 3.11 e 3.12"></a>
  <a href="https://streamlit.io/"><img src="https://img.shields.io/badge/Streamlit-1.66.1-FF4B4B?logo=streamlit&amp;logoColor=white" alt="Streamlit 1.66.1"></a>
</p>

<p align="center">
  <img src="assets/engenharia_05_gestao_estrategica.jpg" alt="Capacete, plantas e indicadores de engenharia com uma instalação industrial ao fundo" width="799">
</p>

<p align="center">
  <a href="#como-executar-no-windows">Executar localmente</a> ·
  <a href="#roteiro-de-demonstração">Roteiro de demonstração</a> ·
  <a href="docs/CATALOGO_100_DASHBOARDS.md">Catálogo P001–P100</a>
</p>

> **Projeto de portfólio** · A demonstração utiliza exclusivamente dados fictícios. As consultas, simulações e exportações do repositório partem dessa base.

---

## Índice

1. [Visão geral](#visão-geral)
2. [O problema de negócio](#o-problema-de-negócio)
3. [A solução](#a-solução)
4. [Antes e depois](#antes-e-depois)
5. [Principais resultados](#principais-resultados)
6. [Evolução do projeto](#evolução-do-projeto)
7. [Funcionalidades e painéis](#funcionalidades-e-painéis)
8. [Roteiro de demonstração](#roteiro-de-demonstração)
9. [Escala de Trabalho 5x2](#escala-de-trabalho-5x2)
10. [Reforma tributária 2027](#reforma-tributária-2027)
11. [Segurança, privacidade e exportações](#segurança-privacidade-e-exportações)
12. [Arquitetura da solução](#arquitetura-da-solução)
13. [Stack tecnológica](#stack-tecnológica)
14. [Estrutura do repositório](#estrutura-do-repositório)
15. [Dados de demonstração](#dados-de-demonstração)
16. [Como executar no Windows](#como-executar-no-windows)
17. [Testes e qualidade](#testes-e-qualidade)
18. [Publicação no GitHub e no Streamlit](#publicação-no-github-e-no-streamlit)
19. [Limitações e próximos passos](#limitações-e-próximos-passos)
20. [Documentação complementar](#documentação-complementar)
21. [Autoria e contribuições](#autoria-e-contribuições)

---

## Visão geral

O **Engenharia e Gestão Estratégica** é um aplicativo de análise em **Python e Streamlit**, criado por Aloisio Junior para seu portfólio profissional. A versão **1.0.0** reúne 24 meses de dados sintéticos de manutenção industrial, instalações, obras, operações de campo, comércio técnico e suporte de TI.

A diretoria acompanha receita, margem e carteira. As equipes operacionais consultam ordens, capacidade e cobertura de turnos. As simulações de jornada e tributação permitem estudar o efeito de diferentes premissas sobre a operação.

## O problema de negócio

Ordens de serviço, apontamentos, medições de obra, contratos e movimentações financeiras costumam ser registrados em momentos diferentes. Quando os recortes divergem, sobram planilhas para reconciliar antes de decidir quais serviços priorizar, onde falta capacidade e quais contratos perderam rentabilidade.

> Como reunir essas informações em uma visão de gestão que permita conferir os indicadores até o registro que deu origem ao cálculo?

## A solução

Uma planilha sintética reúne as fontes da operação. O Python valida tipos e chaves e calcula os indicadores em módulos de domínio. O Streamlit apresenta gráficos, registros e downloads em guias temáticas, com navegação lateral em computador e menu recolhível em tablet e celular.

Os painéis usam **Ano** e **Mês**. **Todos os meses** abrange janeiro a dezembro do ano selecionado. Nas visões de posição, como estoque e frota, o filtro usa o fechamento do mês ou de dezembro.

## Antes e depois

| Processo | Antes da consolidação | Com o painel |
|---|---|---|
| Fechamento | Receita, custos e carteira conferidos em arquivos separados | Indicadores e registros consultados pelo mesmo recorte |
| Ordens de serviço | Atrasos e bloqueios apurados manualmente | Fila organizada por situação, prazo, equipe e equipamento |
| Margem por contrato | Comparações refeitas a cada fechamento | Comparativo mensal de 2027 e 2028 com variação por indicador |
| Escalas | Ajustes distribuídos entre versões da planilha | Prévia antes de salvar e consulta da escala revisada por equipe |
| Comunicação com gestores | Gráficos montados para cada reunião | Apresentação mensal com tendência, prioridades e exportação |

## Principais resultados

- **960 ordens de serviço** na base auditada. O painel geral inclui serviços sem ativo cadastrado.
- **Dois canteiros** com cobertura semanal de segunda a domingo, incluindo exemplos de férias, plantões e remanejamentos.

## Evolução do projeto

| Incremento | Entrega |
|---|---|
| Fundação | Ambiente virtual, iniciadores do Windows, planilha auditada e notebook reproduzível |
| Operações e obras | Diretoria, manutenção industrial, instalações, pintura, campo, qualidade e limpeza |
| Gestão comercial e financeira | Propostas, estoque, locação, suporte de TI, custos, rentabilidade e comparação entre anos |
| Governança | Validação de remessas, atualização incremental, alertas e guias por perfil |
| Experiência de uso | Navegação lateral, filtros mensais, layout responsivo, escala revisável e apresentação da diretoria |

O histórico registra as mudanças entregues e os incrementos em preparação. [Changelog](CHANGELOG.md) · [Etapas de desenvolvimento](docs/ETAPAS_DESENVOLVIMENTO.md)

## Funcionalidades e painéis

| Etapas | Guia | O que acompanha |
|---|---|---|
| P001–P010 | [Diretoria e Contratos](docs/PARTE_1_DIRETORIA_CONTRATOS.md) | Receita, margem, carteira, metas e decisões |
| P011–P020 | [OS e Manutenção Industrial](docs/PARTE_2_MANUTENCAO_INDUSTRIAL.md) | Backlog, preventiva, falhas, MTBF, MTTR e custo por equipamento |
| P021–P030 | [Instalações e Comissionamento](docs/PARTE_3_INSTALACOES_COMISSIONAMENTO.md) | Prontidão, montagem, inspeções, testes e aceite |
| P031–P040 | [Obras, Pintura e Engenharia](docs/PARTE_4_OBRAS_PINTURA_ENGENHARIA.md) | Cronograma, Curva S, medições, aditivos e custo final |
| P041–P050 | [Campo, Qualidade e Limpeza](docs/PARTE_5_CAMPO_QUALIDADE_LIMPEZA.md) | Agenda, especialidades, segurança, retrabalho e aceite |
| P051–P060 | [Comercial e Intermediação](docs/PARTE_6_COMERCIAL_REPRESENTACAO.md) | Propostas, orçamento, representação, comissões e previsão |
| P061–P070 | [Compras, Estoque e Varejo](docs/PARTE_7_COMPRAS_ESTOQUE_VAREJO.md) | Ruptura, curva ABC, ferramentas, fornecedores e inventário |
| P071–P080 | [Locação e Suporte de TI](docs/PARTE_8_LOCACAO_SUPORTE_TI.md) | Reservas, disponibilidade, vistorias, chamados, SLA e franquia |
| P081–P090 | [Finanças e Rentabilidade](docs/PARTE_9_FINANCAS_RENTABILIDADE.md) | Margem contratual, recebíveis, caixa, cenários e desvios |
| P091–P100 | [Dados e Automações](docs/PARTE_10_DADOS_AUTOMACOES.md) · Admin | Modelo, remessas, atualização incremental, alertas e reconciliação |

## Roteiro de demonstração

1. Abra **Diretoria e Contratos → P001**. Selecione um ano e um mês e alterne entre **Gráfico** e **Registros** para conferir receita, margem e atrasos.
2. Vá a **Ordens de Serviço Gerais** para consultar a fila. Em **Capacidade das Equipes**, compare as horas disponíveis, trabalhadas e faturáveis.
3. Abra **Finanças e Rentabilidade → P081 → 2027 × 2028**. Use **Variações** para comparar o mesmo mês dos dois anos e **Registros** para conferir os valores.
4. Em **Escala 5x2 → Consultar Escala**, escolha uma equipe e abra **Calendário individual**. Deslize pela grade e baixe a consulta em PDF ou Excel.
5. Em **Reforma tributária 2027 → Simular documento**, escolha **Todos os meses** para acompanhar, mês a mês, a transição adotada no cenário.

### Apresentação mensal da Diretoria

O botão **Apresentação** fica ao lado de **Exibição**. Escolha o mês de fechamento para consultar dez indicadores, comparar com o mês anterior e ver a tendência de até três meses. A visão **Decisões** reúne até três prioridades com área sugerida e próxima ação. O relatório está disponível em **PDF** e **PowerPoint**. [Método do fechamento executivo](docs/APRESENTACAO_DIRETORIA.md)

## Escala de Trabalho 5x2

Planejamento semanal e mensal por equipe, com validação da cobertura e prévia das alterações antes de salvar.

Abra **Simulações 2027 → Escala 5x2**. Em **Ajustar Escala**, monte a escala manualmente ou gere uma proposta automática. Revise folgas, trocas e plantões antes de confirmar.

Em **Consultar Escala**, confira horários, folgas, feriados e afastamentos e baixe a escala em **PDF** ou **Excel (XLSX)**. [Manual ilustrado](output/pdf/manual_escala_5x2.pdf) · [Calendário de feriados 2027–2028](output/pdf/calendario_feriados_2027_2028.pdf)

## Reforma tributária 2027

O simulador utiliza as premissas do cenário congelado em 23/12/2026. A tela aplica a mudança de regime modelada em março de 2027 e mostra a memória de cálculo da operação com ISS, CBS, IBS e créditos parametrizados.

Em **Como era × como fica**, a mesma operação é comparada em valores e em variação percentual. **Processos e controles** reúne exemplos de tratamento de documentos e créditos de fornecedores. As datas, as alíquotas e as hipóteses de notas, recibos e folha estão descritas no guia. [Premissas do simulador tributário](docs/REFORMA_TRIBUTARIA_2027.md)

## Segurança, privacidade e exportações

- A demonstração utiliza a planilha fictícia versionada. As exportações de registros em CSV, os relatórios da Diretoria e os arquivos de escala são gerados a partir desses dados.
- **Dados e Automações** e **Acessos** exigem perfil Admin. **Integridade da Base** também está disponível para Desenvolvedor. O controle de acesso é verificado no servidor, inclusive na entrada por URL direta.
- Quando configurados, o provedor OIDC autentica a identidade e o PostgreSQL do Supabase guarda os vínculos de acesso. A planilha da demonstração continua como fonte dos painéis.
- Credenciais, arquivos de produção e dados pessoais ficam fora do Git. Integrações corporativas exigem autorização, ambiente separado e ferramentas de IA aprovadas pela organização.

[Matriz de acessos](docs/ACESSOS_E_NAVEGACAO.md) · [Regras para dados e privacidade](docs/SEGURANCA_DADOS.md) · [Política de segurança](SECURITY.md)

## Arquitetura da solução

```mermaid
flowchart LR
    A["Excel fictício versionado"] --> B["Leitura e validação"]
    B --> C["Regras e indicadores em Python"]
    C --> D["Painéis Streamlit"]
    C --> E["Notebook de exploração"]
    D --> F["CSV, XLSX, PDF e PowerPoint"]
    D --> G["Revisões de escala em SQLite local ou na sessão"]
    H["OIDC e PostgreSQL de acessos, quando configurados"] --> D
```

As validações e os cálculos ficam em `src/`. As telas em `app_pages/` carregam os dados e chamam essas regras. A separação permite conferir indicadores no notebook e testar as funções antes de abrir o navegador. [Decisões de arquitetura](docs/ARQUITETURA_DECISOES.md)

## Stack tecnológica

| Uso | Tecnologia |
|---|---|
| Linguagem e interface | Python 3.11 ou 3.12, Streamlit 1.66.1 |
| Dados e gráficos | Pandas, openpyxl, Altair |
| Escalas | SciPy para geração automática e SQLite para revisões locais |
| Relatórios | ReportLab para PDF e python-pptx para PowerPoint |
| Acessos | OIDC e PostgreSQL no Supabase com psycopg, quando configurado |
| Desenvolvimento e testes | JupyterLab, pytest, Streamlit AppTest e GitHub Actions |

As versões das bibliotecas estão nas dependências do aplicativo e do ambiente de desenvolvimento. [requirements.txt](requirements.txt) · [requirements-dev.txt](requirements-dev.txt)

## Estrutura do repositório

```text
Engenharia_Streamlit/
├── streamlit_app.py                       # entrada e navegação
├── app_pages/                             # telas do Streamlit
├── src/                                   # leitura, regras, métricas e exportações
├── assets/                                # banner e estilos responsivos
├── outputs/projeto_engenharia_v1/          # Excel demonstrativo
├── output/pdf/                            # manual e calendário da Escala 5x2
├── scripts/                               # geração auditável da planilha
├── supabase/migrations/                    # esquema de permissões
├── tests/                                 # testes de regras e interface
├── docs/                                  # guias técnicos e roteiros
├── .streamlit/config.toml                 # tema e configuração do Streamlit
└── Projeto_Engenharia.ipynb                # exploração dos dados e indicadores
```

## Dados de demonstração

A base de **01/01/2027 a 31/12/2028** contém **95 abas**. São 93 tabelas de dados, uma aba de parâmetros e uma de auditoria. Os nomes de pessoas, empresas, projetos e unidades são sintéticos.

| Área | Exemplos na base |
|---|---|
| Operações e contratos | 960 ordens de serviço, 18 contratos e 24 fornecedores |
| Pessoas e capacidade | 8 equipes gerais com 40 pessoas e 2 canteiros com 16 membros |
| Manutenção e instalação | 36 ativos industriais, 480 eventos de manutenção e 24 instalações |
| Comercial e estoque | 288 oportunidades, 4 depósitos, 24 itens e 576 vendas |
| Locação, TI e financeiro | 12 equipamentos de locação, 1.512 chamados de TI e 1.491 títulos fictícios |

[Base demonstrativa em Excel](outputs/projeto_engenharia_v1/base_dados_engenharia_24_meses.xlsx) · [Dicionário de dados](docs/DICIONARIO_DADOS.md) · [Geração da base](docs/GERACAO_BASE.md)

## Como executar no Windows

### Pelo iniciador do projeto

1. Abra a pasta do repositório. Se precisar baixá-lo, use **File → Clone repository** no GitHub Desktop com o endereço do [repositório Engenharia_Streamlit](https://github.com/aloisiojrblack-star/Engenharia_Streamlit).
2. Na primeira execução, use [INSTALAR_AMBIENTE.bat](INSTALAR_AMBIENTE.bat) para preparar a pasta `.venv`.
3. Execute [ABRIR_APLICATIVO.bat](ABRIR_APLICATIVO.bat) e mantenha a janela do terminal aberta enquanto usar o painel.

### Pelo terminal

Na pasta raiz, execute os comandos no PowerShell. A validação local foi feita com Python 3.12. A integração contínua também verifica Python 3.11.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
```

Para explorar a base e reproduzir os indicadores, abra [Projeto_Engenharia.ipynb](Projeto_Engenharia.ipynb) com [ABRIR_NOTEBOOK.cmd](ABRIR_NOTEBOOK.cmd).

Em telas estreitas, abra o menu lateral pelo botão no topo. Os filtros quebram em novas linhas e as tabelas deslizam internamente. No calendário individual, a coluna de colaboradores permanece visível. Para abrir o painel em outro aparelho, use o endereço da implantação no Streamlit.

## Testes e qualidade

Use [VALIDAR_ANTES_PUBLICAR.cmd](VALIDAR_ANTES_PUBLICAR.cmd) para conferir sintaxe, notebook, suíte de testes e auditoria da base. Para executar apenas a suíte automatizada, use o Python da pasta `.venv`.

```powershell
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider
```

O guia reúne as evidências locais e o roteiro de conferência em dispositivos e após a publicação. [Evidências e checklist](docs/VALIDACAO_TESTES.md)

## Publicação no GitHub e no Streamlit

| Configuração da demonstração | Valor |
|---|---|
| Repositório | `aloisiojrblack-star/Engenharia_Streamlit` |
| Branch | `main` |
| Arquivo de entrada | `streamlit_app.py` |
| Python | `3.12` |
| Fonte de dados | Excel fictício versionado |
| Secrets | Campo vazio para o modo visitante da demonstração |

O roteiro parte da validação local, passa pelo commit e pelo **Push origin** no GitHub Desktop e termina na conferência da implantação no Streamlit. Após publicar, verifique menus, filtros e downloads em computador e celular. [Guia de publicação passo a passo](docs/GITHUB_PUBLICACAO.md)

## Limitações e próximos passos

- O aplicativo cobre análise e simulação. Emissão fiscal, folha, controle de ponto e gestão transacional exigem sistemas próprios.
- Os indicadores descrevem a operação sintética. Para uso profissional, valide as métricas, os contratos de dados e as premissas fiscais e trabalhistas da empresa.
- A homologação de um ambiente operacional com Supabase é uma etapa futura. Ela inclui migrações, controle de acesso, importação reconciliada e teste de restauração. [Preparação do banco](docs/GITHUB_PUBLICACAO.md#9-etapa-futura-de-banco-de-dados)

## Documentação complementar

| Assunto | Onde consultar |
|---|---|
| Escopo e evolução | [Catálogo de dashboards](docs/CATALOGO_100_DASHBOARDS.md) · [Etapas de desenvolvimento](docs/ETAPAS_DESENVOLVIMENTO.md) |
| Dados e qualidade | [Geração da base](docs/GERACAO_BASE.md) · [Dicionário de dados](docs/DICIONARIO_DADOS.md) · [Validação](docs/VALIDACAO_TESTES.md) |
| Operação e simulações | [Fechamento da Diretoria](docs/APRESENTACAO_DIRETORIA.md) · [Escala 5x2](docs/ESCALA_5X2.md) · [Reforma tributária](docs/REFORMA_TRIBUTARIA_2027.md) |
| Governança e publicação | [Acessos](docs/ACESSOS_E_NAVEGACAO.md) · [Segurança](docs/SEGURANCA_DADOS.md) · [GitHub e Streamlit](docs/GITHUB_PUBLICACAO.md) |

## Autoria e contribuições

**Aloisio Junior** · Portfólio profissional em análise de dados, desenvolvimento Python e automação. [Perfil no GitHub](https://github.com/aloisiojrblack-star) · [Repositório Engenharia_Streamlit](https://github.com/aloisiojrblack-star/Engenharia_Streamlit)

Para contribuir, consulte o fluxo de revisão do projeto. A licença de reutilização depende de definição do titular do repositório. [Guia de contribuição](CONTRIBUTING.md)
