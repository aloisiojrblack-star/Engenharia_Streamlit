"""Remanejamento temporário de turnos entre canteiros da escala 5x2."""

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta

import pandas as pd

from src.ajustes_escala import APOIO, ChaveDia, REMANEJADO, TRABALHO, retirar_ausencias
from src.calendario_escala import classificar_dia
from src.escala_trabalho import INICIO_OBRA, calcular_horarios, horas_liquidas_previstas


@dataclass(frozen=True)
class Alocacao:
    origem: str
    destino: str


Remanejamentos = dict[ChaveDia, Alocacao]


def movimentacoes_da_obra(remanejamentos: Remanejamentos, obra: str,
                          locais: dict[date, str] | None = None) -> tuple[dict[ChaveDia, str], set[ChaveDia]]:
    abertas = {chave: alocacao for chave, alocacao in remanejamentos.items() if classificar_dia(chave[1], locais or {})[0] != "feriado"}
    saidas = {chave: REMANEJADO for chave, alocacao in abertas.items() if alocacao.origem == obra}
    entradas = {chave for chave, alocacao in abertas.items() if alocacao.destino == obra}
    return saidas, entradas


def funcoes_de_apoio(entradas: set[ChaveDia], funcoes: Mapping[str, str]) -> dict[date, list[str]]:
    apoio = defaultdict(list)
    for pessoa, dia in entradas:
        apoio[dia].append(funcoes[pessoa])
    return dict(apoio)


def projetar_remanejamentos(escala: pd.DataFrame, membros: pd.DataFrame, remanejamentos: Remanejamentos,
                             locais: dict[date, str]) -> pd.DataFrame:
    """Projeta a movimentação na consulta de obras que pode filtrar apenas um canteiro."""
    resultado = escala.copy()
    apoios = []
    datas = set(resultado["data"].dt.date)
    for (pessoa, dia), alocacao in remanejamentos.items():
        if dia not in datas or classificar_dia(dia, locais)[0] == "feriado":
            continue
        no_dia = resultado["data"].dt.date.eq(dia)
        origem = no_dia & resultado["obra_id"].eq(alocacao.origem) & resultado["membro_id"].eq(pessoa)
        if origem.any() and not resultado.loc[origem, "situacao"].eq(TRABALHO).all():
            continue
        resultado.loc[origem, ["situacao", "hora_inicio", "hora_fim", "horas_liquidas"]] = (REMANEJADO, None, None, 0.0)
        destino = resultado.loc[no_dia & resultado["obra_id"].eq(alocacao.destino)]
        if destino.empty:
            continue
        pessoa_origem = membros.loc[pessoa]
        horas = horas_liquidas_previstas(dia)
        entrada, saida = calcular_horarios(INICIO_OBRA, horas)
        apoios.append(destino.iloc[0].to_dict() | {"membro_id": pessoa, "nome_ficticio": pessoa_origem["nome_ficticio"],
                      "funcao": pessoa_origem["funcao"], "turma": "Apoio", "situacao": APOIO,
                      "horas_liquidas": horas, "hora_inicio": entrada, "hora_fim": saida})
    return pd.concat([resultado, pd.DataFrame(apoios)], ignore_index=True) if apoios else resultado


@dataclass(frozen=True)
class Canteiro:
    codigo: str
    grade: pd.DataFrame
    restricoes: Mapping[ChaveDia, str]
    funcoes: Mapping[str, str]
    minimo: int
    remanejamentos: Remanejamentos

    def efetivo(self, dias: Sequence[date], funcoes: Mapping[str, str], locais: dict[date, str]) -> dict[date, dict[str, int]]:
        saidas, entradas = movimentacoes_da_obra(self.remanejamentos, self.codigo, locais)
        ativos = retirar_ausencias(self.grade.reindex(dias, fill_value=False), {**self.restricoes, **saidas}, cobertura=True)
        apoios = funcoes_de_apoio(entradas, funcoes)
        resultado = {}
        for dia, linha in ativos.iterrows():
            contagem = dict.fromkeys(self.funcoes.values(), 0)
            for funcao in [*(self.funcoes[p] for p in linha.index[linha]), *apoios.get(dia, [])]:
                contagem[funcao] = contagem.get(funcao, 0) + 1
            resultado[dia] = contagem
        return resultado


@dataclass(frozen=True)
class ImpactoRemanejamento:
    dia: date
    origem: str
    destino: str
    pessoas_origem: tuple[int, int]
    pessoas_destino: tuple[int, int]
    funcao_origem: tuple[int, int]
    funcao_destino: tuple[int, int]
    pendencia: str = ""


def avaliar_remanejamento(
    origem: Canteiro, destino: Canteiro, pessoa: str, dias: Sequence[date], locais: dict[date, str], *,
    funcoes_obras: Mapping[str, str],
) -> tuple[list[ImpactoRemanejamento], Remanejamentos]:
    """Avalia a mudança de local, mantendo a jornada e os repousos da origem."""
    if origem.codigo == destino.codigo or pessoa not in origem.funcoes or origem.funcoes[pessoa] not in destino.funcoes.values():
        raise ValueError("Selecione outras obras e um colaborador com a função exigida no destino.")
    funcao = origem.funcoes[pessoa]
    dias = sorted(set(dias))
    efetivo_origem = origem.efetivo(dias, funcoes_obras, locais)
    efetivo_destino = destino.efetivo(dias, funcoes_obras, locais)
    movimentacoes = origem.remanejamentos | destino.remanejamentos
    impactos = []
    proposta = {}
    for dia in dias:
        chave = pessoa, dia
        segunda = dia - timedelta(days=dia.weekday())
        ciclo = origem.grade[pessoa].reindex([segunda + timedelta(days=i) for i in range(7)])
        antes_origem, antes_destino = efetivo_origem[dia], efetivo_destino[dia]
        total_origem, total_destino = sum(antes_origem.values()), sum(antes_destino.values())
        pendencia = ""
        if dia not in origem.grade.index or dia not in destino.grade.index:
            pendencia = "Data fora do período de operação de uma das obras."
        elif chave in movimentacoes:
            pendencia = "Turno já remanejado."
        elif classificar_dia(dia, locais)[0] == "feriado":
            pendencia = "O dia está marcado como feriado nas obras."
        elif not origem.grade.at[dia, pessoa] or chave in origem.restricoes:
            pendencia = origem.restricoes.get(chave, "Folga na origem.")
        elif ciclo.isna().any() or ciclo.sum() != 5:
            pendencia = "A semana de origem precisa ter cinco jornadas e duas folgas confirmadas."

        # Mostra o impacto mesmo quando a origem perderia sua cobertura mínima.
        sai = int(not pendencia)
        if sai and (total_origem - 1 < origem.minimo or antes_origem[funcao] <= 1
                    or any(qtd == 0 for outra, qtd in antes_origem.items() if outra != funcao)):
            pendencia = "A origem ficaria abaixo da cobertura mínima ou sem uma função obrigatória."
        if not pendencia:
            proposta[chave] = Alocacao(origem.codigo, destino.codigo)
        impactos.append(ImpactoRemanejamento(
            dia, origem.codigo, destino.codigo, (total_origem, total_origem - sai), (total_destino, total_destino + sai),
            (antes_origem[funcao], antes_origem[funcao] - sai), (antes_destino[funcao], antes_destino[funcao] + sai), pendencia,
        ))
    return impactos, proposta if len(proposta) == len(dias) else {}
