"""Cálculos reutilizáveis para os dashboards operacionais e financeiros."""

from __future__ import annotations

from datetime import date
from typing import Mapping

import numpy as np
import pandas as pd


def filtrar_periodo(
    quadro: pd.DataFrame,
    coluna_data: str,
    inicio: date | pd.Timestamp,
    fim: date | pd.Timestamp,
) -> pd.DataFrame:
    """Filtra um quadro com limites inclusivos e preserva a fonte original."""

    datas = pd.to_datetime(quadro[coluna_data], errors="coerce")
    mascara = datas.between(pd.Timestamp(inicio), pd.Timestamp(fim), inclusive="both")
    return quadro.loc[mascara].copy()


def resumo_ordens(ordens: pd.DataFrame) -> dict[str, float | int]:
    """Calcula KPIs de volume, prazo, ciclo e retrabalho."""

    if ordens.empty:
        return {
            "ordens": 0,
            "concluidas": 0,
            "backlog": 0,
            "sla": 0.0,
            "ciclo_medio_dias": 0.0,
            "retrabalho": 0.0,
        }
    concluidas = ordens[ordens["status"].eq("Concluída")].copy()
    no_prazo = concluidas["data_conclusao"].le(concluidas["data_prevista"])
    ciclo = (
        pd.to_datetime(concluidas["data_conclusao"]) - pd.to_datetime(concluidas["data_abertura"])
    ).dt.days
    backlog = ordens["status"].isin(["Aberta", "Planejada", "Em execução", "Aguardando material"]).sum()
    return {
        "ordens": int(len(ordens)),
        "concluidas": int(len(concluidas)),
        "backlog": int(backlog),
        "sla": float(no_prazo.mean()) if len(concluidas) else 0.0,
        "ciclo_medio_dias": float(ciclo.mean()) if len(ciclo) else 0.0,
        "retrabalho": float(ordens["retrabalho"].astype(bool).mean()),
    }


def ordens_por_mes(ordens: pd.DataFrame) -> pd.DataFrame:
    """Agrupa ordens abertas e concluídas por mês."""

    if ordens.empty:
        return pd.DataFrame(columns=["mes", "Abertas", "Concluídas"])
    abertas = (
        ordens.assign(mes=pd.to_datetime(ordens["data_abertura"]).dt.to_period("M").dt.to_timestamp())
        .groupby("mes")
        .size()
        .rename("Abertas")
    )
    concluidas = ordens[ordens["status"].eq("Concluída")].copy()
    concluidas = (
        concluidas.assign(
            mes=pd.to_datetime(concluidas["data_conclusao"]).dt.to_period("M").dt.to_timestamp()
        )
        .groupby("mes")
        .size()
        .rename("Concluídas")
    )
    return pd.concat([abertas, concluidas], axis=1).fillna(0).reset_index()


def capacidade_equipes(
    apontamentos: pd.DataFrame,
    escala_equipes: pd.DataFrame,
    equipes: pd.DataFrame,
) -> pd.DataFrame:
    """Compara horas trabalhadas com a capacidade produtiva planejada."""

    horas = apontamentos.copy()
    horas["mes"] = pd.to_datetime(horas["data_apontamento"]).dt.to_period("M").dt.to_timestamp()
    horas = horas.groupby(["mes", "equipe_id"], as_index=False).agg(
        horas_trabalhadas=("horas_trabalhadas", "sum"),
        horas_faturaveis=("horas_faturaveis", "sum"),
    )

    capacidade = escala_equipes.copy()
    capacidade["mes"] = pd.to_datetime(capacidade["semana_inicio"]).dt.to_period("M").dt.to_timestamp()
    capacidade = capacidade.groupby(["mes", "equipe_id"], as_index=False).agg(
        horas_disponiveis=("horas_disponiveis", "sum")
    )
    resultado = capacidade.merge(horas, how="left", on=["mes", "equipe_id"]).fillna(
        {"horas_trabalhadas": 0, "horas_faturaveis": 0}
    )
    resultado = resultado.merge(
        equipes[["equipe_id", "equipe", "especialidade"]], how="left", on="equipe_id"
    )
    resultado["utilizacao"] = np.where(
        resultado["horas_disponiveis"] > 0,
        resultado["horas_trabalhadas"] / resultado["horas_disponiveis"],
        np.nan,
    )
    resultado["faturabilidade"] = np.where(
        resultado["horas_trabalhadas"] > 0,
        resultado["horas_faturaveis"] / resultado["horas_trabalhadas"],
        np.nan,
    )
    return resultado.sort_values(["mes", "equipe_id"]).reset_index(drop=True)


def margem_por_contrato(
    ordens: pd.DataFrame,
    contratos: pd.DataFrame,
) -> pd.DataFrame:
    """Calcula receita, custos diretos, margem e horas por contrato."""

    if ordens.empty:
        return pd.DataFrame(
            columns=[
                "contrato_id",
                "cliente_ficticio",
                "receita",
                "custo_total",
                "margem_valor",
                "margem_pct",
                "horas_realizadas",
            ]
        )
    base = ordens.copy()
    base["custo_total"] = (
        base["custo_mao_obra"] + base["custo_materiais"] + base["custo_terceiros"]
    )
    resumo = base.groupby("contrato_id", as_index=False).agg(
        receita=("receita_os", "sum"),
        custo_total=("custo_total", "sum"),
        horas_realizadas=("horas_realizadas", "sum"),
        ordens=("os_id", "nunique"),
    )
    resumo["margem_valor"] = resumo["receita"] - resumo["custo_total"]
    resumo["margem_pct"] = np.where(
        resumo["receita"] != 0, resumo["margem_valor"] / resumo["receita"], np.nan
    )
    colunas = ["contrato_id", "cliente_ficticio", "segmento", "gestor_contrato"]
    resumo = resumo.merge(contratos[colunas], how="left", on="contrato_id")
    return resumo.sort_values("margem_valor", ascending=False).reset_index(drop=True)


def indicadores_executivos(base: Mapping[str, pd.DataFrame]) -> dict[str, float | int]:
    """Consolida os principais indicadores da base completa."""

    ordens = base["Ordens_Servico"]
    resumo = resumo_ordens(ordens)
    margens = margem_por_contrato(ordens, base["Contratos"])
    capacidade = capacidade_equipes(base["Apontamentos"], base["Escala_Equipes"], base["Equipes"])
    resumo.update(
        {
            "receita": float(ordens["receita_os"].sum()),
            "margem_valor": float(margens["margem_valor"].sum()),
            "margem_pct": float(margens["margem_valor"].sum() / margens["receita"].sum()),
            "utilizacao": float(
                capacidade["horas_trabalhadas"].sum() / capacidade["horas_disponiveis"].sum()
            ),
        }
    )
    return resumo

