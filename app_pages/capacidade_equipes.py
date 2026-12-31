"""Dashboard de capacidade, utilização e faturabilidade das equipes."""

from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st

from src.exportacao_excel import PERCENTUAL_XLSX
from src.formatadores import numero_br, percentual_br
from src.metricas import capacidade_equipes
from src.ui import baixar_excel, cabecalho_pagina, carregar_base_ou_parar, selecionar_ano_mes


cabecalho_pagina(
    "Capacidade das Equipes",
    "Disponibilidade, horas realizadas e faturabilidade por mês",
    "CAPACIDADE",
)
base = carregar_base_ou_parar()
capacidade = capacidade_equipes(base["Apontamentos"], base["Escala_Equipes"], base["Equipes"])

with st.container(horizontal=True, wrap=True, vertical_alignment="bottom", gap="small", border=True):
    inicio, fim = selecionar_ano_mes("capacidade")
    exibicao = st.segmented_control(
        "Exibição", ["Gráfico", "Registros"], default="Gráfico", required=True,
        key="capacidade_exibicao", persist_state="page",
    )
    with st.popover("Filtros", icon=":material/filter_list:"):
        escolhidas = st.multiselect(
            "Equipes", sorted(capacidade["equipe"].dropna().unique()), placeholder="Todas as equipes",
            key="capacidade_equipes",
        )
    if escolhidas:
        st.caption("Filtros ativos")

filtrado = capacidade[pd.to_datetime(capacidade["mes"]).between(pd.Timestamp(inicio), pd.Timestamp(fim))].copy()
if escolhidas:
    filtrado = filtrado[filtrado["equipe"].isin(escolhidas)]

disponiveis = filtrado["horas_disponiveis"].sum()
trabalhadas = filtrado["horas_trabalhadas"].sum()
faturaveis = filtrado["horas_faturaveis"].sum()
utilizacao = trabalhadas / disponiveis if disponiveis else 0
faturabilidade = faturaveis / trabalhadas if trabalhadas else 0

with st.container(horizontal=True, wrap=True, gap="small", key="metricas_painel_compacto"):
    st.metric("Horas disponíveis", numero_br(disponiveis, 0), width=175)
    st.metric("Horas trabalhadas", numero_br(trabalhadas, 0), width=175)
    st.metric("Utilização", percentual_br(utilizacao), width=175)
    st.metric("Faturabilidade", percentual_br(faturabilidade), width=175)

if filtrado.empty:
    st.warning("Nenhum registro de capacidade corresponde aos filtros.")
    st.stop()

if exibicao == "Gráfico":
    linha = (
        alt.Chart(filtrado)
        .mark_line(point=True)
        .encode(
            x=alt.X("mes:T", title="Mês", axis=alt.Axis(format="%b/%y")),
            y=alt.Y("utilizacao:Q", title="Utilização", axis=alt.Axis(format="%")),
            color=alt.Color("equipe:N", legend=alt.Legend(title="Equipe", orient="bottom", columns=2, labelLimit=105)),
            tooltip=[alt.Tooltip("mes:T", format="%m/%Y"), "equipe:N", alt.Tooltip("utilizacao:Q", format=".1%")],
        )
        .properties(title="Utilização mensal")
    )
    with st.container(height=330, border=True, key="painel_visual"):
        st.altair_chart(linha, height="stretch", alt="Utilização mensal por equipe")
else:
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
    resumo = resumo.sort_values("utilizacao", ascending=False)
    with st.container(height=355, border=False, key="painel_visual"):
        st.dataframe(
            resumo, height="stretch", hide_index=True, alt="Capacidade e faturabilidade por equipe",
            column_config={
                "utilizacao": st.column_config.ProgressColumn("Utilização", min_value=0, max_value=1.2, format="percent"),
                "faturabilidade": st.column_config.NumberColumn("Faturabilidade", format="percent"),
                "horas_disponiveis": st.column_config.NumberColumn("Horas disponíveis", format="%.0f"),
                "horas_trabalhadas": st.column_config.NumberColumn("Horas trabalhadas", format="%.0f"),
                "horas_faturaveis": st.column_config.NumberColumn("Horas faturáveis", format="%.0f"),
            },
        )
    with st.container(horizontal=True, wrap=True, vertical_alignment="center", gap="small"):
        baixar_excel(resumo, "capacidade_equipes", "Capacidade das equipes",
                     formatos=dict.fromkeys(("utilizacao", "faturabilidade"), PERCENTUAL_XLSX))
        st.caption("Faixas demonstrativas · Ociosidade <55%, equilíbrio de 55% a 85% e sobrecarga >85%.")

