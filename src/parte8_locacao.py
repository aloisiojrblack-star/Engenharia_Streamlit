"""Planejamento, disponibilidade e custos para locação sem operador."""

from datetime import date

import pandas as pd

from src.configuracao import PERIODO_FIM
from src.formatadores import moeda_br, numero_br
from src.parte8_comum import Base, PainelOperacao, janela, series, taxa

UM_DIA = pd.Timedelta(days=1)


def _reservas(base: Base, corte: pd.Timestamp) -> pd.DataFrame:
    dados = base["Reservas_Locacao"].loc[lambda r: r["data_solicitacao"].le(corte)].copy()
    dados["confirmada"] = dados["data_confirmacao"].le(corte)
    return dados


def intervalos_frota(base: Base, corte: pd.Timestamp, *, incluir_propostas: bool = False) -> pd.DataFrame:
    """Intervalos bloqueados [início, fim), com a informação conhecida no corte."""
    reservas = _reservas(base, corte)
    reservas = reservas.loc[reservas["confirmada"] | incluir_propostas]
    reservas = reservas.assign(situacao=reservas["confirmada"].map({True: "Confirmada", False: "Em análise"}))
    locacao = reservas[["frota_id", "locacao_id", "data_preparo", "data_liberacao", "situacao"]].rename(
        columns={"locacao_id": "referencia", "data_preparo": "inicio", "data_liberacao": "fim"},
    )
    paradas = base["Paradas_Frota"].loc[lambda p: p["data_registro"].le(corte)]
    manutencao = paradas[["frota_id", "parada_frota_id", "data_inicio", "data_fim"]].rename(
        columns={"parada_frota_id": "referencia", "data_inicio": "inicio", "data_fim": "fim"},
    ).assign(situacao="Manutenção")
    return pd.concat([locacao, manutencao], ignore_index=True).sort_values(["frota_id", "inicio", "fim"])


def detectar_conflitos(intervalos: pd.DataFrame) -> pd.DataFrame:
    cruzados = intervalos.merge(intervalos, on="frota_id", suffixes=("", "_conflito"))
    return cruzados.loc[
        cruzados["referencia"].lt(cruzados["referencia_conflito"])
        & cruzados["inicio"].lt(cruzados["fim_conflito"])
        & cruzados["inicio_conflito"].lt(cruzados["fim"])
    ].copy()


def primeira_data_livre(intervalos: pd.DataFrame, corte: pd.Timestamp) -> pd.Timestamp:
    """Avança sobre compromissos consecutivos até encontrar um dia aberto."""
    livre = corte
    for linha in intervalos.sort_values("inicio").itertuples(index=False):
        if linha.inicio > livre:
            break
        livre = max(livre, linha.fim)
    return livre


def simular_reserva(
    base: Base, frota_id: str, inicio: date, ultimo_dia: date, dias_preparo: int, dias_retorno: int,
    corte: date = PERIODO_FIM,
) -> tuple[pd.Timestamp, pd.Timestamp, pd.DataFrame]:
    """Avalia a janela total, inclusive entrega e retirada planejadas."""
    if inicio > ultimo_dia or dias_preparo < 0 or dias_retorno < 0:
        raise ValueError("Use datas em ordem e quantidades de dias não negativas.")
    bloqueio_inicio = pd.Timestamp(inicio) - pd.Timedelta(days=dias_preparo)
    bloqueio_fim = pd.Timestamp(ultimo_dia) + pd.Timedelta(days=1 + dias_retorno)
    entrada = base["Frota_Locacao"].set_index("frota_id")["data_entrada_frota"].get(frota_id, pd.NaT)
    if pd.isna(entrada) or bloqueio_inicio < entrada:
        raise ValueError("Selecione um equipamento e uma janela posterior à sua entrada na frota.")
    agenda = intervalos_frota(base, pd.Timestamp(corte), incluir_propostas=True)
    conflitos = agenda.loc[
        agenda["frota_id"].eq(frota_id) & agenda["inicio"].lt(bloqueio_fim) & agenda["fim"].gt(bloqueio_inicio)
    ]
    return bloqueio_inicio, bloqueio_fim, conflitos


def _dia_frota(base: Base, frota: pd.DataFrame, inicio: pd.Timestamp, fim: pd.Timestamp) -> pd.DataFrame:
    """Grade diária comum à ocupação e à conciliação financeira."""
    dias = pd.DataFrame({"data": pd.date_range(inicio, fim)})
    grade = frota.merge(dias, how="cross").loc[lambda d: d["data"].ge(d["data_entrada_frota"])].copy()
    grade["mes"] = grade["data"].dt.to_period("M").dt.to_timestamp()
    grade["situacao"] = "Disponível"
    grade["valor_receita"] = 0.0
    grade["valor_logistica"] = 0.0
    grade["valor_manutencao"] = 0.0
    grade["valor_depreciacao"] = grade["valor_depreciacao_mensal"] / grade["data"].dt.days_in_month

    reservas = _reservas(base, fim).loc[lambda r: r["confirmada"] & r["frota_id"].isin(frota["frota_id"])]
    for linha in reservas.itertuples(index=False):
        equipamento = grade["frota_id"].eq(linha.frota_id)
        data = grade["data"]
        preparo = equipamento & data.ge(linha.data_preparo) & data.lt(linha.data_entrega)
        transporte = equipamento & (
            (data.ge(linha.data_entrega) & data.lt(linha.data_inicio_locacao))
            | (data.ge(linha.data_fim_locacao) & data.lt(linha.data_liberacao))
        )
        locado = equipamento & data.ge(linha.data_inicio_locacao) & data.lt(linha.data_fim_locacao)
        grade.loc[preparo, "situacao"] = "Reservado"
        grade.loc[transporte, "situacao"] = "Em transporte"
        grade.loc[locado, "situacao"] = "Locado"
        grade.loc[locado, "valor_receita"] += linha.valor_diaria_contratada
        grade.loc[equipamento & data.eq(linha.data_entrega), "valor_logistica"] += linha.valor_logistica_ida
        grade.loc[equipamento & data.eq(linha.data_fim_locacao), "valor_logistica"] += linha.valor_logistica_volta

    paradas = base["Paradas_Frota"].loc[lambda p: p["data_registro"].le(fim) & p["frota_id"].isin(frota["frota_id"])]
    for linha in paradas.itertuples(index=False):
        ativa = grade["frota_id"].eq(linha.frota_id) & grade["data"].ge(linha.data_inicio) & grade["data"].lt(linha.data_fim)
        grade.loc[ativa, "situacao"] = "Em manutenção"
        grade.loc[ativa, "valor_manutencao"] += linha.valor_manutencao / (linha.data_fim - linha.data_inicio).days
    grade["dias_totais"] = 1
    grade["dias_locados"] = grade["situacao"].eq("Locado").astype(int)
    grade["dias_manutencao"] = grade["situacao"].eq("Em manutenção").astype(int)
    grade["dias_aptos"] = 1 - grade["dias_manutencao"]
    return grade


def _frota(base: Base, frota: pd.DataFrame, corte: pd.Timestamp) -> PainelOperacao:
    dados = _dia_frota(base, frota, corte, corte)
    bloqueios = intervalos_frota(base, corte)
    proximas = bloqueios.loc[bloqueios["inicio"].gt(corte) & bloqueios["situacao"].eq("Confirmada")].groupby("frota_id")["inicio"].min()
    dados = dados.merge(proximas.rename("data_proxima_reserva"), on="frota_id", how="left", validate="one_to_one")
    dados["data_proxima_livre"] = pd.to_datetime([
        primeira_data_livre(bloqueios.loc[bloqueios["frota_id"].eq(i)], corte) for i in dados["frota_id"]
    ])
    dados["equipamentos"] = 1
    contagem = dados["situacao"].value_counts()
    campos = ["frota_id", "equipamento", "familia", "base_operacional", "situacao", "data_proxima_livre", "data_proxima_reserva"]
    return PainelOperacao(
        dados[campos].sort_values(["situacao", "equipamento"]),
        series(dados, "situacao", {"equipamentos": "Equipamentos"}),
        (("Equipamentos ativos", numero_br(len(dados))), ("Disponíveis", numero_br(contagem.get("Disponível", 0))),
         ("Locados", numero_br(contagem.get("Locado", 0))), ("Em manutenção", numero_br(contagem.get("Em manutenção", 0)))),
        "Condição da frota na data de posição",
        "A condição usa o calendário conhecido na data de posição. A próxima data livre avança sobre compromissos "
        "confirmados e manutenção, até encontrar um dia livre no planejamento carregado.", "equipamentos",
    )


def _ocupacao(grade: pd.DataFrame) -> PainelOperacao:
    medidas = ["dias_totais", "dias_locados", "dias_manutencao", "dias_aptos"]
    dados = grade.groupby(["frota_id", "equipamento"], as_index=False)[medidas].sum()
    dados["ocupacao_pct"] = dados["dias_locados"] / dados["dias_aptos"].where(dados["dias_aptos"].gt(0))
    dados["manutencao_pct"] = dados["dias_manutencao"] / dados["dias_totais"]
    resumo = grade.groupby("mes", as_index=False)[medidas].sum()
    resumo["ocupacao_pct"] = resumo["dias_locados"] / resumo["dias_aptos"].where(resumo["dias_aptos"].gt(0))
    resumo["manutencao_pct"] = resumo["dias_manutencao"] / resumo["dias_totais"]
    return PainelOperacao(
        dados.sort_values("ocupacao_pct", ascending=False),
        series(resumo, "mes", {"ocupacao_pct": "Ocupação", "manutencao_pct": "Em manutenção"}),
        (("Dias locados", numero_br(dados["dias_locados"].sum())), ("Dias aptos", numero_br(dados["dias_aptos"].sum())),
         ("Ocupação", taxa(dados["dias_locados"].sum(), dados["dias_aptos"].sum())),
         ("Dias em manutenção", taxa(dados["dias_manutencao"].sum(), dados["dias_totais"].sum()))),
        "Ocupação e participação da manutenção por mês",
        "A ocupação usa dias locados sobre dias aptos. O denominador de dias aptos inclui preparo, transporte e dias "
        "livres e exclui manutenção. A manutenção usa todos os dias da frota ativa.", "%", resumo,
    )


def _agenda(base: Base, frota: pd.DataFrame, de: pd.Timestamp, ate: pd.Timestamp) -> PainelOperacao:
    observado = min(ate, pd.Timestamp(PERIODO_FIM))
    agenda = intervalos_frota(base, observado, incluir_propostas=True).merge(
        frota[["frota_id", "equipamento"]], on="frota_id", validate="many_to_one",
    )
    dados = agenda.loc[agenda["inicio"].le(ate) & agenda["fim"].gt(de)].copy()
    pares = detectar_conflitos(agenda)
    pares = pares.loc[
        pares[["inicio", "inicio_conflito"]].max(axis=1).le(ate)
        & pares[["fim", "fim_conflito"]].min(axis=1).gt(de)
    ]
    envolvidas = set(pares["referencia"]) | set(pares["referencia_conflito"])
    dados["conflito"] = dados["referencia"].isin(envolvidas)
    fases = _reservas(base, observado)[["locacao_id", "data_entrega", "data_inicio_locacao", "data_fim_locacao"]]
    dados = dados.merge(fases, left_on="referencia", right_on="locacao_id", how="left", validate="one_to_one")
    dados["rotulo"] = dados["equipamento"] + " · " + dados["referencia"]
    colunas = ["equipamento", "referencia", "situacao", "inicio", "data_entrega", "data_inicio_locacao",
               "data_fim_locacao", "fim", "conflito"]
    # O gráfico limita a quantidade de barras, com prioridade para conflitos.
    grafico = dados.sort_values(["conflito", "inicio"], ascending=[False, True]).head(14).copy()
    grafico["inicio"] = grafico["inicio"].clip(lower=de)
    grafico["fim"] = grafico["fim"].clip(upper=ate + UM_DIA)
    return PainelOperacao(
        dados[colunas].sort_values(["conflito", "inicio"], ascending=[False, True]),
        grafico[["rotulo", "inicio", "fim", "situacao", "conflito"]],
        (("Compromissos", numero_br(len(dados))), ("Pares sobrepostos", numero_br(len(pares))),
         ("Equipamentos com conflito", numero_br(pares["frota_id"].nunique()))),
        "Primeiros compromissos do recorte, com conflitos em destaque",
        "A janela bloqueia desde o início do preparo até a liberação, excluindo o dia da liberação. "
        "Propostas, reservas confirmadas e manutenções entram na comparação. Os registros exibem o período inteiro.",
        "agenda",
        pares[["equipamento", "referencia", "situacao", "inicio", "fim", "referencia_conflito",
               "situacao_conflito", "inicio_conflito", "fim_conflito"]],
    )


def _vistoria(base: Base, frota: pd.DataFrame, inicio: pd.Timestamp, fim: pd.Timestamp) -> PainelOperacao:
    locacoes = base["Reservas_Locacao"][["locacao_id", "frota_id", "contrato_id"]].merge(
        frota[["frota_id", "equipamento"]], on="frota_id", validate="many_to_one",
    ).merge(base["Contratos"][["contrato_id", "cliente_ficticio"]], on="contrato_id", validate="many_to_one")
    dados = janela(base["Vistorias_Locacao"], "data_vistoria", inicio, fim + UM_DIA).merge(
        locacoes, on="locacao_id", validate="one_to_one",
    )
    dados["horas_uso"] = dados["horimetro_retorno"] - dados["horimetro_saida"]
    dados["acessorios_faltantes"] = dados["acessorios_saida"] - dados["acessorios_retorno"]
    avaria = dados["valor_avaria_estimado"].gt(0)
    decidida = dados["data_decisao"].le(fim)
    dados["data_decisao"] = dados["data_decisao"].where(decidida)
    dados["situacao_avaria"] = dados["decisao_avaria"].where(decidida, "Aguardando aprovação").where(avaria, "Sem avaria")
    dados["vistoria"] = 1
    colunas = ["vistoria_frota_id", "locacao_id", "equipamento", "cliente_ficticio", "data_vistoria", "condicao_saida",
               "condicao_retorno", "acessorios_saida", "acessorios_retorno", "acessorios_faltantes", "horimetro_saida",
               "horimetro_retorno", "horas_uso", "evidencia", "valor_avaria_estimado", "situacao_avaria", "data_decisao"]
    return PainelOperacao(
        dados[colunas].sort_values(["valor_avaria_estimado", "data_vistoria"], ascending=[False, False]),
        series(dados, "situacao_avaria", {"vistoria": "Vistorias"}),
        (("Devoluções vistoriadas", numero_br(len(dados))), ("Avarias para análise", numero_br(avaria.sum())),
         ("Estimativa pendente", moeda_br(dados.loc[dados["situacao_avaria"].eq("Aguardando aprovação"), "valor_avaria_estimado"].sum()))),
        "Situação das vistorias de devolução",
        "A vistoria compara saída e retorno. A ficha fictícia identifica a evidência. "
        "A situação mostra aprovações ou rejeições registradas até o fim do período.", "vistorias",
        dados.loc[avaria, colunas].sort_values("valor_avaria_estimado", ascending=False),
    )


def _rentabilidade(grade: pd.DataFrame) -> PainelOperacao:
    valores = ["valor_receita", "valor_manutencao", "valor_logistica", "valor_depreciacao"]
    medidas = [*valores, "dias_locados", "dias_aptos"]
    dados = grade.groupby(["mes", "frota_id", "equipamento"], as_index=False)[medidas].sum()
    dados[valores] = dados[valores].round(2)
    dados["valor_margem"] = (dados["valor_receita"] - dados[valores[1:]].sum(axis=1)).round(2)
    dados["margem_pct"] = dados["valor_margem"] / dados["valor_receita"].where(dados["valor_receita"].gt(0))
    dados["ocupacao_pct"] = dados["dias_locados"] / dados["dias_aptos"].where(dados["dias_aptos"].gt(0))
    resumo = dados.groupby(["frota_id", "equipamento"], as_index=False)[[*medidas, "valor_margem"]].sum()
    resumo["margem_pct"] = resumo["valor_margem"] / resumo["valor_receita"].where(resumo["valor_receita"].gt(0))
    resumo["ocupacao_pct"] = resumo["dias_locados"] / resumo["dias_aptos"].where(resumo["dias_aptos"].gt(0))
    return PainelOperacao(
        dados, series(dados, "mes", {"valor_receita": "Receita", "valor_margem": "Margem"}),
        (("Receita de locação", moeda_br(dados["valor_receita"].sum())), ("Custos diretos", moeda_br(dados[valores[1:]].sum().sum())),
         ("Margem", moeda_br(dados["valor_margem"].sum())),
         ("Ocupação", taxa(dados["dias_locados"].sum(), dados["dias_aptos"].sum()))),
        "Receita e margem mensal de locação",
        "Receita usa diárias do contrato. Logística entra na entrega e retirada. Manutenção é rateada pelos dias da "
        "parada. A depreciação mensal é proporcional aos dias ativos selecionados. "
        "Os valores por equipamento e mês são arredondados em centavos.",
        "R$", resumo.sort_values("valor_margem", ascending=False),
    )


def construir_etapa_locacao(
    base: Base, codigo: str, inicio: date, fim: date, *, familia: str | None = None, frota_id: str | None = None,
) -> PainelOperacao:
    de, ate = pd.Timestamp(inicio), pd.Timestamp(fim)
    if de > ate:
        raise ValueError("O início deve anteceder o fim.")
    frota = base["Frota_Locacao"]
    if familia:
        frota = frota.loc[frota["familia"].eq(familia)]
    if frota_id:
        frota = frota.loc[frota["frota_id"].eq(frota_id)]
    if codigo == "P071":
        return _frota(base, frota, ate)
    if codigo == "P073":
        return _agenda(base, frota, de, ate)
    if codigo == "P074":
        return _vistoria(base, frota, de, ate)
    grade = _dia_frota(base, frota, de, ate)
    return {"P072": _ocupacao, "P075": _rentabilidade}[codigo](grade)
