"""Catálogo compatível com o roadmap oficial dos 100 prompts de engenharia."""

from __future__ import annotations

from dataclasses import asdict, dataclass

import pandas as pd

from src.roadmap_prompts import PROMPTS_ENGENHARIA


@dataclass(frozen=True)
class DashboardCatalogo:
    codigo: str
    titulo: str
    categoria: str
    decisao_apoiada: str
    indicadores_chave: str
    prioridade: str
    status: str
    rota: str


CATALOGO: tuple[DashboardCatalogo, ...] = tuple(
    DashboardCatalogo(
        codigo=prompt.codigo,
        titulo=prompt.titulo,
        categoria=f"Parte {prompt.parte} · {prompt.categoria}",
        decisao_apoiada=prompt.objetivo,
        indicadores_chave=(
            f"Indicadores definidos na implementação da Parte {prompt.parte}"
            if prompt.status == "Implementado"
            else "A definir na etapa de modelagem e reconciliação"
        ),
        prioridade=f"Parte {prompt.parte}",
        status=prompt.status,
        rota=prompt.rota,
    )
    for prompt in PROMPTS_ENGENHARIA
)


def catalogo_como_dataframe() -> pd.DataFrame:
    """Retorna cópia tabular usada pela tela, Excel e testes."""

    return pd.DataFrame(asdict(item) for item in CATALOGO)


def obter_dashboard(codigo: str) -> DashboardCatalogo:
    """Localiza um prompt por código P001–P100."""

    codigo_normalizado = codigo.strip().upper()
    for item in CATALOGO:
        if item.codigo == codigo_normalizado:
            return item
    raise KeyError(f"Prompt não encontrado: {codigo_normalizado}")
