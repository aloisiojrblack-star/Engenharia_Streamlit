"""Cenários de reconciliação para agenda, campo, limpeza e aceite."""

from datetime import date

import pandas as pd
import pytest

from src.configuracao import PERIODO_FIM, PERIODO_INICIO
from src.parte5_campo import ETAPAS_PARTE_5, conferir_competencias, construir_etapa_parte5, detectar_alertas_agenda


def _etapa(base, codigo, fim=PERIODO_FIM, **filtros):
    return construir_etapa_parte5(base, codigo, PERIODO_INICIO, fim, **filtros)


def test_dez_etapas_da_parte5_e_estado_sem_registros(base_demo):
    assert list(ETAPAS_PARTE_5) == [f"P{numero:03d}" for numero in range(41, 51)]
    for codigo in ETAPAS_PARTE_5:
        painel = _etapa(base_demo, codigo)
        assert not painel.registros.empty and not painel.grafico.empty, codigo
        assert _etapa(base_demo, codigo, equipe_id="SEM-EQUIPE").registros.empty, codigo


def test_agenda_detecta_sobreposicao_deslocamento_e_lacuna_de_alocacao():
    agenda = pd.DataFrame(
        [
            ("A", "T1", "08:00", "10:00", "L1", "Norte"),
            ("B", "T1", "09:30", "11:00", "L1", "Norte"),
            ("C", "T1", "11:10", "12:00", "L2", "Sul"),
            ("D", "T1", "12:00", "14:00", "L2", "Sul"),
            ("E", None, "12:00", "13:00", "L1", "Norte"),
        ],
        columns=["agenda_id", "colaborador_id", "data_inicio", "data_fim", "local", "regiao"],
    )
    for coluna in ["data_inicio", "data_fim"]:
        agenda[coluna] = pd.to_datetime("2027-03-03 " + agenda[coluna])
    dados = detectar_alertas_agenda(agenda).set_index("agenda_id")
    assert set(dados.index[dados["conflito"]]) == {"A", "B"}
    assert set(dados.index[dados["deslocamento_curto"]]) == {"C"}
    assert dados.loc["C", "intervalo_min"] == 10
    assert dados.loc["C", "deslocamento_min"] == 65
    assert dados.loc["D", "deslocamento_min"] == 0
    assert set(dados.index[dados["sem_tecnico"]]) == {"E"}

    # Quando B está contido em A, a saída anterior a C é o fim de A.
    agenda.loc[0, "data_fim"] = pd.Timestamp("2027-03-03 11:05")
    dados = detectar_alertas_agenda(agenda).set_index("agenda_id")
    assert dados.loc["C", "agenda_anterior"] == "A"
    assert dados.loc["C", "intervalo_min"] == 5


def test_agenda_preserva_alerta_quando_o_cliente_em_conflito_e_filtrado(base_demo):
    agenda = _etapa(base_demo, "P041").registros.set_index("agenda_id")
    conflitos = agenda[agenda["conflito"]]
    cliente = conflitos["cliente_ficticio"].iloc[0]
    filtrado = _etapa(base_demo, "P041", cliente=cliente).registros.set_index("agenda_id")
    assert filtrado["cliente_ficticio"].eq(cliente).all()
    pd.testing.assert_series_equal(filtrado["conflito"], agenda.loc[filtrado.index, "conflito"])


def test_qualificacao_vencida_e_renovacao_sem_antecipar_emissao():
    dias = pd.to_datetime(["2027-06-30 09:00", "2027-07-01 09:00", "2027-11-01 09:00", "2027-11-01 09:00"])
    agenda = pd.DataFrame({
        "agenda_id": ["V1", "V2", "V3", "V4"], "colaborador_id": ["C1", "C1", "C1", None],
        "servico": "Serviço A", "data_inicio": dias,
    })
    requisitos = pd.DataFrame({"servico": ["Serviço A"], "competencia": ["Regra A"]})
    qualificacoes = pd.DataFrame({
        "colaborador_id": ["C1", "C1"], "competencia": ["Regra A", "Regra A"],
        "data_emissao": pd.to_datetime(["2026-01-01", "2027-11-01"]),
        "data_validade": pd.to_datetime(["2027-06-30", "2028-12-31"]),
    })
    resultado = conferir_competencias(agenda, requisitos, qualificacoes)
    assert resultado["situacao"].tolist() == ["Válida", "Vencida", "Válida", "Sem técnico"]


def test_capacidade_e_exposicao_reconciliadas_na_mesma_equipe(base_demo):
    capacidade = _etapa(base_demo, "P042", equipe_id="EQ001").registros
    descontos = capacidade[["horas_ferias", "horas_afastamentos", "horas_comprometidas"]].sum(axis=1)
    assert capacidade["horas_liquidas"].eq(capacidade["horas_brutas"] - descontos).all()
    horas = _etapa(base_demo, "P044", equipe_id="EQ001").registros
    painel = _etapa(base_demo, "P045", equipe_id="EQ001")
    esperado = horas["horas_execucao"].sum() + horas["horas_retrabalho"].sum()
    assert painel.registros["horas_exposicao"].sum() == pytest.approx(esperado)
    assert painel.registros["acoes_vencidas"].sum() == painel.detalhe["situacao"].eq("Vencida").sum()


def test_custo_retrabalho_e_relacao_com_a_margem_de_cada_contrato(base_demo):
    painel = _etapa(base_demo, "P047")
    detalhe, total = painel.registros, painel.detalhe
    assert detalhe["os_id"].notna().all()
    esperado = (detalhe["horas_correcao"] * detalhe["custo_hora"]).round(2) + detalhe["custo_material"] + detalhe["custo_deslocamento"]
    assert detalhe["custo_retrabalho"].tolist() == pytest.approx(esperado.tolist())
    assert total["contrato_id"].is_unique
    assert total["margem_consumida_pct"].tolist() == pytest.approx(
        (total["custo_retrabalho"] / total["margem_referencia"]).tolist(),
    )


def test_reclamacao_repetida_mesmo_com_frequencia_de_limpeza_cumprida(base_demo):
    visitas = _etapa(base_demo, "P048").registros
    assert visitas.loc[visitas["situacao"].eq("Perdida"), "area_atendida_m2"].eq(0).all()
    assert visitas.loc[visitas["situacao"].eq("Cobertura emergencial"), "area_atendida_m2"].gt(0).all()
    qualidade = _etapa(base_demo, "P049")
    alerta = qualidade.registros.loc[qualidade.registros["alerta_qualidade"]]
    assert alerta["frequencia_cumprida_pct"].eq(1).all()
    assert "Recepção Vale Âmbar" in alerta["ambiente"].values
    assert qualidade.detalhe.groupby(["ambiente", "motivo"]).size().ge(2).any()


def test_aceite_e_faturamento_consideram_a_data_de_corte(base_demo):
    bruto = base_demo["Aceites_Campo"]
    futuro = bruto[bruto["data_aceite"].gt(bruto["data_conclusao"])].iloc[0]
    antes = _etapa(base_demo, "P050", futuro["data_conclusao"].date()).registros.set_index("os_id").loc[futuro["os_id"]]
    atual = _etapa(base_demo, "P050", futuro["data_aceite"].date()).registros.set_index("os_id").loc[futuro["os_id"]]
    assert antes["situacao"] != "Aceito" and pd.isna(antes["data_aceite"])
    assert antes["valor_dependente"] == futuro["valor_faturavel"]
    assert atual["situacao"] == "Aceito" and atual["valor_dependente"] == 0
    assert atual["dias_ate_aceite"] == (futuro["data_aceite"] - futuro["data_conclusao"]).days


def test_non_conformidades_respeitam_prazo_e_verificacao_no_filtro(base_demo):
    data_corte = date(2027, 9, 15)
    dados = _etapa(base_demo, "P046", data_corte).registros
    assert dados["data_correcao"].dropna().le(pd.Timestamp(data_corte)).all()
    assert dados["data_verificacao"].dropna().le(pd.Timestamp(data_corte)).all()
    assert dados.loc[dados["vencida"], "prazo"].lt(pd.Timestamp(data_corte)).all()
    assert dados.loc[dados["reincidente"], "nc_origem_id"].notna().all()
    grafico = _etapa(base_demo, "P046", data_corte, agrupar_por="reincidencia").grafico
    assert set(grafico["categoria"]) == {"Primeiro registro", "Reincidente"}
    assert grafico["valor"].sum() == len(dados)
