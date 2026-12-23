# Como contribuir

## Antes de alterar

1. Leia o README e a decisão arquitetural relacionada.
2. Confirme que a tarefa usa somente dados fictícios.
3. Para mudança de KPI, documente definição, fórmula, granularidade, filtros e responsável.
4. Para regra tributária ou trabalhista, registre fonte oficial, data de consulta e vigência.

## Fluxo sugerido

```powershell
git switch -c feat/D000-descricao-curta
python -m pytest -q -p no:cacheprovider
python -m compileall -q streamlit_app.py app_pages src
git add .
git commit -m "feat: descreve a mudança"
```

Abra um pull request pequeno, com evidência visual quando houver mudança de interface. Não misture refatoração ampla com mudança de regra.

## Definição de pronto

- cálculo fora da página e testável;
- filtros com estado vazio tratado;
- fonte oficial e premissa documentadas quando aplicável;
- acessibilidade básica: rótulos claros, informação não dependente somente de cor;
- nenhum segredo ou dado real no diff;
- testes, compilação e auditoria verdes;
- README/changelog atualizados quando necessário.

## Convenções

- Python 3.11/3.12, tipagem nas funções de domínio e nomes em português claro;
- `snake_case` para módulos, funções e colunas;
- `D001` a `D100` são identificadores estáveis;
- datas armazenadas como datas, taxas como decimais e moeda como número;
- formatação brasileira somente na camada de exibição.

