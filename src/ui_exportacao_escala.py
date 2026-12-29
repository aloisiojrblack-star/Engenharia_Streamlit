"""Seletor de formato e download das tabelas de escala."""

from collections.abc import Callable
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
    periodo = f"{inicio:%d/%m/%Y} a {fim:%d/%m/%Y}"
    baixar_formatos_escala(
        rotulo, nome, chave=chave, pdf=partial(escala_pdf, tabela, titulo, periodo, locais, datas_colunas),
        xlsx=partial(escala_xlsx, tabela, locais, datas_colunas), desabilitado=tabela.empty,
    )


def baixar_formatos_escala(
    rotulo: str, nome: str, *, chave: str, pdf: Callable[[], bytes], xlsx: Callable[[], bytes], desabilitado: bool = False,
) -> None:
    with st.container(horizontal=True, wrap=True, vertical_alignment="bottom", gap="small"):
        formato = st.segmented_control("Formato do arquivo", ["PDF", "Excel (XLSX)"], default="PDF",
                                      required=True, key=f"{chave}_formato")
        if formato == "PDF":
            gerar, extensao, mime = pdf, "pdf", "application/pdf"
        else:
            gerar, extensao, mime = xlsx, "xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        st.download_button(f"{rotulo} ({extensao.upper()})", gerar, f"{nome}.{extensao}", mime, key=f"{chave}_baixar",
                           icon=":material/download:", on_click="ignore", disabled=desabilitado)
