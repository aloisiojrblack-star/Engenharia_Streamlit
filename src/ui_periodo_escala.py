"""Seleção de mês ou semana fechada no calendário da escala."""

from calendar import monthrange
from datetime import date, timedelta

import streamlit as st

from src.configuracao import PERIODO_FIM, PERIODO_INICIO


MESES = (
    "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
    "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro",
)
PRIMEIRA_SEMANA = PERIODO_INICIO + timedelta(days=(-PERIODO_INICIO.weekday()) % 7)
ULTIMO_DOMINGO = PERIODO_FIM - timedelta(days=(PERIODO_FIM.weekday() + 1) % 7)


def semanas_no_mes(mes: date, inicio: date, fim: date) -> list[date]:
    """Lista as segundas de semanas completas que têm dias no mês."""
    primeiro_dia = mes.replace(day=1)
    ultimo_dia = mes.replace(day=monthrange(mes.year, mes.month)[1])
    segunda = primeiro_dia - timedelta(days=primeiro_dia.weekday())
    semanas = []
    while segunda <= ultimo_dia:
        if inicio <= segunda and segunda + timedelta(days=6) <= fim:
            semanas.append(segunda)
        segunda += timedelta(days=7)
    return semanas


def selecionar_periodo(
    chave: str, *, semanal: bool = True, inicio: date = PERIODO_INICIO,
) -> date:
    """Retorna o primeiro dia do mês, ou a segunda da semana selecionada."""
    anos = list(range(inicio.year, PERIODO_FIM.year + 1))
    ano = st.selectbox("Ano", anos, index=anos.index(PERIODO_INICIO.year), width=90, key=f"{chave}_ano")
    meses = [date(ano, mes, 1) for mes in range(1, 13)
             if (inicio.year, inicio.month) <= (ano, mes) <= (PERIODO_FIM.year, PERIODO_FIM.month)]
    mes = st.selectbox("Mês", meses, format_func=lambda dia: MESES[dia.month - 1], width=126, key=f"{chave}_mes_{ano}")
    if not semanal:
        return mes
    semanas = semanas_no_mes(mes, inicio, PERIODO_FIM)
    indice = semanas.index(PRIMEIRA_SEMANA) if mes == PERIODO_INICIO.replace(day=1) else 0
    return st.selectbox(
        "Semana de referência", semanas, index=indice,
        format_func=lambda segunda: f"{segunda:%d/%m/%Y} a {segunda + timedelta(days=6):%d/%m/%Y}",
        width=224, key=f"{chave}_semana_{mes:%Y%m}",
        help="A semana vai de segunda a domingo. Se cruzar a virada do mês, aparece nos dois meses.",
    )
