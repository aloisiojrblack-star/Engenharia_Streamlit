# Segurança e acesso aos dados

## Princípio do projeto

O portfólio é um ambiente de demonstração isolado. A segurança começa pela ausência de dados reais, não por tentar esconder uma planilha real.

## Classificação sugerida

| Classe | Exemplo | Portfólio público |
|---|---|---|
| Pública | código, documentação, fonte oficial | permitido após revisão |
| Sintética | clientes e valores gerados | permitido com marcação clara |
| Interna | metas, regras, centros de custo reais | proibido |
| Confidencial | contratos, preços, folha, notas | proibido |
| Pessoal/sensível | CPF, contato, saúde, biometria | proibido |

## Controles já aplicados

- dados gerados deterministamente e marcados como fictícios;
- nomes genéricos e e-mails `example.com`;
- demonstração pública sem segredos obrigatórios;
- telemetria de uso do Streamlit desativada;
- somente o Excel aprovado é liberado por `.gitignore`;
- validação de abas, chaves, período, relações e domínio de e-mail;
- código de domínio separado da apresentação;
- testes de páginas sem navegador ou servidor externo;
- parâmetros regulatórios e fontes registrados.

As páginas administrativas verificam a identidade OIDC e o perfil registrado no banco. O perfil é consultado novamente ao entrar em cada guia restrita. O PostgreSQL recebe conexões com TLS verificado e uma credencial dedicada que pode executar apenas as funções de acesso. [Matriz de permissões e configuração](ACESSOS_E_NAVEGACAO.md).

Em P094, o cabeçalho, os domínios sintéticos e os tipos são verificados antes de exibir as linhas aceitas. Fórmulas e erros de célula em arquivos XLSX são rejeitados. Os arquivos locais de estado ficam fora do Git.

P098 aplica projeção e escopo na consulta de demonstração, inclui a política na chave de cache e exporta o mesmo conjunto de linhas e colunas. [Fluxos da Parte 10](PARTE_10_DADOS_AUTOMACOES.md).

## Controles para uma integração real

### Identidade e autorização

- SSO/OIDC e MFA conforme política;
- acesso por menor privilégio;
- escopo por função, contrato, equipe e filial;
- conta técnica separada de conta humana;
- revisão periódica e revogação imediata.

### Dados

- TLS em trânsito e criptografia em repouso;
- secrets manager, nunca arquivo versionado;
- campos pessoais mascarados na origem;
- ambientes separados e dados de teste sintéticos;
- retenção e descarte definidos;
- exportação desabilitada ou auditada conforme perfil.

### Aplicação

- validação de entrada, tamanho e tipo;
- queries parametrizadas;
- proteção contra upload de fórmula maliciosa em CSV/Excel;
- limites de memória, tempo e volume;
- logs de evento sem salários, documentos, tokens ou conteúdo da nota;
- cabeçalhos de segurança e atualizações de dependências.

### Operação

- trilha de acesso e alteração;
- monitoramento e alertas;
- cópias de segurança testadas;
- resposta a incidente e comunicação;
- avaliação de fornecedor/cloud;
- revisão humana de regras fiscais e trabalhistas.

## Regra para exportações

Antes de liberar CSV/Excel em produção, aplicar autorização na consulta, minimizar colunas, registrar o evento e prevenir fórmula injetável em valores iniciados por `=`, `+`, `-` ou `@` quando houver entrada não confiável.

## Checklist de revisão de dados

- [ ] origem autorizada e finalidade documentada
- [ ] campos mínimos necessários
- [ ] classificação e responsável definidos
- [ ] chaves/identificadores indiretos avaliados
- [ ] mascaramento validado
- [ ] prazo de retenção definido
- [ ] acesso testado por perfis positivos e negativos
- [ ] exportação e logs revisados
- [ ] rollback e revogação testados

