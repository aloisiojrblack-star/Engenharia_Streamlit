"""Integração entre o diário de estoque e os fatos da Parte 7."""

from collections.abc import Callable

import pandas as pd

from src.configuracao import PERIODO_FIM, PERIODO_INICIO
from src.parte7_estoque import Base, construir_etapa_parte7


CHAVES_ESTOQUE = {
    "Itens_Estoque": "item_id", "Depositos": "deposito_id", "Posicoes_Estoque": "posicao_id",
    "Movimentos_Estoque": "movimento_id", "Vendas_Varejo": "venda_estoque_id", "Reservas_Estoque": "reserva_id",
    "Pedidos_Estoque": "pedido_estoque_id", "Requisicoes_OS": "requisicao_id", "Custodia_Ferramentas": "custodia_id",
    "Cotacoes_Compra": "cotacao_id", "Contagens_Estoque": "contagem_id",
}


def validar_estoque(base: Base, adicionar: Callable[[str, bool, str], None]) -> None:
    posicoes = base["Posicoes_Estoque"]
    itens = base["Itens_Estoque"].set_index("item_id")
    movimentos = base["Movimentos_Estoque"]
    por_posicao = posicoes.set_index("posicao_id")["item_id"].map(itens["finalidade"])
    adicionar("Cadastro de estoque consistente", (
        posicoes["item_id"].isin(itens.index).all()
        and posicoes["deposito_id"].isin(base["Depositos"]["deposito_id"]).all()
        and not posicoes.duplicated(["item_id", "deposito_id"]).any()
        and posicoes[["saldo_inicial", "estoque_seguranca"]].ge(0).all().all()
        and posicoes["prazo_reposicao_dias"].gt(0).all()
        and itens["custo_unitario"].gt(0).all()
    ), "Posição única por item e depósito e premissas positivas")
    dias = movimentos.groupby(["posicao_id", "data_movimento"], as_index=False)["quantidade"].sum()
    saldos = dias["posicao_id"].map(posicoes.set_index("posicao_id")["saldo_inicial"]) + dias.groupby("posicao_id")["quantidade"].cumsum()
    adicionar("Livro de estoque com saldos físicos válidos", (
        movimentos["posicao_id"].isin(posicoes["posicao_id"]).all()
        and movimentos["data_movimento"].between(pd.Timestamp(PERIODO_INICIO), pd.Timestamp(PERIODO_FIM)).all()
        and movimentos["quantidade"].ne(0).all()
        and saldos.ge(0).all()
    ), "Saldo ao fim de cada dia, inclusive dias com devolução e ajuste")

    vendas = base["Vendas_Varejo"]
    pedidos = base["Pedidos_Estoque"]
    requisicoes = base["Requisicoes_OS"]
    reservas = base["Reservas_Estoque"]
    adicionar("Quantidades de varejo, pedidos e requisições reconciliadas", (
        vendas["posicao_id"].map(por_posicao).eq("Venda").all()
        and vendas["quantidade_devolvida"].between(0, vendas["quantidade_vendida"]).all()
        and vendas["desconto_pct"].between(0, 1).all()
        and pedidos["quantidade_recebida"].between(0, pedidos["quantidade_pedida"]).all()
        and pedidos["quantidade_devolvida"].between(0, pedidos["quantidade_recebida"]).all()
        and pedidos["fornecedor_id"].isin(base["Fornecedores"]["fornecedor_id"]).all()
        and pedidos["data_prometida"].ge(pedidos["data_pedido"]).all()
        and reservas["posicao_id"].isin(por_posicao.index).all()
        and reservas["quantidade_reservada"].gt(0).all()
        and (reservas["data_liberacao"].isna() | reservas["data_liberacao"].ge(reservas["data_reserva"])).all()
        and requisicoes["posicao_id"].map(por_posicao).eq("Consumo em serviço").all()
        and requisicoes["os_id"].isin(base["Ordens_Servico"]["os_id"]).all()
        and requisicoes["quantidade_devolvida"].between(0, requisicoes["quantidade_consumida"]).all()
        and requisicoes["quantidade_consumida"].between(0, requisicoes["quantidade_separada"]).all()
        and requisicoes["quantidade_separada"].between(0, requisicoes["quantidade_solicitada"]).all()
    ), "Entregas, devoluções, reservas e estágios de materiais por OS")
    cotacoes = base["Cotacoes_Compra"]
    demanda = cotacoes.groupby("solicitacao")[["posicao_id", "quantidade_necessaria"]].nunique()
    adicionar("Cotações comparáveis por solicitação", (
        cotacoes["posicao_id"].isin(por_posicao.index).all()
        and cotacoes["fornecedor_id"].isin(base["Fornecedores"]["fornecedor_id"]).all()
        and cotacoes[["quantidade_necessaria", "unidades_embalagem", "quantidade_minima_embalagens", "valor_embalagem"]].gt(0).all().all()
        and cotacoes["valor_frete"].ge(0).all()
        and demanda.eq(1).all().all()
    ), "Uma demanda e um item por solicitação; tamanhos e preços válidos")
    custodia = base["Custodia_Ferramentas"].sort_values("data_retirada")
    proxima_retirada = custodia.groupby("posicao_id")["data_retirada"].shift(-1)
    adicionar("Custódia rastreável", (
        custodia["posicao_id"].map(por_posicao).eq("Empréstimo").all()
        and custodia["obra_id"].isin(base["Obras"]["obra_id"]).all()
        and custodia["os_id"].isin(base["Ordens_Servico"]["os_id"]).all()
        and custodia["colaborador_id"].isin(base["Colaboradores"]["colaborador_id"]).all()
        and custodia["data_retorno_previsto"].ge(custodia["data_retirada"]).all()
        and (proxima_retirada.isna() | proxima_retirada.ge(custodia["data_devolucao"])).all()
    ), "Ferramenta, responsável, obra e OS cadastrados, sem empréstimos sobrepostos")

    fatos = (
        (vendas, "venda_estoque_id", "data_venda", -vendas["quantidade_vendida"], "Venda"),
        (vendas, "venda_estoque_id", "data_devolucao", vendas["quantidade_devolvida"], "Devolução de cliente"),
        (pedidos, "pedido_estoque_id", "data_recebimento", pedidos["quantidade_recebida"], "Recebimento de compra"),
        (pedidos, "pedido_estoque_id", "data_devolucao", -pedidos["quantidade_devolvida"], "Devolução ao fornecedor"),
        (requisicoes, "requisicao_id", "data_consumo", -requisicoes["quantidade_consumida"], "Consumo em OS"),
        (requisicoes, "requisicao_id", "data_devolucao", requisicoes["quantidade_devolvida"], "Devolução de OS"),
        (custodia, "custodia_id", "data_retirada", -1, "Empréstimo"),
        (custodia, "custodia_id", "data_devolucao", 1, "Retorno de ferramenta"),
    )
    colunas = ["referencia", "posicao_id", "data_movimento", "quantidade", "tipo_movimento"]
    gerados = []
    for dados, chave, data, quantidade, tipo in fatos:
        quadro = dados[[chave, "posicao_id", data]].rename(columns={chave: "referencia", data: "data_movimento"})
        quadro["quantidade"] = quantidade
        quadro["tipo_movimento"] = tipo
        gerados.append(quadro.loc[quadro["data_movimento"].notna() & quadro["quantidade"].ne(0), colunas])
    operacionais = movimentos.loc[movimentos["tipo_movimento"].ne("Ajuste aprovado"), colunas]
    esperado = pd.concat(gerados).sort_values(colunas).reset_index(drop=True)
    observado = operacionais.sort_values(colunas).reset_index(drop=True)
    adicionar("Movimentos de estoque conciliados com os fatos", esperado.equals(observado),
              "Uma movimentação por fato, posição, dia e quantidade")

    contagens = base["Contagens_Estoque"]
    aprovados = construir_etapa_parte7(base, "P070", PERIODO_INICIO, PERIODO_FIM).detalhe
    ajustes = movimentos.loc[movimentos["tipo_movimento"].eq("Ajuste aprovado")]
    esperado = aprovados.merge(contagens[["contagem_id", "posicao_id"]], on="contagem_id")[
        ["contagem_id", "posicao_id", "data_decisao", "ajuste_unidades"]
    ].set_index("contagem_id").sort_index()
    observado = ajustes.rename(columns={"referencia": "contagem_id", "data_movimento": "data_decisao", "quantidade": "ajuste_unidades"})[
        ["contagem_id", "posicao_id", "data_decisao", "ajuste_unidades"]
    ].set_index("contagem_id").sort_index()
    adicionar("Ajustes de inventário conciliados", (
        contagens["posicao_id"].isin(por_posicao.index).all()
        and contagens["quantidade_contada"].ge(0).all()
        and contagens["colaborador_id"].isin(base["Colaboradores"]["colaborador_id"]).all()
        and (contagens["data_decisao"].isna() | contagens["data_decisao"].gt(contagens["data_contagem"])).all()
        and esperado.equals(observado)
    ), "Somente divergências aprovadas geram ajuste, registrado na data da decisão")
