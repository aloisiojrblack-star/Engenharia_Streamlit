"""Dashboard de capacidade, utilização e faturabilidade das equipes."""

from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st

from src.formatadores import numero_br, percentual_br
from src.metricas import capacidade_equipes
from src.ui import LARGURA_FILTRO_PRINCIPAL, cabecalho_pagina, carregar_base_ou_parar, csv_para_download, selecionar_periodo


cabecalho_pagina(
    "Capacidade das Equipes",
    "Disponibilidade, horas realizadas e faturabilidade por mês",
    "CAPACIDADE",
)
base = carregar_base_ou_parar()
capacidade = capacidade_equipes(base["Apontamentos"], base["Escala_Equipes"], base["Equipes"])

with st.container(horizontal=True, wrap=True, vertical_alignment="bottom", gap="small", border=True):
    inicio, fim = selecionar_periodo(capacidade, "mes", chave="capacidade_periodo")
    escolhidas = st.multiselect(
        "Equipes",
        options=sorted(capacidade["equipe"].dropna().unique()),
        placeholder="Todas as equipes",
        width=LARGURA_FILTRO_PRINCIPAL,
    )

filtrado = capacidade[pd.to_datetime(capacidade["mes"]).between(pd.Timestamp(inicio), pd.Timestamp(fim))].copy()
if escolhidas:
    filtrado = filtrado[filtrado["equipe"].isin(escolhidas)]

disponiveis = filtrado["horas_disponiveis"].sum()
trabalhadas = filtrado["horas_trabalhadas"].sum()
faturaveis = filtrado["horas_faturaveis"].sum()
utilizacao = trabalhadas / disponiveis if disponiveis else 0
faturabilidade = faturaveis / trabalhadas if trabalhadas else 0

with st.container(horizontal=True, wrap=True, gap="small"):
    st.metric("Horas disponíveis", numero_br(disponiveis, 0), width=175)
    st.metric("Horas trabalhadas", numero_br(trabalhadas, 0), width=175)
    st.metric("Utilização", percentual_br(utilizacao), width=175)
    st.metric("Faturabilidade", percentual_br(faturabilidade), width=175)

if filtrado.empty:
    st.warning("Nenhum registro de capacidade corresponde aos filtros.")
    st.stop()

linha = (
    alt.Chart(filtrado)
    .mark_line(point=True)
    .encode(
        x=alt.X("mes:T", title="Mês", axis=alt.Axis(format="%b/%y")),
        y=alt.Y("utilizacao:Q", title="Utilização", axis=alt.Axis(format="%")),
        color=alt.Color("equipe:N", legend=alt.Legend(title="Equipe", orient="bottom", columns=2, labelLimit=105)),
        tooltip=[alt.Tooltip("mes:T", format="%m/%Y"), "equipe:N", alt.Tooltip("utilizacao:Q", format=".1%")],
    )
    .properties(height=330, title="Utilização mensal")
)
st.altair_chart(linha, width="stretch")

resumo = filtrado.groupby(["equipe", "especialidade"], as_index=False).agg(
    horas_disponiveis=("horas_disponiveis", "sum"),
    horas_trabalhadas=("horas_trabalhadas", "sum"),
    horas_faturaveis=("horas_faturaveis", "sum"),
)
resumo["utilizacao"] = resumo["horas_trabalhadas"] / resumo["horas_disponiveis"]
resumo["faturabilidade"] = resumo["horas_faturaveis"] / resumo["horas_trabalhadas"].replace(0, pd.NA)
resumo["situacao"] = pd.cut(
    resumo["utilizacao"],
    bins=[-float("inf"), 0.55, 0.85, float("inf")],
    labels=["Ociosidade", "Equilíbrio", "Sobrecarga"],
)

st.subheader("Leitura por equipe")
st.dataframe(
    resumo.sort_values("utilizacao", ascending=False),
    width="stretch",
    hide_index=True,
    column_config={
        "utilizacao": st.column_config.ProgressColumn("Utilização", min_value=0, max_value=1.2, format="percent"),
        "faturabilidade": st.column_config.NumberColumn("Faturabilidade", format="percent"),
        "horas_disponiveis": st.column_config.NumberColumn("Horas disponíveis", format="%.0f"),
        "horas_trabalhadas": st.column_config.NumberColumn("Horas trabalhadas", format="%.0f"),
        "horas_faturaveis": st.column_config.NumberColumn("Horas faturáveis", format="%.0f"),
    },
)
st.caption("Faixas demonstrativas: ociosidade <55%; equilíbrio de 55% a 85%; sobrecarga >85%.")
st.download_button(
    "Exportar capacidade em CSV",
    data=csv_para_download(resumo),
    file_name="capacidade_equipes.csv",
    mime="text/csv",
)

