# Geração da base fictícia

O arquivo Excel entregue foi construído por `scripts/build_demo_workbook.mjs` com semente determinística `20270101`.

## O que o construtor faz

1. lê o roadmap P001–P100 do módulo Python;
2. gera equipes, pessoas, contratos, ativos, eventos de manutenção, leituras, ordens, apontamentos, faturamento, fornecedores, compras, folha e escala;
3. gera instalações, obras e escalas. O módulo de campo gera agenda, capacidade, qualificação, horas, segurança, desvios, limpeza e aceites sem alterar a sequência determinística dos incrementos anteriores;
4. escreve tabelas e formatos no Excel;
5. inclui parâmetros, fontes e aviso de demonstração;
6. adiciona fórmulas da aba Auditoria;
7. recalcula e exporta o XLSX;
8. reabre o arquivo, inspeciona estrutura e fórmulas;
9. renderiza uma amostra de todas as abas para verificação visual.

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

- intervalo de 18 meses;
- quantidade e unicidade das chaves;
- relações entre fatos e dimensões;
- limites `aceita ≤ instalada ≤ prevista` e pesos de montagem iguais a 100%;
- coerência entre janela, duração, materiais, autorização e situação;
- domínio `example.com`;
- avisos de dados fictícios;
- parâmetros regulatórios e fontes;
- dicionário, testes e changelog.

Não regenere a planilha com valores copiados de um sistema real, nem mesmo para “anonimizar depois”. Gere sintéticos desde a origem.
