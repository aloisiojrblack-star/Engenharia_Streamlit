"""Validação de trocas no calendário fictício de jornada 5x2."""

from __future__ import annotations

from calendar import monthrange
from collections.abc import Mapping
from datetime import date, timedelta
from itertools import product

import pandas as pd


ChaveDia = tuple[str, date]
Ajustes = dict[ChaveDia, bool]
TRABALHO = "Trabalho"
TREINAMENTO = "Treinamento admissional"
FERIADO = "Feriado"
PLANTAO = "Plantão em feriado"
COMPENSACAO = "Compensação de feriado"
REMANEJADO = "Em apoio a outra obra"
APOIO = "Apoio de outra obra"
# Perfis fictícios com repouso dominical quinzenal no cenário de obras.
REPOUSO_QUINZENAL = frozenset({"MOB001", "MOB003", "MOB005", "MOB007", "MOB011", "MOB013", "MOB015"})


def aplicar_ajustes(grade: pd.DataFrame, ajustes: Ajustes) -> pd.DataFrame:
    """Aplica somente os dias confirmados à grade booleana por pessoa."""
    grade = grade.copy()
    for (pessoa, dia), trabalha in ajustes.items():
        if pessoa in grade.columns and dia in grade.index:
            grade.at[dia, pessoa] = trabalha
    return grade


def grade_de_trabalho(escala: pd.DataFrame, id_pessoa: str) -> pd.DataFrame:
    return escala.assign(data=escala["data"].dt.date, trabalha=escala["situacao"].eq(TRABALHO)).pivot(
        index="data", columns=id_pessoa, values="trabalha",
    ).sort_index()


def saldo_mensal(grade: pd.DataFrame, mes: date) -> pd.DataFrame:
    dias = grade.loc[[dia.year == mes.year and dia.month == mes.month for dia in grade.index]]
    domingos = dias.loc[[dia.weekday() == 6 for dia in dias.index]]
    return pd.DataFrame({
        "Trabalho": dias.sum().astype(int),
        "Folgas": dias.eq(False).sum().astype(int),
        "Domingos de trabalho": domingos.sum().astype(int),
    })


def retirar_ausencias(grade: pd.DataFrame, restricoes: Mapping[ChaveDia, str], *, cobertura: bool = False) -> pd.DataFrame:
    """Projeta a presença. Para medir cobertura, retira também os treinamentos."""
    presentes = {PLANTAO, APOIO} if cobertura else {PLANTAO, APOIO, TREINAMENTO, REMANEJADO}
    return aplicar_ajustes(grade, {chave: False for chave, motivo in restricoes.items() if motivo not in presentes})


def semanas_do_mes(grade: pd.DataFrame, mes: date) -> list[date]:
    return semanas_do_periodo(grade, mes.replace(day=1), mes.replace(day=monthrange(mes.year, mes.month)[1]))


def semanas_do_periodo(grade: pd.DataFrame, inicio: date, fim: date) -> list[date]:
    return sorted({dia - timedelta(days=dia.weekday()) for dia in grade.index if inicio <= dia <= fim})


def _compensacoes(grade: pd.DataFrame, titular: str, substituto: str, dia: date,
                  horas_dia: dict[date, float]) -> list[date]:
    segunda = dia - timedelta(days=dia.weekday())
    return [
        outro for i in range(7) if (outro := segunda + timedelta(days=i)) in grade.index
        and outro != dia and (outro.year, outro.month) == (dia.year, dia.month)
        and horas_dia[outro] == horas_dia[dia]
        and not bool(grade.at[outro, titular]) and bool(grade.at[outro, substituto])
    ]


def _excede_sequencia(grade: pd.DataFrame, dia: date, pessoas: list[str], limite: int, passo: int) -> bool:
    datas = [dia + timedelta(days=i * passo) for i in range(-limite, limite + 1)]
    janela = grade.reindex(datas, fill_value=False)[pessoas].astype(int)
    return bool(janela.rolling(limite + 1).sum().gt(limite).any().any())


def limite_dominical(pessoa: str, limite: int) -> int:
    return 1 if pessoa in REPOUSO_QUINZENAL else limite


def propor_troca(
    grade: pd.DataFrame, dia: date, titular: str, substituto: str, horas_dia: dict[date, float],
    *, cota: int, max_domingos_seguidos: int = 2, restricoes: Mapping[ChaveDia, str] | None = None,
) -> tuple[Ajustes, str]:
    """Troca trabalho por folga e preserva totais diários, semanais e mensais."""
    pessoas = [titular, substituto]
    restricoes = restricoes or {}
    if titular == substituto or not set(pessoas).issubset(grade.columns):
        return {}, "Selecione duas pessoas diferentes da equipe."
    domingo = dia.weekday() == 6
    devolucao = dia + timedelta(days=7)
    trocas = [(dia, titular, substituto)]
    if domingo:
        trocas.append((devolucao, substituto, titular))
    for data, sai, entra in trocas:
        if any((pessoa, data) in restricoes for pessoa in pessoas):
            return {}, "Há uma indisponibilidade na troca ou na devolução."
        segunda = data - timedelta(days=data.weekday())
        semana = grade.reindex([segunda + timedelta(days=i) for i in range(7)])[pessoas]
        if semana.isna().any().any() or not semana.sum().eq(5).all():
            return {}, "A troca precisa de semanas completas com cinco dias de trabalho."
        if not grade.at[data, sai] or grade.at[data, entra]:
            return {}, ("A pessoa substituta precisa folgar neste domingo e trabalhar no próximo."
                        if domingo else "A pessoa substituta precisa estar de folga neste dia.")

    if domingo:
        # Verifica a cota antes de procurar folgas. A devolução pode cair em outro mês.
        domingos = aplicar_ajustes(retirar_ausencias(grade[pessoas], restricoes), {
            (pessoa, data): trabalha for data, sai, entra in trocas
            for pessoa, trabalha in ((sai, False), (entra, True))
        })
        for data in (dia, devolucao):
            cotas = saldo_mensal(domingos, data)["Domingos de trabalho"]
            if cotas.gt(cota).any():
                return {}, f"Cota mensal excedida em {data:%m/%Y} com a troca."
            for pessoa in pessoas:
                limite = limite_dominical(pessoa, max_domingos_seguidos)
                if _excede_sequencia(domingos, data, [pessoa], limite, 7):
                    return {}, "A troca ultrapassa o limite de domingos seguidos do perfil."

    opcoes = [[dia for dia in _compensacoes(grade, sai, entra, data, horas_dia)
               if all((pessoa, dia) not in restricoes for pessoa in pessoas)] for data, sai, entra in trocas]
    for compensacoes in product(*opcoes):
        ajustes = {}
        for (data, sai, entra), folga in zip(trocas, compensacoes, strict=True):
            ajustes.update({(sai, data): False, (entra, data): True, (sai, folga): True, (entra, folga): False})
        proposta = aplicar_ajustes(retirar_ausencias(grade[pessoas], restricoes), ajustes)
        if not any(_excede_sequencia(proposta, data, pessoas, 6, 1) for _, data in ajustes):
            return ajustes, "Disponível"
    return {}, "Nenhuma folga compensatória no mesmo mês preserva os descansos e as horas."


def propor_mes(
    grade: pd.DataFrame, mes: date, folgas: dict[ChaveDia, tuple[int, int]], nomes: dict[str, str],
    *, cota: int, max_domingos_seguidos: int, minimo: dict[int, int], funcoes: dict[str, str] | None = None,
) -> tuple[Ajustes, list[str]]:
    return propor_periodo(grade, mes.replace(day=1), mes.replace(day=monthrange(mes.year, mes.month)[1]),
                          folgas, nomes, cota=cota, max_domingos_seguidos=max_domingos_seguidos,
                          minimo=minimo, funcoes=funcoes)


def propor_periodo(
    grade: pd.DataFrame, inicio: date, fim: date, folgas: dict[ChaveDia, tuple[int, int]], nomes: dict[str, str],
    *, cota: int, max_domingos_seguidos: int, minimo: dict[int, int], funcoes: dict[str, str] | None = None,
    restricoes: Mapping[ChaveDia, str] | None = None, reforcos: Mapping[date, list[str]] | None = None,
) -> tuple[Ajustes, list[str]]:
    """Valida o calendário completo, inclusive as semanas nas bordas do recorte."""
    semanas = semanas_do_periodo(grade, inicio, fim)
    restricoes = restricoes or {}
    proposta = grade.copy()
    erros = []
    for segunda in semanas:
        semana = [segunda + timedelta(days=i) for i in range(7)]
        if not all(dia in grade.index for dia in semana):
            erros.append(f"A semana de {segunda:%d/%m} precisa de sete dias de referência.")
            continue
        dias_no_periodo = [dia for dia in semana if inicio <= dia <= fim]
        for pessoa in grade.columns:
            dias_folga = folgas.get((pessoa, segunda), ())
            if len(set(dias_folga)) != 2 or not set(dias_folga).issubset(range(7)):
                erros.append(f"{nomes[pessoa]} · semana de {segunda:%d/%m}: escolha duas folgas diferentes.")
                continue
            proposta.loc[dias_no_periodo, pessoa] = [dia.weekday() not in dias_folga for dia in dias_no_periodo]
            if any(restricoes.get((pessoa, dia)) not in {None, FERIADO}
                   and proposta.at[dia, pessoa] != grade.at[dia, pessoa] for dia in dias_no_periodo):
                erros.append(f"{nomes[pessoa]} · semana de {segunda:%d/%m}: preserve os dias com ocorrência registrada.")
            if proposta.loc[semana, pessoa].sum() != 5:
                erros.append(f"{nomes[pessoa]} · semana de {segunda:%d/%m}: ajuste as folgas considerando os dias fora do período.")
    if erros:
        return {}, erros

    dias = [dia for dia in grade.index if inicio <= dia <= fim]
    meses = sorted({dia.replace(day=1) for dia in dias})
    presenca = retirar_ausencias(proposta, restricoes)
    for mes in meses:
        domingos = saldo_mensal(presenca, mes)["Domingos de trabalho"]
        erros.extend(f"{nomes[pessoa]} excede a cota de {cota} domingos em {mes:%m/%Y}."
                     for pessoa in grade.columns if domingos[pessoa] > cota)
    for pessoa in grade.columns:
        limite = limite_dominical(pessoa, max_domingos_seguidos)
        if any(_excede_sequencia(presenca, dia, [pessoa], limite, 7) for dia in dias if dia.weekday() == 6):
            erros.append(f"{nomes[pessoa]} excede {limite} domingo(s) de trabalho seguido(s).")
        if any(_excede_sequencia(presenca, dia, [pessoa], 6, 1) for dia in dias):
            erros.append(f"{nomes[pessoa]} ficaria com mais de seis dias seguidos de trabalho.")

    feriados = {dia for (_, dia), motivo in restricoes.items() if motivo in {FERIADO, PLANTAO}}
    cobertura = retirar_ausencias(proposta, restricoes, cobertura=True)
    reforcos = reforcos or {}
    for dia in dias:
        if dia in feriados:
            continue
        pessoas = cobertura.loc[dia]
        apoio = reforcos.get(dia, [])
        if pessoas.sum() + len(apoio) < minimo.get(dia.weekday(), 0):
            erros.append(f"{dia:%d/%m}: cobertura abaixo do mínimo de {minimo[dia.weekday()]} pessoa(s).")
        if funcoes and not set(funcoes.values()).issubset({funcoes[pessoa] for pessoa in pessoas.index[pessoas]} | set(apoio)):
            erros.append(f"{dia:%d/%m}: falta cobertura de uma função do canteiro.")
    if erros:
        return {}, erros
    return {(pessoa, dia): bool(proposta.at[dia, pessoa]) for dia in dias for pessoa in grade.columns
            if proposta.at[dia, pessoa] != grade.at[dia, pessoa]}, []
