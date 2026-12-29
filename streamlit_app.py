"""Ponto de entrada do portfólio demonstrativo de serviços de engenharia."""

from __future__ import annotations

import streamlit as st

from src.navegacao_engenharia import organizar_menu
from src.ui_acessos import mostrar_sessao, perfil_atual


st.set_page_config(
    page_title="Engenharia 2027",
    page_icon=":material/engineering:",
    layout="wide",
    initial_sidebar_state="auto",
)

perfil, banco, identidade = perfil_atual()
paginas = {
    grupo: [st.Page(arquivo, title=titulo, icon=icone, default=arquivo == "app_pages/parte_1_diretoria.py")
            for arquivo, titulo, icone in entradas]
    for grupo, entradas in organizar_menu(perfil).items()
}

navegacao = st.navigation(paginas, position="sidebar", expanded=True)
mostrar_sessao(perfil, banco, identidade)
navegacao.run()

