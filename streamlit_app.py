"""Ponto de entrada do portfólio demonstrativo de serviços de engenharia."""

from __future__ import annotations

import streamlit as st

from src.navegacao_engenharia import PAGINAS_PRINCIPAIS


st.set_page_config(
    page_title="Engenharia 2027",
    page_icon=":material/engineering:",
    layout="wide",
    initial_sidebar_state="auto",
)

paginas = {
    "": [st.Page(arquivo, title=titulo, icon=icone, default=i == 0)
         for i, (arquivo, titulo, icone) in enumerate(PAGINAS_PRINCIPAIS)],
    "Análises atuais": [
        st.Page("app_pages/inicio.py", title="Visão executiva anterior", icon=":material/monitoring:"),
        st.Page("app_pages/ordens_servico.py", title="Ordens de serviço", icon=":material/construction:"),
        st.Page("app_pages/capacidade_equipes.py", title="Capacidade das equipes", icon=":material/groups:"),
        st.Page("app_pages/margem_contratos.py", title="Margem por contrato", icon=":material/finance:"),
    ],
    "Simulações 2027": [
        st.Page("app_pages/reforma_tributaria.py", title="Reforma tributária", icon=":material/receipt_long:"),
        st.Page("app_pages/escala_5x2.py", title="Escala 5x2", icon=":material/calendar_month:"),
    ],
}

navegacao = st.navigation(paginas, position="sidebar", expanded=True)
navegacao.run()

