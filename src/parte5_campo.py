"""Indicadores de campo, segurança, limpeza e aceite dos prompts P041–P050."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Mapping

import pandas as pd

from src.formatadores import moeda_br, numero_br, percentual_br
from src.roadmap_prompts import PROMPTS_ENGENHARIA

ETAPAS_PARTE_5 = {p.codigo: p for p in PROMPTS_ENGENHARIA if p.parte == 5}
Base = Mapping[str, pd.DataFrame]


@dataclass(frozen=True)
class PainelCampo:
    registros: pd.DataFrame
    grafico: pd.DataFrame
    indicadores: tuple[tuple[str, str], ...]
    titulo: str
    nota: str
    unidade: str = "registros"
    detalhe: pd.DataFrame | None = None


def _periodo(dados: pd.DataFrame, coluna: str, inicio: pd.Timestamp, fim: pd.Timestamp) -> pd.DataFrame:
    return dados[dados[coluna].dt.normalize().between(inicio, fim)].copy()


def _equipe(dados: pd.DataFrame, equipe_id: str | None) -> pd.DataFrame:
    return dados.copy() if equipe_id is None else dados[dados["equipe_id"].eq(equipe_id)].copy()


def _razao(numerador: float, denominador: float) -> str:
    return percentual_br(numerador / denominador) if denominador else "—"


def _series(
    dados: pd.DataFrame, categoria: str, colunas: dict[str, str], extras: tuple[str, ...] = (),
) -> pd.DataFrame:
    return dados[[categoria, *extras, *colunas]].rename(columns=colunas).melt(
        id_vars=[categoria, *extras], var_name="serie", value_name="valor",
    ).rename(columns={categoria: "categoria"})


def _contagem(dados: pd.DataFrame, categoria: str, serie: str) -> pd.DataFrame:
    return dados.groupby([categoria, serie], as_index=False).size().rename(
        columns={categoria: "categoria", serie: "serie", "size": "valor"},
    )


def _agenda(base: Base) -> pd.DataFrame:
    ordens = base["Ordens_Servico"][["os_id", "contrato_id"]]
    contratos = base["Contratos"][["contrato_id", "cliente_ficticio", "valor_referencia", "margem_meta_pct"]]
    pessoas = base["Colaboradores"][["colaborador_id", "nome_ficticio"]].rename(columns={"nome_ficticio": "tecnico_ficticio"})
    return (
        base["Agenda_Campo"].merge(ordens, on="os_id", validate="many_to_one")
        .merge(contratos, on="contrato_id", validate="many_to_one")
        .merge(pessoas, on="colaborador_id", how="left", validate="many_to_one")
        .merge(base["Equipes"][["equipe_id", "equipe"]], on="equipe_id", validate="many_to_one")
    )


def detectar_alertas_agenda(agenda: pd.DataFrame) -> pd.DataFrame:
    """Compara intervalos por técnico e viagens entre visitas no mesmo dia."""

    agenda = agenda.reset_index(drop=True).copy()
    agenda["sem_tecnico"] = agenda["colaborador_id"].isna()
    agenda["conflito"] = False
    atribuidas = agenda.loc[~agenda["sem_tecnico"]].sort_values(["data_inicio", "data_fim", "agenda_id"])
    sobrepostas: set[int] = set()
    for _, grupo in atribuidas.groupby("colaborador_id", sort=False):
        em_andamento: list[tuple[int, pd.Timestamp]] = []
        for indice, linha in zip(grupo.index, grupo.itertuples(index=False)):
            em_andamento = [(i, fim) for i, fim in em_andamento if fim > linha.data_inicio]
            if em_andamento:
                sobrepostas.add(indice)
                sobrepostas.update(i for i, _ in em_andamento)
            em_andamento.append((indice, linha.data_fim))
    agenda.loc[list(sobrepostas), "conflito"] = True

    # Usa a última visita terminada, inclusive quando outra começou no meio dela.
    # Um simples shift pela hora de início pode escolher a origem errada nessas agendas.
    chegadas = atribuidas[["colaborador_id", "data_inicio"]].rename_axis("indice").reset_index()
    chegadas["dia"] = chegadas["data_inicio"].dt.normalize()
    origens = atribuidas[["colaborador_id", "agenda_id", "data_fim", "local", "regiao"]].copy()
    origens["dia"] = origens["data_fim"].dt.normalize()
    anterior = pd.merge_asof(
        chegadas.sort_values("data_inicio"), origens.sort_values(["data_fim", "agenda_id"]),
        left_on="data_inicio", right_on="data_fim", by=["colaborador_id", "dia"],
        direction="backward",
    ).set_index("indice")
    intervalo = (anterior["data_inicio"] - anterior["data_fim"]).dt.total_seconds() / 60
    necessario = pd.Series(65, index=atribuidas.index, dtype="Int64")
    necessario = necessario.mask(atribuidas["regiao"].eq(anterior["regiao"]), 25)
    necessario = necessario.mask(atribuidas["local"].eq(anterior["local"]), 0)
    necessario = necessario.where(anterior["agenda_id"].notna())
    agenda["agenda_anterior"] = anterior["agenda_id"]
    agenda["intervalo_min"] = intervalo
    agenda["deslocamento_min"] = necessario
    agenda["deslocamento_curto"] = (~agenda["conflito"] & agenda["intervalo_min"].lt(agenda["deslocamento_min"])).fillna(False)
    return agenda


def _painel_agenda(dados: pd.DataFrame) -> PainelCampo:
    dados = dados.sort_values(["data_inicio", "tecnico_ficticio"], na_position="last")
    alertas = {
        "conflito": "Conflito", "deslocamento_curto": "Deslocamento curto", "sem_tecnico": "Sem técnico",
    }
    resumo = dados.groupby("equipe", as_index=False)[list(alertas)].sum()
    campos = ["agenda_id", "os_id", "data_inicio", "data_fim", "tecnico_ficticio", "equipe",
              "cliente_ficticio", "servico", "local", "regiao", *alertas, "agenda_anterior",
              "intervalo_min", "deslocamento_min"]
    return PainelCampo(
        dados[campos], _series(resumo, "equipe", alertas),
        (("Agendamentos", str(len(dados))), *((r, str(int(dados[c].sum()))) for c, r in alertas.items())),
        "Alertas de agenda por equipe",
        "A comparação usa toda a agenda do técnico antes dos filtros. Visitas que se sobrepõem são marcadas dos dois lados. "
        "O deslocamento estimado é de 0 min no mesmo local, 25 min na mesma região e 65 min entre regiões.",
    )


def _capacidade(dados: pd.DataFrame) -> PainelCampo:
    dados = dados.sort_values(["mes_referencia", "especialidade"])
    dados["horas_liquidas"] = dados["horas_brutas"] - dados[[
        "horas_ferias", "horas_afastamentos", "horas_comprometidas",
    ]].sum(axis=1)
    dados["saldo_horas"] = dados["horas_liquidas"] - dados["horas_demanda"]
    resumo = dados.groupby("especialidade", as_index=False)[["horas_liquidas", "horas_demanda"]].sum()
    faltantes = (-dados["saldo_horas"]).clip(lower=0).sum()
    return PainelCampo(
        dados.drop(columns=["capacidade_id", "equipe_id"]),
        _series(resumo, "especialidade", {"horas_liquidas": "Capacidade líquida", "horas_demanda": "Demanda prevista"}),
        (("Capacidade líquida", f"{numero_br(dados['horas_liquidas'].sum())} h"),
         ("Demanda prevista", f"{numero_br(dados['horas_demanda'].sum())} h"),
         ("Déficit por mês e especialidade", f"{numero_br(faltantes)} h")),
        "Demanda prevista e capacidade disponível",
        "A capacidade desconta férias, afastamentos e compromissos já assumidos. "
        "O filtro inclui competências mensais completas. O déficit soma faltas mensais, sem compensá-las com sobras.",
        "horas",
    )


def conferir_competencias(agenda: pd.DataFrame, requisitos: pd.DataFrame, qualificacoes: pd.DataFrame) -> pd.DataFrame:
    """Avalia todos os requisitos na data da visita, incluindo renovações."""

    matriz = agenda.merge(requisitos, on="servico", validate="many_to_many").reset_index(drop=True)
    candidatas = matriz[["agenda_id", "colaborador_id", "competencia", "data_inicio"]].merge(
        qualificacoes, on=["colaborador_id", "competencia"], how="left",
    )
    emitidas = candidatas[candidatas["data_emissao"].le(candidatas["data_inicio"].dt.normalize())]
    vigencias = emitidas.groupby(["agenda_id", "competencia"], as_index=False)["data_validade"].max()
    matriz = matriz.merge(vigencias, on=["agenda_id", "competencia"], how="left", validate="one_to_one")
    matriz["situacao"] = "Sem registro"
    matriz.loc[matriz["data_validade"].notna(), "situacao"] = "Vencida"
    matriz.loc[matriz["data_validade"].ge(matriz["data_inicio"].dt.normalize()), "situacao"] = "Válida"
    matriz.loc[matriz["colaborador_id"].isna(), "situacao"] = "Sem técnico"
    return matriz


def _matriz(base: Base, agenda: pd.DataFrame) -> PainelCampo:
    dados = conferir_competencias(agenda, base["Requisitos_Campo"], base["Qualificacoes_Campo"])
    lacuna = dados["situacao"].ne("Válida")
    campos = ["agenda_id", "os_id", "data_inicio", "cliente_ficticio", "equipe", "servico",
              "tecnico_ficticio", "competencia", "data_validade", "situacao"]
    return PainelCampo(
        dados.sort_values(["data_inicio", "agenda_id", "competencia"])[campos],
        _contagem(dados, "especialidade", "situacao"),
        (("Requisitos avaliados", str(len(dados))), ("Requisitos com lacuna", str(int(lacuna.sum()))),
         ("Visitas para conferência", str(dados.loc[lacuna, "agenda_id"].nunique()))),
        "Qualificações por especialidade e situação",
        "A validade inclui o dia final e considera registros emitidos até a visita. "
        "A matriz demonstra conferência de cadastro e validade, com qualificações fictícias.",
    )


HORAS_CAMPO = {
    "horas_execucao": "Execução", "horas_deslocamento": "Deslocamento", "horas_espera": "Espera", "horas_retrabalho": "Retrabalho",
}


def _horas(dados: pd.DataFrame, agrupamento: str) -> PainelCampo:
    resumo = dados.groupby(agrupamento, as_index=False)[list(HORAS_CAMPO)].sum()
    total = dados[list(HORAS_CAMPO)].to_numpy().sum()
    espera = dados["horas_espera"].sum()
    campos = ["data_apontamento", "agenda_id", "os_id", "equipe", "tecnico_ficticio",
              "cliente_ficticio", "regiao", *HORAS_CAMPO]
    legenda = "cliente" if agrupamento == "cliente_ficticio" else "região"
    return PainelCampo(
        dados.sort_values(["data_apontamento", "agenda_id"])[campos], _series(resumo, agrupamento, HORAS_CAMPO),
        (("Total apontado", f"{numero_br(total, 1)} h"), ("Espera", f"{numero_br(espera, 1)} h"),
         ("Participação da espera", _razao(espera, total))),
        f"Horas de campo por {legenda}",
        "O total soma execução, deslocamento, espera e retrabalho dos apontamentos. A participação da espera usa esse total.",
        "horas",
    )


def _seguranca(eventos: pd.DataFrame, horas: pd.DataFrame, fim: pd.Timestamp) -> PainelCampo:
    exposicao = horas.assign(horas_exposicao=horas["horas_execucao"] + horas["horas_retrabalho"])
    exposicao_por_equipe = exposicao.groupby("equipe")["horas_exposicao"].sum()
    inspecao = eventos["tipo"].eq("Inspeção")
    concluido = eventos["data_conclusao"].le(fim)
    eventos["inspecoes_previstas"] = inspecao
    eventos["inspecoes_realizadas"] = inspecao & concluido
    eventos["ocorrencias"] = eventos["tipo"].eq("Ocorrência")
    eventos["acoes_vencidas"] = eventos["tipo"].eq("Ação corretiva") & ~concluido & eventos["data_limite"].lt(fim)
    colunas = {"inspecoes_previstas": "Inspeções previstas", "inspecoes_realizadas": "Inspeções realizadas",
               "ocorrencias": "Ocorrências", "acoes_vencidas": "Ações vencidas"}
    resumo = eventos.groupby("equipe")[list(colunas)].sum().join(exposicao_por_equipe, how="outer").fillna(0).reset_index()
    resumo["ocorrencias_por_mil_h"] = resumo["ocorrencias"] * 1000 / resumo["horas_exposicao"].where(resumo["horas_exposicao"].gt(0))
    eventos["situacao"] = "Pendente"
    eventos.loc[eventos["ocorrencias"], "situacao"] = "Registrada"
    eventos.loc[eventos["acoes_vencidas"], "situacao"] = "Vencida"
    eventos.loc[concluido, "situacao"] = "Concluída"
    campos = ["evento_campo_id", "os_id", "equipe", "tipo", "data_referencia", "data_limite",
              "data_conclusao", "situacao", "responsavel", "descricao"]
    eventos["data_conclusao"] = eventos["data_conclusao"].where(concluido)
    return PainelCampo(
        resumo, _series(resumo, "equipe", colunas, ("horas_exposicao",)),
        (("Inspeções realizadas", f"{int(resumo['inspecoes_realizadas'].sum())}/{int(resumo['inspecoes_previstas'].sum())}"),
         ("Ocorrências registradas", str(int(resumo["ocorrencias"].sum()))),
         ("Ações vencidas", str(int(resumo["acoes_vencidas"].sum()))),
         ("Horas de exposição", f"{numero_br(resumo['horas_exposicao'].sum(), 1)} h")),
        "Inspeções, ocorrências e ações por equipe",
        "A exposição demonstrativa soma execução e retrabalho em campo. "
        "A proporção por 1.000 h é um indicador interno e usa apenas equipes com exposição apurada.",
        detalhe=eventos.sort_values("data_referencia")[campos],
    )


def _nao_conformidades(dados: pd.DataFrame, fim: pd.Timestamp, agrupamento: str) -> PainelCampo:
    dados["corrigida"] = dados["data_correcao"].le(fim)
    dados["vencida"] = dados["prazo"].lt(fim) & ~dados["corrigida"]
    dados["reincidente"] = dados["nc_origem_id"].notna()
    dados["reincidencia"] = dados["reincidente"].map({True: "Reincidente", False: "Primeiro registro"})
    dados["eficacia"] = dados["eficacia"].where(dados["data_verificacao"].le(fim), "A verificar")
    dados["data_correcao"] = dados["data_correcao"].where(dados["corrigida"])
    dados["data_verificacao"] = dados["data_verificacao"].where(dados["data_verificacao"].le(fim))
    campos = ["nc_id", "nc_origem_id", "os_id", "equipe", "servico", "data_abertura",
              "causa", "gravidade", "prazo", "responsavel", "vencida", "reincidente",
              "data_correcao", "data_verificacao", "eficacia"]
    return PainelCampo(
        dados.sort_values(["vencida", "prazo"], ascending=[False, True])[campos],
        _contagem(dados, agrupamento, "gravidade"),
        (("Desvios registrados", str(len(dados))), ("Reincidentes", str(int(dados["reincidente"].sum()))),
         ("Correções vencidas", str(int(dados["vencida"].sum()))), ("Eficácia confirmada", str(int(dados["eficacia"].eq("Eficaz").sum())))),
        "Não conformidades por grupo e gravidade",
        "Reincidência exige vínculo à ocorrência anterior. Correções e verificações são apresentadas na posição do fim do filtro.",
    )


def _retrabalho(dados: pd.DataFrame) -> PainelCampo:
    dados["custo_mao_obra"] = (dados["horas_correcao"] * dados["custo_hora"]).round(2)
    custos = {"custo_mao_obra": "Mão de obra", "custo_material": "Materiais", "custo_deslocamento": "Deslocamento"}
    dados["custo_retrabalho"] = dados[list(custos)].sum(axis=1).round(2)
    dados["margem_referencia"] = (dados["valor_referencia"] * dados["margem_meta_pct"]).round(2)
    contratos = dados.groupby(["contrato_id", "cliente_ficticio", "margem_referencia"], as_index=False)[
        [*custos, "custo_retrabalho"]
    ].sum()
    contratos["margem_consumida_pct"] = contratos["custo_retrabalho"] / contratos["margem_referencia"].where(contratos["margem_referencia"].gt(0))
    total = contratos["custo_retrabalho"].sum()
    grafico = contratos.groupby("cliente_ficticio", as_index=False)[list(custos)].sum()
    campos = ["data_correcao", "nc_id", "os_id", "contrato_id", "cliente_ficticio", "equipe", "horas_correcao",
              "custo_hora", *custos, "custo_retrabalho"]
    return PainelCampo(
        dados.sort_values(["custo_retrabalho", "data_correcao"], ascending=[False, True])[campos],
        _series(grafico, "cliente_ficticio", custos),
        (("Custo total", moeda_br(total)), ("Horas de correção", f"{numero_br(dados['horas_correcao'].sum(), 1)} h"),
         ("Margem de referência consumida", _razao(total, contratos["margem_referencia"].sum()))),
        "Composição do custo de retrabalho por cliente",
        "O custo soma horas × custo-hora, materiais e deslocamento. A margem de referência é o valor de contrato × meta de margem. "
        "Cada contrato entra uma vez no denominador da seleção.",
        "R$", contratos.sort_values("custo_retrabalho", ascending=False),
    )


def _limpeza(base: Base, inicio: pd.Timestamp, fim: pd.Timestamp, equipe_id: str | None) -> pd.DataFrame:
    ambientes = _equipe(base["Ambientes_Limpeza"], equipe_id)
    visitas = _periodo(base["Visitas_Limpeza"], "data_prevista", inicio, fim).merge(
        ambientes, on="ambiente_id", validate="many_to_one",
    ).merge(base["Contratos"][["contrato_id", "cliente_ficticio"]], on="contrato_id", validate="many_to_one")
    visitas = visitas.merge(base["Equipes"][["equipe_id", "equipe"]], on="equipe_id", validate="many_to_one")
    visitas["executada"] = visitas["data_execucao"].le(fim)
    visitas["no_dia"] = visitas["data_execucao"].eq(visitas["data_prevista"]) & visitas["executada"]
    visitas["perdida"] = ~visitas["executada"]
    visitas["emergencial"] = visitas["executada"] & visitas["cobertura_emergencial"]
    visitas["area_atendida_m2"] = visitas["area_m2"].where(visitas["executada"], 0)
    return visitas


def _escalas_limpeza(dados: pd.DataFrame) -> PainelCampo:
    dados["situacao"] = "Atendida"
    dados.loc[dados["emergencial"], "situacao"] = "Cobertura emergencial"
    dados.loc[dados["perdida"], "situacao"] = "Perdida"
    dados["contrato"] = dados["contrato_id"] + " · " + dados["cliente_ficticio"]
    campos = ["visita_id", "data_prevista", "contrato_id", "cliente_ficticio", "ambiente", "frequencia",
              "turno", "turno_executado", "equipe", "situacao", "area_atendida_m2"]
    return PainelCampo(
        dados.sort_values(["data_prevista", "ambiente"])[campos], _contagem(dados, "contrato", "situacao"),
        (("Visitas planejadas", str(len(dados))), ("Visitas perdidas", str(int(dados["perdida"].sum()))),
         ("Coberturas emergenciais", str(int(dados["emergencial"].sum()))),
         ("Área acumulada atendida", f"{numero_br(dados['area_atendida_m2'].sum())} m²")),
        "Visitas de limpeza por contrato",
        "A cobertura de reserva no mesmo dia conta como visita atendida. A área é somada por visita executada, "
        "incluindo reaparições do mesmo ambiente no período.",
    )


def _qualidade_limpeza(base: Base, visitas: pd.DataFrame, inicio: pd.Timestamp, fim: pd.Timestamp, equipe_id: str | None) -> PainelCampo:
    visitas["tarefas_executadas"] = visitas["tarefas_executadas"].where(visitas["executada"], 0)
    inspecionada = visitas["data_inspecao"].le(fim)
    for coluna in ["tarefas_inspecionadas", "tarefas_aprovadas"]:
        visitas[coluna] = visitas[coluna].where(inspecionada)
    locais = _equipe(base["Ambientes_Limpeza"], equipe_id)[["ambiente_id", "ambiente", "contrato_id"]]
    resumo = visitas.groupby("ambiente_id", as_index=False).agg(
        visitas_previstas=("visita_id", "size"), visitas_no_dia=("no_dia", "sum"),
        tarefas_previstas=("tarefas_previstas", "sum"), tarefas_executadas=("tarefas_executadas", "sum"),
        tarefas_inspecionadas=("tarefas_inspecionadas", lambda s: s.sum(min_count=1)),
        tarefas_aprovadas=("tarefas_aprovadas", lambda s: s.sum(min_count=1)),
    )
    reclamacoes = _periodo(base["Reclamacoes_Limpeza"], "data_reclamacao", inicio, fim).merge(
        base["Visitas_Limpeza"][["visita_id", "ambiente_id"]], on="visita_id", validate="many_to_one",
    ).merge(locais, on="ambiente_id", validate="many_to_one")
    por_motivo = reclamacoes.groupby(["ambiente_id", "motivo"]).size()
    reincidencia = por_motivo.ge(2).groupby(level="ambiente_id").any()
    total_reclamacoes = reclamacoes.groupby("ambiente_id").size()
    resumo = locais.merge(resumo, on="ambiente_id", how="left", validate="one_to_one")
    resumo["reclamacoes"] = resumo["ambiente_id"].map(total_reclamacoes).fillna(0).astype(int)
    resumo["repetida"] = resumo["ambiente_id"].isin(reincidencia.index[reincidencia])
    resumo = resumo[resumo["visitas_previstas"].notna() | resumo["reclamacoes"].gt(0)].copy()
    resumo["frequencia_cumprida_pct"] = resumo["visitas_no_dia"] / resumo["visitas_previstas"]
    resumo["alerta_qualidade"] = resumo["repetida"] & resumo["frequencia_cumprida_pct"].eq(1)
    resumo["aprovacao_pct"] = resumo["tarefas_aprovadas"] / resumo["tarefas_inspecionadas"].where(resumo["tarefas_inspecionadas"].gt(0))
    quantidades = {"tarefas_previstas": "Previstas", "tarefas_executadas": "Executadas", "tarefas_aprovadas": "Aprovadas"}
    return PainelCampo(
        resumo.sort_values(["alerta_qualidade", "reclamacoes"], ascending=False),
        _series(resumo, "ambiente", quantidades),
        (("Tarefas executadas", str(int(resumo["tarefas_executadas"].sum()))),
         ("Aprovação na inspeção", _razao(resumo["tarefas_aprovadas"].sum(), resumo["tarefas_inspecionadas"].sum())),
         ("Ambientes com reclamações repetidas", str(int(resumo["repetida"].sum()))),
         ("Reincidência com frequência cumprida", str(int(resumo["alerta_qualidade"].sum())))),
        "Tarefas de limpeza por ambiente",
        "A aprovação usa somente tarefas inspecionadas. Dois relatos do mesmo motivo no mesmo ambiente "
        "configuram repetição. O alerta cruza isso com 100% das visitas feitas no dia previsto.",
        "tarefas", reclamacoes[["reclamacao_id", "visita_id", "data_reclamacao", "ambiente", "contrato_id", "motivo"]],
    )


def _aceite(dados: pd.DataFrame, fim: pd.Timestamp) -> PainelCampo:
    aceita = dados["data_aceite"].le(fim)
    vistoria = dados["data_vistoria"].le(fim)
    correcao_pendente = dados["data_solicitacao_correcao"].le(fim) & ~dados["data_correcao"].le(fim)
    dados["situacao"] = "Aguardando vistoria"
    dados.loc[vistoria, "situacao"] = "Aguardando assinatura"
    dados.loc[correcao_pendente, "situacao"] = "Em correção"
    dados.loc[aceita, "situacao"] = "Aceito"
    dados["dias_ate_aceite"] = (dados["data_aceite"] - dados["data_conclusao"]).dt.days.where(aceita).astype("Int64")
    dados["dias_em_aberto"] = (fim - dados["data_conclusao"]).dt.days.where(~aceita).astype("Int64")
    dados["valor_dependente"] = dados["valor_faturavel"].where(~aceita, 0)
    datas = ["data_vistoria", "data_solicitacao_correcao", "data_correcao", "data_aceite"]
    for coluna in datas:
        dados[coluna] = dados[coluna].where(dados[coluna].le(fim))
    campos = ["os_id", "contrato_id", "cliente_ficticio", "equipe", "data_conclusao", *datas,
              "situacao", "dias_ate_aceite", "dias_em_aberto", "valor_faturavel", "valor_dependente"]
    resumo = dados.groupby("situacao", as_index=False)[["valor_faturavel", "valor_dependente"]].sum()
    duracao = dados["dias_ate_aceite"].mean()
    return PainelCampo(
        dados.sort_values(["valor_dependente", "data_conclusao"], ascending=[False, True])[campos],
        _series(resumo, "situacao", {"valor_faturavel": "Faturável no aceite", "valor_dependente": "Ainda condicionado"}),
        (("Serviços concluídos", str(len(dados))), ("Aguardando aceite", str(int((~aceita).sum()))),
         ("Prazo médio dos aceitos", f"{numero_br(duracao, 1)} dias" if pd.notna(duracao) else "—"),
         ("Faturamento condicionado", moeda_br(dados["valor_dependente"].sum()))),
        "Valor faturável por situação do aceite",
        "O filtro seleciona serviços pela conclusão e avalia a situação no último dia. "
        "O prazo médio considera apenas aceites registrados até a data final, em dias corridos.",
        "R$",
    )


def equipes_campo(base: Base, codigo: str) -> dict[str, str]:
    aba = {"P048": "Ambientes_Limpeza", "P049": "Ambientes_Limpeza", "P050": "Aceites_Campo"}.get(codigo, "Agenda_Campo")
    ids = base[aba]["equipe_id"]
    equipes = base["Equipes"].loc[base["Equipes"]["equipe_id"].isin(ids), ["equipe_id", "equipe"]]
    return equipes.set_index("equipe_id")["equipe"].to_dict()


def construir_etapa_parte5(
    base: Base, codigo: str, inicio: date, fim: date, equipe_id: str | None = None,
    *, tecnico: str | None = None, cliente: str | None = None, local: str | None = None, agrupar_por: str | None = None,
) -> PainelCampo:
    """Aplica o filtro da etapa e produz dados reconciliáveis para a interface."""

    de, ate = pd.Timestamp(inicio), pd.Timestamp(fim)
    if de > ate:
        raise ValueError("O início do período deve anteceder o fim.")
    if codigo == "P042":
        dados = _equipe(base["Capacidade_Campo"], equipe_id)
        return _capacidade(dados[dados["mes_referencia"].dt.to_period("M").between(de.to_period("M"), ate.to_period("M"))].copy())
    if codigo in {"P048", "P049"}:
        visitas = _limpeza(base, de, ate, equipe_id)
        if codigo == "P048":
            return _escalas_limpeza(visitas)
        return _qualidade_limpeza(base, visitas, de, ate, equipe_id)
    if codigo == "P050":
        dados = _periodo(_equipe(base["Aceites_Campo"], equipe_id), "data_conclusao", de, ate)
        ordens = base["Ordens_Servico"][["os_id", "contrato_id"]]
        dados = dados.merge(ordens, on="os_id", validate="many_to_one").merge(
            base["Contratos"][["contrato_id", "cliente_ficticio"]], on="contrato_id", validate="many_to_one",
        ).merge(base["Equipes"][["equipe_id", "equipe"]], on="equipe_id", validate="many_to_one")
        return _aceite(dados, ate)

    agenda = _agenda(base)
    if codigo == "P041":
        dados = _periodo(_equipe(detectar_alertas_agenda(agenda), equipe_id), "data_inicio", de, ate)
        for coluna, valor in [("colaborador_id", tecnico), ("cliente_ficticio", cliente), ("local", local)]:
            if valor is not None:
                dados = dados[dados[coluna].eq(valor)]
        return _painel_agenda(dados)
    agenda = _equipe(agenda, equipe_id)
    if codigo == "P043":
        return _matriz(base, _periodo(agenda, "data_inicio", de, ate))
    if codigo in {"P044", "P045"}:
        horas = _periodo(base["Horas_Campo"], "data_apontamento", de, ate).merge(
            agenda, on="agenda_id", validate="many_to_one",
        )
        if codigo == "P044":
            return _horas(horas, agrupar_por or "regiao")
        eventos = _periodo(base["Seguranca_Campo"], "data_referencia", de, ate).merge(
            agenda, on="agenda_id", validate="many_to_one",
        )
        return _seguranca(eventos, horas, ate)
    desvios = base["Nao_Conformidades"].merge(agenda, on="agenda_id", validate="many_to_one")
    if codigo == "P046":
        return _nao_conformidades(_periodo(desvios, "data_abertura", de, ate), ate, agrupar_por or "causa")
    if codigo == "P047":
        custos = _periodo(base["Retrabalho_Campo"], "data_correcao", de, ate).merge(
            desvios.drop(columns="data_correcao"), on="nc_id", validate="many_to_one",
        )
        return _retrabalho(custos)
    raise KeyError(f"Etapa de campo desconhecida: {codigo}")
