"""Datas do Brasil e de São Paulo para a escala demonstrativa."""

from datetime import date


VERDE_FIM_DE_SEMANA = "#E4F4EC"
CORES_DIAS = {
    "sábado": VERDE_FIM_DE_SEMANA, "domingo": VERDE_FIM_DE_SEMANA, "feriado": "#87CDBA",
    "a confirmar": "#EDF5E9", "facultativo": "#D2EDEA",
}
FERIADOS_NACIONAIS = {
    (1, 1): "Confraternização Universal", (4, 21): "Tiradentes", (5, 1): "Dia do Trabalho",
    (9, 7): "Independência do Brasil", (10, 12): "Nossa Senhora Aparecida", (11, 2): "Finados",
    (11, 15): "Proclamação da República", (11, 20): "Consciência Negra", (12, 25): "Natal",
}
# Data Magna do Estado de São Paulo (Lei estadual nº 9.497/1997).
FERIADOS_ESTADUAIS_SP = {(7, 9): "Revolução Constitucionalista de 1932"}
# Município da capital (Lei municipal nº 14.485/2007, art. 10).
FERIADOS_MUNICIPAIS_CAPITAL_SP = {(1, 25): "Aniversário da cidade de São Paulo"}
DATAS_MOVEIS = {
    date(2027, 2, 8): ("facultativo", "Carnaval"),
    date(2027, 2, 9): ("facultativo", "Carnaval"),
    date(2027, 2, 10): ("facultativo", "Quarta-feira de Cinzas · conferir expediente"),
    date(2027, 3, 26): ("a confirmar", "Sexta-feira da Paixão · confirmar feriado municipal"),
    date(2027, 5, 27): ("a confirmar", "Corpus Christi · conferir calendário municipal"),
    date(2028, 2, 28): ("facultativo", "Carnaval"),
    date(2028, 2, 29): ("facultativo", "Carnaval"),
    date(2028, 3, 1): ("facultativo", "Quarta-feira de Cinzas · conferir expediente"),
    date(2028, 4, 14): ("a confirmar", "Sexta-feira da Paixão · confirmar feriado municipal"),
    date(2028, 6, 15): ("a confirmar", "Corpus Christi · conferir calendário municipal"),
}
ABREVIACOES = ("Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom")
ROTULOS_DATAS = {"feriado": "Feriado", "facultativo": "Ponto facultativo", "a confirmar": "A confirmar"}


def feriado_oficial(dia: date) -> str | None:
    data = (dia.month, dia.day)
    if data in FERIADOS_NACIONAIS:
        return f"Feriado nacional · {FERIADOS_NACIONAIS[data]}"
    if data in FERIADOS_ESTADUAIS_SP:
        return f"Feriado estadual de São Paulo · {FERIADOS_ESTADUAIS_SP[data]}"
    if data in FERIADOS_MUNICIPAIS_CAPITAL_SP:
        return f"Feriado municipal · {FERIADOS_MUNICIPAIS_CAPITAL_SP[data]}"
    return None


def classificar_dia(dia: date, locais: dict[date, str]) -> tuple[str, str]:
    tipo_fim_semana = {5: "sábado", 6: "domingo"}.get(dia.weekday(), "")
    texto = feriado_oficial(dia)
    if texto is None and dia in locais:
        texto = f"Feriado municipal · {locais[dia]}"
    if texto:
        return "feriado", f"{tipo_fim_semana.capitalize()} · {texto}" if tipo_fim_semana else texto
    if dia in DATAS_MOVEIS:
        tipo, nome = DATAS_MOVEIS[dia]
        return tipo, f"{nome} · Ponto facultativo" if tipo == "facultativo" else nome
    return tipo_fim_semana, tipo_fim_semana.capitalize()


def rotulo_data(dia: date, locais: dict[date, str]) -> str:
    tipo, _ = classificar_dia(dia, locais)
    extra = f" · {ROTULOS_DATAS[tipo]}" if tipo in ROTULOS_DATAS else ""
    return f"{ABREVIACOES[dia.weekday()]} {dia:%d/%m}{extra}"
