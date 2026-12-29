from datetime import date
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

from src.ajustes_escala import FERIADO, PLANTAO, grade_de_trabalho
from src.armazenamento_escala import carregar_revisao, salvar_ajustes
from src.calendario_individual_escala import calendario_individual
from src.configuracao import PERIODO_FIM, PERIODO_INICIO
from src.escala_automatica import gerar_folgas
from src.parte4_obras import FOLGAS_ALVO_OBRAS, gerar_escala_obras
from src.plantoes_feriados import DOBRA, FOLGA_COMPENSATORIA, Plantao, situacoes_feriados, validar_plantoes


def test_balanco_e_revezamento_em_todas_as_semanas_das_duas_obras(base_demo):
    escala = gerar_escala_obras(base_demo, PERIODO_INICIO, PERIODO_FIM, equilibrar=True)
    assert escala.loc[escala["situacao"].eq("Trabalho")].groupby(["obra_id", "data"])["funcao"].nunique().eq(4).all()
    for _, equipe in escala.groupby("obra_id"):
        grade = grade_de_trabalho(equipe, "membro_id")
        semanas = [grade.iloc[i:i + 7] for i in range(0, len(grade), 7)]
        assert len(semanas) == 104
        assert all(tuple((~semana).sum(axis=1)) == FOLGAS_ALVO_OBRAS and semana.sum().eq(5).all() for semana in semanas)
        assert not grade.rolling(7).sum().gt(6).any().any()
        domingos = grade.loc[[dia.weekday() == 6 for dia in grade.index]]
        assert domingos.groupby(lambda dia: (dia.year, dia.month)).sum().le(3).all().all()
        assert domingos.rolling(2).sum().le(1).iloc[1:].all().all()
        nomes, funcoes = (equipe.set_index("membro_id")[campo].to_dict() for campo in ("nome_ficticio", "funcao"))
        # Passa por meses de cinco domingos e mantém a cobertura nas viradas de mês e ano.
        proposta, erro = gerar_folgas(grade, grade.index[0], grade.index[-1], nomes, expediente=set(range(7)),
                                     minimo=dict.fromkeys(range(7), 4), cota=3, max_domingos_seguidos=2,
                                     funcoes=funcoes, alvo_folgas=FOLGAS_ALVO_OBRAS)
        assert not erro and len(proposta) == 104 * 8


def test_feriados_compensacao_e_plantao_tem_estados_proprios(tmp_path):
    datas = pd.date_range("2027-01-25", "2027-01-31").date
    grade = pd.DataFrame({"A": [True, True, True, True, True, False, False],
                          "B": [False, True, True, True, True, True, False]}, index=datas)
    dia, outro = datas[:2]
    nomes = {"A": "Aline", "B": "Bruna"}
    assert set(situacoes_feriados(nomes, datas, {}, {}).values()) == {FERIADO}
    assert validar_plantoes(grade, dia, nomes, {("B", dia): Plantao(DOBRA, "Norma fictícia")}, {}, {}, cota=2, consecutivos=1)
    assert validar_plantoes(grade, dia, nomes, {("A", dia): Plantao(FOLGA_COMPENSATORIA, "Norma fictícia")}, {}, {}, cota=2, consecutivos=1)
    proposta = {("A", dia): Plantao(FOLGA_COMPENSATORIA, "Norma fictícia", outro, "Instrumento fictício")}
    assert not validar_plantoes(grade, dia, nomes, proposta, {}, {}, cota=2, consecutivos=1, minimo=1)
    assert validar_plantoes(grade, dia, nomes, proposta, {}, {}, cota=2, consecutivos=1, minimo=2)
    marcacoes = situacoes_feriados(nomes, datas, {}, proposta)
    assert marcacoes["A", dia] == PLANTAO
    calendario = calendario_individual(grade, dia, datas[-1], nomes, marcacoes, {})
    assert calendario.codigos[0][:2] == ("PF", "CF") and calendario.codigos[1][0] == "F"
    arquivo = tmp_path / "revisoes.sqlite3"
    salvar_ajustes(arquivo, "equipe", 0, {}, plantoes=proposta)
    salvar_ajustes(arquivo, "equipe", 1, {("A", datas[-1]): False})
    assert carregar_revisao(arquivo, "equipe").plantoes == proposta
    salvar_ajustes(arquivo, "equipe", 2, {}, plantoes={})
    assert carregar_revisao(arquivo, "equipe").plantoes == {}


def test_gestor_confirma_plantao_e_consulta_a_excecao_em_25_de_janeiro(base_demo):
    pagina = Path(__file__).resolve().parents[1] / "app_pages" / "escala_5x2.py"
    app = AppTest.from_file(pagina).run(timeout=30)
    app.button(key="escala_modo_ajustar").click().run(timeout=30)
    app.button(key="escala_acao_plantao").click().run(timeout=30)
    app.selectbox(key="escala_ajuste_tipo").select("geral").run(timeout=30)
    next(w for w in app.selectbox if w.label == "Feriado").select(date(2027, 1, 25)).run(timeout=30)
    pessoas = next(w for w in app.pills if w.label == "Colaboradores do plantão")
    pessoa_id = base_demo["Colaboradores"].set_index("nome_ficticio").at["Marina Figueira", "colaborador_id"]
    pessoas.select(pessoa_id)
    next(w for w in app.text_input if w.label.startswith("Referência da autorização")).set_value("ACT fictício")
    app.button(key="plantao_revisar").click().run(timeout=30)
    assert not app.exception
    assert app.button(key="plantao_salvar")
    app.button(key="plantao_salvar").click().run(timeout=30)
    app.button(key="escala_modo_consultar").click().run(timeout=30)
    app.selectbox(key="escala_ajuste_tipo").select("geral").run(timeout=30)
    app.selectbox(key="escala_consulta_semana_202701").select(date(2027, 1, 25)).run(timeout=30)
    app.segmented_control(key="escala_consulta_detalhes").select("Horários por dia").run(timeout=30)
    assert not app.exception
    detalhe = app.dataframe[0].value
    feriado = detalhe[pd.to_datetime(detalhe["Data"]).dt.date.eq(date(2027, 1, 25))]
    assert feriado["Escala"].eq(PLANTAO).sum() == 1
    assert feriado["Escala"].eq(FERIADO).sum() == len(feriado) - 1
    assert feriado.loc[feriado["Escala"].eq(FERIADO), "Horas líquidas"].eq(0).all()
