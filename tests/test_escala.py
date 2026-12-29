"""Testes das regras gerais e da geração de uma escala fictícia 5x2."""

from datetime import date
from decimal import Decimal

import pandas as pd

from src.escala_trabalho import (
    MODELOS_ESCALA,
    auditar_escala,
    calcular_salario_hora,
    gerar_escala_semanal,
    obter_regra_jornada,
)


def _duas_turmas():
    return pd.DataFrame([
        {"colaborador_id": "C1", "nome_ficticio": "Pessoa 1", "equipe_id": "E1", "grupo_escala": 0},
        {"colaborador_id": "C2", "nome_ficticio": "Pessoa 2", "equipe_id": "E1", "grupo_escala": 1},
    ])


def test_operacao_segunda_a_sabado_combina_duas_turmas_5x2():
    escala = gerar_escala_semanal(_duas_turmas(), date(2027, 1, 4), modelo="seg_sab")
    cobertura = escala[escala["situacao"].eq("Trabalho")].groupby("dia_semana")["colaborador_id"].agg(list)
    assert cobertura["Segunda"] == ["C1"]
    assert cobertura["Sábado"] == ["C2"]
    assert cobertura["Terça"] == ["C1", "C2"]
    assert "Domingo" not in cobertura
    for modelo in MODELOS_ESCALA:
        exemplo = gerar_escala_semanal(_duas_turmas(), date(2027, 12, 20), modelo=modelo)
        auditoria = auditar_escala(exemplo)
        assert auditoria["horas"].eq(40).all()
        assert auditoria["dias_trabalho"].eq(5).all()
        assert auditoria["dias_folga"].eq(2).all()


def test_semanas_historica_e_de_transicao_respeitam_datas():
    historica = gerar_escala_semanal(_duas_turmas(), date(2026, 12, 7), modelo="seg_sab")
    auditoria = auditar_escala(historica)
    assert auditoria["horas"].eq(44).all()
    assert auditoria["dias_trabalho"].eq(6).all()
    assert auditoria["status"].eq("Conforme").all()

    corte = gerar_escala_semanal(_duas_turmas(), date(2026, 12, 16), modelo="seg_sab")
    assert corte.loc[corte.data.eq(pd.Timestamp("2026-12-15")), "horas_planejadas"].eq(8).all()
    assert corte.loc[corte.data.eq(pd.Timestamp("2026-12-16")), "horas_planejadas"].eq(8.4).all()
    assert auditar_escala(corte)["status"].eq("Semana de transição").all()


def test_horarios_de_escritorio_respeitam_jornada_e_folgas():
    colaboradores = _duas_turmas().assign(turno="09:00–18:24")
    escala = gerar_escala_semanal(colaboradores, date(2027, 12, 13), modelo="seg_sex")
    trabalho = escala[escala["situacao"].eq("Trabalho")].set_index("dia_semana")
    assert trabalho["hora_inicio"].eq("08:00").all()
    assert trabalho.loc["Quarta", "hora_fim"].eq("17:24").all()
    assert trabalho.loc["Quinta", "hora_fim"].eq("17:00").all()
    assert escala.loc[escala["situacao"].eq("Folga remunerada"), ["hora_inicio", "hora_fim"]].isna().all().all()

    equipe = colaboradores.assign(funcao=["Analista", "Eletricista"])
    escalados = gerar_escala_semanal(equipe, date(2027, 1, 4), modelo="seg_sab")
    com_turno = escalados.loc[escalados["dia_semana"].eq("Terça")].set_index("colaborador_id")
    assert com_turno["hora_inicio"].to_dict() == {"C1": "08:00", "C2": "09:00"}


def test_marcos_de_jornada_e_divisores():
    assert obter_regra_jornada(date(2026, 12, 15)).divisor_salario_hora == 220
    assert obter_regra_jornada(date(2026, 12, 16)).divisor_salario_hora == 210
    assert obter_regra_jornada(date(2027, 12, 15)).horas_semanais == Decimal("42")
    assert obter_regra_jornada(date(2027, 12, 16)).divisor_salario_hora == 200


def test_salario_mensal_preservado_eleva_salario_hora_com_divisor_menor():
    antes = calcular_salario_hora(4_400, date(2026, 12, 15))
    transicao = calcular_salario_hora(4_400, date(2026, 12, 16))
    definitivo = calcular_salario_hora(4_400, date(2027, 12, 16))
    assert antes == Decimal("20.00")
    assert transicao == Decimal("20.95")
    assert definitivo == Decimal("22.00")


def test_gerador_entrega_cinco_dias_de_trabalho_e_duas_folgas():
    colaboradores = pd.DataFrame(
        [
            {"colaborador_id": "C1", "nome_ficticio": "Pessoa 1", "equipe_id": "E1", "grupo_escala": 0},
            {"colaborador_id": "C2", "nome_ficticio": "Pessoa 2", "equipe_id": "E1", "grupo_escala": 2},
        ]
    )
    escala = gerar_escala_semanal(colaboradores, date(2027, 1, 4))
    auditoria = auditar_escala(escala)
    assert len(escala) == 14
    assert auditoria["dias_trabalho"].eq(5).all()
    assert auditoria["dias_folga"].eq(2).all()
    assert auditoria["status"].eq("Conforme").all()

