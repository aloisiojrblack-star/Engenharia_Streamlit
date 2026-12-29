"""Regras da transição da escala 6x1 para 5x2 e simulações de jornada."""

from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Mapping
from datetime import date, datetime, time, timedelta
from decimal import Decimal, ROUND_HALF_UP

import pandas as pd

from src.configuracao import DATA_INICIO_ESCALA_5X2, DATA_INICIO_JORNADA_40H


@dataclass(frozen=True)
class RegraJornada:
    """Parâmetros gerais adotados pela simulação em uma data de referência."""

    nome: str
    horas_semanais: Decimal
    dias_trabalho: int
    dias_repouso: int
    divisor_salario_hora: int
    vigencia_inicio: date | None
    vigencia_fim: date | None

    @property
    def horas_diarias_referencia(self) -> Decimal:
        return (self.horas_semanais / Decimal(self.dias_trabalho)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )


REGRA_ANTERIOR = RegraJornada(
    nome="Regra anterior 6x1",
    horas_semanais=Decimal("44"),
    dias_trabalho=6,
    dias_repouso=1,
    divisor_salario_hora=220,
    vigencia_inicio=None,
    vigencia_fim=date(2026, 12, 15),
)
REGRA_TRANSICAO_42H = RegraJornada(
    nome="Transição 5x2, 42 horas",
    horas_semanais=Decimal("42"),
    dias_trabalho=5,
    dias_repouso=2,
    divisor_salario_hora=210,
    vigencia_inicio=DATA_INICIO_ESCALA_5X2,
    vigencia_fim=date(2027, 12, 15),
)
REGRA_DEFINITIVA_40H = RegraJornada(
    nome="Regra 5x2, 40 horas",
    horas_semanais=Decimal("40"),
    dias_trabalho=5,
    dias_repouso=2,
    divisor_salario_hora=200,
    vigencia_inicio=DATA_INICIO_JORNADA_40H,
    vigencia_fim=None,
)


def _como_data(valor: date | datetime | pd.Timestamp) -> date:
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, pd.Timestamp):
        return valor.date()
    return valor


def obter_regra_jornada(referencia: date | datetime | pd.Timestamp) -> RegraJornada:
    """Retorna a regra geral vigente na data informada."""

    referencia_data = _como_data(referencia)
    if referencia_data < DATA_INICIO_ESCALA_5X2:
        return REGRA_ANTERIOR
    if referencia_data < DATA_INICIO_JORNADA_40H:
        return REGRA_TRANSICAO_42H
    return REGRA_DEFINITIVA_40H


def horas_liquidas_previstas(referencia: date | datetime | pd.Timestamp) -> float:
    """Retorna a duração prevista de um turno trabalhado na data."""
    dia = _como_data(referencia)
    regra = obter_regra_jornada(dia)
    if regra == REGRA_ANTERIOR:
        return 4.0 if dia.weekday() == 5 else 8.0
    return float(regra.horas_diarias_referencia)


def calcular_salario_hora(
    salario_mensal: Decimal | float | int | str,
    referencia: date | datetime | pd.Timestamp,
) -> Decimal:
    """Calcula o salário-hora com o divisor vigente, sem reduzir o mensal."""

    salario = Decimal(str(salario_mensal))
    if salario < 0:
        raise ValueError("O salário mensal não pode ser negativo.")
    divisor = Decimal(obter_regra_jornada(referencia).divisor_salario_hora)
    return (salario / divisor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def calcular_hora_extra_50(
    salario_mensal: Decimal | float | int | str,
    referencia: date | datetime | pd.Timestamp,
) -> Decimal:
    """Calcula uma hora extra com adicional demonstrativo de 50%."""

    return (calcular_salario_hora(salario_mensal, referencia) * Decimal("1.5")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )


DIAS_SEMANA = ("Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo")
INICIO_OBRA = time(7)
INICIO_ESCRITORIO = time(8)


def inicio_colaborador(colaborador: Mapping[str, object], modelo: str) -> time:
    """Aplica a referência de escritório e mantém o início cadastrado dos demais turnos."""
    if modelo == "seg_sex" or str(colaborador.get("funcao", "")) == "Analista":
        return INICIO_ESCRITORIO
    cadastrado = str(colaborador.get("turno", "")).replace("–", "-").partition("-")[0].strip()
    try:
        return time.fromisoformat(cadastrado)
    except ValueError:
        return INICIO_ESCRITORIO


def calcular_horarios(inicio: time, horas_liquidas: float) -> tuple[str | None, str | None]:
    """Acrescenta o intervalo de referência aos dias trabalhados."""
    if horas_liquidas <= 0:
        return None, None
    minutos = round(horas_liquidas * 60)
    intervalo = 60 if minutos > 6 * 60 else 0
    fim = datetime.combine(date.min, inicio) + timedelta(minutes=minutos + intervalo)
    return inicio.strftime("%H:%M"), fim.strftime("%H:%M")


@dataclass(frozen=True)
class ModeloEscala:
    nome: str
    descricao: str
    folgas_turmas: tuple[tuple[int, ...], ...]


MODELOS_ESCALA = {
    "seg_sab": ModeloEscala(
        "Seg–sáb com duas turmas",
        "Operação de segunda a sábado. A turma A trabalha de segunda a sexta. "
        "A turma B trabalha de terça a sábado. Todos folgam no domingo.",
        ((5, 6), (0, 6)),
    ),
    "seg_sex": ModeloEscala(
        "Seg–sex com fim de semana livre",
        "Equipe administrativa ou de engenharia com trabalho de segunda a sexta "
        "e folga no sábado e no domingo.",
        ((5, 6),),
    ),
    "ter_sab": ModeloEscala(
        "Ter–sáb com domingo e segunda livres",
        "Equipe de atendimento de terça a sábado, com folgas no domingo e na segunda.",
        ((0, 6),),
    ),
    "sete_dias": ModeloEscala(
        "Cobertura diária com folgas por turma",
        "Distribui folgas entre turmas para operações de sete dias. "
        "A validação da frequência de repouso aos domingos é feita fora desta simulação semanal.",
        ((5, 6), (6, 0), (0, 1), (1, 2), (2, 3), (3, 4), (4, 5)),
    ),
}


def gerar_escala_semanal(
    colaboradores: pd.DataFrame,
    inicio_semana: date | datetime | pd.Timestamp,
    *,
    modelo: str = "sete_dias",
) -> pd.DataFrame:
    """Aplica o modelo 5x2 escolhido e a referência histórica antes do corte."""

    inicio = _como_data(inicio_semana)
    inicio = inicio - timedelta(days=inicio.weekday())
    folgas_turmas = MODELOS_ESCALA[modelo].folgas_turmas
    obrigatorias = {"colaborador_id", "nome_ficticio", "equipe_id", "grupo_escala"}
    ausentes = obrigatorias.difference(colaboradores.columns)
    if ausentes:
        raise ValueError(f"Colunas ausentes para gerar a escala: {sorted(ausentes)}")

    registros: list[dict[str, object]] = []
    for colaborador in colaboradores.to_dict("records"):
        grupo = int(colaborador["grupo_escala"]) % len(folgas_turmas)
        inicio_turno = inicio_colaborador(colaborador, modelo)
        for deslocamento in range(7):
            dia = inicio + timedelta(days=deslocamento)
            regra = obter_regra_jornada(dia)
            legado = regra == REGRA_ANTERIOR
            folgas = (6,) if legado else folgas_turmas[grupo]
            trabalha = deslocamento not in folgas
            horas = horas_liquidas_previstas(dia) if trabalha else 0.0
            hora_inicio, hora_fim = calcular_horarios(inicio_turno, horas)
            registros.append(
                {
                    "data": pd.Timestamp(dia),
                    "dia_semana": DIAS_SEMANA[deslocamento],
                    "colaborador_id": colaborador["colaborador_id"],
                    "nome_ficticio": colaborador["nome_ficticio"],
                    "equipe_id": colaborador["equipe_id"],
                    "turma": "Histórica" if legado else chr(ord("A") + grupo),
                    "situacao": "Trabalho" if trabalha else "Folga remunerada",
                    "turno": f"{hora_inicio}–{hora_fim}" if trabalha else "—",
                    "hora_inicio": hora_inicio,
                    "hora_fim": hora_fim,
                    "horas_planejadas": horas,
                    "regra": regra.nome,
                }
            )
    return pd.DataFrame.from_records(registros, columns=[
        "data", "dia_semana", "colaborador_id", "nome_ficticio", "equipe_id",
        "turma", "situacao", "turno", "hora_inicio", "hora_fim", "horas_planejadas", "regra",
    ])


def auditar_escala(escala: pd.DataFrame) -> pd.DataFrame:
    """Confere dias, folgas e horas em semanas com uma única regra."""

    if escala.empty:
        return pd.DataFrame(
            columns=["colaborador_id", "dias_trabalho", "dias_folga", "horas", "status"]
        )
    resumo = (
        escala.assign(
            trabalho=escala["situacao"].eq("Trabalho").astype(int),
            folga=escala["situacao"].eq("Folga remunerada").astype(int),
        )
        .groupby("colaborador_id", as_index=False)
        .agg(
            dias_trabalho=("trabalho", "sum"),
            dias_folga=("folga", "sum"),
            horas=("horas_planejadas", "sum"),
            primeira_data=("data", "min"),
            regras=("regra", "nunique"),
        )
    )

    def conferir_semana(linha) -> str:
        if linha.regras > 1:
            return "Semana de transição"
        regra = obter_regra_jornada(linha.primeira_data)
        confere = (
            linha.dias_trabalho == regra.dias_trabalho
            and linha.dias_folga == regra.dias_repouso
            and round(linha.horas, 2) == float(regra.horas_semanais)
        )
        return "Conforme" if confere else "Revisar"

    resumo["status"] = resumo.apply(conferir_semana, axis=1)
    return resumo.drop(columns=["primeira_data", "regras"])

