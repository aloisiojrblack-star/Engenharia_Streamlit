# Geração da base fictícia

O arquivo Excel entregue foi construído por `scripts/build_demo_workbook.mjs` com semente determinística `20270101`.

## O que o construtor faz

1. lê o roadmap P001–P100 do módulo Python;
2. gera equipes, pessoas, contratos, ativos, eventos de manutenção, leituras, ordens, apontamentos, faturamento, fornecedores, compras, folha e escala;
3. gera instalações, obras e escalas. O módulo de campo gera agenda, capacidade, qualificação, horas, segurança, desvios, limpeza e aceites sem alterar a sequência determinística dos incrementos anteriores;
4. gera as tabelas comerciais com `scripts/dados_comerciais.mjs`, as de estoque com `scripts/dados_estoque.mjs`, as de frota e suporte com `scripts/dados_locacao_ti.mjs` e as financeiras com `scripts/dados_financas.mjs`;
5. escreve tabelas e formatos no Excel;
6. inclui parâmetros, fontes e aviso de demonstração;
7. adiciona fórmulas da aba Auditoria;
8. recalcula e exporta o XLSX;
9. reabre o arquivo, inspeciona estrutura e fórmulas;
10. renderiza amostras das abas para verificação visual.

## Reprodutibilidade

O gerador usa o pacote JavaScript `@oai/artifact-tool`. Ele não é necessário para executar o Streamlit: a planilha fictícia aprovada é versionada no repositório e lida pelo Python com `openpyxl`/pandas.

Em um ambiente que disponibilize o pacote:

```powershell
node scripts/build_demo_workbook.mjs
```

Depois da regeneração, execute:

```powershell
VALIDAR_ANTES_PUBLICAR.cmd
```

## Controle de mudanças

Uma mudança no gerador precisa preservar ou atualizar conscientemente:

- 24 competências mensais completas, de janeiro de 2027 a dezembro de 2028;
- quantidade e unicidade das chaves;
- relações entre fatos e dimensões;
- limites `aceita ≤ instalada ≤ prevista` e pesos de montagem iguais a 100%;
- coerência entre janela, duração, materiais, autorização e situação;
- sequência dos eventos comerciais e reconciliação de orçamento, comissões e parcelas contratadas;
- saldos por item e depósito, vínculos entre os movimentos de estoque e seus fatos e datas dos ajustes aprovados;
- datas de reserva, custos de locação, cronologia de vistorias, calendários e apontamentos de suporte;
- valores executados, aprovados e faturados, baixas dos títulos e reconciliação do realizado por centro.
- histórico sintético de status, incluindo o caso de reabertura da Parte 10 no semestre de 2028.
- domínio `example.com`;
- avisos de dados fictícios;
- parâmetros regulatórios e fontes;
- dicionário, testes e changelog.

Não regenere a planilha com valores copiados de um sistema real, nem mesmo para “anonimizar depois”. Gere sintéticos desde a origem.
