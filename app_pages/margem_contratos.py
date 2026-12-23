"""Dashboard financeiro de margem por contrato."""

from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st

from src.formatadores import moeda_br, percentual_br
from src.metricas import filtrar_periodo, margem_por_contrato
from src.ui import cabecalho_pagina, carregar_base_ou_parar, csv_para_download, selecionar_periodo


cabecalho_pagina(
    "Margem por contrato",
    "Receitas, custos diretos e rentabilidade da carteira fictícia",
    "FINANCEIRO",
)
base = carregar_base_ou_parar()
ordens = base["Ordens_Servico"]

with st.container(border=True):
    coluna_periodo, coluna_segmento = st.columns([1.25, 1])
    with coluna_periodo:
        inicio, fim = selecionar_periodo(ordens, "data_abertura", chave="margem_periodo")
    with coluna_segmento:
        segmentos = st.multiselect(
            "Segmentos",
            options=sorted(base["Contratos"]["segmento"].unique()),
            placeholder="Todos os segmentos",
        )

ordens_filtradas = filtrar_periodo(ordens, "data_abertura", inicio, fim)
contratos = base["Contratos"]
if segmentos:
    contratos = contratos[contratos["segmento"].isin(segmentos)]
    ordens_filtradas = ordens_filtradas[ordens_filtradas["contrato_id"].isin(contratos["contrato_id"])]

margens = margem_por_contrato(ordens_filtradas, contratos)
if margens.empty:
    st.warning("Nenhum contrato corresponde aos filtros selecionados.")
    st.stop()

receita = margens["receita"].sum()
custo = margens["custo_total"].sum()
margem_valor = margens["margem_valor"].sum()
margem_pct = margem_valor / receita if receita else 0
metricas = st.columns(4)
metricas[0].metric("Receita", moeda_br(receita))
metricas[1].metric("Custo direto", moeda_br(custo))
metricas[2].metric("Margem", moeda_br(margem_valor))
metricas[3].metric("Margem percentual", percentual_br(margem_pct))

esquerda, direita = st.columns([1.35, 1])
with esquerda:
    barras = (
        alt.Chart(margens)
        .mark_bar(cornerRadiusEnd=4)
        .encode(
            x=alt.X("margem_pct:Q", title="Margem", axis=alt.Axis(format="%")),
            y=alt.Y("cliente_ficticio:N", title=None, sort="-x"),
            color=alt.condition(alt.datum.margem_pct >= 0.2, alt.value("#0F766E"), alt.value("#F59E0B")),
            tooltip=["contrato_id:N", "cliente_ficticio:N", alt.Tooltip("receita:Q", format=",.2f"), alt.Tooltip("margem_pct:Q", format=".1%")],
        )
        .properties(height=450, title="Margem por cliente fictício")
    )
    st.altair_chart(barras, width="stretch")
with direita:
    dispersao = (
        alt.Chart(margens)
        .mark_circle(size=130, opacity=0.8)
        .encode(
            x=alt.X("receita:Q", title="Receita", axis=alt.Axis(format="~s")),
            y=alt.Y("margem_pct:Q", title="Margem", axis=alt.Axis(format="%")),
            color=alt.Color("segmento:N", title="Segmento"),
            tooltip=["contrato_id:N", "cliente_ficticio:N", "segmento:N", alt.Tooltip("margem_pct:Q", format=".1%")],
        )
        .properties(height=450, title="Receita versus rentabilidade")
    )
    st.altair_chart(dispersao, width="stretch")

st.subheader("Detalhamento")
st.dataframe(
    margens,
    width="stretch",
    hide_index=True,
    column_config={
        "receita": st.column_config.NumberColumn("Receita", format="R$ %.2f"),
        "custo_total": st.column_config.NumberColumn("Custo", format="R$ %.2f"),
        "margem_valor": st.column_config.NumberColumn("Margem", format="R$ %.2f"),
        "margem_pct": st.column_config.ProgressColumn("Margem %", min_value=0, max_value=0.5, format="percent"),
    },
)
st.download_button(
    "Exportar margens em CSV",
    data=csv_para_download(margens),
    file_name="margem_por_contrato.csv",
    mime="text/csv",
)

