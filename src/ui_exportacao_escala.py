"""Seletor de formato e download das tabelas de escala."""

from datetime import date
from functools import partial

import pandas as pd
import streamlit as st

from src.exportacao_escala import escala_pdf, escala_xlsx


def baixar_escala(
    rotulo: str, tabela: pd.DataFrame, nome: str, inicio: date, fim: date,
    locais: dict[date, str], *, chave: str, titulo: str, datas_colunas: dict[str, date] | None = None,
) -> None:
    datas_colunas = datas_colunas or {}
    with st.container(horizontal=True, wrap=True, vertical_alignment="bottom", gap="small"):
        formato = st.segmented_control("Formato do arquivo", ["PDF", "Excel (XLSX)"], default="PDF",
                                      required=True, key=f"{chave}_formato")
        if formato == "PDF":
            periodo = f"{inicio:%d/%m/%Y} a {fim:%d/%m/%Y}"
            gerar = partial(escala_pdf, tabela, titulo, periodo, locais, datas_colunas)
            extensao, mime = "pdf", "application/pdf"
        else:
            gerar = partial(escala_xlsx, tabela, locais, datas_colunas)
            extensao, mime = "xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        st.download_button(f"{rotulo} ({extensao.upper()})", gerar, f"{nome}.{extensao}", mime, key=f"{chave}_baixar",
                           icon=":material/download:", on_click="ignore", disabled=tabela.empty)
