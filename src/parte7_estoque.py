"""Métricas de varejo, compras e estoque por período e data de posição."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Mapping

import pandas as pd

from src.configuracao import PERIODO_INICIO
from src.formatadores import moeda_br, numero_br, percentual_br
from src.roadmap_prompts import PROMPTS_ENGENHARIA


ETAPAS_PARTE_7 = {p.codigo: p for p in PROMPTS_ENGENHARIA if p.parte == 7}
SAIDAS_CONSUMO = {
    "Venda", "Devolução de cliente", "Consumo em OS", "Devolução de OS",
}
Base = Mapping[str, pd.DataFrame]


@dataclass(frozen=True)
class PainelEstoque:
    registros: pd.DataFrame
    grafico: pd.DataFrame
    indicadores: tuple[tuple[str, str], ...]
    titulo: str
    nota: str
    unidade: str = "R$"
    detalhe: pd.DataFrame | None = None


def _janela(dados: pd.DataFrame, coluna: str, inicio: pd.Timestamp, fim: pd.Timestamp) -> pd.DataFrame:
    return dados.loc[dados[coluna].between(inicio, fim)].copy()


def _grafico(dados: pd.DataFrame, grupo: str, medidas: dict[str, str]) -> pd.DataFrame:
    resumo = dados.groupby(grupo, as_index=False)[list(medidas)].sum()
    return resumo.rename(columns={grupo: "categoria", **medidas}).melt(
        id_vars="categoria", var_name="serie", value_name="valor",
    )


def _pct(n: float, d: float) -> str:
    return percentual_br(n / d) if d else "—"


def _fornecedores(base: Base, dados: pd.DataFrame) -> pd.DataFrame:
    nomes = base["Fornecedores"][["fornecedor_id", "razao_social_ficticia"]].rename(
        columns={"razao_social_ficticia": "fornecedor"},
    )
    return dados.merge(nomes, on="fornecedor_id", validate="many_to_one")


def saldo_em(posicoes: pd.DataFrame, movimentos: pd.DataFrame, corte: pd.Timestamp, *, inclusivo: bool = True) -> pd.Series:
    """Reconstrói o físico, somando o saldo inicial e os movimentos lançados."""
    datas = movimentos["data_movimento"]
    filtro = datas.le(corte) if inclusivo else datas.lt(corte)
    por_posicao = movimentos.loc[filtro].groupby("posicao_id")["quantidade"].sum()
    return posicoes["saldo_inicial"] + posicoes["posicao_id"].map(por_posicao).fillna(0).astype(int)


def _reservas_ativas(base: Base, corte: pd.Timestamp) -> pd.DataFrame:
    reservas = base["Reservas_Estoque"]
    return reservas.loc[
        reservas["data_reserva"].le(corte) & (reservas["data_liberacao"].isna() | reservas["data_liberacao"].gt(corte))
    ]


def _pendencias_tecnicas(custodia: pd.DataFrame, corte: pd.Timestamp) -> pd.Series:
    bloqueios = custodia["data_devolucao"].le(corte) & custodia["condicao_devolucao"].eq("Com avaria")
    return bloqueios & (custodia["data_liberacao_tecnica"].isna() | custodia["data_liberacao_tecnica"].gt(corte))


def _saldo(base: Base, posicoes: pd.DataFrame, corte: pd.Timestamp) -> pd.DataFrame:
    dados = posicoes.copy()
    dados["saldo_fisico"] = saldo_em(dados, base["Movimentos_Estoque"], corte)
    reservadas = _reservas_ativas(base, corte).groupby("posicao_id")["quantidade_reservada"].sum()
    custodia = base["Custodia_Ferramentas"]
    bloqueadas = custodia.loc[_pendencias_tecnicas(custodia, corte)].groupby("posicao_id").size()
    dados["quantidade_reservada"] = dados["posicao_id"].map(reservadas).fillna(0).astype(int)
    dados["quantidade_bloqueada"] = dados["posicao_id"].map(bloqueadas).fillna(0).astype(int)
    dados["saldo_liquido"] = dados["saldo_fisico"] - dados["quantidade_reservada"] - dados["quantidade_bloqueada"]
    dados["saldo_disponivel"] = dados["saldo_liquido"].clip(lower=0)
    dados["valor_saldo"] = (dados["saldo_fisico"] * dados["custo_unitario"]).round(2)
    return dados


def _varejo(base: Base, posicoes: pd.DataFrame, inicio: pd.Timestamp, fim: pd.Timestamp) -> PainelEstoque:
    vendas = base["Vendas_Varejo"].merge(posicoes, on="posicao_id", validate="many_to_one")
    vendidas = _janela(vendas, "data_venda", inicio, fim)
    devolvidas = _janela(vendas, "data_devolucao", inicio, fim)
    vendidas["quantidade_devolvida"] = 0
    devolvidas["quantidade_vendida"] = 0
    dados = pd.concat([vendidas.assign(tipo="Venda", data=vendidas["data_venda"]),
                       devolvidas.assign(tipo="Devolução", data=devolvidas["data_devolucao"])], ignore_index=True)
    dados["valor_vendas_brutas"] = (dados["quantidade_vendida"] * dados["valor_unitario_venda"]).round(2)
    dados["valor_descontos"] = (dados["valor_vendas_brutas"] * dados["desconto_pct"]).round(2)
    dados["valor_devolucoes"] = (
        (dados["quantidade_devolvida"] * dados["valor_unitario_venda"]).round(2) * (1 - dados["desconto_pct"])
    ).round(2)
    dados["valor_venda_liquida"] = (dados["valor_vendas_brutas"] - dados["valor_descontos"] - dados["valor_devolucoes"]).round(2)
    dados["unidades_liquidas"] = dados["quantidade_vendida"] - dados["quantidade_devolvida"]
    dados["custo_liquido"] = (dados["unidades_liquidas"] * dados["custo_unitario"]).round(2)
    dados["valor_margem"] = (dados["valor_venda_liquida"] - dados["custo_liquido"]).round(2)
    medidas = ["quantidade_vendida", "quantidade_devolvida", "unidades_liquidas", "valor_vendas_brutas",
               "valor_descontos", "valor_devolucoes", "valor_venda_liquida", "custo_liquido", "valor_margem"]
    resumo = dados.groupby(["deposito", "familia"], as_index=False)[medidas].sum()
    resumo["margem_pct"] = resumo["valor_margem"].div(resumo["valor_venda_liquida"].where(resumo["valor_venda_liquida"].ne(0)))
    dados["loja_familia"] = dados["deposito"] + " · " + dados["familia"]
    receita, margem = dados["valor_venda_liquida"].sum(), dados["valor_margem"].sum()
    return PainelEstoque(
        dados[["data", "tipo", "venda_estoque_id", "deposito", "familia", "item", *medidas]].sort_values("data"),
        _grafico(dados, "loja_familia", {"valor_venda_liquida": "Venda líquida", "valor_margem": "Margem"}),
        (("Venda líquida", moeda_br(receita)), ("Unidades líquidas", numero_br(dados["unidades_liquidas"].sum())),
         ("Devoluções", moeda_br(dados["valor_devolucoes"].sum())), ("Margem", _pct(margem, receita))),
        "Vendas líquidas e margem por loja e família",
        "Venda entra na data da venda. Devolução entra na data em que ocorreu pelo preço com desconto. "
        "Margem desconta o custo padrão das unidades líquidas.", detalhe=resumo,
    )


def _estoque_disponivel(base: Base, posicoes: pd.DataFrame, fim: pd.Timestamp) -> PainelEstoque:
    dados = _saldo(base, posicoes, fim)
    colunas = ["deposito", "item_id", "item", "familia", "finalidade", "saldo_fisico", "quantidade_reservada",
               "quantidade_bloqueada", "saldo_disponivel", "valor_saldo"]
    return PainelEstoque(
        dados[colunas].sort_values(["deposito", "item"]),
        _grafico(dados, "deposito", {"saldo_fisico": "Físico", "quantidade_reservada": "Reservado",
                                   "quantidade_bloqueada": "Bloqueado", "saldo_disponivel": "Disponível"}),
        (("Unidades físicas", numero_br(dados["saldo_fisico"].sum())),
         ("Unidades reservadas", numero_br(dados["quantidade_reservada"].sum())),
         ("Unidades disponíveis", numero_br(dados["saldo_disponivel"].sum()))),
        "Saldos por depósito", "Disponível é físico menos reservas ativas e ferramentas bloqueadas por avaria, "
        "com mínimo de zero. A ferramenta emprestada retorna ao físico quando devolvida.", "un",
    )


def _pedidos_no_corte(base: Base, posicoes: pd.DataFrame, corte: pd.Timestamp) -> pd.DataFrame:
    pedidos = base["Pedidos_Estoque"]
    dados = pedidos.loc[pedidos["data_pedido"].le(corte)].merge(posicoes, on="posicao_id", validate="many_to_one")
    recebida, devolvida = dados["data_recebimento"].le(corte), dados["data_devolucao"].le(corte)
    dados["quantidade_recebida"] = dados["quantidade_recebida"].where(recebida, 0)
    dados["quantidade_devolvida"] = dados["quantidade_devolvida"].where(devolvida, 0)
    dados["data_recebimento"] = dados["data_recebimento"].where(recebida)
    dados["data_devolucao"] = dados["data_devolucao"].where(devolvida)
    dados["quantidade_pendente"] = dados["quantidade_pedida"] - dados["quantidade_recebida"]
    return dados


def _reposicao(base: Base, posicoes: pd.DataFrame, corte: pd.Timestamp) -> PainelEstoque:
    dados = _saldo(base, posicoes.loc[posicoes["finalidade"].ne("Empréstimo")], corte)
    inicio = max(pd.Timestamp(PERIODO_INICIO), corte - pd.Timedelta(days=89))
    movimentos = _janela(base["Movimentos_Estoque"], "data_movimento", inicio, corte)
    consumo = -movimentos.loc[movimentos["tipo_movimento"].isin(SAIDAS_CONSUMO)].groupby("posicao_id")["quantidade"].sum()
    dados["consumo_diario"] = dados["posicao_id"].map(consumo).fillna(0).clip(lower=0) / ((corte - inicio).days + 1)
    pedidos = _pedidos_no_corte(base, posicoes, corte)
    abertos = pedidos.loc[pedidos["quantidade_pendente"].gt(0)]
    vencidos = abertos.loc[abertos["data_prometida"].le(corte)].groupby("posicao_id")["quantidade_pendente"].sum()
    futuros = abertos.loc[abertos["data_prometida"].gt(corte)]
    entregas = {k: g.groupby("data_prometida")["quantidade_pendente"].sum() for k, g in futuros.groupby("posicao_id")}
    linhas = []
    for linha in dados.itertuples(index=False):
        agenda = entregas.get(linha.posicao_id, pd.Series(dtype=int))
        datas = pd.date_range(corte, periods=linha.prazo_reposicao_dias + 1)
        saldo = linha.saldo_liquido + agenda.reindex(datas, fill_value=0).cumsum() - linha.consumo_diario * (datas - corte).days
        critico = saldo.lt(0)
        alerta = saldo.lt(linha.estoque_seguranca)
        linhas.append((
            agenda.index.min(), int(agenda.sum()), int(vencidos.get(linha.posicao_id, 0)), float(saldo.min()),
            datas[critico][0] if critico.any() else pd.NaT,
            "Ruptura projetada" if critico.any() else "Abaixo da segurança" if alerta.any() else "Coberto",
        ))
    dados[["data_proxima_entrega", "quantidade_em_pedido", "quantidade_atrasada", "saldo_minimo_projetado",
           "data_ruptura", "situacao"]] = pd.DataFrame(linhas, index=dados.index, columns=range(6))
    dados["data_proxima_entrega"] = pd.to_datetime(dados["data_proxima_entrega"])
    dados["data_ruptura"] = pd.to_datetime(dados["data_ruptura"])
    dados["consumo_diario"] = dados["consumo_diario"].round(2)
    dados["saldo_minimo_projetado"] = dados["saldo_minimo_projetado"].round(2)
    dados["itens"] = 1
    rupturas = dados["data_ruptura"].notna()
    colunas = ["deposito", "item", "critico", "situacao", "saldo_liquido", "consumo_diario", "estoque_seguranca",
               "prazo_reposicao_dias", "data_ruptura", "data_proxima_entrega", "quantidade_em_pedido",
               "quantidade_atrasada", "saldo_minimo_projetado"]
    return PainelEstoque(
        dados[colunas].sort_values(["data_ruptura", "saldo_minimo_projetado"]),
        _grafico(dados, "situacao", {"itens": "Posições"}),
        (("Ruptura projetada", numero_br(rupturas.sum())), ("Abaixo da segurança", numero_br(dados["situacao"].eq("Abaixo da segurança").sum())),
         ("Unidades com entrega atrasada", numero_br(dados["quantidade_atrasada"].sum()))),
        "Projeção de reposição por posição de estoque",
        "Usa a média líquida dos últimos 90 dias disponíveis. Projeta pelo prazo de reposição do item, "
        "com entregas futuras na data prometida. Pedidos vencidos ficam sinalizados e não sustentam a projeção.", "posições",
    )


def _saidas(base: Base, inicio: pd.Timestamp, fim: pd.Timestamp) -> pd.DataFrame:
    dados = _janela(base["Movimentos_Estoque"], "data_movimento", inicio, fim)
    return dados.loc[dados["tipo_movimento"].isin(SAIDAS_CONSUMO)]


def _abc(base: Base, posicoes: pd.DataFrame, corte: pd.Timestamp) -> PainelEstoque:
    inicio = corte + pd.Timedelta(days=1) - pd.DateOffset(months=12)
    saidas = _saidas(base, inicio, corte).groupby("posicao_id")["quantidade"].sum()
    dados = posicoes.copy()
    dados["valor_saida_anual"] = (-dados["posicao_id"].map(saidas).fillna(0) * dados["custo_unitario"]).round(2)
    campos = ["item_id", "item", "familia", "critico"]
    dados = dados.groupby(campos, as_index=False)["valor_saida_anual"].sum().sort_values(
        ["valor_saida_anual", "item_id"], ascending=[False, True],
    )
    valores = dados["valor_saida_anual"].clip(lower=0)
    total = valores.sum()
    anterior = (valores.cumsum() - valores) / total if total else valores
    dados["classe_abc"] = "A"
    dados.loc[anterior.ge(0.80), "classe_abc"] = "B"
    dados.loc[anterior.ge(0.95), "classe_abc"] = "C"
    dados.loc[valores.eq(0), "classe_abc"] = "Sem saída líquida"
    dados["participacao_pct"] = valores / total if total else 0.0
    dados["acumulado_pct"] = dados["participacao_pct"].cumsum()
    dados["valor_classificado"] = valores
    baixa_critica = dados["critico"] & dados["classe_abc"].isin(["C", "Sem saída líquida"])
    return PainelEstoque(
        dados.drop(columns="valor_classificado"),
        _grafico(dados, "classe_abc", {"valor_classificado": "Valor classificado"}),
        (("Valor classificado", moeda_br(total)), ("Itens classe A", numero_br(dados["classe_abc"].eq("A").sum())),
         ("Críticos classe C ou sem saída", numero_br(baixa_critica.sum()))),
        "Valor de venda e consumo a custo em até 12 meses",
        f"Janela de {max(inicio.date(), PERIODO_INICIO):%d/%m/%Y} a {corte:%d/%m/%Y}. "
        "Classe A até cruzar 80%, B até cruzar 95% e C para o restante. Criticidade tem classificação própria.",
    )


def _giro(base: Base, posicoes: pd.DataFrame, inicio: pd.Timestamp, fim: pd.Timestamp) -> PainelEstoque:
    dados = posicoes.copy()
    periodo = (fim - inicio).days + 1
    movimentos = _janela(base["Movimentos_Estoque"], "data_movimento", inicio, fim)
    movimentos["quantidade_dias"] = movimentos["quantidade"] * ((fim - movimentos["data_movimento"]).dt.days + 1)
    soma = movimentos.groupby("posicao_id")["quantidade_dias"].sum()
    inicial = saldo_em(dados, base["Movimentos_Estoque"], inicio, inclusivo=False)
    medio = inicial + dados["posicao_id"].map(soma).fillna(0) / periodo
    dados["valor_estoque_medio"] = (medio * dados["custo_unitario"]).round(2)
    dados["valor_estoque_final"] = (saldo_em(dados, base["Movimentos_Estoque"], fim) * dados["custo_unitario"]).round(2)
    saidas = movimentos.loc[movimentos["tipo_movimento"].isin(SAIDAS_CONSUMO)].groupby("posicao_id")["quantidade"].sum()
    dados["custo_saidas"] = (-dados["posicao_id"].map(saidas).fillna(0) * dados["custo_unitario"]).round(2)
    dados["sem_movimento"] = ~dados["posicao_id"].isin(movimentos["posicao_id"])
    dados["valor_parado"] = dados["valor_estoque_final"].where(dados["sem_movimento"], 0)
    dados["giro_vezes"] = dados["custo_saidas"].div(dados["valor_estoque_medio"].where(dados["valor_estoque_medio"].gt(0)))
    resumo = dados.groupby("familia", as_index=False)[["valor_estoque_medio", "valor_estoque_final", "custo_saidas", "valor_parado"]].sum()
    resumo["giro_vezes"] = resumo["custo_saidas"].div(resumo["valor_estoque_medio"].where(resumo["valor_estoque_medio"].gt(0)))
    custo, estoque = dados["custo_saidas"].sum(), dados["valor_estoque_medio"].sum()
    colunas = ["deposito", "item", "familia", "sem_movimento", "custo_saidas", "valor_estoque_medio",
               "valor_estoque_final", "giro_vezes", "valor_parado"]
    return PainelEstoque(
        dados[colunas].sort_values("valor_parado", ascending=False),
        _grafico(dados, "familia", {"valor_estoque_final": "Capital em estoque", "valor_parado": "Capital em estoque parado"}),
        (("Giro no período", f"{numero_br(custo / estoque, 2)}×" if estoque else "—"),
         ("Estoque médio", moeda_br(estoque)), ("Capital parado", moeda_br(dados["valor_parado"].sum()))),
        "Capital em estoque por família",
        "Giro é custo líquido de vendas e consumo dividido pelo estoque médio diário valorizado. "
        "O capital parado considera posições com saldo ao final e sem movimento na janela.", detalhe=resumo,
    )


def _ferramentas(base: Base, posicoes: pd.DataFrame, corte: pd.Timestamp) -> PainelEstoque:
    nominais = base["Colaboradores"][["colaborador_id", "nome_ficticio"]].rename(columns={"nome_ficticio": "responsavel"})
    saldos = _saldo(base, posicoes.loc[posicoes["finalidade"].eq("Empréstimo")], corte)
    dados = base["Custodia_Ferramentas"].merge(
        saldos[["posicao_id", "deposito", "item"]], on="posicao_id", validate="many_to_one",
    )
    dados = dados.loc[dados["data_retirada"].le(corte)].merge(
        nominais, on="colaborador_id", validate="many_to_one",
    ).merge(base["Obras"][["obra_id", "obra"]], on="obra_id", validate="many_to_one")
    devolvidas = dados["data_devolucao"].le(corte)
    dados["data_devolucao"] = dados["data_devolucao"].where(devolvidas)
    dados["condicao_devolucao"] = dados["condicao_devolucao"].where(devolvidas)
    dados["bloqueada"] = _pendencias_tecnicas(dados, corte)
    dados["em_custodia"] = ~devolvidas
    dados["situacao"] = "Devolvida"
    dados.loc[dados["bloqueada"], "situacao"] = "Bloqueada por avaria"
    dados.loc[dados["em_custodia"], "situacao"] = "Em custódia"
    dados.loc[dados["em_custodia"] & dados["data_retorno_previsto"].lt(corte), "situacao"] = "Retorno atrasado"
    ativas = dados.loc[dados["em_custodia"] | dados["bloqueada"]].sort_values("data_retirada").drop_duplicates("posicao_id", keep="last")

    reservas = _reservas_ativas(base, corte)
    reservas = reservas.loc[reservas["data_necessidade"].ge(corte)].sort_values("data_necessidade")
    proxima = reservas.drop_duplicates("posicao_id").merge(
        saldos[["posicao_id", "deposito", "item"]], on="posicao_id", validate="one_to_one",
    ).merge(
        ativas[["posicao_id", "data_retorno_previsto", "em_custodia", "bloqueada", "responsavel"]],
        on="posicao_id", how="left", validate="one_to_one",
    )
    previsivel = proxima["data_retorno_previsto"].between(corte, proxima["data_necessidade"])
    proxima["situacao_proximo_servico"] = "Disponível no corte"
    proxima.loc[proxima["em_custodia"].eq(True), "situacao_proximo_servico"] = "Retorno em atraso ou após o serviço"
    proxima.loc[proxima["em_custodia"].eq(True) & previsivel, "situacao_proximo_servico"] = "Depende de retorno a tempo"
    proxima.loc[proxima["bloqueada"].eq(True), "situacao_proximo_servico"] = "Bloqueada por avaria"
    risco = proxima["situacao_proximo_servico"].isin(["Retorno em atraso ou após o serviço", "Bloqueada por avaria"])
    condicionadas = proxima["situacao_proximo_servico"].eq("Depende de retorno a tempo")
    atual = saldos[["posicao_id", "item"]].merge(ativas[["posicao_id", "situacao"]], on="posicao_id", how="left", validate="one_to_one")
    atual["situacao"] = atual["situacao"].fillna("Na ferramentaria")
    atual["itens"] = 1
    campos = ["custodia_id", "item", "situacao", "responsavel", "obra", "os_id", "data_retirada",
              "data_retorno_previsto", "data_devolucao", "condicao_devolucao"]
    detalhe = ["item", "referencia", "data_necessidade", "situacao_proximo_servico", "responsavel", "data_retorno_previsto"]
    return PainelEstoque(
        dados[campos].sort_values("data_retirada", ascending=False),
        _grafico(atual, "situacao", {"itens": "Ferramentas"}),
        (("Emprestadas", numero_br(ativas["em_custodia"].sum())), ("Bloqueadas por avaria", numero_br(ativas["bloqueada"].sum())),
         ("Indisponíveis para a próxima OS", numero_br(risco.sum())), ("Dependem do retorno", numero_br(condicionadas.sum()))),
        "Situação das ferramentas na data de posição",
        "A próxima OS vem da reserva registrada até o corte. Pendências de retorno seguem a previsão da custódia. "
        "Ferramenta com avaria precisa de liberação técnica para voltar a ficar disponível.",
        "ferramentas", proxima[detalhe],
    )


def _requisicoes(base: Base, posicoes: pd.DataFrame, inicio: pd.Timestamp, fim: pd.Timestamp) -> PainelEstoque:
    ordens = base["Ordens_Servico"][["os_id", "contrato_id"]]
    dados = _janela(base["Requisicoes_OS"], "data_solicitacao", inicio, fim).merge(
        posicoes, on="posicao_id", validate="many_to_one",
    ).merge(ordens, on="os_id", validate="many_to_one").merge(
        base["Contratos"][["contrato_id", "cliente_ficticio"]], on="contrato_id", validate="many_to_one",
    )
    for data, quantidade in [
        ("data_separacao", "quantidade_separada"), ("data_consumo", "quantidade_consumida"),
        ("data_devolucao", "quantidade_devolvida"),
    ]:
        visivel = dados[data].le(fim)
        dados[data] = dados[data].where(visivel)
        dados[quantidade] = dados[quantidade].where(visivel, 0)
    dados["consumo_liquido"] = dados["quantidade_consumida"] - dados["quantidade_devolvida"]
    dados["custo_consumo"] = (dados["consumo_liquido"] * dados["custo_unitario"]).round(2)
    medidas = ["quantidade_solicitada", "quantidade_separada", "quantidade_consumida", "quantidade_devolvida",
               "consumo_liquido", "custo_consumo"]
    campos = ["requisicao_id", "os_id", "contrato_id", "cliente_ficticio", "item", "data_solicitacao",
              "data_separacao", "data_consumo", "data_devolucao", "custo_unitario", *medidas]
    resumo = dados.groupby(["contrato_id", "cliente_ficticio"], as_index=False)[medidas].sum()
    return PainelEstoque(
        dados[campos].sort_values("data_solicitacao", ascending=False),
        _grafico(dados, "contrato_id", {"custo_consumo": "Custo do consumo líquido"}),
        (("Requisições", numero_br(len(dados))), ("Unidades líquidas", numero_br(dados["consumo_liquido"].sum())),
         ("Custo líquido atribuído", moeda_br(dados["custo_consumo"].sum()))),
        "Custo de materiais requisitados por contrato",
        "Seleciona pela solicitação. O custo do contrato nesta visão usa consumo menos devoluções observadas até o fim "
        "da seleção, multiplicado pelo custo padrão. O detalhamento CSV permite conciliar por contrato.",
        detalhe=resumo,
    )


def normalizar_cotacoes(dados: pd.DataFrame) -> pd.DataFrame:
    """Normaliza a demanda, os mínimos e os preços usando a unidade base do item."""
    dados = dados.copy()
    dados["embalagens_compra"] = (
        (dados["quantidade_necessaria"] + dados["unidades_embalagem"] - 1) // dados["unidades_embalagem"]
    ).clip(lower=dados["quantidade_minima_embalagens"])
    dados["unidades_compradas"] = dados["embalagens_compra"] * dados["unidades_embalagem"]
    dados["unidades_excedentes"] = dados["unidades_compradas"] - dados["quantidade_necessaria"]
    dados["valor_posto"] = (dados["embalagens_compra"] * dados["valor_embalagem"] + dados["valor_frete"]).round(2)
    dados["valor_unitario_posto"] = (dados["valor_posto"] / dados["unidades_compradas"]).round(4)
    return dados.sort_values(["solicitacao", "valor_posto", "prazo_entrega_dias", "fornecedor_id"])


def _cotacoes(base: Base, posicoes: pd.DataFrame, inicio: pd.Timestamp, fim: pd.Timestamp, solicitacao: str | None) -> PainelEstoque:
    dados = _janela(base["Cotacoes_Compra"], "data_cotacao", inicio, fim).merge(posicoes, on="posicao_id", validate="many_to_one")
    if solicitacao is not None:
        dados = dados.loc[dados["solicitacao"].eq(solicitacao)]
    normalizado = normalizar_cotacoes(_fornecedores(base, dados))
    resumo = normalizado.groupby("solicitacao", as_index=False).agg(
        custo_menor=("valor_posto", "min"), custo_maior=("valor_posto", "max"),
    )
    resumo["diferenca_custo"] = (resumo["custo_maior"] - resumo["custo_menor"]).round(2)
    if solicitacao:
        grafico = _grafico(normalizado, "fornecedor", {"valor_posto": "Custo total entregue"})
        titulo = "Custo entregue por fornecedor"
    else:
        grafico = _grafico(resumo.nlargest(10, "diferenca_custo"), "solicitacao",
                           {"custo_menor": "Menor custo entregue", "custo_maior": "Maior custo entregue"})
        titulo = "Solicitações com maiores diferenças de custo"
    campos = ["solicitacao", "fornecedor", "item", "deposito", "data_cotacao", "embalagem", "unidades_embalagem",
              "quantidade_necessaria", "quantidade_minima_embalagens", "unidades_compradas", "unidades_excedentes",
              "valor_embalagem", "valor_frete", "valor_posto", "valor_unitario_posto", "prazo_entrega_dias", "prazo_pagamento_dias"]
    return PainelEstoque(
        normalizado[campos], grafico,
        (("Solicitações cotadas", numero_br(normalizado["solicitacao"].nunique())),
         ("Ofertas", numero_br(len(normalizado))), ("Maior diferença numa cotação", moeda_br(resumo["diferenca_custo"].max()) if len(resumo) else "—")),
        titulo, "Cumpre a demanda com embalagens inteiras e respeita o mínimo contratado. "
        "Custo entregue é o valor das embalagens mais frete. Compare também excedente, prazo e pagamento.",
    )


def _desempenho(base: Base, posicoes: pd.DataFrame, inicio: pd.Timestamp, fim: pd.Timestamp) -> PainelEstoque:
    dados = _fornecedores(base, _janela(_pedidos_no_corte(base, posicoes, fim), "data_prometida", inicio, fim))
    dados["no_prazo"] = dados["data_recebimento"].le(dados["data_prometida"])
    dados["completo"] = dados["quantidade_recebida"].ge(dados["quantidade_pedida"])
    dados["otif"] = dados["no_prazo"] & dados["completo"]
    dados["pedido"] = 1
    dados["com_devolucao"] = dados["quantidade_devolvida"].gt(0)
    resumo = dados.groupby("fornecedor", as_index=False)[
        ["pedido", "no_prazo", "completo", "otif", "com_devolucao", "quantidade_devolvida"]
    ].sum()
    resumo["otif_pct"] = resumo["otif"] / resumo["pedido"]
    resumo = resumo.rename(columns={"pedido": "pedidos", "otif": "pedidos_otif"})
    resumo["devolucoes_pct"] = resumo["com_devolucao"] / resumo["pedidos"]
    campos = ["pedido_estoque_id", "fornecedor", "item", "deposito", "data_prometida", "data_recebimento",
              "quantidade_pedida", "quantidade_recebida", "quantidade_devolvida", "data_devolucao", "no_prazo", "completo", "otif"]
    falhas = dados.loc[~dados["otif"] | dados["com_devolucao"], campos].sort_values("data_prometida")
    grafico = resumo.nsmallest(10, "otif_pct")[["fornecedor", "otif_pct", "devolucoes_pct"]].rename(
        columns={"fornecedor": "categoria", "otif_pct": "OTIF", "devolucoes_pct": "Pedidos com devolução"},
    ).melt(id_vars="categoria", var_name="serie", value_name="valor")
    return PainelEstoque(
        resumo.sort_values(["otif_pct", "pedidos"]), grafico,
        (("Pedidos com vencimento", numero_br(len(dados))), ("No prazo e completos", _pct(dados["otif"].sum(), len(dados))),
         ("Com devolução por qualidade", _pct(dados["com_devolucao"].sum(), len(dados)))),
        "Fornecedores com menor taxa de entrega no prazo e completa (OTIF)",
        "A taxa usa os pedidos com entrega prometida no período. Pedidos vencidos sem recebimento entram no denominador. "
        "Devoluções por qualidade observadas até o fim são apuradas separadamente.", "%", falhas,
    )


def _contagens(base: Base, posicoes: pd.DataFrame, inicio: pd.Timestamp, fim: pd.Timestamp) -> PainelEstoque:
    dados = _janela(base["Contagens_Estoque"], "data_contagem", inicio, fim).merge(posicoes, on="posicao_id", validate="many_to_one")
    movimento = base["Movimentos_Estoque"][["posicao_id", "data_movimento", "quantidade"]]
    conciliar = dados[["contagem_id", "posicao_id", "data_contagem"]].merge(movimento, on="posicao_id")
    valores = conciliar.loc[conciliar["data_movimento"].le(conciliar["data_contagem"])].groupby("contagem_id")["quantidade"].sum()
    dados["saldo_sistema"] = dados["saldo_inicial"] + dados["contagem_id"].map(valores).fillna(0).astype(int)
    dados["divergencia_unidades"] = dados["quantidade_contada"] - dados["saldo_sistema"]
    dados["valor_divergencia"] = (dados["divergencia_unidades"] * dados["custo_unitario"]).round(2)
    dados["valor_absoluto_divergencia"] = dados["valor_divergencia"].abs()
    decidida = dados["data_decisao"].le(fim)
    dados["data_decisao"] = dados["data_decisao"].where(decidida)
    dados["situacao"] = dados["resultado"].where(decidida, "Pendente")
    dados.loc[dados["divergencia_unidades"].eq(0), "situacao"] = "Sem divergência"
    dados["valor_ajuste_aprovado"] = dados["valor_divergencia"].where(dados["situacao"].eq("Aprovado"), 0)
    dados["ajuste_unidades"] = dados["divergencia_unidades"].where(dados["situacao"].eq("Aprovado"), 0)
    responsaveis = base["Colaboradores"][["colaborador_id", "nome_ficticio"]].rename(columns={"nome_ficticio": "responsavel"})
    dados = dados.merge(responsaveis, on="colaborador_id", validate="many_to_one")
    campos = ["contagem_id", "deposito", "item", "data_contagem", "saldo_sistema", "quantidade_contada", "custo_unitario",
              "divergencia_unidades", "valor_divergencia", "situacao", "data_decisao", "ajuste_unidades",
              "valor_ajuste_aprovado", "responsavel"]
    registros = dados.sort_values("valor_absoluto_divergencia", ascending=False)[campos]
    return PainelEstoque(
        registros, _grafico(dados, "deposito", {"valor_absoluto_divergencia": "Divergência absoluta"}),
        (("Contagens com divergência", numero_br(dados["divergencia_unidades"].ne(0).sum())),
         ("Divergência absoluta", moeda_br(dados["valor_absoluto_divergencia"].sum())),
         ("Ajuste líquido aprovado", moeda_br(dados["valor_ajuste_aprovado"].sum()))),
        "Divergência financeira por depósito",
        "A contagem usa o saldo do sistema no fim do dia contado. Uma decisão aprovada gera movimento na data da decisão. "
        "Divergência absoluta soma excessos e faltas em módulo para priorizar a conferência.",
        detalhe=registros.loc[registros["situacao"].eq("Aprovado")],
    )


def construir_etapa_parte7(
    base: Base, codigo: str, inicio: date, fim: date, *, deposito: str | None = None,
    familia: str | None = None, finalidade: str | None = None, solicitacao: str | None = None,
) -> PainelEstoque:
    de, ate = pd.Timestamp(inicio), pd.Timestamp(fim)
    if de > ate:
        raise ValueError("O início do período deve anteceder o fim.")
    posicoes = base["Posicoes_Estoque"].merge(
        base["Itens_Estoque"], on="item_id", validate="many_to_one",
    ).merge(base["Depositos"], on="deposito_id", validate="many_to_one")
    if deposito is not None:
        posicoes = posicoes.loc[posicoes["deposito_id"].eq(deposito)]
    if familia is not None:
        posicoes = posicoes.loc[posicoes["familia"].eq(familia)]
    if finalidade is not None:
        posicoes = posicoes.loc[posicoes["finalidade"].eq(finalidade)]
    if codigo == "P068":
        return _cotacoes(base, posicoes, de, ate, solicitacao)
    posicao_atual = {"P062": _estoque_disponivel, "P063": _reposicao, "P064": _abc, "P066": _ferramentas}
    if codigo in posicao_atual:
        return posicao_atual[codigo](base, posicoes, ate)
    por_periodo = {"P061": _varejo, "P065": _giro, "P067": _requisicoes, "P069": _desempenho, "P070": _contagens}
    return por_periodo[codigo](base, posicoes, de, ate)
