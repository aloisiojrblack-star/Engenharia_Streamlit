"""Componentes pequenos e consistentes para as páginas Streamlit."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

from src.configuracao import ARQUIVO_BASE_DEMO
from src.dados_streamlit import carregar_base_aplicacao, versao_fonte


LARGURA_FILTRO_PRINCIPAL = 310

ROTULOS_REGISTROS = {
    "os_id": "OS",
    "contrato_id": "Contrato",
    "instalacao_id": "Instalação",
    "cliente_ficticio": "Cliente fictício",
    "equipamento_ficticio": "Equipamento",
    "tecnico_ficticio": "Técnico fictício",
    "projeto_ficticio": "Projeto fictício",
    "unidade_ficticia": "Unidade fictícia",
    "responsavel_ficticio": "Responsável fictício",
    "responsavel_tecnico": "Responsável técnico",
    "receita_os": "Receita OS",
    "custo_total": "Custo total",
    "margem_valor": "Margem em R$",
    "margem_pct": "Margem em %",
}


def rotulo_registro(coluna: str) -> str:
    """Converte identificadores internos em rótulos para a tela."""

    return ROTULOS_REGISTROS.get(coluna, coluna.replace("_", " ").capitalize())


def cabecalho_pagina(titulo: str, descricao: str, codigo: str) -> None:
    """Exibe um cabeçalho com código rastreável do catálogo."""

    st.title(titulo)
    st.caption(f"{codigo} · {descricao}")


def carregar_base_ou_parar() -> dict[str, pd.DataFrame]:
    """Carrega a base fictícia com mensagem acionável em caso de falha."""

    try:
        return carregar_base_aplicacao()
    except (FileNotFoundError, PermissionError, ValueError) as erro:
        st.error("Não foi possível abrir a base demonstrativa.")
        st.code(str(erro))
        st.info("Execute o construtor documentado em scripts/build_demo_workbook.mjs.")
        st.stop()


def selecionar_periodo(
    quadro: pd.DataFrame,
    coluna: str,
    *,
    chave: str,
    rotulo: str = "Período",
) -> tuple[date, date]:
    """Cria um filtro inclusivo protegido contra seleção incompleta."""

    datas = pd.to_datetime(quadro[coluna], errors="coerce").dropna()
    minimo = datas.min().date()
    maximo = datas.max().date()
    selecionado = st.date_input(
        rotulo,
        value=(minimo, maximo),
        min_value=minimo,
        max_value=maximo,
        key=chave,
        format="DD/MM/YYYY",
        width=LARGURA_FILTRO_PRINCIPAL,
    )
    if isinstance(selecionado, tuple) and len(selecionado) == 2:
        return selecionado
    st.warning("Selecione a data inicial e a data final.")
    return minimo, maximo


@st.cache_data(max_entries=2, ttl=900, show_spinner=False)
def _bytes_da_base(caminho: str, alterado_em_ns: int, tamanho: int) -> bytes:
    return Path(caminho).read_bytes()


def arquivo_para_download(caminho: str = str(ARQUIVO_BASE_DEMO)) -> bytes:
    """Lê o arquivo apenas quando necessário para o botão de download."""

    if Path(caminho).resolve() != ARQUIVO_BASE_DEMO.resolve():
        raise PermissionError("Somente o Excel público da demonstração pode ser baixado.")
    return _bytes_da_base(*versao_fonte(caminho))


def csv_para_download(quadro: pd.DataFrame) -> bytes:
    """Gera CSV em UTF-8 com BOM, amigável ao Excel em português."""

    return quadro.to_csv(index=False, sep=";").encode("utf-8-sig")

