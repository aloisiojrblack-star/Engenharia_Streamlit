"""Resumo das folgas da equipe por semana operacional."""

from dataclasses import dataclass
from datetime import date, timedelta

import pandas as pd

from src.ajustes_escala import COMPENSACAO, FERIADO, semanas_do_periodo
from src.calendario_escala import classificar_dia
from src.escala_trabalho import DIAS_SEMANA
from src.pessoas_escala import Restricoes, situacao_operacional


@dataclass(frozen=True)
class SemanaFolgas:
    titulo: str
    linhas: tuple[tuple[str, str], ...]
    nota: str = ""


def folgas_por_semana(
    grade: pd.DataFrame, inicio: date, fim: date, nomes: dict[str, str],
    restricoes: Restricoes, locais: dict[date, str],
) -> list[SemanaFolgas]:
    """Relata folgas da grade revisada, incluindo a parte da semana no mês vizinho."""
    pessoas = sorted(grade.columns, key=lambda pessoa: nomes[pessoa].casefold())
    blocos = []
    for segunda in semanas_do_periodo(grade, inicio, fim):
        domingo = segunda + timedelta(days=6)
        semana = grade.loc[segunda:domingo]
        rotulos = {}
        for dia in semana.index:
            nome_dia = DIAS_SEMANA[dia.weekday()]
            if dia.weekday() < 5:
                nome_dia += "-feira"
            tipo, descricao = classificar_dia(dia, locais)
            separadores = 2 if dia.weekday() >= 5 else 1
            extra = f" ({descricao.split(' · ', separadores)[-1]})" if tipo == "feriado" else ""
            rotulos[dia] = f"{nome_dia} {dia:%d/%m}{extra}"

        linhas = []
        for pessoa in pessoas:
            dias_validos = semana[pessoa].dropna()
            folgas = []
            for dia, trabalha in dias_validos.items():
                situacao = situacao_operacional(bool(trabalha), restricoes.get((pessoa, dia)))
                if situacao in {"Folga", FERIADO, COMPENSACAO}:
                    sufixo = f" · {situacao}" if situacao != "Folga" else ""
                    folgas.append(rotulos[dia] + sufixo)
            texto = " · ".join(folgas) if folgas else ("Sem escala registrada" if dias_validos.empty else "Sem folga registrada")
            linhas.append((nomes[pessoa], texto))

        titulo = f"Domingo {domingo:%d/%m} - Semana de {segunda:%d/%m} a {domingo:%d/%m}"
        nota = ""
        if semana.index[0] != segunda or semana.index[-1] != domingo:
            nota = f"Dados disponíveis de {semana.index[0]:%d/%m} a {semana.index[-1]:%d/%m}."
        blocos.append(SemanaFolgas(titulo, tuple(linhas), nota))
    return blocos
