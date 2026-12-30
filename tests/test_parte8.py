"""Datas, conciliações e regras da Parte 8."""

from datetime import date

import pandas as pd
import pytest

from src.configuracao import PERIODO_FIM as ATE, PERIODO_INICIO as DE
from src.parte8_comum import ETAPAS_PARTE_8
from src.parte8_locacao import construir_etapa_locacao, simular_reserva
from src.parte8_suporte import CalendarioSLA, construir_etapa_suporte, minutos_sla


def test_etapas_e_selecoes_vazias(base_demo):
    assert list(ETAPAS_PARTE_8) == [f"P{i:03d}" for i in range(71, 81)]
    for i in range(71, 81):
        codigo = f"P{i:03d}"
        construir = construir_etapa_locacao if i <= 75 else construir_etapa_suporte
        filtros = {"familia": "Inexistente"} if i <= 75 else {"contrato_id": "Inexistente"}
        painel = construir(base_demo, codigo, DE, ATE)
        assert not painel.registros.empty and not painel.grafico.empty, codigo
        assert construir(base_demo, codigo, DE, ATE, **filtros).registros.empty


def test_frota_mostra_cinco_situacoes_e_proxima_livre(base_demo):
    frota = construir_etapa_locacao(base_demo, "P071", DE, ATE).registros
    assert set(frota["situacao"]) == {"Disponível", "Reservado", "Locado", "Em transporte", "Em manutenção"}
    assert frota.loc[frota["situacao"].eq("Disponível"), "data_proxima_livre"].eq(pd.Timestamp(ATE)).all()
    assert frota.loc[frota["situacao"].ne("Disponível"), "data_proxima_livre"].gt(pd.Timestamp(ATE)).all()
    assert frota["data_proxima_reserva"].notna().any()


def test_ocupacao_separa_do_total_de_dias_em_manutencao(base_demo):
    painel = construir_etapa_locacao(base_demo, "P072", DE, ATE)
    dados = painel.registros
    assert dados["dias_totais"].eq(dados["dias_aptos"] + dados["dias_manutencao"]).all()
    assert dados["dias_locados"].le(dados["dias_aptos"]).all()
    assert painel.detalhe["dias_locados"].sum() == dados["dias_locados"].sum()
    assert dados["ocupacao_pct"].tolist() == pytest.approx((dados["dias_locados"] / dados["dias_aptos"]).tolist())


def test_reserva_contigua_sem_conflito_ate_incluir_retorno(base_demo):
    data = date(2029, 1, 8)
    de, livre, janela = simular_reserva(base_demo, "FL001", data, data, 0, 0)
    assert (de.date(), livre.date()) == (data, date(2029, 1, 9))
    assert janela.empty
    _, _, conflitos = simular_reserva(base_demo, "FL001", data, data, 0, 1)
    assert conflitos["situacao"].tolist() == ["Confirmada"]
    reais = construir_etapa_locacao(base_demo, "P073", DE, ATE).detalhe
    assert (reais["situacao"].eq("Em análise") | reais["situacao_conflito"].eq("Em análise")).all()


def test_vistoria_oculta_aprovacao_futura_e_concilia_medidas(base_demo):
    v = construir_etapa_locacao(base_demo, "P074", DE, ATE).detalhe
    aprovada = v.loc[v["situacao_avaria"].eq("Aprovada")].iloc[0]
    corte = (aprovada["data_decisao"] - pd.Timedelta(days=1)).date()
    anterior = construir_etapa_locacao(base_demo, "P074", DE, corte).detalhe.set_index("vistoria_frota_id")
    linha = anterior.loc[aprovada["vistoria_frota_id"]]
    assert linha["situacao_avaria"] == "Aguardando aprovação"
    assert pd.isna(linha["data_decisao"])
    assert linha["horas_uso"] == linha["horimetro_retorno"] - linha["horimetro_saida"]
    assert linha["evidencia"]


def test_margem_e_historico_reconciliam_equipamento_e_mes(base_demo):
    painel = construir_etapa_locacao(base_demo, "P075", DE, ATE)
    dados = painel.registros
    custos = dados[["valor_manutencao", "valor_logistica", "valor_depreciacao"]].sum(axis=1)
    assert dados["valor_margem"].tolist() == pytest.approx((dados["valor_receita"] - custos).round(2).tolist())
    assert painel.detalhe["valor_margem"].sum() == pytest.approx(dados["valor_margem"].sum())
    assert dados["mes"].nunique() == 24


def test_sla_cruza_fim_de_semana_excecao_e_pausas_sobrepostas():
    calendario = CalendarioSLA(False, 8, 18, frozenset({date(2028, 6, 12)}))
    ini, fim = pd.Timestamp("2028-06-09 16:00"), pd.Timestamp("2028-06-13 11:00")
    suspensoes = [(pd.Timestamp(a), pd.Timestamp(b)) for a, b in [
        ("2028-06-09 16:30", "2028-06-09 17:30"), ("2028-06-09 17:00", "2028-06-09 18:30"),
        ("2028-06-13 09:30", "2028-06-13 10:00"),
    ]]
    assert minutos_sla(calendario, ini, fim) == 300
    assert minutos_sla(calendario, ini, fim, suspensoes) == 180
    assert minutos_sla(CalendarioSLA(True, 0, 24), ini, fim) == (fim - ini).total_seconds() / 60


def test_central_filtra_impacto_e_sla_exibe_alerta_em_aberto(base_demo):
    central = construir_etapa_suporte(base_demo, "P076", DE, ATE, impacto="Interrupção")
    assert central.registros["tipo_atendimento"].eq("Incidente com interrupção").all()
    sla = construir_etapa_suporte(base_demo, "P077", DE, ATE)
    alertas = sla.detalhe
    perto = alertas.loc[alertas["prazo_resposta"].eq("Próximo do limite")]
    assert len(perto) >= 1
    assert perto["data_primeira_resposta"].isna().all()
    assert perto["minutos_resposta"].lt(perto["meta_resposta_min"]).all()
    assert sla.registros["minutos_pausa"].gt(0).any()


def test_fcr_exige_janela_completa_e_exclui_reabertura(base_demo):
    dados = construir_etapa_suporte(base_demo, "P078", DE, ATE).registros
    numerador = dados.loc[dados["resolvido_primeiro_contato"]]
    assert numerador["elegivel_maduro"].all()
    assert numerador["data_primeira_resposta"].eq(numerador["data_resolucao_inicial"]).all()
    assert not numerador["reaberto_na_janela"].any()
    assert dados["reaberto_na_janela"].any()
    assert dados.loc[dados["elegivel_maduro"], "data_limite_observacao"].lt(pd.Timestamp(ATE) + pd.Timedelta(days=1)).all()


def test_recorrencia_concilia_o_detalhe_e_franquia_projeta_dias_corridos(base_demo):
    recorrencia = construir_etapa_suporte(base_demo, "P079", DE, ATE)
    assert recorrencia.registros["ocorrencias"].ge(2).all()
    assert recorrencia.registros["ocorrencias"].sum() == len(recorrencia.detalhe)
    assert recorrencia.registros["usuarios_impactados_eventos"].sum() == recorrencia.detalhe["usuarios_afetados"].sum()
    quinze = construir_etapa_suporte(base_demo, "P080", date(2028, 6, 1), date(2028, 6, 15)).registros
    assert quinze["horas_projetadas"].tolist() == pytest.approx((quinze["horas_consumidas"] * 2).round(2).tolist())
    mes = construir_etapa_suporte(base_demo, "P080", DE, ATE)
    assert mes.detalhe["minutos_pendentes"].gt(0).all()
    assert mes.detalhe["minutos_pendentes"].sum() / 60 == pytest.approx(mes.registros["horas_excedentes_pendentes"].sum(), abs=0.04)


def test_franquia_anual_preserva_o_limite_de_cada_competencia(base_demo):
    anual = construir_etapa_suporte(base_demo, "P080", date(2028, 1, 1), date(2028, 12, 31))
    junho = construir_etapa_suporte(base_demo, "P080", date(2028, 6, 1), date(2028, 6, 30))
    assert anual.registros["competencia"].dt.month.nunique() == 12
    junho_no_ano = anual.registros[anual.registros["competencia"].dt.month.eq(6)]
    colunas = ["horas_consumidas", "horas_projetadas", "horas_excedentes_pendentes"]
    pd.testing.assert_frame_equal(
        junho_no_ano.set_index("contrato_id")[colunas].sort_index(),
        junho.registros.set_index("contrato_id")[colunas].sort_index(),
    )
