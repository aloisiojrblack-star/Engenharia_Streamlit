"""Integração de cache do Streamlit com a leitura pura da base Excel."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from src.configuracao import ARQUIVO_BASE_DEMO
from src.dados import carregar_base_excel


@st.cache_data(max_entries=4, show_spinner="Carregando a base fictícia...")
def _carregar_com_cache(caminho: str, alterado_em_ns: int) -> dict[str, pd.DataFrame]:
    del alterado_em_ns
    return carregar_base_excel(caminho)


def carregar_base_aplicacao(caminho: str | Path = ARQUIVO_BASE_DEMO) -> dict[str, pd.DataFrame]:
    """Carrega a base e invalida o cache quando o arquivo for substituído."""

    arquivo = Path(caminho)
    return _carregar_com_cache(str(arquivo), arquivo.stat().st_mtime_ns)

