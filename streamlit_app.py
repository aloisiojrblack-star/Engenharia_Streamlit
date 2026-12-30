"""Ponto de entrada do portfólio demonstrativo de serviços de engenharia."""

from __future__ import annotations

import streamlit as st

from src.configuracao import BANNER_APLICATIVO, NOME_APLICATIVO
from src.navegacao_engenharia import organizar_menu
from src.ui_acessos import mostrar_sessao, perfil_atual


st.set_page_config(
    page_title=NOME_APLICATIVO,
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

navegacao = st.navigation(paginas, position="hidden")
with st.sidebar:
    st.subheader(NOME_APLICATIVO)
    st.space("xxsmall")
    for grupo, itens in paginas.items():
        if grupo:
            st.caption(grupo)
        with st.container(gap="xsmall"):
            for pagina in itens:
                st.page_link(pagina, width="stretch")
mostrar_sessao(perfil, banco, identidade)
if navegacao.url_path == "":
    with st.container(key="banner_inicio"):
        st.html("""
            <style>
                .st-key-banner_inicio {
                    max-width: 70%;
                }
            </style>
        """)
        st.image(BANNER_APLICATIVO, width="stretch",
                 alt="Capacete, plantas e indicadores de engenharia com uma instalação industrial ao fundo.")
navegacao.run()

