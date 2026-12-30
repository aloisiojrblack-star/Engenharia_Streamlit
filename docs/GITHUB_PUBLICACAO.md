# Como publicar o aplicativo Engenharia e Gestão Estratégica

O roteiro publica a demonstração da versão 1.0.0, com as Partes 1 a 10 e o Excel fictício. O GitHub guarda o código e o histórico de versões. O Streamlit Community Cloud hospeda o aplicativo que o visitante abre no navegador.

## 1. Revisão local

```powershell
VALIDAR_ANTES_PUBLICAR.cmd
git diff --check
```

Abra a planilha e confirme a aba `Auditoria`. Revise capturas e documentos procurando nomes, caminhos, dados ou URLs privadas.

## 2. Conferir os commits no GitHub Desktop

1. Abra o GitHub Desktop e entre na conta que será proprietária do repositório.
2. Use **File → Add local repository → Choose…** e selecione a pasta existente `Projeto_Engenharia`, onde está o arquivo `streamlit_app.py`.
3. Clique em **Add repository** e confirme que a branch selecionada é `main`.
4. Em **History**, confira o commit inicial (P001–P040) e os commits separados das Partes 5 a 10. O [CHANGELOG](../CHANGELOG.md) registra a evolução das versões.

Na revisão do commit, confirme a presença de `requirements.txt`, `.streamlit/config.toml`, `outputs/projeto_engenharia_v1/base_dados_engenharia_24_meses.xlsx` e dos PDFs em `output/pdf`. Ambiente virtual, temporários e credenciais devem ficar excluídos pelo [`.gitignore`](../.gitignore). [Como adicionar um repositório local no Windows](https://docs.github.com/en/desktop/adding-and-cloning-repositories/adding-a-repository-from-your-local-computer-to-github-desktop?platform=windows)

## 3. Publicar o repositório público

Se o remoto já está configurado, use **Push origin** para enviar o commit local e confira o resultado em **Repository → View on GitHub**.

1. No GitHub Desktop, clique em **Publish repository**.
2. Selecione a conta e sugira o nome `engenharia-2027-streamlit`. Escolha outro nome se esse já existir na sua conta.
3. Desmarque **Keep this code private** para tornar o repositório público e clique em **Publish repository** para confirmar.
4. Abra **Repository → View on GitHub**. Confira o indicador **Public**, a branch `main`, o README e a planilha sintética. [Publicar um projeto existente](https://docs.github.com/en/desktop/adding-and-cloning-repositories/adding-an-existing-project-to-github-using-github-desktop)

Defina uma licença quando decidir como terceiros poderão reutilizar o código. Nas próximas etapas, revise **Changes**, registre um commit descritivo e envie com **Push origin**.

## 4. Verificar a automação

Em **Actions**, o workflow `testes` deve validar Python 3.11 e 3.12, compilar os módulos e executar pytest. Não prossiga para demonstração pública se estiver vermelho.

## 5. Proteção recomendada

Para colaboração:

- exigir pull request para `main`;
- exigir o check `pytest`;
- bloquear push com segredo;
- exigir revisão para mudanças em `src/tributacao.py`, `src/escala_trabalho.py` e `docs` regulatórios;
- usar issues sem dados pessoais ou anexos reais.

## 6. Página do portfólio

Descrição curta sugerida:

> Produto analítico responsivo em Streamlit para serviços de engenharia com dados sintéticos e cem etapas implementadas (P001–P100), incluindo obras, operações, comercial, finanças e automações.

Tópicos sugeridos:

`python`, `streamlit`, `data-analytics`, `engineering`, `maintenance`, `tax-reform`, `workforce-planning`, `synthetic-data`, `portfolio`.

## 7. Implantar a demonstração no Streamlit Community Cloud

1. Abra o [painel do Streamlit Community Cloud](https://share.streamlit.io/) e conecte a mesma conta do GitHub.
2. Clique em **Create app** e escolha **Yup, I have an app**.
3. Em **Repository**, selecione `aloisiojrblack-star/Engenharia_Streamlit` ou informe o nome que você publicou. Use a branch `main` e o arquivo principal `streamlit_app.py`.
4. Em **Advanced settings**, confirme Python **3.12**, a versão validada localmente. O campo **Secrets** fica em branco. As dependências vêm do `requirements.txt`, e os dados vêm do Excel fictício incluído no commit.
5. Clique em **Deploy**. Quando o link `streamlit.app` abrir, teste em janela anônima o menu público, **P081 → Receita × margem**, **P037 → Escala 7 dias** e o download do manual em **Escala 5x2**. Confira que as três guias restritas ficam fora desse menu. Depois de configurar um Admin, valide **Dados e Automações**, **Integridade da Base** e **Acessos** em sessão separada. Registre versão, URL e resultado conforme o padrão V3. [Guia de deploy](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) · [Configuração de acessos](ACESSOS_E_NAVEGACAO.md).

Se a implantação falhar, abra **Manage app** para consultar os logs. Ao enviar commits posteriores à branch selecionada, confira a versão e os cenários alterados no endereço público. [Gerenciar o aplicativo](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app)

## 8. Evidências para recrutadores/clientes

Inclua no README ou na descrição:

- imagem da visão executiva;
- imagem de uma página operacional;
- imagem da memória tributária ou da escala;
- resultado da suíte de testes;
- diagrama da arquitetura;
- cem etapas implementadas nas Partes 1 a 10.
- captura em notebook e celular, sem afirmar validação em dispositivo que não tenha sido realizada.

## 9. Etapa futura de banco de dados

O Supabase com PostgreSQL é o candidato para homologação quando o projeto terminar. O plano gratuito informa 500 MB de banco por projeto, pausa após uma semana de baixa atividade e ausência de backups automáticos no plano. Confira esses limites novamente na data da implantação. [Preços do Supabase](https://supabase.com/pricing)

1. Use um projeto de homologação com dados sintéticos. Separe a demonstração pública de qualquer ambiente operacional.
2. Modele o esquema com migrações versionadas, chaves, relacionamentos e tipos adequados para valores monetários. Importe primeiro uma amostra do Excel e reconcilie contagens, totais e indicadores.
3. Use autenticação individual, permissões mínimas e RLS nas tabelas expostas. Teste acesso permitido e negado por perfil. Guarde credenciais no ambiente privado e mantenha chaves administrativas fora do aplicativo público. [Controle de acesso no PostgreSQL do Supabase](https://supabase.com/docs/guides/database/postgres/row-level-security)
4. Teste backup, restauração e disponibilidade antes de decidir o plano para dados reais. A demonstração publicada pode continuar lendo o Excel sintético enquanto o ambiente operacional é avaliado.

## 10. Publicar a versão HTML no GitHub Pages

A versão HTML do portfólio usa o arquivo `docs/index.html` e o banner `docs/banner-engenharia.jpg`. Abra o HTML no navegador para conferir a página localmente.

1. No GitHub Desktop, inclua os dois arquivos no commit e envie com **Push origin**.
2. No GitHub, abra **Settings → Pages** do repositório.
3. Em **Build and deployment**, escolha **Deploy from a branch** e selecione **main** e **/docs**. Clique em **Save**. [Configuração da fonte de publicação](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site#publishing-from-a-branch)
4. Depois da implantação, abra o endereço exibido em **Pages**. Confira o banner, o índice e os links no computador e no celular.

