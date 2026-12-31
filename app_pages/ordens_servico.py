"""Dashboard operacional de ordens de serviço."""

from __future__ import annotations

import altair as alt
import streamlit as st

from src.formatadores import percentual_br
from src.metricas import filtrar_periodo, ordens_por_mes, resumo_ordens
from src.ui import baixar_excel, cabecalho_pagina, carregar_base_ou_parar, selecionar_ano_mes


cabecalho_pagina(
    "Ordens de Serviço Gerais",
    "Volume, fila, SLA e ciclo de todas as ordens, inclusive serviços sem ativo vinculado",
    "OPERACIONAL",
)
base = carregar_base_ou_parar()
ordens = base["Ordens_Servico"].copy()
equipes = base["Equipes"]
mapa_equipes = dict(zip(equipes["equipe_id"], equipes["equipe"], strict=False))

with st.container(horizontal=True, wrap=True, vertical_alignment="bottom", gap="small", border=True):
    inicio, fim = selecionar_ano_mes("os")
    exibicao = st.segmented_control(
        "Exibição", ["Gráfico", "Registros"], default="Gráfico", required=True,
        key="os_exibicao", persist_state="page",
    )
    with st.popover("Filtros", icon=":material/filter_list:"):
        equipes_selecionadas = st.multiselect(
            "Equipes", equipes["equipe_id"].tolist(), format_func=mapa_equipes.get,
            placeholder="Todas as equipes", key="os_equipes",
        )
        status_selecionados = st.multiselect(
            "Status", sorted(ordens["status"].dropna().unique()), placeholder="Todos os status", key="os_status",
        )
    if equipes_selecionadas or status_selecionados:
        st.caption("Filtros ativos")

filtrado = filtrar_periodo(ordens, "data_abertura", inicio, fim)
if equipes_selecionadas:
    filtrado = filtrado[filtrado["equipe_id"].isin(equipes_selecionadas)]
if status_selecionados:
    filtrado = filtrado[filtrado["status"].isin(status_selecionados)]

resumo = resumo_ordens(filtrado)
with st.container(horizontal=True, wrap=True, gap="small", key="metricas_painel_compacto"):
    st.metric("Ordens", resumo["ordens"], width=145)
    st.metric("Concluídas", resumo["concluidas"], width=145)
    st.metric("Backlog", resumo["backlog"], width=145)
    st.metric("SLA", percentual_br(resumo["sla"]), width=145)
    st.metric("Ciclo médio", f"{resumo['ciclo_medio_dias']:.1f} dias", width=145)
    st.metric("Retrabalho", percentual_br(resumo["retrabalho"]), width=145)

if filtrado.empty:
    st.warning("Nenhuma ordem corresponde aos filtros selecionados.")
    st.stop()

if exibicao == "Gráfico":
    mensal = ordens_por_mes(filtrado).melt("mes", var_name="movimento", value_name="quantidade")
    status = filtrado.groupby("status", as_index=False).size().rename(columns={"size": "quantidade"})
    tendencia = (
        alt.Chart(mensal)
        .mark_line(point=True, strokeWidth=3)
        .encode(
            x=alt.X("mes:T", title="Mês", axis=alt.Axis(format="%b/%y")),
            y=alt.Y("quantidade:Q", title="Ordens"),
            color=alt.Color("movimento:N", legend=alt.Legend(title=None, orient="bottom")),
            tooltip=[alt.Tooltip("mes:T", format="%m/%Y"), "movimento:N", "quantidade:Q"],
        )
        .properties(title="Aberturas e conclusões")
    )
    barras = (
        alt.Chart(status)
        .mark_bar(cornerRadiusEnd=4)
        .encode(
            x=alt.X("quantidade:Q", title="Ordens"),
            y=alt.Y("status:N", title=None, sort="-x"),
            color=alt.Color("status:N", legend=None),
            tooltip=["status:N", "quantidade:Q"],
        )
        .properties(title="Situação atual")
    )
    with st.container(horizontal=True, gap="small", key="painel_visual"):
        with st.container(height=320, border=True):
            st.altair_chart(tendencia, height="stretch", alt="Aberturas e conclusões por mês")
        with st.container(height=320, border=True):
            st.altair_chart(barras, height="stretch", alt="Quantidade de ordens por situação")
else:
    registros = filtrado.assign(equipe=filtrado["equipe_id"].map(mapa_equipes))[
        ["os_id", "data_abertura", "data_prevista", "data_conclusao", "equipe", "atividade",
         "prioridade", "status", "horas_realizadas", "retrabalho"]
    ].sort_values("data_abertura", ascending=False)
    with st.container(height=355, border=False, key="painel_visual"):
        st.dataframe(
            registros, height="stretch", hide_index=True, alt="Ordens de serviço do recorte selecionado",
            column_config={
                "data_abertura": st.column_config.DateColumn("Abertura", format="DD/MM/YYYY"),
                "data_prevista": st.column_config.DateColumn("Prevista", format="DD/MM/YYYY"),
                "data_conclusao": st.column_config.DateColumn("Conclusão", format="DD/MM/YYYY"),
                "retrabalho": st.column_config.CheckboxColumn("Retrabalho"),
            },
        )
    baixar_excel(registros, "ordens_servico_filtradas", "Ordens de serviço")

