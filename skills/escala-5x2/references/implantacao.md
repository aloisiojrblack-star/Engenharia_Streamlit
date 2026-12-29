# Implantação técnica da Escala 5x2

Este roteiro vale para uma página em um sistema existente ou para um aplicativo separado. A referência em Python e Streamlit é a guia Escala 5x2 do Projeto Engenharia. O [perfil de exemplo](../assets/perfil-empresa.exemplo.toml) documenta as decisões de implantação. Para usá-lo como configuração, mapeie suas chaves para os parâmetros do novo aplicativo.

## 1. Levantar a operação

1. Confirme se a entrega é uma escala em planilha, uma nova guia ou um aplicativo independente. Registre quem monta, quem confirma, quem consulta e quais exportações cada perfil precisa.
2. Escolha uma unidade piloto e uma semana completa. Levante abertura, produção, atendimento, fechamento, horários de refeição e demanda por faixa. Uma padaria pode iniciar a produção antes de abrir ao público. Num supermercado, duas pessoas disponíveis no dia podem coincidir no mesmo horário e deixar o fechamento sem caixa.
3. Registre o mínimo de profissionais qualificados por faixa, dia e função. Verifique substituições autorizadas, jornadas individuais, dias permitidos, indisponibilidades, feriados locais e rodízio.
4. Defina qual calendário representa a semana operacional, quais regras estão vigentes e como importar o último período confirmado para validar a virada. Use o [contrato de dados e regras](dados-e-regras.md) para preparar esse recorte.

## 2. Escolher a integração

### Guia em um aplicativo existente

1. Identifique a fonte oficial do cadastro e da jornada. Crie um adaptador para entregar ao motor equipe, unidade, pessoa, data e turno por identificadores estáveis, com os vínculos de contrato e disponibilidade. Preserve o controle de acesso do projeto anfitrião.
2. Acrescente a página à navegação existente. Num projeto que já usa `st.navigation`, registre `st.Page` no grupo apropriado e aplique a mesma autorização na abertura direta da página, na gravação e na exportação.
3. Reuse as funções de cálculo, projeção de ausências, revisão e exportação. Troque as chamadas às abas e constantes do projeto de origem por parâmetros ou por um adaptador. Verifique os imports e execute os testes da guia e das páginas que consomem sua escala.
4. Se houver migração de revisões, mapeie pessoas, datas, equipes e regras antigas para a nova base. Gere uma conferência antes de gravar a migração. Guarde o original para auditoria e restauração.

### Aplicativo independente

1. Crie a entrada da aplicação web e o núcleo de escala como módulos separados da interface. Use o Excel sintético como fonte inicial. Para a primeira versão, implemente **Pessoas e ocorrências**, **Montar e revisar** e **Consultar e exportar**.
2. Comece por montagem manual e preenchimento em lote para uma unidade. Acrescente sugestões automáticas e troca em lote quando a operação exigir. Reserve um único controle de período para a tarefa atual e mantenha as tabelas extensas com rolagem interna.
3. Use a pilha já adotada quando houver um projeto anfitrião. Para reproduzir a referência em Python, instale Streamlit para a página, pandas para as tabelas, openpyxl para Excel e ReportLab para PDF. Inclua SciPy se for usar o gerador automático existente. Fixe as versões verificadas no projeto de destino e mantenha a geração da planilha demonstrativa fora das dependências de execução.
4. Use um arquivo SQLite por instalação local, quando esse formato for suficiente para o escopo. Para acesso remoto compartilhado, escolha armazenamento persistente com autenticação, isolamento e backup. Em Supabase/PostgreSQL, aplique a autorização no backend e políticas de linha para as tabelas expostas. Faça um teste com duas empresas antes de aceitar dados reais.

Com uma entrada `streamlit_app.py` e dependências já registradas em `requirements.txt`, o arranque no Windows pode ser feito assim:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py --server.address=127.0.0.1
```

## 3. Reaproveitar a implementação do Projeto Engenharia

| Camada | Arquivos na origem | O que conferir ao transferir |
| --- | --- | --- |
| Página e navegação | `app_pages/escala_5x2.py`, `src/navegacao_engenharia.py` | Registre a página, use o carregador e os perfis do destino. O `src/ui.py` chama o carregador geral do portfólio. Para a escala independente, forneça apenas as entidades usadas pela guia. |
| Jornada e calendário | `src/escala_trabalho.py`, `src/calendario_escala.py`, `src/ui_periodo_escala.py`, `src/ui_calendario_escala.py`, `src/orientacao_escala.py` | Substitua a janela demonstrativa, os feriados fixos de SP e os turnos e as vigências de referência definidos nesse cenário. Revise como o seletor trata meses que contêm apenas semanas parciais. |
| Pessoas e ocorrências | `src/pessoas_escala.py`, `src/ui_pessoas_escala.py`, `src/dados.py` | Intercepte IDs, cargos, lotação e datas de admissão e afastamento. Use o adaptador de dados do destino e preserve a projeção de disponibilidade. |
| Montagem, trocas e revisões | `src/ajustes_escala.py`, `src/escala_automatica.py`, `src/ui_ajustes_escala.py`, `src/armazenamento_escala.py` | A origem mede cobertura por dia e usa alguns IDs fictícios para repouso quinzenal. Parametrize a política por pessoa ou grupo. Separe o repositório de revisão da condição de servidor em loopback usada na demonstração. |
| Operação de canteiros | `src/ui_obras.py`, `src/parte4_obras.py` | Se houver operação contínua, aproveite a ideia de turmas e funções mínimas. Isole `gerar_escala_obras` e `cobertura_diaria_obras` dos painéis de contratos, custos e diário caso essas partes fiquem fora do destino. |
| Arquivos | `src/ui_exportacao_escala.py`, `src/exportacao_escala.py` | Use os mesmos filtros e a revisão aprovada na tela e no arquivo. Revise a identificação, o nome do arquivo, as colunas exportadas e o calendário PDF do novo local. |
| Geração de dados sintéticos | `scripts/build_demo_workbook.mjs`, `scripts/dados_pessoas.mjs` | Use como referência para exemplos reproduzíveis. O construtor completo inclui áreas de engenharia e um ambiente Node à parte. Para um projeto independente, gere somente as entidades necessárias. |

Na origem, a chave da revisão combina equipe, modelo e versão do Excel. A execução em loopback salva em `dados_locais/escala_5x2.sqlite3`. Em rede e na demonstração publicada, as revisões ficam na sessão. Em um aplicativo compartilhado, substitua esses critérios por uma chave com empresa, unidade e versão explícita da escala. A escolha de banco e de autenticação faz parte da implantação do novo cliente.

## 4. Construir e revisar a primeira escala

1. Importe pessoas, unidades e funções. Cadastre turnos com início, fim e intervalo e registre as ocorrências que intersectam a semana piloto. Valide datas e chaves antes de gerar a primeira grade.
2. Gere a escala nominal pela jornada de cada pessoa. Deixe visível o efeito de férias, licenças, afastamentos, início de contrato e treinamento sobre presença e cobertura. Se o negócio depende de faixas do dia, distribua a demanda por faixa e desconte intervalos onde houver perda de efetivo.
3. Monte uma semana de segunda a domingo como referência e mostre as datas completas. No mês, inclua o contexto da semana anterior e da seguinte na validação, quando necessário. Deixe claro quando o relatório mostra parte de uma semana por corte de data.
4. Mostre déficits por data, hora inicial e final, função e quantidade. Se a solução for inviável, permita retornar ao rascunho e indique o conflito que o gestor pode corrigir. Preserve ausências, qualificações e limites acordados em qualquer tentativa de reparo.
5. Compare a versão atual com a proposta. Mostre pessoa, data, horário, folga, impacto de cobertura e cotas quando aplicáveis. Grave só após confirmação e verificação da revisão atual. Trocas com compensação ou devolução entram na mesma revisão e são conferidas nas duas datas.
6. Exporte a revisão aprovada em PDF para comunicação e em XLSX para análise. No relatório entregue à equipe, priorize horários e folgas. Reserve razões restritas de indisponibilidade para quem precisa delas.

## 5. Homologar e operar

1. Execute os testes do perfil, incluindo uma semana comum, uma virada de mês, uma ausência e uma proposta inviável. Use o [roteiro de aceite](cenarios-e-testes.md).
2. Confira a interface no computador e no navegador móvel. Compare pelo menos um dia da tela com o PDF e o XLSX. Confirme que o usuário autorizado consegue reabrir a revisão após sair da sessão, quando o projeto prevê persistência.
3. Em implantação real, valide parâmetros e permissões com o responsável em homologação. Teste concorrência, restauração e isolamento entre empresas antes de disponibilizar. Registre quem confirmou a escala, fonte e vigência das premissas e procedimento de correção. Mantenha a demonstração pública em ambiente separado com dados fictícios.
