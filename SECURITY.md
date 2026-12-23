# Política de segurança

## Escopo público

Este repositório deve conter apenas código, documentação e dados sintéticos. A planilha entregue é marcada como demonstração e usa identidades fictícias.

## Não publicar

- credenciais, tokens, cookies, chaves, certificados e URLs privadas;
- CPF/CNPJ real, contatos, salários, notas fiscais, contratos ou dados bancários;
- dumps, logs, capturas ou planilhas retiradas de produção;
- nomes de clientes, fornecedores ou funcionários sem autorização formal;
- regras internas que revelem controles físicos ou vulnerabilidades.

## Segredos

Use `.streamlit/secrets.toml` ou o gerenciador de segredos do ambiente. Nunca use valores padrão funcionais no código. O arquivo de exemplo contém somente placeholders.

## Conexão futura com produção

Uma integração real exige, antes da primeira leitura:

1. base legal/finalidade e aprovação do responsável pelos dados;
2. classificação de sensibilidade e contrato de dados;
3. autenticação e autorização por menor privilégio;
4. criptografia em trânsito e repouso;
5. segregação entre desenvolvimento, homologação e produção;
6. mascaramento de campos pessoais e financeiros;
7. logs de acesso sem conteúdo sensível;
8. retenção, descarte e resposta a incidentes definidos;
9. testes de segurança e revisão do código;
10. plano de revogação e continuidade.

## Relato de vulnerabilidade

Não abra issue pública contendo segredo ou dado pessoal. Use um canal privado do proprietário do repositório e informe: impacto, passos mínimos para reproduzir, arquivo/versão e sugestão de mitigação. Revogue credenciais expostas imediatamente e reescreva o histórico se necessário.

