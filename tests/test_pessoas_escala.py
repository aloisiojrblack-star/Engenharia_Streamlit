from datetime import date

import pandas as pd
from streamlit.testing.v1 import AppTest

from src.ajustes_escala import TREINAMENTO, propor_periodo, propor_troca
from src.configuracao import RAIZ_PROJETO
from src.escala_automatica import gerar_folgas
from src.escala_trabalho import gerar_escala_semanal
from src.pessoas_escala import (
    ANTES_ADMISSAO, FERIAS, LICENCA, aplicar_disponibilidade, cadastro_escala, restricoes_escala, validar_pessoas_escala,
)


def test_cadastro_e_ferias_fecham_ciclos_de_30_dias_com_as_tres_modalidades(base_demo):
    pessoas = cadastro_escala(base_demo)
    assert len(pessoas) == 56 and pessoas["pessoa_id"].is_unique
    assert pessoas["cargo"].nunique() >= 20
    assert validar_pessoas_escala(base_demo)
    ferias = base_demo["Ferias_5x2"]
    ciclos = ferias.groupby(["pessoa_id", "inicio_aquisitivo"])
    assert len(ciclos) == 110
    assert {tuple(sorted(dias)) for _, dias in ciclos["dias_gozo"]} == {(30,), (20,), (15, 15)}
    gerais = base_demo["Colaboradores"].set_index("colaborador_id")["equipe_id"]
    restricoes = restricoes_escala(base_demo, gerais.index, date(2027, 1, 1), date(2028, 12, 31))
    indisponiveis = pd.DataFrame([(gerais.at[pessoa], dia) for pessoa, dia in restricoes], columns=["equipe", "dia"])
    assert indisponiveis.groupby(["equipe", "dia"]).size().max() < gerais.value_counts().min()
    modificado = ferias.copy()
    modificado.loc[0, "data_inicio"] = modificado.loc[0, "disponivel_desde"] - pd.Timedelta(days=1)
    assert not validar_pessoas_escala({**base_demo, "Ferias_5x2": modificado})


def test_escala_respeita_admissao_treinamento_licenca_e_retorno(base_demo):
    pessoas = base_demo["Colaboradores"]
    escala = gerar_escala_semanal(pessoas, date(2027, 5, 10), modelo="seg_sex")
    atual = aplicar_disponibilidade(escala, base_demo, obras=False)
    assert atual.loc[atual["colaborador_id"].eq("COL036"), "situacao"].eq(ANTES_ADMISSAO).all()
    escala = gerar_escala_semanal(pessoas, date(2027, 5, 17), modelo="seg_sex")
    atual = aplicar_disponibilidade(escala, base_demo, obras=False)
    treinamento = atual[atual["situacao"].eq(TREINAMENTO)]
    assert len(treinamento) == 5 and treinamento["horas_planejadas"].eq(8.4).all()
    assert treinamento["hora_inicio"].eq("08:00").all()
    doenca = atual[atual["situacao"].eq("Afastamento por doença")]
    assert len(doenca) == 7 and doenca["horas_planejadas"].eq(0).all()
    for segunda, situacao in [(date(2027, 10, 4), LICENCA), (date(2027, 10, 11), FERIAS)]:
        escala = gerar_escala_semanal(pessoas, segunda, modelo="seg_sex")
        atual = aplicar_disponibilidade(escala, base_demo, obras=False)
        pessoa = atual[atual["colaborador_id"].eq("COL007")]
        assert situacao in pessoa["situacao"].to_list()
        assert pessoa.loc[pessoa["situacao"].eq(situacao), "hora_inicio"].isna().all()


def test_ocorrencia_bloqueia_troca_e_reduz_cobertura_na_montagem():
    dias = pd.date_range("2027-01-04", periods=7).date
    grade = pd.DataFrame({"A": [True] * 5 + [False] * 2, "B": [False] + [True] * 5 + [False]}, index=dias)
    restricoes = {("B", dias[0]): FERIAS, ("B", dias[3]): TREINAMENTO}
    troca, erro = propor_troca(grade, dias[0], "A", "B", dict.fromkeys(dias, 8.4), cota=2, restricoes=restricoes)
    assert not troca and "indisponibilidade" in erro
    folgas = {("A", dias[0]): (5, 6), ("B", dias[0]): (0, 6)}
    criterios = {"cota": 2, "max_domingos_seguidos": 2, "minimo": {3: 2}, "restricoes": restricoes}
    mudancas, erros = propor_periodo(grade, dias[0], dias[-1], folgas, {"A": "A", "B": "B"}, **criterios)
    assert not mudancas and any("abaixo do mínimo" in erro for erro in erros)
    proposta, erro = gerar_folgas(grade, dias[0], dias[-1], {"A": "A", "B": "B"}, expediente=set(range(7)), **criterios)
    assert not proposta and "não admitem" in erro


def test_guia_exibe_exemplos_de_rh_e_escala_diaria(base_demo):
    app = AppTest.from_file(RAIZ_PROJETO / "app_pages" / "escala_5x2.py").run(timeout=35)
    app.segmented_control(key="exibicao_escala").select("Pessoas e ocorrências").run(timeout=35)
    assert not app.exception
    quadro = app.dataframe[0].value
    assert set(quadro["Ocorrência"]) == set(base_demo["Ocorrencias_5x2"]["tipo"]) | {FERIAS}
    campo = next(campo for campo in app.selectbox if campo.label == "Ocorrência")
    campo.select(LICENCA).run(timeout=35)
    assert app.dataframe[0].value.iloc[0]["Pessoa fictícia"] == "Fernanda Meireles"
    app.segmented_control(key="exibicao_escala").select("Consultar escala").run(timeout=35)
    app.segmented_control(key="escala_recorte").select("Mês").run(timeout=35)
    app.selectbox(key="escala_ajuste_equipe_obra").select("OB002").run(timeout=35)
    app.selectbox(key="escala_consulta_mes_2027").select(date(2027, 5, 1)).run(timeout=35)
    app.segmented_control(key="escala_consulta_detalhes").select("Horários por dia").run(timeout=35)
    assert not app.exception
    assert TREINAMENTO in set(app.dataframe[0].value["Escala"])
