from datetime import date
from io import BytesIO
import json
import sqlite3

import pandas as pd
from openpyxl import load_workbook

from src.ajustes_escala import TREINAMENTO, aplicar_ajustes, grade_de_trabalho
from src.armazenamento_escala import carregar_revisao, salvar_ajustes
from src.calendario_individual_escala import calendario_individual
from src.configuracao import PERIODO_FIM, PERIODO_INICIO
from src.escala_automatica import gerar_folgas
from src.exportacao_escala import calendario_individual_pdf, calendario_individual_xlsx
from src.parte4_obras import FOLGAS_ALVO_OBRAS, gerar_escala_obras
from src.pessoas_escala import ANTES_ADMISSAO, FERIAS, LICENCA, restricoes_escala


def test_calendario_traz_a_semana_inteira_e_conta_somente_folgas():
    datas = pd.date_range("2027-12-28", "2028-01-01").date
    grade = pd.DataFrame({"A": True, "B": False}, index=datas)
    grade = aplicar_ajustes(grade, {("A", date(2027, 12, 29)): False})
    nomes = {"A": "Ana Silva", "B": "Bruno Lima"}
    restricoes = {
        ("A", date(2027, 12, 28)): ANTES_ADMISSAO,
        ("A", date(2027, 12, 30)): TREINAMENTO,
        ("A", date(2027, 12, 31)): "Afastamento por acidente",
        ("A", date(2028, 1, 1)): LICENCA,
        ("B", date(2027, 12, 29)): FERIAS,
        ("B", date(2027, 12, 30)): TREINAMENTO,
    }
    quadro = calendario_individual(grade, date(2027, 12, 31), date(2027, 12, 31), nomes, restricoes, {})

    assert quadro.semanas == ("27/12 a 02/01",)
    assert quadro.codigos == (("-", "PA", "X", "TR", "AF", "LM", "-"), ("-", "X", "FE", "X", "X", "X", "-"))
    assert quadro.folgas_por_pessoa == (1, 4)
    assert quadro.folgas_por_dia == (0, 1, 1, 1, 1, 1, 0)
    assert quadro.dias[5].numero == "01*"
    assert "Confraternização Universal" in quadro.dias[5].descricao


def test_calendario_pdf_e_excel_preservam_ciclos_de_seis_semanas_e_totais():
    datas = pd.date_range("2027-05-01", "2027-05-31").date
    grade = pd.DataFrame({f"P{i}": False for i in range(40)}, index=datas)
    nomes = {pessoa: f"Pessoa de teste {pessoa}" for pessoa in grade.columns}
    nomes["P0"] = "=Teste"
    quadro = calendario_individual(grade, datas[0], datas[-1], nomes, {}, {})
    titulo = "Calendário individual"
    periodo = "Equipe de teste | Maio de 2027"
    folha = load_workbook(BytesIO(calendario_individual_xlsx(quadro, titulo, periodo))).active

    assert folha["B4"].value == "Semana de 26/04 a 02/05"
    assert folha["AK4"].value == "Semana de 31/05 a 06/06"
    assert folha["G5"].value.date() == date(2027, 5, 1)
    assert folha["G5"].number_format == 'dd"*"'
    assert folha["A7"].value == "=Teste" and folha["A7"].data_type == "s"
    assert folha["B7"].value == "-" and folha["G7"].value == "X"
    assert folha["AR7"].value == 31 and folha["AR47"].value == 1240
    assert folha["B47"].value == 0 and folha["G47"].value == 40
    assert folha.freeze_panes == "B7"
    pdf = calendario_individual_pdf(quadro, titulo, periodo)
    assert pdf.startswith(b"%PDF-") and pdf.count(b"/Type /Page\n") > 1


def test_calendario_de_obras_distingue_a_folga_do_ciclo_das_ocorrencias():
    datas = pd.date_range("2028-10-30", "2028-11-05").date
    grade = pd.DataFrame({"A": [False, True, True, False, True, True, True]}, index=datas)
    restricoes = {("A", datas[0]): FERIAS, ("A", datas[3]): "Feriado"}
    quadro = calendario_individual(grade, datas[0], datas[-1], {"A": "Ana"}, restricoes, {}, mostrar_ciclo=True)

    assert quadro.codigos[0] == ("FE", "T", "T", "F", "T", "T", "T")
    assert quadro.folgas_por_pessoa == (0,)
    assert quadro.totais_diarios == (("Folgas X por dia", (0,) * 7), ("Folgas do ciclo/dia", (1, 0, 0, 1, 0, 0, 0)))
    planilha = load_workbook(BytesIO(calendario_individual_xlsx(quadro, "Calendário", "Novembro"))).active
    assert [celula.value for celula in planilha[9]] == ["Folgas do ciclo/dia", 1, 0, 0, 1, 0, 0, 0, 2]


def test_revisao_legada_preserva_semana_salva_sem_afetar_o_restante_da_obra(base_demo, tmp_path):
    arquivo = tmp_path / "escala.sqlite3"
    primeira = date(2027, 1, 4)
    fim_semana = date(2027, 1, 10)
    antigo = grade_de_trabalho(gerar_escala_obras(base_demo, primeira, fim_semana, "OB001"), "membro_id")
    novo = grade_de_trabalho(gerar_escala_obras(base_demo, primeira, fim_semana, "OB001", equilibrar=True), "membro_id")
    ajustes = [(pessoa, dia.isoformat(), bool(novo.at[dia, pessoa])) for pessoa in novo.columns for dia in novo.index
               if novo.at[dia, pessoa] != antigo.at[dia, pessoa]]
    salvar_ajustes(arquivo, "obra", 0, {})
    with sqlite3.connect(arquivo) as conexao:
        conexao.execute("UPDATE ajustes_escala SET grade = ? WHERE escopo = ?", (json.dumps(ajustes), "obra"))

    revisao = carregar_revisao(arquivo, "obra")
    assert revisao.semanas_do_ciclo_anterior == {primeira}
    base_mista = gerar_escala_obras(base_demo, PERIODO_INICIO, PERIODO_FIM, "OB001", equilibrar=True,
                                   semanas_legadas=revisao.semanas_do_ciclo_anterior)
    grade = aplicar_ajustes(grade_de_trabalho(base_mista, "membro_id"), revisao.ajustes)
    pd.testing.assert_frame_equal(grade.loc[primeira:fim_semana], novo)
    assert len(grade) == 104 * 7
    assert all(tuple((~grade.iloc[i:i + 7]).sum(axis=1)) == FOLGAS_ALVO_OBRAS for i in range(0, len(grade), 7))

    dia_novo = date(2028, 5, 29)
    pessoa = grade.columns[0]
    salvar_ajustes(arquivo, "obra", revisao.numero, {(pessoa, dia_novo): bool(grade.at[dia_novo, pessoa])})
    depois = carregar_revisao(arquivo, "obra")
    assert depois.semanas_do_ciclo_anterior == {primeira}
    assert depois.ajustes[pessoa, dia_novo] == grade.at[dia_novo, pessoa]


def test_geracao_identifica_a_funcao_sem_cobertura_nas_ferias_do_vale_do_cedro(base_demo):
    inicio, fim = date(2027, 3, 29), date(2027, 4, 4)
    escala = gerar_escala_obras(base_demo, inicio, fim, "OB001", equilibrar=True)
    grade = grade_de_trabalho(escala, "membro_id")
    nomes = escala.set_index("membro_id")["nome_ficticio"].to_dict()
    funcoes = escala.set_index("membro_id")["funcao"].to_dict()
    restricoes = restricoes_escala(base_demo, nomes, inicio, fim)
    proposta, aviso = gerar_folgas(grade, inicio, fim, nomes, expediente=set(range(7)), minimo=dict.fromkeys(range(7), 4),
                                   cota=3, max_domingos_seguidos=2, funcoes=funcoes, restricoes=restricoes,
                                   alvo_folgas=FOLGAS_ALVO_OBRAS)
    assert not proposta
    assert "29/03/2027" in aviso and "Auxiliar de obra" in aviso and "até 5 de 7 dias" in aviso
