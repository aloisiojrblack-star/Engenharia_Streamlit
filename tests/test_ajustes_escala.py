"""Trocas, geração mensal e persistência da escala fictícia."""

from datetime import date
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from src.ajustes_escala import aplicar_ajustes, grade_de_trabalho, propor_mes, propor_troca, saldo_mensal, semanas_do_mes
from src.armazenamento_escala import RevisaoDesatualizada, carregar_ajustes, salvar_ajustes
from src.escala_trabalho import gerar_escala_semanal
from src.parte4_obras import gerar_escala_obras


@pytest.fixture
def grade_obras(base_demo):
    dados = gerar_escala_obras(base_demo, date(2027, 1, 4), date(2027, 3, 7), "OB001")
    return grade_de_trabalho(dados, "membro_id")


def test_troca_domingo_e_devolucao_preservam_cobertura_e_contagem_mensal(grade_obras):
    dia = date(2027, 1, 10)
    ajustes, _ = propor_troca(grade_obras, dia, "MOB006", "MOB002", dict.fromkeys(grade_obras.index, 8.0), cota=2)
    assert len(ajustes) == 8
    depois = aplicar_ajustes(grade_obras, ajustes)
    assert not bool(depois.at[dia, "MOB006"]) and bool(depois.at[dia, "MOB002"])
    assert bool(depois.at[date(2027, 1, 17), "MOB006"]) and not bool(depois.at[date(2027, 1, 17), "MOB002"])
    pd.testing.assert_series_equal(depois.sum(axis=1), grade_obras.sum(axis=1))
    pd.testing.assert_frame_equal(saldo_mensal(grade_obras, dia), saldo_mensal(depois, dia))


def test_cota_entre_meses_e_revezamento_quinzenal_bloqueiam_previa(grade_obras):
    horas = dict.fromkeys(grade_obras.index, 8.0)
    ajustes, motivo = propor_troca(grade_obras, date(2027, 1, 31), "MOB002", "MOB006", horas, cota=2)
    assert not ajustes and "Cota mensal excedida" in motivo
    ajustes, motivo = propor_troca(grade_obras, date(2027, 1, 10), "MOB005", "MOB001", horas, cota=2)
    assert not ajustes and "domingos seguidos" in motivo


def test_troca_dia_util_compensa_na_mesma_semana(grade_obras):
    dia = date(2027, 1, 5)
    ajustes, _ = propor_troca(grade_obras, dia, "MOB002", "MOB006", dict.fromkeys(grade_obras.index, 8.0), cota=2)
    assert len(ajustes) == 4
    depois = aplicar_ajustes(grade_obras, ajustes)
    assert not bool(depois.at[dia, "MOB002"]) and bool(depois.at[dia, "MOB006"])
    pd.testing.assert_series_equal(depois.sum(axis=1), grade_obras.sum(axis=1))


def test_montagem_mensal_exige_folgas_e_confere_cobertura(base_demo):
    equipe = base_demo["Colaboradores"].iloc[:2]
    partes = [gerar_escala_semanal(equipe, segunda, modelo="seg_sab")
              for segunda in pd.date_range("2027-01-25", "2027-03-01", freq="W-MON")]
    grade = grade_de_trabalho(pd.concat(partes), "colaborador_id")
    nomes = equipe.set_index("colaborador_id")["nome_ficticio"].to_dict()
    mes = date(2027, 2, 1)
    criterios = dict(cota=2, max_domingos_seguidos=1, minimo=dict.fromkeys(range(5), 1))
    ajustes, erros = propor_mes(grade, mes, {}, nomes, **criterios)
    assert not ajustes and "duas folgas diferentes" in erros[0]
    folgas = {(pessoa, semana): (5, 6) for semana in semanas_do_mes(grade, mes) for pessoa in nomes}
    ajustes, erros = propor_mes(grade, mes, folgas, nomes, **criterios)
    assert ajustes and not erros
    depois = aplicar_ajustes(grade, ajustes)
    assert saldo_mensal(depois, mes)["Trabalho"].eq(20).all()
    assert all(dia.month == 2 for _, dia in ajustes)
    ajustes, erros = propor_mes(grade, mes, folgas, nomes, cota=2, max_domingos_seguidos=1, minimo={5: 1})
    assert not ajustes and "cobertura abaixo" in erros[0]


def test_gravacao_local_dirige_revisao_e_rejeita_previa_obsoleta(tmp_path):
    arquivo = tmp_path / "escala.sqlite3"
    primeira = {("P1", date(2027, 1, 10)): False}
    segunda = {("P1", date(2027, 1, 17)): True}
    assert carregar_ajustes(arquivo, "obra-1") == (0, {})
    salvar_ajustes(arquivo, "obra-1", 0, primeira)
    with pytest.raises(RevisaoDesatualizada):
        salvar_ajustes(arquivo, "obra-1", 0, segunda)
    assert carregar_ajustes(arquivo, "obra-1") == (1, primeira)
    salvar_ajustes(arquivo, "obra-1", 1, segunda)
    assert carregar_ajustes(arquivo, "obra-1") == (2, primeira | segunda)
    assert carregar_ajustes(arquivo, "obra-2") == (0, {})


def test_interface_escala_mensal_geral_abre_grade_em_branco_e_valida_pendencias():
    pagina = Path(__file__).resolve().parents[1] / "app_pages" / "escala_5x2.py"
    app = AppTest.from_file(pagina).run(timeout=30)
    app.segmented_control(key="exibicao_escala").select("Ajustar escala").run(timeout=30)
    app.segmented_control(key="escala_acao_ajuste").select("Montar mês").run(timeout=30)
    app.selectbox(key="escala_ajuste_tipo").select("geral").run(timeout=30)
    app.selectbox(key="escala_montagem_mes").select(date(2027, 2, 1)).run(timeout=30)
    assert not app.exception
    assert app.radio(key="escala_montagem_origem").value == "Em branco"
    app.button(key="escala_revisar_mes").click().run(timeout=30)
    assert not app.exception
    assert any("pendência" in aviso.value for aviso in app.warning)
    app.selectbox(key="escala_lote_folga1").select("Sábado")
    app.selectbox(key="escala_lote_folga2").select("Domingo").run(timeout=30)
    app.button(key="escala_lote_aplicar").click().run(timeout=30)
    app.button(key="escala_revisar_mes").click().run(timeout=30)
    assert not app.exception
    assert app.button(key="escala_salvar_ajuste").label == "Confirmar e salvar"
