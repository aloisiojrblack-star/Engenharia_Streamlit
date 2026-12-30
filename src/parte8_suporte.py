"""Calendário de SLA, chamados, reincidência e franquia de suporte."""

from dataclasses import dataclass
from datetime import date
from typing import Iterable

import pandas as pd

from src.formatadores import numero_br
from src.parte8_comum import Base, PainelOperacao, janela, series, taxa

UM_DIA = pd.Timedelta(days=1)
UM_MINUTO = pd.Timedelta(minutes=1)


@dataclass(frozen=True)
class CalendarioSLA:
    integral: bool
    hora_inicio: int
    hora_fim: int
    excecoes: frozenset[date] = frozenset()

    def janelas(self, inicio: pd.Timestamp, fim: pd.Timestamp) -> Iterable[tuple[pd.Timestamp, pd.Timestamp]]:
        if self.integral and not self.excecoes:
            if inicio < fim:
                yield inicio, fim
            return
        dias = pd.date_range(inicio.normalize(), fim.normalize())
        for dia in dias:
            if (not self.integral and dia.dayofweek >= 5) or dia.date() in self.excecoes:
                continue
            a = max(inicio, dia + pd.Timedelta(hours=self.hora_inicio))
            b = min(fim, dia + pd.Timedelta(hours=self.hora_fim))
            if a < b:
                yield a, b


def _unir_intervalos(intervalos: Iterable[tuple[pd.Timestamp, pd.Timestamp]]) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    unidos = []
    for a, b in sorted((a, b) for a, b in intervalos if a < b):
        if unidos and a <= unidos[-1][1]:
            unidos[-1] = (unidos[-1][0], max(unidos[-1][1], b))
        else:
            unidos.append((a, b))
    return unidos


def _duracao_uniao(intervalos: Iterable[tuple[pd.Timestamp, pd.Timestamp]]) -> float:
    return sum((b - a) / UM_MINUTO for a, b in _unir_intervalos(intervalos))


def minutos_sla(
    calendario: CalendarioSLA, inicio: pd.Timestamp, fim: pd.Timestamp,
    pausas: Iterable[tuple[pd.Timestamp, pd.Timestamp]] = (),
) -> float:
    """Computa interseções de expediente, sem duplicar pausas sobrepostas."""
    intervalos = _unir_intervalos(pausas)
    total = 0.0
    for a, b in calendario.janelas(inicio, fim):
        suspenso = sum((min(b, p_fim) - max(a, p_ini)) / UM_MINUTO
                       for p_ini, p_fim in intervalos if p_ini < b and p_fim > a)
        total += (b - a) / UM_MINUTO - suspenso
    return total


def _cadastro_suporte(base: Base, contrato_id: str | None) -> pd.DataFrame:
    contratos = base["Contratos"][["contrato_id", "cliente_ficticio"]]
    if contrato_id:
        contratos = contratos.loc[contratos["contrato_id"].eq(contrato_id)]
    return base["Contratos_SLA_TI"].merge(contratos, on="contrato_id", validate="one_to_one")


def _chamados_no_corte(base: Base, cadastro: pd.DataFrame, inicio: pd.Timestamp, depois: pd.Timestamp) -> pd.DataFrame:
    ativos = base["Ativos_Suporte_TI"].merge(cadastro, on="sla_ti_id", validate="many_to_one")
    dados = janela(base["Chamados_TI"], "data_abertura", inicio, depois).merge(ativos, on="ativo_ti_id", validate="many_to_one")
    for campo in ["data_primeira_resposta", "data_resolucao_inicial", "data_reabertura", "data_resolucao_final",
                  "data_restabelecimento"]:
        dados[campo] = dados[campo].where(dados[campo].lt(depois))
    dados["data_resolucao"] = dados["data_resolucao_inicial"].where(
        dados["data_reabertura"].isna(), dados["data_resolucao_final"],
    )
    dados["situacao"] = "Aberto"
    dados.loc[dados["data_primeira_resposta"].notna(), "situacao"] = "Em atendimento"
    dados.loc[dados["data_reabertura"].notna(), "situacao"] = "Reaberto"
    dados.loc[dados["data_resolucao"].notna(), "situacao"] = "Resolvido"
    dados["chamados"] = 1
    return dados


def _central(dados: pd.DataFrame) -> PainelOperacao:
    dados = dados.copy()
    dados["tipo_atendimento"] = dados["natureza"].where(dados["natureza"].ne("Incidente"), "Incidente com degradação")
    dados.loc[dados["impacto"].eq("Interrupção"), "tipo_atendimento"] = "Incidente com interrupção"
    campos = ["chamado_id", "cliente_ficticio", "ativo", "sistema", "unidade", "tipo_atendimento", "categoria", "impacto",
              "usuarios_afetados", "situacao", "data_abertura", "data_primeira_resposta", "data_resolucao"]
    return PainelOperacao(
        dados[campos].sort_values("data_abertura", ascending=False),
        series(dados, "tipo_atendimento", {"chamados": "Chamados"}),
        (("Chamados", numero_br(len(dados))), ("Incidentes com interrupção", numero_br(dados["impacto"].eq("Interrupção").sum())),
         ("Solicitações", numero_br(dados["natureza"].eq("Solicitação").sum())),
         ("Em aberto ou atendimento", numero_br(dados["data_resolucao"].isna().sum()))),
        "Chamados por natureza e impacto",
        "O período seleciona chamados pela abertura. O estado usa os eventos registrados até o fim da seleção. "
        "A interrupção separa os incidentes com serviço parado das degradações e das solicitações de rotina.", "chamados",
    )


def _situacao_sla(tempo: float, meta: float, em_aberto: bool, alerta: float) -> str:
    if tempo > meta or (em_aberto and tempo >= meta):
        return "Vencido"
    if em_aberto and tempo >= meta * alerta:
        return "Próximo do limite"
    return "Dentro do prazo" if em_aberto else "Cumprido"


def _sla(base: Base, dados: pd.DataFrame, depois: pd.Timestamp) -> PainelOperacao:
    excecoes = base["Excecoes_SLA_TI"].groupby("sla_ti_id")["data_excecao"].agg(lambda d: frozenset(d.dt.date))
    calendarios = {
        r.sla_ti_id: CalendarioSLA(r.calendario == "24x7", r.hora_inicio, r.hora_fim, excecoes.get(r.sla_ti_id, frozenset()))
        for r in dados.drop_duplicates("sla_ti_id").itertuples(index=False)
    }
    pausas = base["Pausas_Chamados_TI"].loc[lambda p: p["autorizada"] & p["data_inicio_pausa"].lt(depois)].copy()
    pausas["data_fim_pausa"] = pausas["data_fim_pausa"].fillna(depois).clip(upper=depois)
    por_chamado = {
        i: list(g[["data_inicio_pausa", "data_fim_pausa"]].itertuples(index=False, name=None))
        for i, g in pausas.groupby("chamado_id")
    }
    tempos = []
    for linha in dados.itertuples(index=False):
        calendario = calendarios[linha.sla_ti_id]
        sem_resposta, sem_resolucao = pd.isna(linha.data_primeira_resposta), pd.isna(linha.data_resolucao)
        fim_resposta = depois if sem_resposta else linha.data_primeira_resposta
        fim_resolucao = depois if sem_resolucao else linha.data_resolucao
        permitidas = por_chamado.get(linha.chamado_id, []) if linha.permite_pausa_cliente else []
        # O relógio de resolução desconta pausas autorizadas apenas depois da primeira resposta.
        permitidas = [(max(a, fim_resposta), b) for a, b in permitidas]
        resposta = minutos_sla(calendario, linha.data_abertura, fim_resposta)
        bruto = minutos_sla(calendario, linha.data_abertura, fim_resolucao)
        resolucao = minutos_sla(calendario, linha.data_abertura, fim_resolucao, permitidas)
        tempos.append((resposta, resolucao, bruto - resolucao,
                       _situacao_sla(resposta, linha.meta_resposta_min, sem_resposta, linha.limite_alerta_pct),
                       _situacao_sla(resolucao, linha.meta_resolucao_min, sem_resolucao, linha.limite_alerta_pct)))
    colunas = ["minutos_resposta", "minutos_resolucao", "minutos_pausa", "prazo_resposta", "prazo_resolucao"]
    dados = dados.join(pd.DataFrame(tempos, index=dados.index, columns=colunas))
    vencidos = dados["prazo_resposta"].eq("Vencido") | dados["prazo_resolucao"].eq("Vencido")
    perto = dados["prazo_resposta"].eq("Próximo do limite") | dados["prazo_resolucao"].eq("Próximo do limite")
    campos = ["chamado_id", "cliente_ficticio", "ativo", "calendario", "situacao", "data_abertura", "data_primeira_resposta",
              "data_resolucao", "meta_resposta_min", "meta_resolucao_min", *colunas]
    totais = pd.concat([
        dados["prazo_resposta"].value_counts().rename("Primeira resposta"),
        dados["prazo_resolucao"].value_counts().rename("Resolução"),
    ], axis=1).fillna(0).rename_axis("categoria").reset_index().melt(id_vars="categoria", var_name="serie", value_name="valor")
    return PainelOperacao(
        dados[campos].sort_values("data_abertura", ascending=False), totais,
        (("Chamados avaliados", numero_br(len(dados))), ("Com SLA vencido", numero_br(vencidos.sum())),
         ("Próximos do limite", numero_br((perto & ~vencidos).sum()))),
        "Situação da primeira resposta e da resolução",
        "Conta minutos do expediente contratual e aplica as exceções cadastradas. A pausa autorizada após a resposta "
        "desconta tempo da resolução. Na reabertura, a resolução volta a ser apurada desde a abertura até a solução final.",
        "chamados", dados.loc[vencidos | perto, campos].sort_values("data_abertura"),
    )


def _primeiro_contato(dados: pd.DataFrame, depois: pd.Timestamp) -> PainelOperacao:
    dados = dados.copy()
    dados["data_limite_observacao"] = dados["data_resolucao_inicial"] + pd.to_timedelta(dados["dias_janela_reabertura"], unit="D")
    elegiveis = dados["elegivel_primeiro_contato"]
    madura = dados["data_limite_observacao"].lt(depois)
    reaberta = dados["data_reabertura"].le(dados["data_limite_observacao"])
    dados["elegivel_maduro"] = elegiveis & madura
    dados["reaberto_na_janela"] = dados["elegivel_maduro"] & reaberta
    dados["resolvido_primeiro_contato"] = (
        dados["elegivel_maduro"] & dados["data_primeira_resposta"].eq(dados["data_resolucao_inicial"]) & ~reaberta
    )
    numerador = dados["resolvido_primeiro_contato"].sum()
    denominador = dados["elegivel_maduro"].sum()
    reabertos = dados["reaberto_na_janela"].sum()
    resumo = dados.groupby("cliente_ficticio", as_index=False)[
        ["elegivel_maduro", "resolvido_primeiro_contato", "reaberto_na_janela"]
    ].sum()
    resumo["fcr_pct"] = resumo["resolvido_primeiro_contato"] / resumo["elegivel_maduro"].where(resumo["elegivel_maduro"].gt(0))
    campos = ["chamado_id", "cliente_ficticio", "ativo", "elegivel_primeiro_contato", "data_primeira_resposta",
              "data_resolucao_inicial", "data_reabertura", "dias_janela_reabertura", "data_limite_observacao",
              "elegivel_maduro", "resolvido_primeiro_contato", "reaberto_na_janela"]
    return PainelOperacao(
        dados[campos].sort_values(["elegivel_maduro", "data_primeira_resposta"], ascending=[False, False]),
        series(resumo, "cliente_ficticio", {"elegivel_maduro": "Elegíveis observados",
                                           "resolvido_primeiro_contato": "Resolvidos no primeiro contato"}),
        (("Resolução no primeiro contato", taxa(numerador, denominador)), ("Numerador / denominador", f"{numerador} / {denominador}"),
         ("Reabertos na janela", numero_br(reabertos)), ("Elegíveis em observação", numero_br((elegiveis & ~madura).sum()))),
        "Resolução no primeiro contato por cliente",
        "A taxa exige elegibilidade e janela de observação encerrada. Conta solução no instante da primeira resposta, "
        "com ausência de reabertura dentro da janela contratual. Os demais elegíveis ficam em observação.", "chamados", resumo,
    )


def _recorrencia(dados: pd.DataFrame, depois: pd.Timestamp) -> PainelOperacao:
    incidentes = dados.loc[dados["natureza"].eq("Incidente")].copy()
    campos = ["cliente_ficticio", "ativo_ti_id", "ativo", "sistema", "unidade", "categoria"]
    resumo = incidentes.groupby(campos, as_index=False).agg(
        ocorrencias=("chamado_id", "size"), usuarios_impactados_eventos=("usuarios_afetados", "sum"),
    ).loc[lambda d: d["ocorrencias"].ge(2)]
    detalhe = incidentes.merge(resumo[campos], on=campos, validate="many_to_one")
    detalhe["data_fim_impacto"] = detalhe["data_restabelecimento"].fillna(depois)
    indisponiveis = detalhe.dropna(subset=["data_inicio_indisponibilidade"])
    horas = []
    for chaves, grupo in indisponiveis.groupby(campos):
        intervalo = grupo[["data_inicio_indisponibilidade", "data_fim_impacto"]].itertuples(index=False, name=None)
        horas.append((*chaves, round(_duracao_uniao(intervalo) / 60, 2)))
    resumo = resumo.merge(pd.DataFrame(horas, columns=[*campos, "horas_indisponiveis"]), on=campos, how="left", validate="one_to_one")
    resumo["horas_indisponiveis"] = resumo["horas_indisponiveis"].fillna(0)
    resumo = resumo.sort_values(["usuarios_impactados_eventos", "horas_indisponiveis", "ocorrencias"], ascending=False)
    top = resumo.head(10).assign(grupo=lambda d: d["ativo_ti_id"] + " · " + d["categoria"])
    campos_detalhe = ["chamado_id", *campos, "data_abertura", "impacto", "usuarios_afetados",
                      "data_inicio_indisponibilidade", "data_restabelecimento"]
    return PainelOperacao(
        resumo.drop(columns="ativo_ti_id"),
        series(top, "grupo", {"usuarios_impactados_eventos": "Usuários afetados por ocorrência"}),
        (("Grupos recorrentes", numero_br(len(resumo))), ("Incidentes recorrentes", numero_br(resumo["ocorrencias"].sum())),
         ("Usuários afetados (soma)", numero_br(resumo["usuarios_impactados_eventos"].sum())),
         ("Indisponibilidade por grupo (h)", numero_br(resumo["horas_indisponiveis"].sum(), 1))),
        "Grupos recorrentes com maior impacto em usuários",
        "Grupo recorrente tem ao menos dois incidentes de mesma categoria por ativo, sistema e unidade. "
        "A soma de usuários é por ocorrência. Dentro de cada grupo, períodos sobrepostos de indisponibilidade contam uma vez.",
        "usuários", detalhe[campos_detalhe].sort_values("data_abertura", ascending=False),
    )


def _franquia(base: Base, cadastro: pd.DataFrame, inicio: pd.Timestamp, corte: pd.Timestamp) -> PainelOperacao:
    primeiro_mes = inicio.to_period("M").to_timestamp()
    ultimo_mes = corte.to_period("M").to_timestamp()
    chaves = ["sla_ti_id", "competencia"]
    franquias = base["Franquias_Suporte_TI"].loc[lambda f: f["competencia"].between(primeiro_mes, ultimo_mes)].merge(
        cadastro[["sla_ti_id", "cliente_ficticio", "contrato_id"]], on="sla_ti_id", validate="many_to_one",
    )
    vinculo = base["Chamados_TI"][["chamado_id", "ativo_ti_id"]].merge(
        base["Ativos_Suporte_TI"][["ativo_ti_id", "sla_ti_id"]], on="ativo_ti_id", validate="many_to_one",
    )
    dados = janela(base["Atendimentos_TI"], "data_atendimento", primeiro_mes, corte + UM_DIA)
    dados["competencia"] = dados["data_atendimento"].dt.to_period("M").dt.to_timestamp()
    dados = dados.merge(
        vinculo, on="chamado_id", validate="many_to_one",
    ).merge(franquias, on=chaves, validate="many_to_one")
    dados = dados.sort_values(["data_atendimento", "atendimento_ti_id"])
    depois_lancamento = dados.groupby(chaves)["minutos_registrados"].cumsum()
    antes_lancamento = depois_lancamento - dados["minutos_registrados"]
    franquia = dados["minutos_contratados"]
    dados["minutos_excedentes"] = (depois_lancamento - franquia).clip(lower=0) - (antes_lancamento - franquia).clip(lower=0)
    fim_competencia = (dados["competencia"] + pd.offsets.MonthEnd()).clip(upper=corte)
    aprovada = dados["data_aprovacao_excedente"].lt(fim_competencia + UM_DIA)
    dados["data_aprovacao_excedente"] = dados["data_aprovacao_excedente"].where(aprovada)
    dados["minutos_pendentes"] = dados["minutos_excedentes"].where(~aprovada, 0)
    medidas = ["minutos_registrados", "minutos_excedentes", "minutos_pendentes"]
    resumo = franquias.merge(dados.groupby(chaves)[medidas].sum(), on=chaves, how="left", validate="one_to_one")
    resumo[medidas] = resumo[medidas].fillna(0)
    resumo["horas_contratadas"] = resumo["minutos_contratados"] / 60
    resumo["horas_consumidas"] = resumo["minutos_registrados"] / 60
    fim_competencia = (resumo["competencia"] + pd.offsets.MonthEnd()).clip(upper=corte)
    resumo["horas_projetadas"] = (resumo["horas_consumidas"] * fim_competencia.dt.days_in_month / fim_competencia.dt.day).round(2)
    resumo["horas_saldo_projetado"] = (resumo["horas_contratadas"] - resumo["horas_projetadas"]).round(2)
    resumo["horas_excedentes_pendentes"] = resumo["minutos_pendentes"] / 60
    campos = ["competencia", "contrato_id", "cliente_ficticio", "horas_contratadas", "horas_consumidas", "horas_projetadas",
              "horas_saldo_projetado", "horas_excedentes_pendentes"]
    detalhe = dados.loc[dados["minutos_pendentes"].gt(0),
                        ["competencia", "atendimento_ti_id", "chamado_id", "contrato_id", "cliente_ficticio", "data_atendimento",
                         "minutos_registrados", "minutos_excedentes", "minutos_pendentes"]]
    return PainelOperacao(
        resumo[campos].sort_values("horas_saldo_projetado"),
        series(resumo, "cliente_ficticio", {"horas_contratadas": "Contratadas", "horas_consumidas": "Consumidas",
                                           "horas_projetadas": "Projeção no fim do mês"}),
        (("Horas contratadas", numero_br(resumo["horas_contratadas"].sum(), 1)),
         ("Horas consumidas", numero_br(resumo["horas_consumidas"].sum(), 1)),
         ("Saldo projetado (h)", numero_br(resumo["horas_saldo_projetado"].sum(), 1)),
         ("Horas excedentes a aprovar", numero_br(resumo["minutos_pendentes"].sum() / 60, 1))),
        "Franquia de suporte e projeção por cliente",
        "A projeção extrapola as horas consumidas pelo ritmo de dias corridos do mês até o corte. "
        "A franquia é apurada por contrato e competência, incluindo aprovações até o fechamento de cada mês ou data de corte.",
        "horas", detalhe,
    )


def construir_etapa_suporte(
    base: Base, codigo: str, inicio: date, fim: date, *, contrato_id: str | None = None,
    natureza: str | None = None, impacto: str | None = None, ativo_ti_id: str | None = None,
    categoria: str | None = None, situacao: str | None = None,
) -> PainelOperacao:
    de, ate = pd.Timestamp(inicio), pd.Timestamp(fim)
    if de > ate:
        raise ValueError("O início deve anteceder o fim.")
    cadastro = _cadastro_suporte(base, contrato_id)
    if codigo == "P080":
        return _franquia(base, cadastro, de, ate)
    depois = ate + UM_DIA
    dados = _chamados_no_corte(base, cadastro, de, depois)
    for coluna, filtro in [
        ("natureza", natureza), ("impacto", impacto), ("ativo_ti_id", ativo_ti_id),
        ("categoria", categoria), ("situacao", situacao),
    ]:
        if filtro:
            dados = dados.loc[dados[coluna].eq(filtro)]
    if codigo == "P077":
        return _sla(base, dados, depois)
    if codigo == "P078":
        return _primeiro_contato(dados, depois)
    if codigo == "P079":
        return _recorrencia(dados, depois)
    if codigo == "P076":
        return _central(dados)
    raise KeyError(f"Etapa de suporte desconhecida: {codigo}")
