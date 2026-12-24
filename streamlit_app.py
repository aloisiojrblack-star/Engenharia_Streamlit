"""Ponto de entrada do portfólio demonstrativo de serviços de engenharia."""

from __future__ import annotations

import streamlit as st


st.set_page_config(
    page_title="Engenharia 2027",
    page_icon=":material/engineering:",
    layout="wide",
    initial_sidebar_state="auto",
)

paginas = {
    "": [
        st.Page(
            "app_pages/parte_1_diretoria.py",
            title="Diretoria e contratos",
            icon=":material/dashboard:",
            default=True,
        ),
        st.Page(
            "app_pages/parte_2_manutencao.py",
            title="OS e manutenção industrial",
            icon=":material/precision_manufacturing:",
        ),
        st.Page(
            "app_pages/parte_3_instalacoes.py",
            title="Instalações e comissionamento",
            icon=":material/electric_bolt:",
        ),
        st.Page(
            "app_pages/parte_4_obras.py",
            title="Obras, pintura e engenharia",
            icon=":material/construction:",
        ),
        st.Page(
            "app_pages/parte_5_campo.py",
            title="Campo, qualidade e limpeza",
            icon=":material/groups:",
        ),
        st.Page(
            "app_pages/parte_6_comercial.py",
            title="Comercial e intermediação",
            icon=":material/handshake:",
        ),
        st.Page(
            "app_pages/parte_7_estoque.py",
            title="Compras, estoque e varejo",
            icon=":material/inventory_2:",
        ),
        st.Page(
            "app_pages/parte_8_locacao_ti.py",
            title="Locação e suporte de TI",
            icon=":material/construction:",
        ),
        st.Page(
            "app_pages/parte_9_financas.py",
            title="Finanças e rentabilidade",
            icon=":material/monitoring:",
        ),
    ],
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

navegacao = st.navigation(paginas, position="top", expanded=False)
navegacao.run()

