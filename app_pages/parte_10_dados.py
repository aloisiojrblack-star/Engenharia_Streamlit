"""Painel compacto de dados, automações e desenvolvimento."""

import altair as alt
import pandas as pd
import streamlit as st

from src.alertas_operacionais import detectar_alertas
from src.configuracao import PERIODO_FIM, PERIODO_INICIO
from src.consulta_os import DATAS_OS, ESCOPO_CONTRATO_DEMO, ESCOPO_PUBLICO, filtrar_ordens
from src.dados import validar_base
from src.dados_streamlit import consultar_ordens_aplicacao
from src.formatadores import moeda_br
from src.importacao_os import exemplo_remessa, validar_remessa_os
from src.navegacao_engenharia import PAGINAS_PRINCIPAIS
from src.parte10_dados import (
    ETAPAS_PARTE_10, FIM_SEMESTRE, INICIO_SEMESTRE, MODELO, carregar_dicionario_indicadores,
    caso_controle, casos_semestre, exemplo_incremental,
)
from src.ui import LARGURA_FILTRO_PRINCIPAL, carregar_base_ou_parar, csv_para_download, rotulo_registro
from src.ui_acessos import exigir_perfil


exigir_perfil("admin")
st.title("Dados e Automações", icon=":material/database:")
st.caption("Modelo, consulta, automação e reconciliação com dados fictícios.")

modos = {
    "P091": ["Tabelas", "Junção por OS"], "P094": ["Aceitas", "Rejeitadas"],
    "P095": ["Auditoria", "Posição"], "P097": ["Indicadores", "Registros"],
    "P100": ["Caso R$ 350", "Controles da base"],
}
with st.container(horizontal=True, wrap=True, vertical_alignment="bottom", gap="xsmall"):
    codigo = st.selectbox(
        "Etapa", list(ETAPAS_PARTE_10), format_func=lambda c: f"{c} · {ETAPAS_PARTE_10[c].titulo}",
        key="parte10_etapa", width=LARGURA_FILTRO_PRINCIPAL,
    )
    modo = st.segmented_control("Exibição", modos[codigo], default=modos[codigo][0],
                                key=f"parte10_modo_{codigo}", required=True) if codigo in modos else None
    if codigo == "P092":
        busca = st.text_input("Buscar por código, indicador ou fonte", width=290, key="parte10_busca")
    if codigo == "P098":
        acesso = st.selectbox("Escopo demonstrativo", ["Consulta pública", "Contrato CTR001 · leitura operacional"],
                             key="parte10_escopo", width=300)
    if codigo == "P099":
        data = st.date_input("Posição em", PERIODO_FIM, min_value=PERIODO_INICIO, max_value=PERIODO_FIM,
                             format="DD/MM/YYYY", width=175, key="parte10_data_alertas")
        antecedencia = st.selectbox("Aviso de contrato", [30, 60, 90, 180], format_func=lambda n: f"{n} dias",
                                    key="parte10_antecedencia", width=150)
    with st.popover("Como ler", icon=":material/info:"):
        st.write(ETAPAS_PARTE_10[codigo].objetivo)
        if codigo == "P099":
            st.caption("A consulta mostra as condições atuais. A rotina local registra episódios e resoluções em SQLite.")
            st.code("python -m src.automacoes_dados alertas", language="powershell")
        if codigo == "P095":
            st.caption("A amostra executa em memória. A rotina local aceita remessas e registra a auditoria em SQLite.")
            st.code("python -m src.automacoes_dados importar remessa.csv", language="powershell")

indicadores = []
exportar = None
if codigo == "P091":
    if modo == "Junção por OS":
        exibido = caso_controle().iloc[[0]]
        indicadores = [("Custo reconstituído", moeda_br(exibido.iloc[0]["custo_total"]))]
        st.caption("Os lançamentos de mão de obra e material são somados por OS antes de cruzar as duas origens.")
    else:
        exibido = pd.DataFrame(MODELO, columns=["tabela", "chave", "grao", "relacao"])
        indicadores = [("Tabelas do modelo de referência", len(exibido))]
elif codigo == "P092":
    dicionario = carregar_dicionario_indicadores()
    exibido = dicionario
    if busca.strip():
        encontrar = exibido[["codigo", "indicador", "fonte"]].apply(
            lambda coluna: coluna.str.contains(busca.strip(), case=False, regex=False),
        ).any(axis=1)
        exibido = exibido.loc[encontrar]
    indicadores = [("Indicadores de referência", len(dicionario)), ("Resultado da busca", len(exibido))]
elif codigo == "P093":
    exibido = casos_semestre(carregar_base_ou_parar())
    indicadores = [("Casos localizados", int(exibido["referencia"].notna().sum()))]
    st.caption("Janeiro a junho de 2028 · evidências extraídas do Excel fictício.")
    ordens = consultar_ordens_aplicacao(ESCOPO_PUBLICO)
    semestre = filtrar_ordens(ordens, "data_abertura", INICIO_SEMESTRE, FIM_SEMESTRE)
    st.download_button("Baixar OS do semestre", csv_para_download(semestre), "p093_os_jan_jun_2028.csv", "text/csv",
                       on_click="ignore")
elif codigo == "P094":
    base = carregar_base_ou_parar()
    amostra = csv_para_download(exemplo_remessa(base))
    with st.form("parte10_importar", border=False):
        arquivo = st.file_uploader("Remessa de OS fictícias", type=["csv", "xlsx"], max_upload_size=2,
                                   key="parte10_arquivo", help="A primeira aba do Excel deve ter o cabeçalho do modelo.")
        aplicar = st.form_submit_button("Validar linhas", icon=":material/fact_check:")
    if aplicar:
        st.session_state["parte10_conferencia"] = None
        try:
            st.session_state["parte10_conferencia"] = validar_remessa_os(
                arquivo.getvalue() if arquivo else amostra, arquivo.name if arquivo else "exemplo.csv", base,
            )
        except ValueError as erro:
            st.error(str(erro))
            st.stop()
    remessa = st.session_state.get("parte10_conferencia") or validar_remessa_os(amostra, "exemplo.csv", base)
    indicadores = [("Linhas aceitas", len(remessa.aceitas)), ("Linhas rejeitadas", len(remessa.rejeitadas))]
    exibido = remessa.aceitas if modo == "Aceitas" else remessa.rejeitadas
    st.download_button("Baixar modelo CSV", amostra, "p094_modelo_os.csv", "text/csv", on_click="ignore")
elif codigo == "P095":
    auditoria, posicao = exemplo_incremental(carregar_base_ou_parar())
    exibido = auditoria if modo == "Auditoria" else posicao
    indicadores = [("OS incluídas", int(auditoria["resultado"].eq("Incluída").sum())),
                   ("OS corrigidas", int(auditoria["resultado"].eq("Corrigida").sum())),
                   ("Remessas repetidas", int(auditoria["resultado"].eq("Lote repetido").sum()))]
elif codigo == "P096":
    exibido = pd.DataFrame([(i, titulo, arquivo) for i, (arquivo, titulo, _) in enumerate(PAGINAS_PRINCIPAIS, 1)],
                           columns=["parte", "painel", "arquivo"])
    indicadores = [("Dashboards principais", len(exibido))]
    st.caption("Abra os painéis pela navegação da aplicação.")
elif codigo == "P097":
    ordens = consultar_ordens_aplicacao(ESCOPO_PUBLICO)
    nomes_datas = dict(zip(DATAS_OS, ["Abertura", "Prazo previsto", "Conclusão"], strict=True))
    with st.container(horizontal=True, wrap=True, vertical_alignment="bottom", gap="xsmall"):
        campo = st.selectbox("Data usada no filtro", DATAS_OS, format_func=nomes_datas.get, key="parte10_campo", width=175)
        intervalo = st.date_input("Período", (PERIODO_INICIO, PERIODO_FIM), min_value=PERIODO_INICIO,
                                  max_value=max(PERIODO_FIM, ordens["data_prevista"].max().date()), format="DD/MM/YYYY",
                                  key="parte10_periodo", width=LARGURA_FILTRO_PRINCIPAL)
        with st.popover("Filtros de OS", icon=":material/filter_list:"):
            filtros = {}
            for chave, coluna, rotulo in [("cliente", "cliente_ficticio", "Cliente"), ("contrato", "contrato_id", "Contrato"),
                                          ("local", "municipio_ficticio", "Município"), ("atividade", "atividade", "Atividade")]:
                filtros[chave] = st.selectbox(rotulo, [None, *sorted(ordens[coluna].dropna().unique())],
                                              format_func=lambda x: x or "Todos", key=f"parte10_{chave}")
    if len(intervalo) != 2:
        st.info("Selecione as duas datas do período.")
        st.stop()
    exibido = filtrar_ordens(ordens, campo, *intervalo, **filtros)
    indicadores = [("OS no recorte", exibido["os_id"].nunique()), ("Receita das OS", moeda_br(exibido["receita_os"].sum()))]
    st.caption(f"Data de referência: {nomes_datas[campo]}. Indicadores e registros usam o mesmo recorte.")
    if modo == "Indicadores" and not exibido.empty:
        exportar = exibido
elif codigo == "P098":
    escopo = ESCOPO_PUBLICO if acesso == "Consulta pública" else ESCOPO_CONTRATO_DEMO
    exibido = consultar_ordens_aplicacao(escopo)
    indicadores = [("Linhas no escopo", len(exibido)), ("Colunas autorizadas", len(exibido.columns))]
    st.caption("Comparação de duas políticas sobre os dados fictícios. O mesmo recorte alimenta a tabela, o cache e o CSV.")
elif codigo == "P099":
    exibido = detectar_alertas(carregar_base_ou_parar(), data, antecedencia)
    indicadores = [(regra, int(exibido["regra"].eq(regra).sum()))
                   for regra in ("OS vencida", "Contrato a expirar", "Estoque crítico")]
else:
    if modo == "Controles da base":
        exibido = validar_base(carregar_base_ou_parar())
        indicadores = [("Verificações", len(exibido)), ("Aprovadas", int(exibido["status"].eq("OK").sum()))]
    else:
        exibido = caso_controle().iloc[[0]]
        indicadores = [("Custo esperado", moeda_br(exibido.iloc[0]["valor_esperado"])),
                       ("Custo após filtro", moeda_br(exibido.iloc[0]["valor_apos_filtro"])),
                       ("Diferença", moeda_br(exibido.iloc[0]["diferenca"]))]

with st.container(horizontal=True, wrap=True, gap="xsmall"):
    for rotulo, valor in indicadores:
        st.metric(rotulo, valor, border=True, width=170 if codigo in {"P094", "P098"} else 220)

if exibido.empty:
    st.info("Nenhum registro neste recorte.")
else:
    if exportar is not None:
        contagens = exibido["atividade"].value_counts().rename_axis("atividade").reset_index(name="ordens")
        grafico = alt.Chart(contagens).mark_bar(cornerRadiusEnd=3).encode(
            x=alt.X("ordens:Q", title="OS", axis=alt.Axis(tickCount=6, tickMinStep=1)),
            y=alt.Y("atividade:N", title=None, sort="-x", axis=alt.Axis(labelLimit=185)),
            tooltip=[alt.Tooltip("atividade:N", title="Atividade"), alt.Tooltip("ordens:Q", title="OS")],
        ).properties(height=290, title="OS por atividade")
        st.altair_chart(grafico, alt="Quantidade de ordens por atividade no recorte")
    else:
        configuracao, formatos = {}, {}
        dinheiro = {"custo_mao_obra", "custo_materiais", "custo_terceiros", "custo_total", "receita_os",
                    "valor_esperado", "valor_apos_filtro", "diferenca"}
        for coluna in exibido:
            rotulo = rotulo_registro(coluna)
            if pd.api.types.is_datetime64_any_dtype(exibido[coluna]):
                configuracao[coluna] = st.column_config.DateColumn(rotulo, format="DD/MM/YYYY")
            elif coluna in dinheiro:
                configuracao[coluna] = st.column_config.NumberColumn(rotulo)
                formatos[coluna] = moeda_br
            else:
                configuracao[coluna] = rotulo
        st.dataframe(exibido.style.format(formatos, na_rep="—") if formatos else exibido, hide_index=True,
                     height=min(350, 62 + 31 * len(exibido)), column_config=configuracao,
                     alt=ETAPAS_PARTE_10[codigo].titulo)
    rotulo_download = "Baixar CSV"
    nome_download = f"{codigo.lower()}_dados.csv"
    if codigo == "P094":
        rotulo_download, nome_download = (
            ("Baixar rejeições", "p094_rejeicoes.csv") if modo == "Rejeitadas"
            else ("Baixar linhas aceitas", "p094_aceitas.csv")
        )
    st.download_button(rotulo_download, csv_para_download(exibido if exportar is None else exportar),
                       nome_download, "text/csv", icon=":material/download:", on_click="ignore",
                       key=f"parte10_csv_{codigo}_{modo}")
