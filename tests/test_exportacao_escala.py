from datetime import date, timedelta
from io import BytesIO

import pandas as pd
from openpyxl import load_workbook

from src.ajustes_escala import aplicar_ajustes
from src.calendario_escala import CORES_DIAS, rotulo_data
from src.exportacao_escala import escala_pdf, escala_xlsx, folgas_pdf, folgas_xlsx
from src.folgas_semanais import SemanaFolgas, folgas_por_semana
from src.pessoas_escala import FERIAS, TREINAMENTO
from src.ui_periodo_escala import semanas_no_mes


def test_semana_fechada_permanece_inteira_entre_mes_e_ano():
    inicio, fim = date(2027, 1, 1), date(2028, 12, 31)
    assert semanas_no_mes(date(2027, 1, 1), inicio, fim)[0] == date(2027, 1, 4)
    virada = date(2027, 12, 27)
    assert semanas_no_mes(virada, inicio, fim)[-1] == virada
    assert semanas_no_mes(date(2028, 1, 1), inicio, fim)[0] == virada
    semanas = semanas_no_mes(date(2028, 2, 1), inicio, fim)
    assert semanas[-1] == date(2028, 2, 28)
    assert semanas[-1] + timedelta(days=6) == date(2028, 3, 5)


def test_planilha_preserva_dados_e_destaques_com_precedencia_do_feriado():
    tabela = pd.DataFrame({
        "Data": pd.to_datetime(["2027-05-01", "2027-05-02", "2027-05-08"]),
        "Pessoa": ["=texto", "Pessoa de Teste", "Pessoa de Teste"],
        "Horário": [None, "16:24", "16:24"],
        "Horas líquidas": [0.0, 8.4, 8.4],
    })
    folha = load_workbook(BytesIO(escala_xlsx(tabela, {}, {}))).active
    assert folha["A2"].value.date() == date(2027, 5, 1)
    assert folha["A2"].number_format == "dd/mm/yyyy"
    assert folha["B2"].value == "=texto" and folha["B2"].data_type == "s"
    assert folha["C2"].value is None and folha["D3"].value == 8.4
    assert folha["A2"].fill.fgColor.rgb.endswith(CORES_DIAS["feriado"][1:])
    assert folha["A3"].fill.fgColor.rgb == folha["A4"].fill.fgColor.rgb
    assert folha["A4"].fill.fgColor.rgb.endswith(CORES_DIAS["sábado"][1:])


def test_exporta_grade_mensal_com_destaques_em_pdf_e_excel():
    dias = pd.date_range("2027-05-01", "2027-05-31").date
    datas = {rotulo_data(dia, {}): dia for dia in dias}
    tabela = pd.DataFrame({"Pessoa": ["Lídia & João"], **{coluna: ["Trabalho"] for coluna in datas}})
    pdf = escala_pdf(tabela, "Escala de maio", "01/05/2027 a 31/05/2027", {}, datas)
    assert pdf.startswith(b"%PDF-") and pdf.rstrip().endswith(b"%%EOF")
    folha = load_workbook(BytesIO(escala_xlsx(tabela, {}, datas))).active
    assert folha.max_column == 32
    assert folha["B1"].fill.fgColor.rgb == folha["B2"].fill.fgColor.rgb
    assert folha["B1"].fill.fgColor.rgb.endswith(CORES_DIAS["feriado"][1:])


def test_folgas_seguem_a_revisao_e_mantem_a_semana_na_virada_do_ano():
    datas = pd.date_range("2027-12-20", "2028-01-02").date
    grade = pd.DataFrame({"P1": True, "P2": False, "P3": True}, index=datas, dtype="boolean")
    dezembro = date(2027, 12, 31)
    janeiro = date(2028, 1, 1)
    ajustes = {("P1", dezembro): False, ("P1", janeiro): False, ("P3", dezembro): False}
    grade = aplicar_ajustes(grade, ajustes)
    grade.loc[date(2027, 12, 30), "P3"] = None
    nomes = {"P1": "Ana", "P2": "Beatriz", "P3": "Caio"}
    restricoes = {("P3", dezembro): FERIAS, ("P1", dezembro): TREINAMENTO}
    locais = {dezembro: "Dia da Cidade · Decreto municipal"}
    semanas = folgas_por_semana(grade, dezembro, dezembro, nomes, restricoes, locais)

    assert len(semanas) == 1
    assert semanas[0].titulo == "Domingo 02/01 - Semana de 27/12 a 02/01"
    assert not semanas[0].nota
    assert semanas[0].linhas[0] == (
        "Ana", "Sexta-feira 31/12 (Dia da Cidade · Decreto municipal) · Sábado 01/01 (Confraternização Universal)",
    )
    assert semanas[0].linhas[-1] == ("Caio", "Sem folga registrada")

    parcial = folgas_por_semana(grade.loc[:dezembro], dezembro, dezembro, nomes, restricoes, locais)[0]
    assert parcial.nota == "Dados disponíveis de 27/12 a 31/12."
    assert "Sábado 01/01" not in parcial.linhas[0][1]


def test_relatorio_de_folgas_exporta_blocos_lado_a_lado_e_equipes_grandes():
    equipe = (("=Nome de teste", "Sábado 01/01 · Domingo 02/01"),) * 48
    semanas = [SemanaFolgas("Domingo 02/01 - Semana de 27/12 a 02/01", equipe),
               SemanaFolgas("Domingo 09/01 - Semana de 03/01 a 09/01", equipe)]
    titulo = "Folgas por semana"
    periodo = "Equipe de teste | Dezembro de 2027"
    folha = load_workbook(BytesIO(folgas_xlsx(semanas, titulo, periodo))).active
    assert folha["A1"].value == titulo and folha["A2"].value == periodo
    assert folha["A4"].value == semanas[0].titulo and folha["D4"].value == semanas[1].titulo
    assert folha["A6"].value == "=Nome de teste" and folha["A6"].data_type == "s"
    assert folha["E53"].value == equipe[-1][1]
    pdf = folgas_pdf(semanas, titulo, periodo)
    assert pdf.startswith(b"%PDF-") and pdf.count(b"/Type /Page\n") > 1
