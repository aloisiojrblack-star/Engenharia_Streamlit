from datetime import date
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from src.ajustes_escala import APOIO, REMANEJADO, grade_de_trabalho
from src.armazenamento_escala import RevisaoDesatualizada, carregar_revisao, salvar_ajustes, salvar_remanejamento
from src.parte4_obras import gerar_escala_obras
from src.pessoas_escala import aplicar_disponibilidade, restricoes_escala
from src.remanejamento_escala import Alocacao, Canteiro, avaliar_remanejamento, projetar_remanejamentos


def test_remanejamento_conserva_folgas_e_bloqueia_falta_de_cobertura(base_demo):
    def canteiro(codigo, inicio, fim):
        escala = gerar_escala_obras(base_demo, inicio, fim, codigo, equilibrar=True)
        grade = grade_de_trabalho(escala, "membro_id")
        funcoes = escala.set_index("membro_id")["funcao"].to_dict()
        return Canteiro(codigo, grade, restricoes_escala(base_demo, grade.columns, inicio, fim), funcoes, 4, {})

    inicio, fim = date(2027, 3, 29), date(2027, 4, 4)
    origem, destino = (canteiro(codigo, inicio, fim) for codigo in ("OB002", "OB001"))
    mapa = origem.funcoes | destino.funcoes
    impactos, proposta = avaliar_remanejamento(origem, destino, "MOB012", list(origem.grade.index), {}, funcoes_obras=mapa)
    assert not proposta and impactos[0].pendencia == "Folga na origem."
    assert impactos[1].funcao_origem == (1, 0) and "função obrigatória" in impactos[1].pendencia
    assert not avaliar_remanejamento(origem, destino, "MOB016", [inicio], {}, funcoes_obras=mapa)[1]

    inicio, fim = date(2027, 5, 31), date(2027, 6, 6)
    dia = date(2027, 6, 2)
    origem, destino = (canteiro(codigo, inicio, fim) for codigo in ("OB002", "OB001"))
    anterior = origem.grade.copy()
    impactos, proposta = avaliar_remanejamento(origem, destino, "MOB012", [dia], {}, funcoes_obras=mapa)
    assert proposta == {("MOB012", dia): Alocacao("OB002", "OB001")}
    assert impactos[0].funcao_origem == (2, 1)
    assert impactos[0].funcao_destino[1] == impactos[0].funcao_destino[0] + 1
    pd.testing.assert_frame_equal(origem.grade, anterior)
    membros = base_demo["Membros_Obras"].set_index("membro_id")
    escala = gerar_escala_obras(base_demo, dia, dia, equilibrar=True)
    escala = aplicar_disponibilidade(escala, base_demo, obras=True, locais={})
    resultado = projetar_remanejamentos(escala, membros, proposta, {})
    pessoa = resultado.loc[resultado["membro_id"].eq("MOB012")].set_index("obra_id")
    assert pessoa.at["OB001", "situacao"] == APOIO and pessoa.at["OB001", "horas_liquidas"] == 8.4
    assert pessoa.at["OB002", "situacao"] == REMANEJADO and pessoa.at["OB002", "horas_liquidas"] == 0
    assert projetar_remanejamentos(escala.loc[escala["obra_id"].eq("OB001")], membros, proposta, {})["situacao"].eq(APOIO).sum() == 1


def test_remanejamento_grava_duas_revisoes_na_mesma_transacao(tmp_path):
    arquivo = tmp_path / "escala.sqlite3"
    turnos = {("MOB012", date(2027, 6, 2)): Alocacao("OB002", "OB001")}
    salvar_ajustes(arquivo, "OB001", 0, {})
    with pytest.raises(RevisaoDesatualizada):
        salvar_remanejamento(arquivo, {"OB002": 0, "OB001": 0}, turnos)
    assert carregar_revisao(arquivo, "OB002").numero == 0
    salvar_remanejamento(arquivo, {"OB002": 0, "OB001": 1}, turnos)
    assert carregar_revisao(arquivo, "OB001").remanejamentos == turnos
    assert carregar_revisao(arquivo, "OB002").remanejamentos == turnos
    salvar_ajustes(arquivo, "OB002", 1, {})
    assert carregar_revisao(arquivo, "OB002").remanejamentos == turnos


def test_menu_compacto_e_confirmacao_exibem_o_apoio_nas_duas_obras():
    pagina = Path(__file__).resolve().parents[1] / "app_pages" / "escala_5x2.py"
    app = AppTest.from_file(pagina).run(timeout=35)
    menu = [botao for botao in app.button if botao.key.startswith("escala_modo_")]
    assert [botao.label for botao in menu] == ["Consultar Escala", "Ajustar Escala", "Pessoas e Ocorrências", "Salário-hora"]
    assert all(botao.proto.help for botao in menu)
    app.button(key="escala_modo_ajustar").click().run(timeout=35)
    app.button(key="escala_acao_remanejar").click().run(timeout=35)
    app.selectbox(key="remanejamento_semana_mes_2027").select(date(2027, 6, 1)).run(timeout=35)
    dia = date(2027, 6, 2)
    next(c for c in app.multiselect if c.label == "Dias para remanejar").set_value([dia]).run(timeout=35)
    app.button(key="remanejamento_revisar").click().run(timeout=35)
    assert not app.exception
    app.button(key="remanejamento_salvar").click().run(timeout=35)
    assert "Remanejamento salvo nas duas obras." in [msg.value for msg in app.success]
    app.button(key="escala_modo_consultar").click().run(timeout=35)
    app.selectbox(key="escala_consulta_mes_2027").select(date(2027, 6, 1)).run(timeout=35)
    app.segmented_control(key="escala_consulta_detalhes").select("Horários por dia").run(timeout=35)
    assert APOIO in set(app.dataframe[0].value["Escala"])
    app.selectbox(key="escala_ajuste_equipe_obra").select("OB002").run(timeout=35)
    assert REMANEJADO in set(app.dataframe[0].value["Escala"])
