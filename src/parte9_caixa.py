"""Conciliação de medições, títulos e caixa por data de posição."""

import pandas as pd

from src.configuracao import PERIODO_INICIO
from src.formatadores import moeda_br, numero_br
from src.painel_etapas import Base, PainelOperacao, series, janela

UM_DIA = pd.Timedelta(days=1)


def parametro_fin(base: Base, chave: str) -> float:
    return float(base["Parametros_Fin"].set_index("parametro_fin").at[chave, "valor"])


def _clientes(base: Base) -> pd.DataFrame:
    return base["Contratos"][["contrato_id", "cliente_ficticio"]]


def executado_a_faturar(
    base: Base, inicio: pd.Timestamp, corte: pd.Timestamp, contrato_id: str | None = None,
) -> PainelOperacao:
    dados = janela(base["Medicoes_Fin"], "data_execucao", inicio, corte + UM_DIA)
    if contrato_id:
        dados = dados.loc[dados["contrato_id"].eq(contrato_id)].copy()
    notas = base["Itens_Notas_Fin"].merge(
        base["Titulos_Receber"][["titulo_id", "data_emissao"]], on="titulo_id", validate="many_to_one",
    )
    notas = notas.loc[notas["data_emissao"].le(corte) & notas["medicao_fin_id"].isin(dados["medicao_fin_id"])]
    por_item = notas.groupby("medicao_fin_id")["valor_faturado"].sum()
    aprovadas = dados["data_aprovacao"].le(corte)
    dados["data_aprovacao"] = dados["data_aprovacao"].where(aprovadas)
    dados["valor_aprovado"] = dados["valor_aprovado"].where(aprovadas, 0)
    dados["valor_faturado"] = dados["medicao_fin_id"].map(por_item).fillna(0)
    dados["valor_liberado"] = (dados["valor_aprovado"] - dados["valor_faturado"]).round(2)
    dados["valor_pendente_aprovacao"] = (dados["valor_executado"] - dados["valor_aprovado"]).round(2)
    dados = dados.merge(_clientes(base), on="contrato_id", validate="many_to_one")
    campos = ["medicao_fin_id", "os_id", "contrato_id", "cliente_ficticio", "item_medicao", "data_execucao",
              "data_aprovacao", "valor_executado", "valor_aprovado", "valor_faturado", "valor_liberado",
              "valor_pendente_aprovacao"]
    detalhe = notas.merge(dados[["medicao_fin_id", "os_id", "contrato_id"]], on="medicao_fin_id", validate="many_to_one")
    return PainelOperacao(
        dados[campos].sort_values(["valor_liberado", "valor_pendente_aprovacao"], ascending=False),
        series(dados, "contrato_id", {"valor_liberado": "Liberado para faturar", "valor_pendente_aprovacao": "Aguardando aprovação"}),
        (("Serviços executados", moeda_br(dados["valor_executado"].sum())),
         ("Faturado no corte", moeda_br(dados["valor_faturado"].sum())),
         ("Liberado para faturar", moeda_br(dados["valor_liberado"].sum())),
         ("Aguardando aprovação", moeda_br(dados["valor_pendente_aprovacao"].sum()))),
        "Faturamento pendente por contrato",
        "Seleciona itens pela data de execução. O valor liberado é o aprovado até o corte menos as notas já emitidas. "
        "O saldo em aprovação é a parcela executada ainda sem aprovação.", "R$", detalhe.sort_values("data_emissao"),
    )


def posicao_titulos(base: Base, corte: pd.Timestamp) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Aplica baixas conhecidas e a última renegociação de cada título."""
    dados = base["Titulos_Receber"].loc[lambda t: t["data_emissao"].le(corte)].copy()
    eventos = base["Eventos_Receber"].loc[lambda e: e["data_evento"].le(corte) & e["titulo_id"].isin(dados["titulo_id"])].copy()
    baixas = eventos.groupby(["titulo_id", "tipo"])["valor_evento"].sum().unstack(fill_value=0)
    dados["valor_pago"] = dados["titulo_id"].map(baixas.get("Pagamento", pd.Series(dtype=float))).fillna(0)
    dados["valor_credito"] = dados["titulo_id"].map(baixas.get("Crédito", pd.Series(dtype=float))).fillna(0)
    atual = eventos.loc[eventos["tipo"].eq("Renegociação")].sort_values(["data_evento", "evento_receber_id"]).drop_duplicates(
        "titulo_id", keep="last",
    ).set_index("titulo_id")
    dados["renegociado"] = dados["titulo_id"].isin(atual.index)
    dados = dados.merge(atual[["data_novo_vencimento"]], on="titulo_id", how="left", validate="one_to_one")
    dados["data_vencimento_atual"] = dados["data_novo_vencimento"].fillna(dados["data_vencimento_original"])
    dados["valor_aberto"] = (dados["valor_titulo"] - dados["valor_pago"] - dados["valor_credito"]).round(2)
    return dados, eventos


def contas_a_receber(base: Base, corte: pd.Timestamp, contrato_id: str | None = None) -> PainelOperacao:
    posicao, eventos = posicao_titulos(base, corte)
    dados = posicao.loc[posicao["valor_aberto"].gt(0)].copy()
    if contrato_id:
        dados = dados.loc[dados["cliente_referencia_id"].eq(contrato_id)].copy()
    dias = (corte - dados["data_vencimento_atual"]).dt.days
    dados["dias_atraso"] = dias.clip(lower=0)
    dados["faixa_vencimento"] = pd.cut(
        dias, [-float("inf"), -1, 0, 15, 30, 60, float("inf")],
        labels=["A vencer", "Vence no corte", "1 a 15 dias", "16 a 30 dias", "31 a 60 dias", "Mais de 60 dias"],
    ).astype("str")
    vencido = dados["dias_atraso"].gt(0)
    campos = ["titulo_id", "contraparte", "origem", "data_emissao", "data_vencimento_original", "data_vencimento_atual",
              "dias_atraso", "faixa_vencimento", "valor_titulo", "valor_pago", "valor_credito", "valor_aberto", "renegociado"]
    detalhe = eventos.loc[eventos["titulo_id"].isin(dados["titulo_id"])].sort_values(["titulo_id", "data_evento"])
    return PainelOperacao(
        dados[campos].sort_values(["dias_atraso", "valor_aberto"], ascending=False),
        series(dados.sort_values("data_vencimento_atual", ascending=False), "faixa_vencimento", {"valor_aberto": "Saldo em aberto"}),
        (("Saldo efetivamente aberto", moeda_br(dados["valor_aberto"].sum())),
         ("Saldo vencido", moeda_br(dados.loc[vencido, "valor_aberto"].sum())),
         ("Saldo a vencer ou no dia", moeda_br(dados.loc[~vencido, "valor_aberto"].sum())),
         ("Títulos renegociados", numero_br(dados["renegociado"].sum()))),
        "Saldo a receber por faixa de vencimento",
        "Subtrai pagamentos e créditos já ocorridos. A última renegociação conhecida altera o vencimento do saldo "
        "remanescente no mesmo título. A coluna de atraso conta dias corridos após o vencimento vigente.", "R$", detalhe,
    )


def caixa_realizado(base: Base, inicio: pd.Timestamp, corte: pd.Timestamp) -> tuple[float, float]:
    eventos = janela(base["Eventos_Receber"], "data_evento", inicio, corte + UM_DIA)
    entradas = eventos.loc[eventos["tipo"].eq("Pagamento"), "valor_evento"].sum()
    saidas = janela(base["Saidas_Fin"], "data_pagamento", inicio, corte + UM_DIA)["valor_saida"].sum()
    return round(float(entradas), 2), round(float(saidas), 2)


def fluxo_de_caixa(base: Base, corte: pd.Timestamp, semanas: int) -> PainelOperacao:
    if semanas < 1 or semanas > 16:
        raise ValueError("Selecione entre 1 e 16 semanas.")
    abertura = parametro_fin(base, "saldo_caixa_abertura")
    piso = parametro_fin(base, "piso_caixa")
    realizadas_entrada, realizadas_saida = caixa_realizado(base, pd.Timestamp(PERIODO_INICIO), corte)
    saldo_inicial = round(abertura + realizadas_entrada - realizadas_saida, 2)
    inicio = corte + UM_DIA
    periodos = pd.period_range(inicio, periods=semanas, freq="W-SUN")
    horizonte = periodos[-1].end_time.normalize()
    titulos, _ = posicao_titulos(base, corte)
    a_receber = titulos.loc[titulos["valor_aberto"].gt(0),
                           ["titulo_id", "contraparte", "origem", "data_vencimento_atual", "valor_aberto"]].rename(
        columns={"titulo_id": "identificador", "contraparte": "referencia", "origem": "categoria",
                 "data_vencimento_atual": "data_vencimento", "valor_aberto": "valor"},
    ).assign(tipo="Entrada")
    saidas = base["Saidas_Fin"].loc[lambda d: d["data_compromisso"].le(corte)
                                   & (d["data_pagamento"].isna() | d["data_pagamento"].gt(corte))]
    a_pagar = saidas[["saida_fin_id", "referencia", "categoria", "data_vencimento", "valor_saida"]].rename(
        columns={"saida_fin_id": "identificador", "valor_saida": "valor"},
    ).assign(tipo="Saída")
    compromissos = pd.concat([a_receber, a_pagar], ignore_index=True)
    compromissos["data_projetada"] = compromissos["data_vencimento"].clip(lower=inicio)
    compromissos = compromissos.loc[compromissos["data_projetada"].le(horizonte)].copy()
    compromissos["semana"] = compromissos["data_projetada"].dt.to_period("W-SUN")
    agrupado = compromissos.groupby(["semana", "tipo"])["valor"].sum().unstack(fill_value=0)
    totais = agrupado.reindex(index=periodos, columns=["Entrada", "Saída"], fill_value=0).fillna(0)
    dados = pd.DataFrame({
        "inicio_semana": periodos.start_time,
        "fim_semana": periodos.end_time.normalize(), "valor_entradas": totais["Entrada"].to_numpy(),
        "valor_saidas": totais["Saída"].to_numpy(),
    })
    dados["inicio_semana"] = dados["inicio_semana"].clip(lower=inicio)
    dados["valor_variacao_caixa"] = (dados["valor_entradas"] - dados["valor_saidas"]).round(2)
    dados["valor_saldo_projetado"] = (saldo_inicial + dados["valor_variacao_caixa"].cumsum()).round(2)
    dados["valor_piso"] = piso
    insuficiente = dados.loc[dados["valor_saldo_projetado"].lt(piso), "fim_semana"]
    primeira = insuficiente.min().strftime("%d/%m/%Y") if not insuficiente.empty else "Nenhuma no horizonte"
    return PainelOperacao(
        dados, series(dados, "fim_semana", {"valor_saldo_projetado": "Saldo projetado", "valor_piso": "Piso de caixa"}),
        (("Saldo na data de posição", moeda_br(saldo_inicial)), ("Menor saldo projetado", moeda_br(dados["valor_saldo_projetado"].min())),
         ("Primeira semana insuficiente", primeira), ("Saldo no fim do horizonte", moeda_br(dados["valor_saldo_projetado"].iloc[-1]))),
        "Saldo semanal projetado e piso de caixa",
        "A posição soma pagamentos de clientes e saídas realizadas ao saldo inicial fictício. A projeção usa os "
        "compromissos conhecidos no corte. Vencidos em aberto são alocados na primeira semana a partir do dia seguinte.",
        "R$", compromissos.drop(columns="semana").rename(columns={"valor": "valor_previsto"}).sort_values(["data_projetada", "tipo"]),
    )
