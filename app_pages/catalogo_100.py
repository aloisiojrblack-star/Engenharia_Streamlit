"""Roadmap pesquisável dos 100 prompts de engenharia."""

from __future__ import annotations

import altair as alt
import streamlit as st

from src.catalogo_dashboards import catalogo_como_dataframe
from src.ui import cabecalho_pagina, csv_para_download


cabecalho_pagina(
    "Roadmap dos 100 prompts",
    "Dez partes evolutivas · P001–P060 formam as Partes 1 a 6 implementadas",
    "ROADMAP",
)
catalogo = catalogo_como_dataframe()
implementados = int(catalogo["status"].eq("Implementado").sum())

with st.container(horizontal=True, wrap=True, gap="xsmall"):
    st.metric("Prompts", len(catalogo), border=True, width=180)
    st.metric("Etapas funcionais", implementados, border=True, width=180)
    st.metric("Planejados", int(catalogo["status"].eq("Planejado").sum()), border=True, width=180)
    st.metric("Partes", 10, border=True, width=180)
st.progress(implementados / len(catalogo), text=f"{implementados} etapas implementadas nas Partes 1, 2 e 3")

with st.container(horizontal=True, wrap=True, vertical_alignment="bottom", gap="xsmall", border=True):
    termo = st.text_input("Buscar", placeholder="Ex.: manutenção, margem, fornecedor", width=280)
    categoria = st.multiselect("Parte", sorted(catalogo["categoria"].unique()), placeholder="Todas", width=360)
    situacao = st.multiselect("Status", sorted(catalogo["status"].unique()), placeholder="Todos", width=220)
    exibicao = st.segmented_control(
        "Exibição",
        ["Panorama", "Registros"],
        default="Panorama",
        required=True,
        key="catalogo_exibicao",
    )

filtrado = catalogo.copy()
if termo:
    texto = filtrado.astype(str).agg(" ".join, axis=1)
    filtrado = filtrado[texto.str.contains(termo, case=False, regex=False)]
if categoria:
    filtrado = filtrado[filtrado["categoria"].isin(categoria)]
if situacao:
    filtrado = filtrado[filtrado["status"].isin(situacao)]

contagem = catalogo.groupby(["categoria", "status"], as_index=False).size().rename(columns={"size": "quantidade"})
grafico = (
    alt.Chart(contagem)
    .mark_bar(cornerRadiusEnd=3)
    .encode(
        x=alt.X("quantidade:Q", title="Quantidade"),
        y=alt.Y("categoria:N", title=None, sort="-x"),
        color=alt.Color("status:N", title="Status"),
        tooltip=["categoria:N", "status:N", "quantidade:Q"],
    )
    .properties(height=330, title="Distribuição do catálogo")
)
if exibicao == "Panorama":
    st.altair_chart(
        grafico,
        width="stretch",
        alt="Quantidade de prompts implementados e planejados em cada parte",
    )
else:
    st.dataframe(
        filtrado,
        width="stretch",
        height=380,
        hide_index=True,
        column_config={
            "codigo": st.column_config.TextColumn("Código", width="small", pinned=True),
            "titulo": st.column_config.TextColumn("Dashboard", width="medium"),
            "rota": st.column_config.TextColumn("Rota", width="medium"),
            "decisao_apoiada": st.column_config.TextColumn("Decisão apoiada", width="large"),
            "indicadores_chave": st.column_config.TextColumn("Indicadores-chave", width="large"),
        },
        alt="Roadmap completo dos 100 prompts de engenharia",
    )
    st.download_button(
        "Exportar roadmap completo",
        data=csv_para_download(catalogo),
        file_name="roadmap_100_prompts_engenharia.csv",
        mime="text/csv",
        icon=":material/download:",
    )
st.caption(f"{len(filtrado)} prompt(s) exibido(s). ‘Planejado’ significa etapa de roadmap, não tela concluída.")
