"""Verifica os tipos e dados dos relatórios tabulares baixados em Excel."""

from datetime import datetime
from io import BytesIO

import pandas as pd
from openpyxl import load_workbook

from src.exportacao_excel import MOEDA_XLSX, PERCENTUAL_XLSX, tabela_xlsx


def test_tabela_xlsx_preserva_valores_e_grava_texto_sem_executar_formulas():
    tabela = pd.DataFrame([{
        "Contrato": "001",
        "Data": datetime(2028, 2, 29),
        "Receita": 12345.67,
        "Margem": 0.2575,
        "Observação": "=1+1",
        "Data de baixa": pd.NaT,
    }])
    conteudo = tabela_xlsx(tabela, "Registros", {"Receita": MOEDA_XLSX, "Margem": PERCENTUAL_XLSX})
    livro = load_workbook(BytesIO(conteudo))
    folha = livro["Registros"]

    assert list(next(folha.values)) == list(tabela.columns)
    assert folha.freeze_panes == "A2"
    assert folha.auto_filter.ref == "A1:F2"
    assert folha["A2"].value == "001"
    assert folha["B2"].value == datetime(2028, 2, 29)
    assert folha["C2"].value == 12345.67 and folha["C2"].number_format == MOEDA_XLSX
    assert folha["D2"].value == 0.2575 and folha["D2"].number_format == PERCENTUAL_XLSX
    assert folha["E2"].value == "=1+1" and folha["E2"].data_type == "s"
    assert folha["F2"].value is None
    livro.close()
