"""Cadastro fictício de pessoas e disponibilidade na escala operacional."""

from collections.abc import Mapping
from datetime import date, timedelta

import pandas as pd

from src.ajustes_escala import ChaveDia, PLANTAO, TRABALHO, TREINAMENTO
from src.calendario_escala import feriado_oficial
from src.plantoes_feriados import Plantoes, situacoes_feriados


FERIAS = "Férias"
ANTES_ADMISSAO = "Pré-admissão"
LICENCA = "Licença-maternidade"
OUTROS_EVENTOS = {LICENCA, "Afastamento por doença", "Afastamento por acidente", TREINAMENTO}
Restricoes = dict[ChaveDia, str]


def cadastro_escala(base: Mapping[str, pd.DataFrame]) -> pd.DataFrame:
    """Reúne as pessoas das equipes gerais e dos canteiros por identificador."""
    colunas = ["pessoa_id", "nome_ficticio", "cargo", "funcao", "data_admissao", "lotacao"]
    grupos = []
    for aba, identificador, area, chave, rotulo in (
        ("Colaboradores", "colaborador_id", "Equipes", "equipe_id", "equipe"),
        ("Membros_Obras", "membro_id", "Obras", "obra_id", "unidade"),
    ):
        if aba not in base:
            continue
        pessoas = base[aba].rename(columns={identificador: "pessoa_id"}).copy()
        pessoas["cargo"] = pessoas.get("cargo", pessoas["funcao"])
        pessoas["lotacao"] = pessoas[chave].map(base[area].set_index(chave)[rotulo])
        grupos.append(pessoas.reindex(columns=colunas))
    return pd.concat(grupos, ignore_index=True)


def ocorrencias_escala(base: Mapping[str, pd.DataFrame]) -> pd.DataFrame:
    colunas = ["pessoa_id", "tipo", "data_inicio", "data_fim"]
    ferias = base.get("Ferias_5x2", pd.DataFrame()).assign(tipo=FERIAS).reindex(columns=colunas)
    demais = base.get("Ocorrencias_5x2", pd.DataFrame(columns=colunas))
    return pd.concat([ferias, demais[colunas]], ignore_index=True)


def restricoes_escala(base: Mapping[str, pd.DataFrame], pessoas, inicio: date, fim: date) -> Restricoes:
    if "Ocorrencias_5x2" not in base and "Ferias_5x2" not in base:
        return {}
    cadastro = cadastro_escala(base)
    restricoes = {}
    for linha in cadastro[cadastro["pessoa_id"].isin(pessoas)].itertuples(index=False):
        if pd.notna(linha.data_admissao):
            limite = min(fim, linha.data_admissao.date() - timedelta(days=1))
            for dia in pd.date_range(inicio, limite).date:
                restricoes[linha.pessoa_id, dia] = ANTES_ADMISSAO
    eventos = ocorrencias_escala(base)
    for evento in eventos[eventos["pessoa_id"].isin(pessoas)].itertuples(index=False):
        for dia in pd.date_range(max(inicio, evento.data_inicio.date()), min(fim, evento.data_fim.date())).date:
            restricoes[evento.pessoa_id, dia] = evento.tipo
    return restricoes


def situacao_operacional(trabalha: bool, restricao: str | None, folga: str = "Folga") -> str:
    if restricao and (restricao != TREINAMENTO or trabalha):
        return restricao
    return TRABALHO if trabalha else folga


def aplicar_disponibilidade(escala: pd.DataFrame, base: Mapping[str, pd.DataFrame], *, obras: bool,
                            locais: dict[date, str] | None = None, plantoes: Plantoes | None = None) -> pd.DataFrame:
    if escala.empty:
        return escala
    id_pessoa = "membro_id" if obras else "colaborador_id"
    horas = "horas_liquidas" if obras else "horas_planejadas"
    restricoes = restricoes_escala(base, escala[id_pessoa].unique(), escala["data"].min().date(), escala["data"].max().date())
    if locais is not None:
        dias = escala["data"].dt.date.unique()
        restricoes.update(situacoes_feriados(escala[id_pessoa].unique(), dias, locais, plantoes or {}))
    if not restricoes:
        return escala
    resultado = escala.copy()
    for linha in escala.itertuples():
        restricao = restricoes.get((getattr(linha, id_pessoa), linha.data.date()))
        if not restricao or (restricao == TREINAMENTO and linha.situacao != TRABALHO):
            continue
        resultado.at[linha.Index, "situacao"] = restricao
        if restricao not in {TREINAMENTO, PLANTAO}:
            resultado.loc[linha.Index, ["hora_inicio", "hora_fim"]] = None
            resultado.at[linha.Index, horas] = 0.0
            if "turno" in resultado:
                resultado.at[linha.Index, "turno"] = "—"
    return resultado


def validar_pessoas_escala(base: Mapping[str, pd.DataFrame]) -> bool:
    """Confere vínculos, datas, duração e fechamento dos ciclos demonstrativos."""
    if {"Ferias_5x2", "Ocorrencias_5x2"}.isdisjoint(base):
        return True
    if not {"Ferias_5x2", "Ocorrencias_5x2"}.issubset(base):
        return False
    cadastro = cadastro_escala(base)
    if cadastro[["cargo", "data_admissao"]].isna().any().any() or not cadastro["pessoa_id"].is_unique:
        return False
    admissoes = cadastro.set_index("pessoa_id")["data_admissao"]
    eventos = ocorrencias_escala(base).sort_values(["pessoa_id", "data_inicio"])
    if (eventos.isna().any().any() or not eventos["pessoa_id"].isin(admissoes.index).all()
            or eventos["data_inicio"].lt(eventos["pessoa_id"].map(admissoes)).any()
            or eventos["data_inicio"].gt(eventos["data_fim"]).any()
            or eventos["data_inicio"].le(eventos.groupby("pessoa_id")["data_fim"].shift()).any()):
        return False
    outros = base["Ocorrencias_5x2"]
    if not outros["tipo"].isin(OUTROS_EVENTOS).all() or not outros["ocorrencia_id"].is_unique:
        return False
    licencas = outros.loc[outros["tipo"].eq(LICENCA)]
    treino = outros.loc[outros["tipo"].eq(TREINAMENTO)]
    if (not (licencas["data_fim"] - licencas["data_inicio"]).dt.days.eq(119).all()
            or not treino["data_inicio"].eq(treino["pessoa_id"].map(admissoes)).all()):
        return False
    ferias = base["Ferias_5x2"]
    if ferias.isna().any().any() or not ferias["ferias_id"].is_unique:
        return False
    for (pessoa, inicio), parcelas in ferias.groupby(["pessoa_id", "inicio_aquisitivo"]):
        meses = (inicio.year - admissoes.at[pessoa].year) * 12
        adquirido = admissoes.at[pessoa] + pd.DateOffset(months=meses + 12)
        prazo = admissoes.at[pessoa] + pd.DateOffset(months=meses + 24) - pd.Timedelta(days=1)
        gozo, abono = parcelas["dias_gozo"], parcelas["dias_abono"]
        if (meses < 0 or inicio != admissoes.at[pessoa] + pd.DateOffset(months=meses)
                or not parcelas["fim_aquisitivo"].eq(adquirido - pd.Timedelta(days=1)).all()
                or not parcelas["disponivel_desde"].eq(adquirido).all()
                or not parcelas["prazo_concessivo"].eq(prazo).all()
                or parcelas["data_inicio"].lt(adquirido).any() or parcelas["data_fim"].gt(prazo).any()
                or not (parcelas["data_fim"] - parcelas["data_inicio"]).dt.days.add(1).eq(gozo).all()
                or not parcelas["dias_direito"].eq(30).all()
                or sum(gozo) + sum(abono) != 30 or sum(abono) not in {0, 10} or abono.lt(0).any()
                or len(gozo) > 3 or gozo.max() < 14 or gozo.min() < 5
                or (len(gozo) > 1 and not parcelas["fracionamento_aceito"].eq(True).all())):
            return False
        if any(feriado_oficial((dia + timedelta(days=i)).date()) for dia in parcelas["data_inicio"] for i in (1, 2)):
            return False
    return True
