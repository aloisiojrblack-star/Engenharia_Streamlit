"""Dashboard operacional de ordens de serviço."""

from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st

from src.formatadores import percentual_br
from src.metricas import filtrar_periodo, ordens_por_mes, resumo_ordens
from src.ui import LARGURA_FILTRO_PRINCIPAL, cabecalho_pagina, carregar_base_ou_parar, csv_para_download, selecionar_periodo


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
    inicio, fim = selecionar_periodo(ordens, "data_abertura", chave="os_periodo")
    equipes_selecionadas = st.multiselect(
        "Equipes",
        options=equipes["equipe_id"].tolist(),
        format_func=lambda item: mapa_equipes.get(item, item),
        placeholder="Todas as equipes",
        width=LARGURA_FILTRO_PRINCIPAL,
    )
    status_selecionados = st.multiselect(
        "Status",
        options=sorted(ordens["status"].dropna().unique()),
        placeholder="Todos os status",
        width=LARGURA_FILTRO_PRINCIPAL,
    )

filtrado = filtrar_periodo(ordens, "data_abertura", inicio, fim)
if equipes_selecionadas:
    filtrado = filtrado[filtrado["equipe_id"].isin(equipes_selecionadas)]
if status_selecionados:
    filtrado = filtrado[filtrado["status"].isin(status_selecionados)]

resumo = resumo_ordens(filtrado)
with st.container(horizontal=True, wrap=True, gap="small"):
    st.metric("Ordens", resumo["ordens"], width=145)
    st.metric("Concluídas", resumo["concluidas"], width=145)
    st.metric("Backlog", resumo["backlog"], width=145)
    st.metric("SLA", percentual_br(resumo["sla"]), width=145)
    st.metric("Ciclo médio", f"{resumo['ciclo_medio_dias']:.1f} dias", width=145)
    st.metric("Retrabalho", percentual_br(resumo["retrabalho"]), width=145)

if filtrado.empty:
    st.warning("Nenhuma ordem corresponde aos filtros selecionados.")
    st.stop()

mensal = ordens_por_mes(filtrado).melt("mes", var_name="movimento", value_name="quantidade")
status = filtrado.groupby("status", as_index=False).size().rename(columns={"size": "quantidade"})
esquerda, direita = st.columns([1.6, 1])
with esquerda:
    tendencia = (
        alt.Chart(mensal)
        .mark_line(point=True, strokeWidth=3)
        .encode(
            x=alt.X("mes:T", title="Mês", axis=alt.Axis(format="%b/%y")),
            y=alt.Y("quantidade:Q", title="Ordens"),
            color=alt.Color("movimento:N", legend=alt.Legend(title=None, orient="bottom")),
            tooltip=[alt.Tooltip("mes:T", format="%m/%Y"), "movimento:N", "quantidade:Q"],
        )
        .properties(height=320, title="Aberturas e conclusões")
    )
    st.altair_chart(tendencia, width="stretch")
with direita:
    barras = (
        alt.Chart(status)
        .mark_bar(cornerRadiusEnd=4)
        .encode(
            x=alt.X("quantidade:Q", title="Ordens"),
            y=alt.Y("status:N", title=None, sort="-x"),
            color=alt.Color("status:N", legend=None),
            tooltip=["status:N", "quantidade:Q"],
        )
        .properties(height=320, title="Situação atual")
    )
    st.altair_chart(barras, width="stretch")

st.subheader("Ordens filtradas")
exibicao = filtrado.assign(equipe=filtrado["equipe_id"].map(mapa_equipes))[
    ["os_id", "data_abertura", "data_prevista", "data_conclusao", "equipe", "atividade", "prioridade", "status", "horas_realizadas", "retrabalho"]
].sort_values("data_abertura", ascending=False)
st.dataframe(
    exibicao,
    width="stretch",
    hide_index=True,
    column_config={
        "data_abertura": st.column_config.DateColumn("Abertura", format="DD/MM/YYYY"),
        "data_prevista": st.column_config.DateColumn("Prevista", format="DD/MM/YYYY"),
        "data_conclusao": st.column_config.DateColumn("Conclusão", format="DD/MM/YYYY"),
        "retrabalho": st.column_config.CheckboxColumn("Retrabalho"),
    },
)
st.download_button(
    "Exportar seleção em CSV",
    data=csv_para_download(exibicao),
    file_name="ordens_servico_filtradas.csv",
    mime="text/csv",
)

