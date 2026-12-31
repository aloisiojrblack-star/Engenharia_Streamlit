"""Exportação de tabelas filtradas para Excel, em memória."""

from datetime import date
from io import BytesIO

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill


MIME_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
MOEDA_XLSX = '"R$" #,##0.00'
PERCENTUAL_XLSX = "0.00%"


def tabela_xlsx(tabela: pd.DataFrame, aba: str, formatos: dict[str, str] | None = None) -> bytes:
    """Preserva datas, números e textos no recorte destinado ao download."""
    formatos = formatos or {}
    arquivo = BytesIO()
    livro = Workbook()
    folha = livro.active
    folha.title = aba
    folha.freeze_panes = "A2"
    folha.append(list(tabela.columns))

    fonte = Font(bold=True, color="17324D")
    fundo = PatternFill("solid", fgColor="E0EBF0")
    for cabecalho in folha[1]:
        cabecalho.font = fonte
        cabecalho.fill = fundo
        cabecalho.data_type = "s"

    for numero, valores in enumerate(tabela.itertuples(index=False, name=None), start=2):
        for indice, (coluna, valor) in enumerate(zip(tabela.columns, valores, strict=True), start=1):
            celula = folha.cell(numero, indice, None if pd.isna(valor) else valor)
            if isinstance(valor, str):
                celula.data_type = "s"
            if coluna in formatos:
                celula.number_format = formatos[coluna]
            elif isinstance(valor, date):
                celula.number_format = "dd/mm/yyyy"

    for coluna in folha.columns:
        maior = max((len(str(celula.value)) for celula in coluna if celula.value is not None), default=0)
        folha.column_dimensions[coluna[0].column_letter].width = min(42, max(13, maior + 3))
    folha.auto_filter.ref = folha.dimensions
    livro.save(arquivo)
    return arquivo.getvalue()
