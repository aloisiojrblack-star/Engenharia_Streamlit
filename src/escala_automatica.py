"""Gera uma proposta 5x2 respeitando as restrições do calendário de treinamento."""

from datetime import date, timedelta
from itertools import product

import numpy as np
import pandas as pd

from src.ajustes_escala import ChaveDia, FERIADO, PLANTAO, REMANEJADO, TREINAMENTO, limite_dominical, propor_periodo, semanas_do_periodo


def gerar_folgas(
    grade: pd.DataFrame, inicio: date, fim: date, nomes: dict[str, str], *,
    expediente: set[int], minimo: dict[int, int], cota: int, max_domingos_seguidos: int,
    funcoes: dict[str, str] | None = None, semente: int | None = None,
    restricoes: dict[ChaveDia, str] | None = None, alvo_folgas: tuple[int, ...] | None = None,
    reforcos: dict[date, list[str]] | None = None,
) -> tuple[dict[ChaveDia, tuple[int, int]], str]:
    """Equilibra cobertura e folgas nos dias de operação sem alterar a grade vigente."""
    from scipy.optimize import Bounds, LinearConstraint, milp
    from scipy.sparse import coo_array

    datas = [dia for dia in grade.index if inicio <= dia <= fim]
    semanas = semanas_do_periodo(grade, inicio, fim)
    dias_por_semana = {dia: [dia + timedelta(days=i) for i in range(7)] for dia in semanas}
    if not datas or any(dia not in grade.index for semana in dias_por_semana.values() for dia in semana):
        return {}, "A geração precisa de semanas completas no calendário da equipe."

    pessoas = list(grade.columns)
    restricoes = restricoes or {}
    reforcos = reforcos or {}
    feriados = {dia for (_, dia), motivo in restricoes.items() if motivo in {FERIADO, PLANTAO}}
    sem_cobertura = {chave for chave, motivo in restricoes.items() if motivo != PLANTAO}
    grupos_por_funcao = {funcao: [pessoa for pessoa in pessoas if funcoes[pessoa] == funcao]
                         for funcao in sorted(set(funcoes.values()))} if funcoes else {}
    for segunda, semana in dias_por_semana.items():
        dias_obrigatorios = [dia for dia in semana if inicio <= dia <= fim and dia not in feriados]
        for funcao, grupo in grupos_por_funcao.items():
            sem_apoio = [dia for dia in dias_obrigatorios if funcao not in reforcos.get(dia, [])]
            turnos = sum(min(5, sum(dia.weekday() in expediente and (pessoa, dia) not in sem_cobertura
                                    for dia in sem_apoio)) for pessoa in grupo) + len(dias_obrigatorios) - len(sem_apoio)
            if turnos < len(dias_obrigatorios):
                return {}, (f"Na semana de {segunda:%d/%m/%Y}, a função {funcao} tem disponibilidade para "
                            f"até {turnos} de {len(dias_obrigatorios)} dias com cobertura obrigatória. "
                            "O período exige reforço nessa função para manter os descansos previstos.")

    criterios = dict(cota=cota, max_domingos_seguidos=max_domingos_seguidos, minimo=minimo,
                    funcoes=funcoes, restricoes=restricoes, reforcos=reforcos)
    if alvo_folgas:
        referencia = {(pessoa, segunda): tuple(dia.weekday() for dia in semana if not grade.at[dia, pessoa])
                      for segunda, semana in dias_por_semana.items() for pessoa in pessoas}
        alvo_atendido = all(tuple((~grade.loc[semana]).sum(axis=1)) == alvo_folgas for semana in dias_por_semana.values())
        expediente_atendido = not any(dia.weekday() not in expediente and grade.loc[dia].any() for dia in datas)
        if alvo_atendido and expediente_atendido and not propor_periodo(grade, inicio, fim, referencia, nomes, **criterios)[1]:
            return referencia, ""

    chaves = list(product(pessoas, datas))
    indices = {chave: i for i, chave in enumerate(chaves)}
    linha, coluna, coeficientes, inferiores, superiores = [], [], [], [], []
    rng = np.random.default_rng(semente)
    objetivo = (rng.uniform(0, 1, len(chaves)) / max(len(chaves) * 10, 1)).tolist()

    def restringir(grupo, dias, inferior, superior, *, ignorar=()):
        fixos = 0
        for pessoa, dia in product(grupo, dias):
            chave = (pessoa, dia)
            if chave in ignorar:
                continue
            if chave in indices:
                linha.append(len(inferiores))
                coluna.append(indices[chave])
                coeficientes.append(1)
            elif dia in grade.index:
                fixos += int(grade.at[dia, pessoa])
        inferiores.append(inferior - fixos)
        superiores.append(superior - fixos)

    meses = {dia.replace(day=1) for dia in datas}
    ausencias = {chave for chave, motivo in restricoes.items() if motivo not in {TREINAMENTO, PLANTAO, REMANEJADO}}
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

    for dia in datas:
        if dia in feriados:
            continue
        apoio = reforcos.get(dia, [])
        restringir(pessoas, [dia], minimo.get(dia.weekday(), 0) - len(apoio), len(pessoas), ignorar=sem_cobertura)
        for funcao, grupo in grupos_por_funcao.items():
            if funcao not in apoio:
                restringir(grupo, [dia], 1, len(grupo), ignorar=sem_cobertura)

    limites_fixos = {chave: int(grade.at[chave[1], chave[0]]) for chave in chaves
                     if restricoes.get(chave) not in {None, FERIADO}}
    abertas = expediente | {dia for dia, quantidade in minimo.items() if quantidade > 0}

    def equilibrar(semana, ignorar, peso):
        # Para uma semana, a soma nos dias abertos é fixa. Minimizar a soma
        # dos quadrados das escalas diárias também minimiza sua variância.
        for dia in semana:
            if dia.weekday() not in abertas or dia not in datas:
                continue
            variaveis = [indices[pessoa, dia] for pessoa in pessoas if (pessoa, dia) not in ignorar]
            if not variaveis:
                continue
            quadrado = len(objetivo)
            objetivo.append(peso)
            for quantidade in range(len(variaveis)):
                # Nas contagens inteiras, a maior das retas é exatamente n².
                inclinacao = 2 * quantidade + 1
                linha.extend([len(inferiores)] * (len(variaveis) + 1))
                coluna.extend([*variaveis, quadrado])
                coeficientes.extend([inclinacao] * len(variaveis) + [-1])
                inferiores.append(-np.inf)
                superiores.append(quantidade * (quantidade + 1))

    for semana in dias_por_semana.values():
        equilibrar([dia for dia in semana if dia not in feriados], sem_cobertura, 1)
        if alvo_folgas:
            peso_alvo = len(datas) * len(pessoas) ** 2 + 1
            for dia in semana:
                if dia not in datas:
                    continue
                variaveis = [indices[pessoa, dia] for pessoa in pessoas]
                desvio = len(objetivo)
                objetivo.append(peso_alvo)
                alvo_trabalho = len(pessoas) - alvo_folgas[dia.weekday()]
                for sinal in (1, -1):
                    linha.extend([len(inferiores)] * (len(variaveis) + 1))
                    coluna.extend([*variaveis, desvio])
                    coeficientes.extend([sinal] * len(variaveis) + [-1])
                    inferiores.append(-np.inf)
                    superiores.append(sinal * alvo_trabalho)
        elif sem_cobertura and any((pessoa, dia) in sem_cobertura for pessoa, dia in product(pessoas, semana)):
            equilibrar(semana, (), 0.5 / max(len(datas) * len(pessoas) ** 2, 1))

    adicionais = len(objetivo) - len(chaves)
    matriz = coo_array((np.array(coeficientes, dtype=float), (linha, coluna)),
                       shape=(len(inferiores), len(objetivo))).tocsc()
    resultado = milp(objetivo, integrality=[1] * len(chaves) + [0] * adicionais,
                     bounds=Bounds([limites_fixos.get(chave, 0) for chave in chaves] + [0] * adicionais,
                                   [limites_fixos.get((pessoa, dia), int(dia.weekday() in expediente)) for pessoa, dia in chaves]
                                   + [np.inf] * adicionais),
                     constraints=LinearConstraint(matriz, inferiores, superiores), options={"time_limit": 6})
    if resultado.x is None:
        if resultado.status == 2:
            return {}, "O expediente, a cobertura e as cotas escolhidas não admitem uma escala neste período."
        return {}, "Não foi possível gerar uma proposta dentro do tempo limite. Tente novamente ou edite a grade."

    proposta = dict(zip(chaves, resultado.x[:len(chaves)] >= 0.5, strict=True))
    folgas = {(pessoa, segunda): tuple(dia.weekday() for dia in semana
                                      if not proposta.get((pessoa, dia), grade.at[dia, pessoa]))
              for segunda, semana in dias_por_semana.items() for pessoa in pessoas}
    _, erros = propor_periodo(grade, inicio, fim, folgas, nomes, **criterios)
    if erros:
        return {}, "A proposta não passou na conferência final. Revise os limites e gere novamente."
    return folgas, ""
