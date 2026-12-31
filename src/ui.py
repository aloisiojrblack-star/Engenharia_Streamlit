"""Componentes pequenos e consistentes para as páginas Streamlit."""

from __future__ import annotations

from calendar import monthrange
from datetime import date
from functools import partial
from pathlib import Path

import pandas as pd
import streamlit as st

from src.configuracao import ARQUIVO_BASE_DEMO, PERIODO_FIM, PERIODO_INICIO
from src.dados_streamlit import carregar_base_aplicacao, versao_fonte
from src.exportacao_excel import MIME_XLSX, tabela_xlsx


LARGURA_FILTRO_PRINCIPAL = 310
MESES = (
    "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
    "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro",
)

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


def selecionar_ano_mes(
    chave: str,
    *,
    ultimo_ano: int = PERIODO_FIM.year,
    ano_padrao: int = PERIODO_FIM.year,
    mes_padrao: int = 0,
    posicao: bool = False,
) -> tuple[date, date]:
    """Seleciona um mês civil ou os 12 meses de um ano e retorna datas inclusivas."""

    anos = list(range(PERIODO_INICIO.year, ultimo_ano + 1))
    ano = st.selectbox(
        "Ano", anos, index=anos.index(ano_padrao), width=95, key=f"{chave}_ano", persist_state="page",
    )
    ajuda = (
        "Posição no último dia do mês selecionado, ou em 31/12 para Todos os meses."
        if posicao else "Todos os meses inclui janeiro a dezembro do ano selecionado."
    )
    mes = st.selectbox(
        "Mês", list(range(13)), index=mes_padrao,
        format_func=lambda numero: MESES[numero - 1] if numero else "Todos os meses",
        width=155, key=f"{chave}_mes", help=ajuda, persist_state="page",
    )
    inicio = PERIODO_INICIO if posicao else date(ano, mes or 1, 1)
    mes_final = mes or 12
    return inicio, date(ano, mes_final, monthrange(ano, mes_final)[1])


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


def baixar_excel(
    quadro: pd.DataFrame, nome: str, aba: str, *,
    rotulo: str = "Baixar Excel (XLSX)", formatos: dict[str, str] | None = None,
) -> None:
    """Baixa o recorte exibido como planilha do Excel."""
    st.download_button(
        rotulo, partial(tabela_xlsx, quadro, aba, formatos), f"{nome}.xlsx", MIME_XLSX,
        icon=":material/download:", on_click="ignore",
    )

