"""Calendário de turnos e folgas por colaborador, agrupado em semanas completas."""

from dataclasses import dataclass
from datetime import date, timedelta

import pandas as pd

from src.ajustes_escala import APOIO, COMPENSACAO, FERIADO, PLANTAO, REMANEJADO, TRABALHO, TREINAMENTO
from src.calendario_escala import ABREVIACOES, CORES_DIAS, classificar_dia
from src.pessoas_escala import ANTES_ADMISSAO, FERIAS, LICENCA, Restricoes, situacao_operacional


ESTADOS = {
    "T": ("Trabalho", "#F8FAFC", "#375268"),
    "X": ("Folga semanal", "#DBEAF8", "#214F80"),
    "F": ("Feriado", "#BEE5D8", "#124A3C"),
    "PF": ("Plantão em feriado", "#CFE1F4", "#163D65"),
    "CF": ("Compensação de feriado", "#F5E6C7", "#68450D"),
    "AP": (APOIO, "#D8EFE8", "#124A3C"),
    "RM": (REMANEJADO, "#E8E4F4", "#4F3A71"),
    "FE": ("Férias", "#F0E5FA", "#593781"),
    "AF": ("Afastamento", "#FBE4E6", "#8F3347"),
    "LM": ("Licença-maternidade", "#F5E7F1", "#763C69"),
    "TR": ("Treinamento", "#DCF1EB", "#1D6456"),
    "PA": ("Pré-admissão", "#E9EEF2", "#506171"),
    "OC": ("Outra ocorrência", "#FAEFDD", "#784916"),
    "-": ("Sem escala registrada", "#F2F5F7", "#657481"),
}

CODIGOS = {
    TRABALHO: "T", "Folga": "X", FERIAS: "FE", LICENCA: "LM", TREINAMENTO: "TR", ANTES_ADMISSAO: "PA",
    FERIADO: "F", PLANTAO: "PF", COMPENSACAO: "CF", APOIO: "AP", REMANEJADO: "RM",
    "Afastamento por doença": "AF", "Afastamento por acidente": "AF",
}


@dataclass(frozen=True)
class DiaCalendario:
    data: date
    tipo: str
    descricao: str

    @property
    def numero(self) -> str:
        return f"{self.data:%d}" + ("*" if self.tipo == "feriado" else "")

    @property
    def abreviacao(self) -> str:
        return ABREVIACOES[self.data.weekday()].upper()

    @property
    def cor(self) -> str:
        return CORES_DIAS.get(self.tipo, "#EAF1F5")


@dataclass(frozen=True)
class CalendarioIndividual:
    dias: tuple[DiaCalendario, ...]
    nomes: tuple[str, ...]
    codigos: tuple[tuple[str, ...], ...]
    folgas_ciclo_por_dia: tuple[int, ...] = ()

    @property
    def semanas(self) -> tuple[str, ...]:
        return tuple(f"{self.dias[i].data:%d/%m} a {self.dias[i + 6].data:%d/%m}" for i in range(0, len(self.dias), 7))

    @property
    def folgas_por_pessoa(self) -> tuple[int, ...]:
        return tuple(linha.count("X") for linha in self.codigos)

    @property
    def folgas_por_dia(self) -> tuple[int, ...]:
        return tuple(coluna.count("X") for coluna in zip(*self.codigos, strict=True))

    @property
    def totais_diarios(self) -> tuple[tuple[str, tuple[int, ...]], ...]:
        realizados = ("Folgas X por dia" if self.folgas_ciclo_por_dia else "Total de folgas/dia", self.folgas_por_dia)
        if self.folgas_ciclo_por_dia:
            return realizados, ("Folgas do ciclo/dia", self.folgas_ciclo_por_dia)
        return (realizados,)

    @property
    def legenda(self) -> str:
        usados = {codigo for linha in self.codigos for codigo in linha} | {"T", "X"}
        itens = [f"{codigo} = {descricao}" for codigo, (descricao, _, _) in ESTADOS.items() if codigo in usados]
        if any(dia.tipo == "feriado" for dia in self.dias):
            itens.append("* = Feriado")
        return " | ".join(itens)


def calendario_individual(
    grade: pd.DataFrame, inicio: date, fim: date, nomes: dict[str, str], restricoes: Restricoes, locais: dict[date, str],
    *, mostrar_ciclo: bool = False,
) -> CalendarioIndividual:
    """Projeta a escala revisada sem transformar ocorrências ou datas vazias em folgas."""
    segunda = inicio - timedelta(days=inicio.weekday())
    domingo = fim + timedelta(days=6 - fim.weekday())
    datas = pd.date_range(segunda, domingo).date
    pessoas = sorted(grade.columns, key=lambda pessoa: nomes[pessoa].casefold())
    recorte = grade.reindex(datas)
    linhas = []
    for pessoa in pessoas:
        linha = []
        for dia, trabalha in recorte[pessoa].items():
            if pd.isna(trabalha):
                linha.append("-")
            else:
                situacao = situacao_operacional(bool(trabalha), restricoes.get((pessoa, dia)))
                linha.append(CODIGOS.get(situacao, "OC"))
        linhas.append(tuple(linha))
    dias = tuple(DiaCalendario(dia, *classificar_dia(dia, locais)) for dia in datas)
    folgas_ciclo = tuple(recorte.eq(False).sum(axis=1)) if mostrar_ciclo else ()
    return CalendarioIndividual(dias, tuple(nomes[pessoa] for pessoa in pessoas), tuple(linhas), folgas_ciclo)
