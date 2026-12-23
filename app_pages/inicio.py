"""Página inicial e visão executiva do MVP."""

from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st

from src.catalogo_dashboards import catalogo_como_dataframe
from src.configuracao import ARQUIVO_BASE_DEMO
from src.dados import validar_base
from src.formatadores import moeda_br, percentual_br
from src.metricas import indicadores_executivos
from src.ui import arquivo_para_download, cabecalho_pagina, carregar_base_ou_parar


cabecalho_pagina(
    "Visão executiva",
    "Panorama do cenário fictício de 18 meses e situação do MVP",
    "EXECUTIVO",
)
st.info(
    "Ambiente de demonstração: 01/01/2027 a 30/06/2028. "
    "Nenhuma pessoa, empresa, nota ou documento desta base é real.",
    icon="🔒",
)

base = carregar_base_ou_parar()
indicadores = indicadores_executivos(base)

colunas = st.columns(5)
colunas[0].metric("Receita de OS", moeda_br(indicadores["receita"]))
colunas[1].metric("Margem", percentual_br(indicadores["margem_pct"]))
colunas[2].metric("SLA concluídas", percentual_br(indicadores["sla"]))
colunas[3].metric("Utilização", percentual_br(indicadores["utilizacao"]))
colunas[4].metric("Backlog", f"{indicadores['backlog']} OS")

ordens = base["Ordens_Servico"].copy()
ordens["mes"] = pd.to_datetime(ordens["data_abertura"]).dt.to_period("M").dt.to_timestamp()
ordens["custo_total"] = ordens[["custo_mao_obra", "custo_materiais", "custo_terceiros"]].sum(axis=1)
mensal = ordens.groupby("mes", as_index=False).agg(
    receita=("receita_os", "sum"),
    custo=("custo_total", "sum"),
    ordens=("os_id", "nunique"),
)
mensal["margem"] = mensal["receita"] - mensal["custo"]
mensal_longo = mensal.melt("mes", ["receita", "margem"], var_name="indicador", value_name="valor")

grafico = (
    alt.Chart(mensal_longo)
    .mark_line(point=True, strokeWidth=3)
    .encode(
        x=alt.X("mes:T", title="Mês", axis=alt.Axis(format="%b/%y")),
        y=alt.Y("valor:Q", title="Valor (R$)", axis=alt.Axis(format="~s")),
        color=alt.Color("indicador:N", title="Série"),
        tooltip=[alt.Tooltip("mes:T", title="Mês", format="%m/%Y"), "indicador:N", alt.Tooltip("valor:Q", title="Valor", format=",.2f")],
    )
    .properties(height=310, title="Receita e margem mensal das ordens")
)
st.altair_chart(grafico, width="stretch")

esquerda, direita = st.columns([1.25, 1])
with esquerda:
    st.subheader("Integridade da base")
    auditoria = validar_base(base)
    st.dataframe(
        auditoria,
        width="stretch",
        hide_index=True,
        column_config={"status": st.column_config.TextColumn("Status")},
    )

with direita:
    st.subheader("Evolução do portfólio")
    catalogo = catalogo_como_dataframe()
    implementados = int(catalogo["status"].eq("Implementado").sum())
    st.metric("Painéis funcionais no MVP", f"{implementados} de {len(catalogo)}")
    st.progress(implementados / len(catalogo), text="Catálogo versionado e priorizado")
    st.caption("Os demais itens são especificações de backlog; não são apresentados como telas prontas.")
    st.download_button(
        "Baixar base Excel fictícia",
        data=arquivo_para_download(),
        file_name=ARQUIVO_BASE_DEMO.name,
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        width="stretch",
    )

st.subheader("Próximas etapas sugeridas")
st.markdown(
    "1. Validar os indicadores com usuários-chave.\n"
    "2. Conectar fontes homologadas em uma camada separada da demonstração.\n"
    "3. Implantar autenticação, perfis e trilhas de auditoria antes de dados reais.\n"
    "4. Publicar apenas a base fictícia e as capturas revisadas no portfólio."
)

