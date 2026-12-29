"""Reconciliação das obras, comportamento dos filtros e escala de domingo."""

from datetime import date

import pandas as pd
import pytest

from src.configuracao import PERIODO_FIM, PERIODO_INICIO
from src.parte4_obras import (
    ETAPAS_PARTE_4,
    condicoes_pintura,
    construir_etapa_parte4,
    cobertura_diaria_obras,
    gerar_escala_obras,
)


def test_dez_etapas_tem_dados_e_filtros_por_obra(base_demo):
    assert list(ETAPAS_PARTE_4) == [f"P{n:03d}" for n in range(31, 41)]
    obra = base_demo["Obras"].set_index("obra_id").loc["OB002", "obra"]
    for codigo in ETAPAS_PARTE_4:
        painel = construir_etapa_parte4(base_demo, codigo, PERIODO_INICIO, PERIODO_FIM, "OB002")
        assert not painel.registros.empty, codigo
        assert not painel.dados_grafico.empty, codigo
        if "obra" in painel.registros:
            assert painel.registros["obra"].eq(obra).all(), codigo


def test_dois_canteiros_cobertos_inclusive_no_domingo_e_folgas_alternadas(base_demo):
    escala = gerar_escala_obras(base_demo, PERIODO_INICIO, PERIODO_FIM)
    trabalham = escala["situacao"].eq("Trabalho")
    transicao = escala["data"].lt(pd.Timestamp("2027-12-16"))
    assert escala.loc[trabalham, "hora_inicio"].eq("07:00").all()
    assert escala.loc[trabalham & transicao, "hora_fim"].eq("16:24").all()
    assert escala.loc[trabalham & ~transicao, "hora_fim"].eq("16:00").all()
    assert escala.loc[trabalham & transicao, "horas_liquidas"].eq(8.4).all()
    assert escala.loc[trabalham & ~transicao, "horas_liquidas"].eq(8).all()
    assert escala.loc[~trabalham, ["hora_inicio", "hora_fim"]].isna().all().all()
    cobertura = cobertura_diaria_obras(escala)
    assert cobertura["equipe_id"].nunique() == 2
    assert cobertura.groupby("obra_id").size().eq(728).all()
    domingos = cobertura[cobertura["dia"].eq("Domingo")]
    assert domingos.groupby("obra_id").size().eq(104).all()
    assert domingos["pessoas_trabalho"].eq(4).all()
    assert cobertura["pessoas_trabalho"].ge(4).all()

    por_pessoa = escala.assign(
        semana=escala["data"].dt.to_period("W-SUN"),
        trabalho=escala["situacao"].eq("Trabalho").astype(int),
    )
    semanal = por_pessoa.groupby(["membro_id", "semana"])[["trabalho", "horas_liquidas"]].sum()
    assert semanal["trabalho"].eq(5).all()
    semanas = semanal.index.get_level_values("semana")
    semana_mudanca = pd.Period("2027-12-16", freq="W-SUN")
    assert semanal.loc[semanas < semana_mudanca, "horas_liquidas"].round(2).eq(42).all()
    assert semanal.loc[semanas > semana_mudanca, "horas_liquidas"].eq(40).all()
    assert semanal.loc[semanas == semana_mudanca, "horas_liquidas"].round(2).between(40.4, 41.2).all()
    for _, pessoa in por_pessoa.groupby("membro_id"):
        pessoa = pessoa.sort_values("data")
        assert pessoa["trabalho"].rolling(6).sum().max() < 6
        sequencia = pessoa.loc[pessoa["dia"].eq("Domingo"), "trabalho"]
        assert sequencia.diff().dropna().abs().eq(1).all()


def test_pedidos_abertos_e_eac_sem_dupla_contagem(base_demo):
    periodo = (PERIODO_INICIO, PERIODO_FIM)
    custos = construir_etapa_parte4(base_demo, "P033", *periodo).registros
    previsao = construir_etapa_parte4(base_demo, "P040", *periodo).registros
    assert custos["valor_pedidos_apropriado"].gt(0).any()
    assert custos["saldo_pedidos"].sum() == pytest.approx(
        custos["valor_pedidos"].sum() - custos["valor_pedidos_apropriado"].sum(),
    )
    assert custos["exposicao"].sum() == pytest.approx(custos["custo_incorrido"].sum() + custos["saldo_pedidos"].sum())
    assert previsao["custo_final"].sum() == pytest.approx(
        previsao["custo_incorrido"].sum() + previsao["estimativa_conclusao"].sum(),
    )
    assert previsao["mudanca_projecao"].abs().gt(0).any()


def test_curva_s_preserva_planejado_e_interrompe_realizado_no_corte(base_demo):
    mensal = construir_etapa_parte4(base_demo, "P032", PERIODO_INICIO, PERIODO_FIM).registros
    assert mensal["planejado_pct"].is_monotonic_increasing
    assert mensal["planejado_pct"].iloc[-1] == pytest.approx(1)
    assert mensal.loc[mensal["data_referencia"].gt(pd.Timestamp("2028-04-30")), "realizado_pct"].isna().all()


def test_rendimento_por_sistema_nao_duplica_demaos_e_compara_condicoes(base_demo):
    painel = construir_etapa_parte4(base_demo, "P036", PERIODO_INICIO, PERIODO_FIM)
    dados = painel.registros
    sistema = dados[dados["modo_rendimento"].eq("Sistema completo")].iloc[0]
    por_demao = dados[dados["modo_rendimento"].eq("Por demão")].iloc[0]
    for linha, fator in [(sistema, 1), (por_demao, por_demao.demaos)]:
        assert linha.litros_previstos == pytest.approx(linha.area_aplicada_m2 / linha.rendimento_m2_l * fator * (1 + linha.perda_pct))
    condicao = condicoes_pintura(dados).iloc[0]
    produtividade = construir_etapa_parte4(base_demo, "P035", PERIODO_INICIO, PERIODO_FIM, condicao=condicao)
    assert condicoes_pintura(produtividade.registros).eq(condicao).all()


def test_diario_isola_frentes_paradas_e_fev_sem_revisao_futura(base_demo):
    diario = construir_etapa_parte4(
        base_demo, "P037", date(2027, 1, 4), date(2027, 2, 1), "OB001", somente_paradas=True,
    ).registros
    assert not diario.empty and diario["frente_parada"].all()
    assert diario["impedimento"].notna().all()
    antes = construir_etapa_parte4(base_demo, "P039", PERIODO_INICIO, date(2027, 1, 7)).registros
    atual = construir_etapa_parte4(base_demo, "P039", PERIODO_INICIO, PERIODO_FIM).registros
    assert antes["revisao"].le(0).all()
    assert atual["frente_desatualizada"].sum() > 0
