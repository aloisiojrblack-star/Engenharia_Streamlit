# Acessos e organização dos painéis

## Quem pode abrir cada guia

| Perfil | Painéis públicos e simulações | Integridade da Base | Dados e Automações | Acessos |
| --- | --- | --- | --- | --- |
| Visitante | Sim, com dados fictícios | — | — | — |
| Leitor | Sim, com dados fictícios | — | — | — |
| Desenvolvedor | Sim | Sim | — | — |
| Admin | Sim | Sim | Sim | Sim |

O menu filtra as páginas pela permissão e cada página restrita confere o perfil no servidor antes de ler ou mostrar dados. Acessar a rota diretamente exige a mesma permissão. Sem credenciais configuradas, o aplicativo funciona como demonstração pública. Uma identidade sem vínculo ativo, com sessão vencida ou com o banco indisponível recebe apenas o perfil de visitante. O acesso ao código e à planilha fictícia versionados segue a visibilidade do repositório no GitHub.

## Auditoria das antigas Análises atuais

| Guia anterior | Comparação | Decisão |
| --- | --- | --- |
| Visão executiva anterior | Receita, margem e backlog se sobrepõem ao P001 e ao P009. O SLA aparece nas visões de OS e a utilização está na capacidade. A série antiga agregava OS pelo mês de abertura, enquanto o P001 identifica a receita reconhecida. | Remover a tela do MVP. Colocar a auditoria e o download do Excel fictício em **Integridade da Base**. |
| Ordens de serviço | O P011 é restrito a OS vinculadas a ativos. A consulta geral conta também ordens sem ativo, com filtros por equipe e situação e séries de abertura e conclusão. | Manter como **Ordens de Serviço Gerais** antes de **OS e Manutenção Industrial**. |
| Capacidade das equipes | O P042 compara capacidade operacional e demanda prevista por especialidade. A análise de horas compara apontamentos e horas disponíveis e mostra utilização e faturabilidade mensais por equipe. | Manter **Capacidade das Equipes** depois de **Campo, Qualidade e Limpeza**. |
| Margem por contrato | A guia antiga calcula margem a partir das OS abertas. O P081 apura receita líquida, custos, despesas variáveis e contribuição por competência. O filtro de segmento e a dispersão de receita e margem eram úteis para investigar a carteira. | Reunir filtro e dispersão em **Finanças e Rentabilidade → P081**, com a mesma base por competência para gráfico, totais e exportação. |

## Escolha do banco

| Critério | Supabase com PostgreSQL | SQLite |
| --- | --- | --- |
| Custo e capacidade | Plano Free a US$ 0 por mês, 500 MB de banco por projeto, 1 GB separado para arquivos, 5 GB de tráfego de saída e até dois projetos ativos. Os projetos gratuitos podem pausar após uma semana de inatividade e o plano não inclui backups automáticos. | Biblioteca gratuita e arquivo local. A capacidade prática depende do disco e do sistema de arquivos. O limite teórico é aproximadamente 281 TB sob as condições máximas de página e arquivo. |
| Concorrência | Banco servidor com transações para múltiplos usuários. O Free tem CPU compartilhada e 500 MB de RAM. Meça latência, consultas e concorrência com a carga esperada. | Leitura local rápida e baixo custo de operação. Há um escritor por vez por arquivo. Funciona bem para um aplicativo local com poucas gravações concorrentes. |
| Uso no projeto | Recomendado para usuários e permissões compartilhados no Streamlit publicado. A demonstração continua usando Excel fictício para os indicadores. | Usado para guardar revisões de escala no iniciador local. O armazenamento local do Community Cloud pode ser descartado pela plataforma. |

Para perfis e uma trilha de alterações, 500 MB são um ponto de partida para homologação. A implantação deve acompanhar o crescimento do histórico, testar restauração e avaliar desempenho com usuários simultâneos. A franquia de usuários do Supabase Auth é de 50 mil usuários ativos mensais no Free. Nesta arquitetura, a identidade vem do provedor OIDC do Streamlit e o Supabase armazena os vínculos de acesso. [Planos do Supabase](https://supabase.com/pricing) · [Quando usar SQLite](https://www.sqlite.org/whentouse.html) · [Persistência no Streamlit Community Cloud](https://docs.streamlit.io/develop/concepts/connections/connecting-to-data).

## Preparação para ativar o primeiro Admin

1. Em um projeto privado de homologação do Supabase, aplique [a migração de acessos](../supabase/migrations/001_acessos_engenharia.sql) com a conta responsável pelo banco. Ela cria o schema privado `engenharia_acessos`, os vínculos por emissor e identificador do provedor, o histórico de alterações e a função de banco `engenharia_acessos_app`.
2. Crie uma credencial PostgreSQL dedicada com `LOGIN` para a aplicação e conceda a ela somente o papel `engenharia_acessos_app`. Esse papel executa apenas as funções do schema de acessos. O schema fica fora da Data API. Use a DSN da credencial dedicada, o certificado CA do projeto e a conexão direta ou o pooler em modo sessão, conforme a rede do servidor. [Conexão PostgreSQL no Supabase](https://supabase.com/docs/guides/database/connecting-to-postgres).
3. Configure um cliente OIDC institucional, preferencialmente com MFA no provedor, e o endereço `/oauth2callback` para cada ambiente. Preencha `[auth]` e `[acessos]` conforme o [exemplo de segredos](../.streamlit/secrets.toml.example) no arquivo ignorado local ou em **Settings → Secrets** no Streamlit. Use o `iss` exato do provedor no campo `emissor` e cole o certificado no campo `certificado_ca`. A sessão usa `st.login` e a conexão com o PostgreSQL exige TLS com `verify-full`. [Autenticação Streamlit](https://docs.streamlit.io/develop/concepts/connections/authentication) · [Gerenciamento de segredos](https://docs.streamlit.io/deploy/concepts/secrets).
4. A pessoa designada como Admin entra com sua conta individual e obtém seu **Código de vínculo** em **Minha conta**. Após verificar a identidade pelo procedimento interno da empresa, o responsável pelo banco insere essa associação em `engenharia_acessos.usuarios` com `perfil` igual a `admin` e `ativo` igual a `true`. A migração não cria contas nem um Admin automático.
5. O primeiro Admin abre **Acessos**, vincula as demais contas e define o perfil e a situação. A função de gravação revalida a autorização no banco, impede alterar o próprio vínculo e registra os estados anterior e posterior. Para desativar um usuário, marque o vínculo como suspenso.
6. Em homologação, teste o fluxo com visitante, leitor, desenvolvedor e Admin. Confira login, acesso por URL direta, alteração e suspensão do vínculo, recusa de acesso após expiração e restauração do banco de acessos. A presença dos testes locais não substitui a validação com o provedor e o Supabase configurados.

Antes de integrar dados operacionais reais, defina as permissões por equipe ou contrato, políticas por linha nas tabelas expostas, retenção do histórico e rotinas de backup. [Políticas de acesso por linha no Supabase](https://supabase.com/docs/guides/database/postgres/row-level-security).
