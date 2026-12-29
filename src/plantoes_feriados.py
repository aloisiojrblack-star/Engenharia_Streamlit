"""Tratamento de feriados e propostas de plantão na escala demonstrativa."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, timedelta

import pandas as pd

from src.ajustes_escala import COMPENSACAO, FERIADO, PLANTAO, ChaveDia, limite_dominical, retirar_ausencias
from src.calendario_escala import classificar_dia


DOBRA = "Pagamento em dobro"
FOLGA_COMPENSATORIA = "Folga compensatória"


@dataclass(frozen=True)
class Plantao:
    tratamento: str
    fundamento: str
    compensacao: date | None = None
    referencia_banco: str = ""


Plantoes = dict[ChaveDia, Plantao]


def situacoes_feriados(pessoas, datas, locais: dict[date, str], plantoes: Mapping[ChaveDia, Plantao]) -> dict[ChaveDia, str]:
    feriados = {dia for dia in datas if classificar_dia(dia, locais)[0] == "feriado"}
    efetivos = {chave: plantao for chave, plantao in plantoes.items() if classificar_dia(chave[1], locais)[0] == "feriado"}
    dias_compensados = {(pessoa, plantao.compensacao): COMPENSACAO for (pessoa, _), plantao in efetivos.items()
                        if plantao.compensacao is not None}
    dias_compensados.update({(pessoa, dia): PLANTAO if (pessoa, dia) in efetivos else FERIADO
                            for pessoa in pessoas for dia in feriados})
    return dias_compensados


def validar_plantoes(
    grade: pd.DataFrame, dia: date, nomes: Mapping[str, str], propostas: Plantoes, ocorrencias: Mapping[ChaveDia, str],
    locais: dict[date, str], *, cota: int, consecutivos: int, minimo: int = 0, funcoes: Mapping[str, str] | None = None,
) -> list[str]:
    """Confere o plantão e suas compensações sem mover os repousos da escala-base."""
    if dia not in grade.index or classificar_dia(dia, locais)[0] != "feriado":
        return ["Escolha um feriado confirmado dentro da escala da equipe."]
    erros, compensadas = [], set()
    situacoes = situacoes_feriados(grade.columns, grade.index, locais, propostas)
    for (pessoa, data), plantao in propostas.items():
        if classificar_dia(data, locais)[0] != "feriado":
            continue
        compensacao = plantao.compensacao
        if data == dia:
            if pessoa not in grade or not grade.at[data, pessoa] or (pessoa, data) in ocorrencias:
                erros.append(f"{nomes.get(pessoa, pessoa)} precisa estar disponível em um dia de jornada normal.")
            if not plantao.fundamento.strip() or plantao.tratamento not in {DOBRA, FOLGA_COMPENSATORIA}:
                erros.append("Informe o fundamento da autorização e selecione o tratamento do feriado.")
            if (plantao.tratamento == FOLGA_COMPENSATORIA) != bool(compensacao):
                erros.append("Selecione a data da folga compensatória quando esse for o tratamento escolhido.")
            if plantao.referencia_banco and not compensacao:
                erros.append("Vincule o banco de horas a uma folga compensatória efetivamente programada.")
        if compensacao is not None:
            chave = (pessoa, compensacao)
            if chave in compensadas or compensacao <= data or compensacao not in grade.index or pessoa not in grade or (
                not grade.at[compensacao, pessoa] or chave in ocorrencias or situacoes.get(chave) != COMPENSACAO
            ):
                erros.append(f"{nomes.get(pessoa, pessoa)} precisa de uma data de compensação futura, disponível e de trabalho normal.")
            compensadas.add(chave)
    if erros:
        return list(dict.fromkeys(erros))

    restricoes = situacoes | ocorrencias
    presenca = retirar_ausencias(grade, restricoes)
    cobertura = retirar_ausencias(grade, restricoes, cobertura=True)
    for (pessoa, data), plantao in propostas.items():
        if data != dia:
            continue
        if dia.weekday() == 6:
            domingos_mes = [data for data in grade.index if data.weekday() == 6 and data.year == dia.year and data.month == dia.month]
            limite = limite_dominical(pessoa, consecutivos)
            janela = [dia + timedelta(weeks=i) for i in range(-limite, limite + 1)]
            seguidos = presenca[pessoa].reindex(janela, fill_value=False).rolling(limite + 1).sum().gt(limite).any()
            if presenca.loc[domingos_mes, pessoa].sum() > cota or seguidos:
                erros.append(f"{nomes[pessoa]} ultrapassa o revezamento ou o limite mensal de domingos com este plantão.")
        janela = [dia + timedelta(days=i) for i in range(-6, 7)]
        if presenca[pessoa].reindex(janela, fill_value=False).rolling(7).sum().gt(6).any():
            erros.append(f"{nomes[pessoa]} ultrapassa seis dias seguidos de trabalho.")
        if plantao.compensacao is not None:
            pessoas = set(cobertura.columns[cobertura.loc[plantao.compensacao]])
            if len(pessoas) < minimo or (funcoes and {funcoes[p] for p in pessoas} != set(funcoes.values())):
                erros.append(f"Em {plantao.compensacao:%d/%m/%Y} a compensação deixa a equipe abaixo da cobertura ou sem função obrigatória.")
    return list(dict.fromkeys(erros))
