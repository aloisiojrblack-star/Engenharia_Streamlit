"""Estrutura compartilhada pelas análises de locação e suporte."""

from dataclasses import dataclass
from typing import Mapping

import pandas as pd

from src.formatadores import percentual_br
from src.roadmap_prompts import PROMPTS_ENGENHARIA

Base = Mapping[str, pd.DataFrame]
ETAPAS_PARTE_8 = {p.codigo: p for p in PROMPTS_ENGENHARIA if p.parte == 8}


@dataclass(frozen=True)
class PainelOperacao:
    registros: pd.DataFrame
    grafico: pd.DataFrame
    indicadores: tuple[tuple[str, str], ...]
    titulo: str
    nota: str
    unidade: str
    detalhe: pd.DataFrame | None = None


def janela(dados: pd.DataFrame, coluna: str, inicio: pd.Timestamp, depois: pd.Timestamp) -> pd.DataFrame:
    return dados.loc[dados[coluna].ge(inicio) & dados[coluna].lt(depois)].copy()


def series(dados: pd.DataFrame, grupo: str, medidas: dict[str, str]) -> pd.DataFrame:
    resumo = dados.groupby(grupo, as_index=False, sort=False)[list(medidas)].sum(min_count=1)
    return resumo.rename(columns={grupo: "categoria", **medidas}).melt(
        id_vars="categoria", var_name="serie", value_name="valor",
    )


def taxa(numerador: float, denominador: float) -> str:
    return percentual_br(numerador / denominador) if denominador else "—"
