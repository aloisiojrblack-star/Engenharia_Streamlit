"""Gera uma proposta 5x2 respeitando as restrições do calendário de treinamento."""

from datetime import date, timedelta
from itertools import product

import numpy as np
import pandas as pd

from src.ajustes_escala import ChaveDia, TREINAMENTO, limite_dominical, propor_periodo, semanas_do_periodo


def gerar_folgas(
    grade: pd.DataFrame, inicio: date, fim: date, nomes: dict[str, str], *,
    expediente: set[int], minimo: dict[int, int], cota: int, max_domingos_seguidos: int,
    funcoes: dict[str, str] | None = None, semente: int | None = None,
    restricoes: dict[ChaveDia, str] | None = None,
) -> tuple[dict[ChaveDia, tuple[int, int]], str]:
    """Usa pesos aleatórios para encontrar uma escala viável sem alterar a grade vigente."""
    from scipy.optimize import Bounds, LinearConstraint, milp
    from scipy.sparse import coo_array

    datas = [dia for dia in grade.index if inicio <= dia <= fim]
    semanas = semanas_do_periodo(grade, inicio, fim)
    dias_por_semana = {dia: [dia + timedelta(days=i) for i in range(7)] for dia in semanas}
    if not datas or any(dia not in grade.index for semana in dias_por_semana.values() for dia in semana):
        return {}, "A geração precisa de semanas completas no calendário da equipe."

    pessoas = list(grade.columns)
    restricoes = restricoes or {}
    chaves = list(product(pessoas, datas))
    indices = {chave: i for i, chave in enumerate(chaves)}
    linha, coluna, inferiores, superiores = [], [], [], []

    def restringir(grupo, dias, inferior, superior, *, ignorar=()):
        fixos = 0
        for pessoa, dia in product(grupo, dias):
            chave = (pessoa, dia)
            if chave in ignorar:
                continue
            if chave in indices:
                linha.append(len(inferiores))
                coluna.append(indices[chave])
            elif dia in grade.index:
                fixos += int(grade.at[dia, pessoa])
        inferiores.append(inferior - fixos)
        superiores.append(superior - fixos)

    meses = {dia.replace(day=1) for dia in datas}
    ausencias = {chave for chave, motivo in restricoes.items() if motivo != TREINAMENTO}
    domingos_mes = {mes: [d for d in grade.index if d.weekday() == 6 and d.replace(day=1) == mes] for mes in meses}
    for pessoa in pessoas:
        for semana in dias_por_semana.values():
            restringir([pessoa], semana, 5, 5)
        for domingos in domingos_mes.values():
            restringir([pessoa], domingos, 0, cota, ignorar=ausencias)
        for dia in pd.date_range(datas[0] - timedelta(days=6), datas[-1]).date:
            restringir([pessoa], [dia + timedelta(days=i) for i in range(7)], 0, 6, ignorar=ausencias)
        limite = limite_dominical(pessoa, max_domingos_seguidos)
        for domingo in pd.date_range(datas[0] - timedelta(weeks=limite), datas[-1], freq="W-SUN").date:
            restringir([pessoa], [domingo + timedelta(weeks=i) for i in range(limite + 1)], 0, limite, ignorar=ausencias)

    grupos_por_funcao = [[pessoa for pessoa in pessoas if funcoes[pessoa] == funcao]
                         for funcao in sorted(set(funcoes.values()))] if funcoes else []
    for dia in datas:
        restringir(pessoas, [dia], minimo.get(dia.weekday(), 0), len(pessoas), ignorar=restricoes)
        for grupo in grupos_por_funcao:
            restringir(grupo, [dia], 1, len(grupo), ignorar=restricoes)

    matriz = coo_array((np.ones(len(linha)), (linha, coluna)), shape=(len(inferiores), len(chaves))).tocsc()
    limites_fixos = {chave: int(grade.at[chave[1], chave[0]]) for chave in chaves if chave in restricoes}
    resultado = milp(np.random.default_rng(semente).uniform(-1, 1, len(chaves)), integrality=np.ones(len(chaves)),
                     bounds=Bounds([limites_fixos.get(chave, 0) for chave in chaves],
                                   [limites_fixos.get((pessoa, dia), int(dia.weekday() in expediente)) for pessoa, dia in chaves]),
                     constraints=LinearConstraint(matriz, inferiores, superiores), options={"time_limit": 4})
    if resultado.x is None:
        if resultado.status == 2:
            return {}, "O expediente, a cobertura e as cotas escolhidas não admitem uma escala neste período."
        return {}, "Não foi possível gerar uma proposta dentro do tempo limite. Tente novamente ou edite a grade."

    proposta = dict(zip(chaves, resultado.x >= 0.5, strict=True))
    folgas = {(pessoa, segunda): tuple(dia.weekday() for dia in semana
                                      if not proposta.get((pessoa, dia), grade.at[dia, pessoa]))
              for segunda, semana in dias_por_semana.items() for pessoa in pessoas}
    _, erros = propor_periodo(grade, inicio, fim, folgas, nomes, cota=cota,
                              max_domingos_seguidos=max_domingos_seguidos, minimo=minimo, funcoes=funcoes, restricoes=restricoes)
    if erros:
        return {}, "A proposta não passou na conferência final. Revise os limites e gere novamente."
    return folgas, ""
