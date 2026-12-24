"""Consulta e exportação da demonstração sob um escopo definido no servidor."""

from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pandas as pd

from src.painel_etapas import janela

COLUNAS_PUBLICAS = (
    "os_id", "contrato_id", "cliente_ficticio", "equipe_id", "municipio_ficticio", "atividade", "status",
    "data_abertura", "data_prevista", "data_conclusao", "receita_os", "custo_mao_obra", "custo_materiais",
    "custo_terceiros", "horas_realizadas",
)
DATAS_OS = ("data_abertura", "data_prevista", "data_conclusao")


@dataclass(frozen=True)
class EscopoOS:
    contratos: tuple[str, ...] | None
    colunas: tuple[str, ...]

    def __post_init__(self) -> None:
        if not self.colunas or not set(self.colunas) <= set(COLUNAS_PUBLICAS):
            raise PermissionError("O escopo contém colunas fora da consulta demonstrativa.")
        if len(self.colunas) != len(set(self.colunas)):
            raise ValueError("As colunas do escopo devem ser únicas.")


ESCOPO_PUBLICO = EscopoOS(None, COLUNAS_PUBLICAS)
ESCOPO_CONTRATO_DEMO = EscopoOS(
    ("CTR001",), ("os_id", "contrato_id", "cliente_ficticio", "atividade", "status", "data_abertura"),
)


def projetar_ordens(ordens: pd.DataFrame, escopo: EscopoOS) -> pd.DataFrame:
    if escopo.contratos is not None:
        ordens = ordens.loc[ordens["contrato_id"].isin(escopo.contratos)]
    return ordens.loc[:, list(escopo.colunas)].copy()


def ler_ordens_projetadas(caminho: str | Path, escopo: EscopoOS) -> pd.DataFrame:
    """O Excel recebe a projeção de colunas. O retorno já respeita o escopo de linhas."""
    colunas = set(escopo.colunas) - {"cliente_ficticio"}
    if escopo.contratos is not None or "cliente_ficticio" in escopo.colunas:
        colunas.add("contrato_id")
    with pd.ExcelFile(caminho, engine="openpyxl") as livro:
        ordens = pd.read_excel(livro, "Ordens_Servico", usecols=lambda c: c in colunas)
        if escopo.contratos is not None:
            ordens = ordens.loc[ordens["contrato_id"].isin(escopo.contratos)]
        if "cliente_ficticio" in escopo.colunas:
            clientes = pd.read_excel(livro, "Contratos", usecols=["contrato_id", "cliente_ficticio"])
            ordens = ordens.merge(clientes, on="contrato_id", validate="many_to_one")
    for coluna in set(DATAS_OS).intersection(colunas):
        ordens[coluna] = pd.to_datetime(ordens[coluna], errors="raise")
    return projetar_ordens(ordens, escopo)


def filtrar_ordens(
    ordens: pd.DataFrame, campo_data: str, inicio: date, fim: date, *,
    cliente: str | None = None, contrato: str | None = None, local: str | None = None, atividade: str | None = None,
) -> pd.DataFrame:
    if campo_data not in DATAS_OS or fim < inicio:
        raise ValueError("Selecione um campo de data e um período válidos.")
    dados = janela(ordens, campo_data, pd.Timestamp(inicio), pd.Timestamp(fim) + pd.Timedelta(days=1))
    for campo, valor in [
        ("cliente_ficticio", cliente), ("contrato_id", contrato), ("municipio_ficticio", local), ("atividade", atividade),
    ]:
        if valor is not None:
            dados = dados.loc[dados[campo].eq(valor)]
    return dados.sort_values([campo_data, "os_id"])
