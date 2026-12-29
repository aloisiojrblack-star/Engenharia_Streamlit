"""Auditoria demonstrativa reservada à administração e ao desenvolvimento."""

import streamlit as st

from src.configuracao import ARQUIVO_BASE_DEMO
from src.dados import validar_base
from src.ui import arquivo_para_download, carregar_base_ou_parar
from src.ui_acessos import exigir_perfil


exigir_perfil("admin", "desenvolvedor")
st.title("Integridade da Base", icon=":material/fact_check:")
st.caption("Validação de campos, chaves e relações da base fictícia.")
auditoria = validar_base(carregar_base_ou_parar())
st.dataframe(auditoria, hide_index=True, height=400, alt="Resultados da validação da base")
st.download_button("Baixar base Excel fictícia", arquivo_para_download(), ARQUIVO_BASE_DEMO.name,
                   "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", on_click="ignore")
