from datetime import date, timedelta
from io import BytesIO

import pandas as pd
from openpyxl import load_workbook

from src.calendario_escala import CORES_DIAS, rotulo_data
from src.exportacao_escala import escala_pdf, escala_xlsx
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
