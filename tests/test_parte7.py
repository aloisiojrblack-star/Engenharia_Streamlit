"""Conciliações da Parte 7 e cenários de corte."""

from datetime import timedelta

import pandas as pd
import pytest

from src.configuracao import PERIODO_FIM as ATE, PERIODO_INICIO as DE
from src.parte7_estoque import ETAPAS_PARTE_7, construir_etapa_parte7, normalizar_cotacoes, saldo_em


def _painel(base, codigo, inicio=DE, fim=ATE, **filtros):
    return construir_etapa_parte7(base, codigo, inicio, fim, **filtros)


def test_dez_etapas_e_filtros_vazios(base_demo):
    assert list(ETAPAS_PARTE_7) == [f"P{i:03d}" for i in range(61, 71)]
    for codigo in ETAPAS_PARTE_7:
        painel = _painel(base_demo, codigo)
        assert not painel.registros.empty and not painel.grafico.empty, codigo
        assert _painel(base_demo, codigo, deposito="Inexistente").registros.empty


def test_varejo_registra_devolucao_no_dia_da_ocorrencia(base_demo):
    venda = base_demo["Vendas_Varejo"].dropna(subset=["data_devolucao"]).iloc[0]
    dia = venda["data_devolucao"].date()
    painel = _painel(base_demo, "P061", dia, dia)
    evento = painel.registros.loc[painel.registros["venda_estoque_id"].eq(venda["venda_estoque_id"])].iloc[0]
    assert evento["tipo"] == "Devolução"
    assert evento["quantidade_vendida"] == 0
    assert evento["valor_venda_liquida"] == -round(venda["quantidade_devolvida"] * venda["valor_unitario_venda"] * (1 - venda["desconto_pct"]), 2)
    assert painel.detalhe["valor_margem"].sum() == pytest.approx(painel.registros["valor_margem"].sum())


def test_estoque_usa_saldo_do_dia_e_reserva_vigente(base_demo):
    tabela = _painel(base_demo, "P062", fim=ATE, deposito="DP01").registros.set_index("item_id")
    posicoes = base_demo["Posicoes_Estoque"].query("deposito_id == 'DP01'")
    linha = posicoes.loc[posicoes["item_id"].eq("SKU001")].iloc[0]
    movimentos = base_demo["Movimentos_Estoque"].loc[lambda m: m["posicao_id"].eq(linha["posicao_id"])]
    saldo = linha["saldo_inicial"] + movimentos.loc[movimentos["data_movimento"].le(pd.Timestamp(ATE)), "quantidade"].sum()
    assert tabela.at["SKU001", "saldo_fisico"] == saldo
    assert tabela.at["SKU001", "quantidade_reservada"] == 2
    assert tabela.at["SKU001", "saldo_disponivel"] == max(saldo - 2, 0)


def test_reposicao_prioriza_ruptura_antes_da_entrega(base_demo):
    painel = _painel(base_demo, "P063", deposito="DP01")
    critico = painel.registros.iloc[0]
    assert critico["situacao"] == "Ruptura projetada"
    assert pd.Timestamp(ATE) <= critico["data_ruptura"] < critico["data_proxima_entrega"]
    assert critico["saldo_minimo_projetado"] < 0
    assert critico["quantidade_em_pedido"] > 0


def test_curva_abc_e_giro_preservam_criticidade_e_capital_parado(base_demo):
    abc = _painel(base_demo, "P064").registros
    assert abc["participacao_pct"].sum() == pytest.approx(1)
    assert abc.loc[abc["classe_abc"].eq("A"), "participacao_pct"].sum() >= 0.80
    assert abc.loc[abc["classe_abc"].isin(["C", "Sem saída líquida"]), "critico"].any()
    giro = _painel(base_demo, "P065").registros
    parado = giro.loc[giro["valor_parado"].gt(0)]
    assert not parado.empty and parado["sem_movimento"].all()
    assert parado["valor_parado"].sum() == pytest.approx(parado["valor_estoque_final"].sum())
    medidos = giro.loc[giro["valor_estoque_medio"].gt(0)]
    assert medidos["giro_vezes"].tolist() == pytest.approx((medidos["custo_saidas"] / medidos["valor_estoque_medio"]).tolist())


def test_proxima_os_mostra_atraso_devolucao_e_bloqueio(base_demo):
    painel = _painel(base_demo, "P066")
    seguintes = painel.detalhe
    assert seguintes["data_necessidade"].ge(pd.Timestamp(ATE)).all()
    assert seguintes["referencia"].isin(base_demo["Ordens_Servico"]["os_id"]).all()
    assert set(seguintes["situacao_proximo_servico"]) == {
        "Retorno em atraso ou após o serviço", "Bloqueada por avaria", "Depende de retorno a tempo",
    }


def test_requisicao_repassa_custo_liquido_ao_contrato_correto(base_demo):
    painel = _painel(base_demo, "P067")
    dados = painel.registros
    assert dados["consumo_liquido"].eq(dados["quantidade_consumida"] - dados["quantidade_devolvida"]).all()
    assert dados["custo_consumo"].eq((dados["consumo_liquido"] * dados["custo_unitario"]).round(2)).all()
    assert dados["contrato_id"].eq(dados["os_id"].map(base_demo["Ordens_Servico"].set_index("os_id")["contrato_id"])).all()
    assert painel.detalhe["custo_consumo"].sum() == pytest.approx(dados["custo_consumo"].sum())


def test_cotacao_respeita_embalagem_lote_minimo_e_custo_posto():
    dados = pd.DataFrame({
        "solicitacao": ["CT1", "CT1"], "fornecedor_id": ["F1", "F2"],
        "quantidade_necessaria": [17, 17], "unidades_embalagem": [6, 1],
        "quantidade_minima_embalagens": [4, 1], "valor_embalagem": [30, 8],
        "valor_frete": [12, 0], "prazo_entrega_dias": [5, 7],
    })
    cotacoes = normalizar_cotacoes(dados)
    caixa = cotacoes.iloc[0]
    assert caixa["fornecedor_id"] == "F1"
    assert caixa["unidades_compradas"] == 24
    assert caixa["unidades_excedentes"] == 7
    assert caixa["valor_posto"] == 132
    assert caixa["valor_unitario_posto"] == 5.50


def test_otif_inclui_atrasos_e_concilia_ocorrencias(base_demo):
    painel = _painel(base_demo, "P069")
    falhas = painel.detalhe
    assert (~falhas["otif"] | falhas["quantidade_devolvida"].gt(0)).all()
    total = painel.registros
    assert total["pedidos_otif"].sum() + (~falhas["otif"]).sum() == total["pedidos"].sum()
    atrasado = falhas.loc[falhas["data_recebimento"].gt(falhas["data_prometida"])].iloc[0]
    corte = atrasado["data_prometida"].date()
    posicao = _painel(base_demo, "P069", fim=corte).detalhe.set_index("pedido_estoque_id")
    assert pd.isna(posicao.at[atrasado["pedido_estoque_id"], "data_recebimento"])
    assert not posicao.at[atrasado["pedido_estoque_id"], "otif"]


def test_inventario_aplica_ajuste_uma_vez_e_na_data_da_decisao(base_demo):
    inteiro = _painel(base_demo, "P070")
    aprovado = inteiro.detalhe.iloc[0]
    decisao = aprovado["data_decisao"]
    antes = _painel(base_demo, "P070", fim=(decisao - timedelta(days=1)).date()).registros.set_index("contagem_id")
    assert antes.at[aprovado["contagem_id"], "situacao"] == "Pendente"
    assert antes.at[aprovado["contagem_id"], "valor_ajuste_aprovado"] == 0
    movimentos = base_demo["Movimentos_Estoque"]
    ajuste = movimentos.loc[movimentos["referencia"].eq(aprovado["contagem_id"])]
    assert ajuste["data_movimento"].tolist() == [decisao]
    assert ajuste["quantidade"].tolist() == [aprovado["ajuste_unidades"]]
    posicao = base_demo["Posicoes_Estoque"].loc[lambda p: p["posicao_id"].eq(ajuste.iloc[0]["posicao_id"])]
    sem_ajuste = movimentos.loc[movimentos["referencia"].ne(aprovado["contagem_id"])]
    assert (saldo_em(posicao, movimentos, decisao) - saldo_em(posicao, sem_ajuste, decisao)).item() == aprovado["ajuste_unidades"]
