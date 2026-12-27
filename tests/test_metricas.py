"""Testes de sanidade das métricas dos três dashboards principais."""

from src.metricas import capacidade_equipes, indicadores_executivos, margem_por_contrato, resumo_ordens


def test_indicadores_operacionais_sao_finitos_e_coerentes(base_demo):
    resumo = resumo_ordens(base_demo["Ordens_Servico"])
    assert resumo["ordens"] == 960
    assert 0 <= resumo["sla"] <= 1
    assert 0 <= resumo["retrabalho"] <= 1
    assert resumo["concluidas"] <= resumo["ordens"]


def test_margem_consolidada_fecha_com_receita_menos_custos(base_demo):
    margens = margem_por_contrato(base_demo["Ordens_Servico"], base_demo["Contratos"])
    assert len(margens) == 18
    assert (margens["margem_valor"].round(2) == (margens["receita"] - margens["custo_total"]).round(2)).all()
    assert margens["receita"].sum() > 0


def test_capacidade_e_visao_executiva_tem_limites_validos(base_demo):
    capacidade = capacidade_equipes(base_demo["Apontamentos"], base_demo["Escala_Equipes"], base_demo["Equipes"])
    indicadores = indicadores_executivos(base_demo)
    assert not capacidade.empty
    assert capacidade["horas_disponiveis"].gt(0).all()
    assert 0 < indicadores["utilizacao"] < 1.5
    assert 0 < indicadores["margem_pct"] < 1

