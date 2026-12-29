"""Trocas, geração mensal e persistência da escala fictícia."""

from datetime import date
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from src.ajustes_escala import aplicar_ajustes, grade_de_trabalho, propor_mes, propor_troca, saldo_mensal, semanas_do_mes
from src.calendario_escala import classificar_dia, rotulo_data
from src.armazenamento_escala import RevisaoDesatualizada, carregar_ajustes, salvar_ajustes
from src.escala_automatica import gerar_folgas
from src.escala_trabalho import gerar_escala_semanal, horas_liquidas_previstas
from src.parte4_obras import gerar_escala_obras


@pytest.fixture
def grade_obras(base_demo):
    dados = gerar_escala_obras(base_demo, date(2027, 1, 4), date(2027, 3, 7), "OB001")
    return grade_de_trabalho(dados, "membro_id")


def test_troca_domingo_e_devolucao_preservam_cobertura_e_contagem_mensal(grade_obras):
    dia = date(2027, 1, 10)
    horas = {data: horas_liquidas_previstas(data) for data in grade_obras.index}
    ajustes, _ = propor_troca(grade_obras, dia, "MOB006", "MOB002", horas, cota=2)
    assert len(ajustes) == 8
    depois = aplicar_ajustes(grade_obras, ajustes)
    assert not bool(depois.at[dia, "MOB006"]) and bool(depois.at[dia, "MOB002"])
    assert bool(depois.at[date(2027, 1, 17), "MOB006"]) and not bool(depois.at[date(2027, 1, 17), "MOB002"])
    pd.testing.assert_series_equal(depois.sum(axis=1), grade_obras.sum(axis=1))
    pd.testing.assert_frame_equal(saldo_mensal(grade_obras, dia), saldo_mensal(depois, dia))


def test_cota_entre_meses_e_revezamento_quinzenal_bloqueiam_previa(grade_obras):
    horas = {data: horas_liquidas_previstas(data) for data in grade_obras.index}
    ajustes, motivo = propor_troca(grade_obras, date(2027, 1, 31), "MOB002", "MOB006", horas, cota=2)
    assert not ajustes and "Cota mensal excedida" in motivo
    ajustes, motivo = propor_troca(grade_obras, date(2027, 1, 10), "MOB005", "MOB001", horas, cota=2)
    assert not ajustes and "domingos seguidos" in motivo


def test_troca_dia_util_compensa_na_mesma_semana(grade_obras):
    dia = date(2027, 1, 5)
    horas = {data: horas_liquidas_previstas(data) for data in grade_obras.index}
    ajustes, _ = propor_troca(grade_obras, dia, "MOB002", "MOB006", horas, cota=2)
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
    app.button(key="escala_modo_ajustar").click().run(timeout=30)
    app.button(key="escala_acao_mes").click().run(timeout=30)
    app.selectbox(key="escala_ajuste_tipo").select("geral").run(timeout=30)
    app.selectbox(key="escala_montagem_mes_2027").select(date(2027, 2, 1)).run(timeout=30)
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


def test_feriado_em_sabado_tem_prioridade_e_mantem_o_dia_da_semana():
    dia = date(2027, 5, 1)
    assert classificar_dia(dia, {}) == ("feriado", "Sábado · Feriado nacional · Dia do Trabalho")
    assert rotulo_data(dia, {}) == "Sáb 01/05 · Feriado"
    sexta = date(2028, 4, 14)
    assert classificar_dia(sexta, {})[0] == "a confirmar"
    assert classificar_dia(sexta, {sexta: "Sexta-feira da Paixão"})[0] == "feriado"


def test_feriado_estadual_sp_automatico_em_2027_e_2028():
    assert classificar_dia(date(2027, 7, 9), {}) == (
        "feriado", "Feriado estadual de São Paulo · Revolução Constitucionalista de 1932",
    )
    dia = date(2028, 7, 9)
    assert classificar_dia(dia, {dia: "Cadastro antigo"})[1].startswith("Domingo · Feriado estadual de São Paulo")


def test_aniversario_de_sao_paulo_e_feriado_municipal_em_2027_e_2028():
    for ano, semana in ((2027, "Seg"), (2028, "Ter")):
        dia = date(ano, 1, 25)
        assert classificar_dia(dia, {}) == ("feriado", "Feriado municipal · Aniversário da cidade de São Paulo")
        assert rotulo_data(dia, {}) == f"{semana} 25/01 · Feriado"


def test_carnaval_de_2027_e_2028_entra_no_calendario_como_facultativo():
    for dia in (date(2027, 2, 8), date(2027, 2, 9), date(2028, 2, 28), date(2028, 2, 29)):
        assert classificar_dia(dia, {}) == ("facultativo", "Carnaval · Ponto facultativo")
        assert rotulo_data(dia, {}).endswith("Ponto facultativo")
        assert classificar_dia(dia, {dia: "Carnaval municipal"})[0] == "feriado"


def test_interface_aceita_feriado_municipal_e_bloqueia_data_automatica():
    pagina = Path(__file__).resolve().parents[1] / "app_pages" / "escala_5x2.py"
    app = AppTest.from_file(pagina).run(timeout=30)
    assert any("Baixar feriados 2027–2028" in botao.proto.label for botao in app.download_button)
    aniversario = date(2027, 12, 8)
    assert classificar_dia(aniversario, app.session_state["escala_feriados_locais"]) == ("", "")
    app.text_input(key="escala_nome_feriado").set_value("Aniversário de Guarulhos")
    for automatico in (date(2027, 1, 25), date(2027, 5, 1), date(2027, 7, 9)):
        app.date_input(key="escala_data_feriado").set_value(automatico).run(timeout=30)
        assert app.button(key="escala_incluir_feriado").disabled
    app.date_input(key="escala_data_feriado").set_value(aniversario).run(timeout=30)
    app.button(key="escala_incluir_feriado").click().run(timeout=30)
    assert app.session_state["escala_feriados_locais"] == {aniversario: "Aniversário de Guarulhos"}
    assert app.button(key="escala_remover_feriado").label == "Remover feriado municipal"


def test_geracao_automatica_aceita_cenario_viavel_sem_alterar_a_grade(grade_obras):
    nomes = dict.fromkeys(grade_obras.columns, "Pessoa fictícia")
    funcoes = {pessoa: str(i % 4) for i, pessoa in enumerate(grade_obras.columns)}
    inicio, fim = date(2027, 2, 1), date(2027, 2, 28)
    minimo = dict.fromkeys(range(7), 4)
    antes = grade_obras.copy()
    folgas, erro = gerar_folgas(grade_obras, inicio, fim, nomes, expediente=set(range(7)), minimo=minimo,
                               cota=2, max_domingos_seguidos=2, funcoes=funcoes, semente=121)
    assert folgas and not erro
    alteracoes, erros = propor_mes(grade_obras, inicio, folgas, nomes, cota=2, max_domingos_seguidos=2,
                                   minimo=minimo, funcoes=funcoes)
    assert not erros and all(inicio <= dia <= fim for _, dia in alteracoes)
    pd.testing.assert_frame_equal(grade_obras, antes)
    folgas, erro = gerar_folgas(grade_obras, inicio, fim, nomes, expediente=set(range(7)), minimo=minimo,
                              cota=1, max_domingos_seguidos=2, funcoes=funcoes, semente=121)
    assert not folgas and "não admitem" in erro


def test_geracao_equilibra_folgas_da_semana_preservando_revezamento(base_demo, grade_obras):
    inicio, fim = date(2027, 1, 4), date(2027, 1, 10)
    nomes = dict.fromkeys(grade_obras.columns, "Pessoa fictícia")
    equipe = base_demo["Membros_Obras"].set_index("membro_id")
    funcoes = equipe.loc[list(nomes), "funcao"].to_dict()
    assert (~grade_obras.loc[inicio:fim]).sum(axis=1).tolist() == [0, 4, 4, 0, 0, 4, 4]
    folgas, erro = gerar_folgas(grade_obras, inicio, fim, nomes, expediente=set(range(7)), minimo=dict.fromkeys(range(7), 4),
                               cota=2, max_domingos_seguidos=2, funcoes=funcoes, semente=10)
    assert not erro
    por_dia = [sum(dia in par for par in folgas.values()) for dia in range(7)]
    assert por_dia == [2, 2, 2, 2, 2, 2, 4]

    # Sem domingos de trabalho já fixados fora do recorte, 16 folgas cabem em sete dias com 2 ou 3 por dia.
    grade = grade_obras.loc[inicio:fim].copy()
    folgas, erro = gerar_folgas(grade, inicio, fim, nomes, expediente=set(range(7)), minimo=dict.fromkeys(range(7), 4),
                               cota=2, max_domingos_seguidos=2, funcoes=funcoes, semente=10)
    assert not erro
    por_dia = [sum(dia in par for par in folgas.values()) for dia in range(7)]
    assert sorted(por_dia) == [2, 2, 2, 2, 2, 3, 3]
