"""Casos financeiros e conciliação de competência, títulos e caixa."""

from datetime import date

import pandas as pd
import pytest

from src.configuracao import PERIODO_FIM as ATE, PERIODO_INICIO as DE
from src.parte9_caixa import caixa_realizado, parametro_fin, posicao_titulos
from src.parte9_financas import (
    ATIVIDADES_MIX,
    ETAPAS_PARTE_9,
    PremissasCenario,
    comparar_anos_financeiros,
    construir_etapa_financas,
    decompor_orcamento,
    resultado_itens,
)


def _painel(base, codigo, inicio=DE, fim=ATE, **filtros):
    return construir_etapa_financas(base, codigo, inicio, fim, **filtros)


def test_dez_etapas_e_filtros_sem_dados(base_demo):
    assert list(ETAPAS_PARTE_9) == [f"P{i:03d}" for i in range(81, 91)]
    for codigo in ETAPAS_PARTE_9:
        painel = _painel(base_demo, codigo)
        assert not painel.registros.empty and not painel.grafico.empty, codigo
    for codigo in ("P081", "P082", "P083", "P084", "P087"):
        assert _painel(base_demo, codigo, contrato_id="Inexistente").registros.empty


def test_margem_contrato_reconcilia_receita_e_custos_permanecendo_aditiva(base_demo):
    painel = _painel(base_demo, "P081")
    d = painel.registros
    assert d["valor_receita_liquida"].tolist() == pytest.approx((d["valor_receita_bruta"] - d["valor_deducoes"]).tolist())
    assert d["valor_contribuicao"].tolist() == pytest.approx((d["valor_receita_liquida"] - d["valor_custos_variaveis"]).tolist())
    assert d["valor_contribuicao"].sum() == pytest.approx(painel.detalhe["valor_contribuicao"].sum())


def test_margem_por_segmento_filtra_resultado_e_lancamentos_juntos(base_demo):
    contratos = base_demo["Contratos"].set_index("contrato_id")
    segmento = contratos["segmento"].iloc[0]
    painel = _painel(base_demo, "P081", segmentos=[segmento])
    assert not painel.registros.empty
    assert painel.registros["segmento"].eq(segmento).all()
    assert painel.detalhe["contrato_id"].map(contratos["segmento"]).eq(segmento).all()


def test_comparacao_pareia_os_12_meses_e_concilia_margem_percentual(base_demo):
    quadro = comparar_anos_financeiros(base_demo).set_index(["indicador", "mes"])
    assert quadro.groupby(level="indicador").size().eq(12).all()
    dezembros = quadro.xs(12, level="mes")
    for ano in (2027, 2028):
        esperado = resultado_itens(base_demo, pd.Timestamp(ano, 12, 1), pd.Timestamp(ano, 12, 31))
        receita = esperado["valor_receita_liquida"].sum()
        margem = esperado["valor_contribuicao"].sum()
        valores = dezembros[f"valor_{ano}"]
        assert receita > 0
        assert valores["valor_receita_liquida"] == pytest.approx(receita)
        assert valores["margem_pct"] == pytest.approx(margem / receita)
    margem = dezembros.loc["margem_pct"]
    assert margem["variacao"] == pytest.approx(round(100 * (margem["valor_2028"] - margem["valor_2027"]), 2))
    custos = quadro.loc["valor_custos_variaveis"]
    assert custos.loc[custos["variacao"].gt(0), "situacao"].eq("Piorou").all()
    assert custos.loc[custos["variacao"].lt(0), "situacao"].eq("Melhorou").all()
    vazio = comparar_anos_financeiros(base_demo, contrato_id="Inexistente")
    assert vazio["variacao_pct"].isna().all()
    assert vazio.loc[vazio["indicador"].eq("margem_pct"), "situacao"].eq("Sem base").all()


def test_cliente_cresce_em_receita_com_queda_de_contribuicao(base_demo):
    painel = _painel(base_demo, "P082", inicio=date(2028, 7, 1), fim=date(2028, 9, 30))
    dados = painel.registros
    assert dados["alerta"].any()
    assert dados["alerta"].eq(dados["valor_variacao_receita"].gt(0) & dados["valor_variacao_contribuicao"].lt(0)).all()
    assert dados[["valor_servicos", "valor_vendas", "valor_locacao", "valor_comissoes"]].sum().sum() == pytest.approx(
        dados["valor_receita_liquida"].sum(),
    )
    assert _painel(base_demo, "P082").registros["valor_receita_anterior"].isna().all()


def test_faturamento_por_item_preserva_execucao_aprovacao_e_corte(base_demo):
    painel = _painel(base_demo, "P083")
    d = painel.registros
    assert (d["valor_faturado"] + d["valor_liberado"] + d["valor_pendente_aprovacao"]).tolist() == pytest.approx(d["valor_executado"].tolist())
    assert painel.detalhe["valor_faturado"].sum() == pytest.approx(d["valor_faturado"].sum())
    medida = d.loc[d["data_aprovacao"].notna() & d["valor_faturado"].gt(0)].iloc[0]
    antes = (medida["data_aprovacao"] - pd.Timedelta(days=1)).date()
    visivel = _painel(base_demo, "P083", fim=antes).registros.set_index("medicao_fin_id").loc[medida["medicao_fin_id"]]
    assert visivel["valor_aprovado"] == visivel["valor_faturado"] == 0
    assert visivel["valor_pendente_aprovacao"] == visivel["valor_executado"]


def test_receber_renegociacao_muda_vencimento_sem_duplicar_saldo(base_demo):
    evento = base_demo["Eventos_Receber"].loc[lambda e: e["tipo"].eq("Renegociação")].iloc[0]
    corte = evento["data_evento"]
    antes, _ = posicao_titulos(base_demo, corte - pd.Timedelta(days=1))
    depois, _ = posicao_titulos(base_demo, corte)
    a = antes.set_index("titulo_id").loc[evento["titulo_id"]]
    b = depois.set_index("titulo_id").loc[evento["titulo_id"]]
    assert b["data_vencimento_atual"] == evento["data_novo_vencimento"]
    assert a["data_vencimento_atual"] != b["data_vencimento_atual"]
    assert b["valor_aberto"] == a["valor_aberto"]
    abertas = _painel(base_demo, "P084").registros
    assert abertas["valor_aberto"].gt(0).all()
    assert abertas["valor_aberto"].tolist() == pytest.approx((abertas["valor_titulo"] - abertas["valor_pago"] - abertas["valor_credito"]).tolist())
    assert (abertas["valor_pago"].gt(0) & abertas["valor_aberto"].gt(0)).any()
    assert abertas["valor_credito"].gt(0).any()


def test_caixa_fecha_semana_e_aponta_primeira_insuficiencia(base_demo):
    painel = _painel(base_demo, "P085", semanas=8)
    dados = painel.registros
    entradas, saidas = caixa_realizado(base_demo, pd.Timestamp(DE), pd.Timestamp(ATE))
    abertura = parametro_fin(base_demo, "saldo_caixa_abertura") + entradas - saidas
    assert abertura > 0
    assert dados["valor_saldo_projetado"].tolist() == pytest.approx(
        (abertura + (dados["valor_entradas"] - dados["valor_saidas"]).cumsum()).tolist(),
    )
    assert len(dados) == 8
    primeira = dados.loc[dados["valor_saldo_projetado"].lt(dados["valor_piso"]), "fim_semana"].iloc[0]
    assert dict(painel.indicadores)["Primeira semana insuficiente"] == primeira.strftime("%d/%m/%Y")
    originais = painel.detalhe.loc[painel.detalhe["data_vencimento"].le(pd.Timestamp(ATE))]
    assert originais["data_projetada"].eq(pd.Timestamp(ATE) + pd.Timedelta(days=1)).all()


def test_margem_por_hora_usa_razao_de_totais_para_a_equipe(base_demo):
    equipe = base_demo["Equipes"].iloc[0]["equipe_id"]
    painel = _painel(base_demo, "P086", equipe=equipe)
    d = painel.registros
    assert d["equipe"].nunique() == 1
    ativas = d.loc[d["horas_tecnicas"].gt(0)]
    assert ativas["valor_margem_por_hora"].tolist() == pytest.approx(
        (ativas["valor_contribuicao"] / ativas["horas_tecnicas"]).round(2).tolist(),
    )


def test_mobilizacao_simula_agrupamento_sem_incluir_diarias_na_economia(base_demo):
    total = _painel(base_demo, "P087", agrupamento=1).detalhe
    sem = _painel(base_demo, "P087", agrupamento=0).registros
    assert total["valor_economia_simulada"].gt(0).any()
    assert total.loc[total["atendimentos"].eq(1), "valor_economia_simulada"].eq(0).all()
    assert sem["valor_base"].tolist() == pytest.approx(sem["valor_simulado"].tolist())


def test_equilibrio_usa_mix_atual_e_pesos_relativos(base_demo):
    normal = _painel(base_demo, "P088")
    assert normal.registros["mix_pct"].sum() == pytest.approx(1)
    varejo = _painel(base_demo, "P088", pesos=dict(zip(ATIVIDADES_MIX, [0, 30, 0])))
    linha = varejo.registros.set_index("atividade_mix").loc["Comércio"]
    assert linha["mix_pct"] == 1
    assert linha["contribuicao_ponderada_pct"] == pytest.approx(linha["margem_pct"])
    with pytest.raises(ValueError):
        _painel(base_demo, "P088", pesos=dict.fromkeys(ATIVIDADES_MIX, 0))


def test_cenario_encadeia_preco_custo_e_caixa_em_bases_distintas(base_demo):
    inicio = date(2028, 4, 1)
    padrao = _painel(base_demo, "P089", inicio).registros.set_index("medida")
    assert padrao["valor_variacao"].eq(0).all()
    ajuste = PremissasCenario(preco=0.10, materiais=0.20, horas_extras=0.10, recebimento=0.6, pagamento=0.4)
    painel = _painel(base_demo, "P089", inicio, cenario=ajuste)
    d = painel.registros.set_index("medida")
    grupos = painel.detalhe.set_index("origem")
    esperado = resultado_itens(base_demo, pd.Timestamp(inicio), pd.Timestamp(ATE))
    esperado = esperado.loc[esperado["origem"].ne("Comissão")]
    assert d.at["Receita líquida", "valor_variacao"] == pytest.approx(esperado["valor_receita_liquida"].sum() * 0.10, abs=0.5)
    assert grupos.at["Comissão", "valor_receita_simulada"] == grupos.at["Comissão", "valor_receita_liquida"]
    custo_extra = (grupos["valor_custos_simulados"] - grupos["valor_custos_variaveis"]).sum()
    assert d.at["Caixa líquido", "valor_variacao"] == pytest.approx(d.at["Receita líquida", "valor_variacao"] * 0.6 - custo_extra * 0.4, abs=0.01)


def test_desvio_de_preco_quantidade_escopo_e_sem_base():
    dados = pd.DataFrame({
        "natureza_desvio": ["Comparável", "Mudança de escopo", "Sem base unitária"],
        "valor_previsto": [100, 25, 140], "valor_realizado": [132, 60, 120],
        "quantidade_prevista": [10, None, None], "quantidade_realizada": [12, None, None],
    })
    desvio = decompor_orcamento(dados)
    assert desvio["valor_desvio_preco"].tolist() == [12, 0, 0]
    assert desvio["valor_desvio_quantidade"].tolist() == [20, 0, 0]
    assert desvio["valor_desvio_escopo"].tolist() == [0, 35, 0]
    assert desvio["valor_desvio_sem_base"].tolist() == [0, 0, -20]
