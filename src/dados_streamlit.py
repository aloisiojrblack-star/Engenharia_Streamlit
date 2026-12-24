"""Integração de cache do Streamlit com a leitura pura da base Excel."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from src.configuracao import ARQUIVO_BASE_DEMO
from src.consulta_os import EscopoOS, ler_ordens_projetadas
from src.dados import carregar_base_excel


def versao_fonte(caminho: str | Path) -> tuple[str, int, int]:
    arquivo = Path(caminho).resolve()
    metadados = arquivo.stat()
    return str(arquivo), metadados.st_mtime_ns, metadados.st_size


@st.cache_data(max_entries=4, ttl=3600, show_spinner="Carregando a base fictícia...")
def _carregar_com_cache(caminho: str, alterado_em_ns: int, tamanho: int) -> dict[str, pd.DataFrame]:
    return carregar_base_excel(caminho)


def carregar_base_aplicacao(caminho: str | Path = ARQUIVO_BASE_DEMO) -> dict[str, pd.DataFrame]:
    """Carrega a base e invalida o cache quando o arquivo for substituído."""

    return _carregar_com_cache(*versao_fonte(caminho))


@st.cache_data(max_entries=16, ttl=900, show_spinner=False)
def _consultar_com_cache(caminho: str, alterado_em_ns: int, tamanho: int, escopo: EscopoOS) -> pd.DataFrame:
    return ler_ordens_projetadas(caminho, escopo)


def consultar_ordens_aplicacao(escopo: EscopoOS, caminho: str | Path = ARQUIVO_BASE_DEMO) -> pd.DataFrame:
    return _consultar_com_cache(*versao_fonte(caminho), escopo)

