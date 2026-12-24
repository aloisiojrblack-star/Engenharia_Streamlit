"""Cenários de propostas, receitas e cortes comerciais."""

from datetime import date
from decimal import Decimal

import pandas as pd
import pytest

from src.configuracao import PERIODO_FIM, PERIODO_INICIO
from src.parte6_comercial import (
    ETAPAS_PARTE_6,
    apurar_comissoes,
    calcular_orcamento,
    construir_etapa_parte6,
    posicao_funil,
)


CORTE = date(2028, 3, 31)


def _painel(base, codigo, inicio=PERIODO_INICIO, fim=PERIODO_FIM, **filtros):
    return construir_etapa_parte6(base, codigo, inicio, fim, **filtros)


def test_dez_etapas_comerciais_e_cenario_sem_segmento(base_demo):
    assert list(ETAPAS_PARTE_6) == [f"P{n:03d}" for n in range(51, 61)]
    for codigo in ETAPAS_PARTE_6:
        painel = _painel(base_demo, codigo, data_corte=CORTE)
        assert not painel.registros.empty and not painel.grafico.empty, codigo
        if codigo not in {"P058", "P059"}:
            assert _painel(base_demo, codigo, segmento="Sem registros", data_corte=CORTE).registros.empty


def test_funil_e_conversao_respeitam_eventos_conhecidos(base_demo):
    oportunidades = base_demo["Oportunidades_Comerciais"]
    ganha = oportunidades[oportunidades["resultado"].eq("Ganha")].iloc[0]
    atual = posicao_funil(oportunidades, ganha.data_decisao).set_index("oportunidade_id")
    anterior = posicao_funil(oportunidades, ganha.data_decisao - pd.Timedelta(days=1)).set_index("oportunidade_id")
    assert anterior.at[ganha.oportunidade_id, "aberta"]
    assert pd.isna(anterior.at[ganha.oportunidade_id, "data_decisao"])
    assert atual.at[ganha.oportunidade_id, "etapa"] == "Ganha"
    painel = _painel(base_demo, "P052")
    contagem = painel.registros["situacao_proposta"].value_counts()
    esperada = contagem["Ganha"] / (contagem["Ganha"] + contagem["Perdida"])
    assert float(painel.indicadores[0][1][:-1].replace(",", ".")) / 100 == pytest.approx(esperada, abs=0.001)
    assert painel.detalhe["propostas_perdidas"].sum() == contagem["Perdida"]
    assert dict(_painel(base_demo, "P052", segmento="Sem registros").indicadores)["Conversão das decididas"] == "—"


def test_orcamento_com_desconto_prazo_de_pagamento_e_zero_de_receita():
    itens = pd.DataFrame({"quantidade": [1, 3], "custo_unitario": [50.00, 15.25]})
    resultado = calcular_orcamento(itens, Decimal("140.01"), Decimal("0.15"), 3)
    assert resultado.custo == Decimal("95.75")
    assert resultado.preco_liquido == Decimal("119.01")
    assert resultado.margem_valor == Decimal("23.26")
    assert sum(resultado.parcelas) == Decimal("119.01")
    assert calcular_orcamento(itens, 100, 1).margem_pct is None
    with pytest.raises(ValueError):
        calcular_orcamento(itens.assign(quantidade=-1), 100, 0.1)


def test_precisao_usa_foi_executado_e_categoria_de_quantidade(base_demo):
    painel = _painel(base_demo, "P054")
    execucao = base_demo["Execucao_Propostas"]
    dados = painel.registros
    assert set(dados["orcamento_id"]) == set(execucao["orcamento_id"])
    assert dados["horas_subestimadas"].eq(dados["horas_realizadas"].gt(dados["horas_orcadas"])).all()
    assert dados["viagens_subestimadas"].eq(dados["viagens_realizadas"].gt(dados["viagens_orcadas"])).all()


def test_comissao_usa_evento_pactuado_e_fecha_centavos_no_acumulado():
    parcelas = pd.DataFrame({
        "oportunidade_id": ["R1", "R1", "R2"], "parcela": [1, 2, 1],
        "valor_base": [100.01, 100.01, 200.0], "taxa_comissao_pct": [0.05, 0.05, 0.10],
        "evento_comissao": ["Faturamento", "Faturamento", "Recebimento"],
        "data_faturamento": pd.to_datetime(["2028-01-10", "2028-02-10", "2028-01-10"]),
        "data_recebimento": pd.to_datetime(["2028-01-12", "2028-03-10", "2028-02-20"]),
        "data_pagamento_comissao": pd.to_datetime(["2028-01-15", "2028-03-01", "2028-03-01"]),
        "valor_pago": [2.5, 5.0, 20.0],
    })
    antes = apurar_comissoes(parcelas, date(2028, 2, 12)).reset_index(drop=True)
    assert antes["valor_adquirido"].tolist() == [5.0, 5.0, 0.0]
    assert antes["valor_pago_corte"].tolist() == [2.5, 0.0, 0.0]
    assert antes["valor_a_receber"].sum() == pytest.approx(7.5)
    parcelas.loc[0:1, "valor_base"] = 0.10
    centavos = apurar_comissoes(parcelas.iloc[:2], date(2028, 2, 12))
    assert centavos["valor_previsto"].tolist() == [0.01, 0.0]


def test_representacao_mantem_valor_do_bem_separado_e_usa_comissao_na_previsao(base_demo):
    representacao = _painel(base_demo, "P055").registros
    assert representacao["categoria_bem"].nunique() == 4
    assert representacao["valor_negocio"].gt(representacao["valor_receita_empresa"]).all()
    previsao = _painel(base_demo, "P060", modalidade="Representação", data_corte=CORTE).registros
    assert not previsao.empty
    assert previsao["valor_ponderado"].le(previsao["valor_receita_empresa"]).all()


def test_intermediacao_so_reconhece_honorario_pendente_apos_concluir(base_demo):
    todas = _painel(base_demo, "P057").registros
    pendentes = _painel(base_demo, "P057", somente_pendentes=True).registros
    assert set(pendentes["intermediacao_id"]) == set(todas.loc[todas["valor_pendente"].gt(0), "intermediacao_id"])
    assert pendentes["data_conclusao"].notna().all()
    assert pendentes["situacao"].eq("Concluído · pendente").all()


def test_renovacao_e_venda_cruzada_mostram_evidencia(base_demo):
    renovacoes = _painel(base_demo, "P058", data_corte=CORTE).registros
    assert renovacoes["data_limite_contato"].eq(
        renovacoes["data_vencimento_ciclo"] - pd.to_timedelta(renovacoes["dias_aviso"], unit="D"),
    ).all()
    assert renovacoes["os_90_dias"].ge(renovacoes["os_fora_prazo"]).all()
    sinais = _painel(base_demo, "P059").registros
    assert set(sinais["tipo_oportunidade"]) == {"Manutenção de ativo instalado", "Suporte para locatário"}
    assert sinais["evidencia"].notna().all()
    locatarios = sinais[sinais["tipo_oportunidade"].eq("Suporte para locatário")]
    assert locatarios["os_suporte"].ge(2).all()
    assert locatarios["ordens_suporte_referencia"].str.split(", ").str.len().eq(2).all()


def test_previsao_nao_soma_funil_e_carteira_da_mesma_oportunidade(base_demo):
    painel = _painel(base_demo, "P060", inicio=date(2028, 4, 1), data_corte=CORTE)
    abertas = painel.registros
    assinadas = painel.detalhe
    assert not (set(abertas["oportunidade_id"]) & set(assinadas["oportunidade_id"]))
    assert assinadas["data_decisao"].le(pd.Timestamp(CORTE)).all()
    assert assinadas["data_programada"].gt(pd.Timestamp(CORTE)).all()
    assert abertas["valor_ponderado"].sum() == pytest.approx(
        (abertas["valor_receita_empresa"] * abertas["probabilidade_pct"]).round(2).sum(),
    )
    totais = painel.grafico.groupby("serie")["valor"].sum()
    assert totais["Carteira contratada"] == pytest.approx(assinadas["valor_carteira"].sum())
    assert totais["Funil ponderado"] == pytest.approx(abertas["valor_ponderado"].sum())
