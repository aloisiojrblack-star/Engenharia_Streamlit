"""Gera arquivos da escala em memória para o recorte selecionado."""

from datetime import date, datetime, timedelta
from html import escape
from io import BytesIO

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, Spacer

from src.calendario_escala import CORES_DIAS, classificar_dia


AZUL = "#17324D"
FUNDO_CABECALHO = "#E6F0EE"


def _cor(dia: date | None, locais: dict[date, str]) -> str | None:
    if dia is None:
        return None
    if isinstance(dia, datetime):
        dia = dia.date()
    return CORES_DIAS.get(classificar_dia(dia, locais)[0])


def _linhas(tabela: pd.DataFrame):
    for linha in tabela.itertuples(index=False, name=None):
        yield tuple(None if pd.isna(valor) else valor for valor in linha)


def escala_xlsx(tabela: pd.DataFrame, locais: dict, datas_colunas: dict[str, date]) -> bytes:
    arquivo = BytesIO()
    pasta = Workbook()
    folha = pasta.active
    folha.title = "Escala"
    folha.freeze_panes = "B2"
    folha.append(list(tabela.columns))
    for indice, coluna in enumerate(tabela.columns, 1):
        cabecalho = folha.cell(1, indice)
        cabecalho.font = Font(bold=True, color=AZUL[1:])
        cor = _cor(datas_colunas.get(coluna), locais) or FUNDO_CABECALHO
        cabecalho.fill = PatternFill("solid", fgColor=cor[1:])
        folha.column_dimensions[cabecalho.column_letter].width = min(42, max(13, len(coluna) + 3))
    for indice_linha, valores in enumerate(_linhas(tabela), 2):
        data = valores[tabela.columns.get_loc("Data")] if "Data" in tabela else None
        for indice, (coluna, valor) in enumerate(zip(tabela.columns, valores, strict=True), 1):
            celula = folha.cell(indice_linha, indice, valor)
            if isinstance(valor, str):
                celula.data_type = "s"
            if isinstance(valor, (date, datetime)):
                celula.number_format = "dd/mm/yyyy"
            elif coluna == "Horas líquidas":
                celula.number_format = "0.00"
            celula.alignment = Alignment(wrap_text=True, vertical="center")
            cor = _cor(datas_colunas.get(coluna, data), locais)
            if cor:
                celula.fill = PatternFill("solid", fgColor=cor[1:])
    folha.auto_filter.ref = folha.dimensions
    pasta.save(arquivo)
    return arquivo.getvalue()


def _texto(valor) -> str:
    if valor is None:
        return ""
    if isinstance(valor, (date, datetime)):
        return valor.strftime("%d/%m/%Y")
    if isinstance(valor, float):
        return f"{valor:.2f}".replace(".", ",")
    return str(valor)


def _tabela_pdf(tabela: pd.DataFrame, largura: float, locais: dict, datas_colunas: dict[str, date]) -> LongTable:
    linhas = [tuple(tabela.columns), *_linhas(tabela)]
    textos = [[_texto(valor) for valor in linha] for linha in linhas]
    corpo = ParagraphStyle("Celula", fontName="Helvetica", fontSize=8, leading=10, textColor=HexColor(AZUL))
    cabecalho = ParagraphStyle("Coluna", parent=corpo, fontName="Helvetica-Bold")
    pesos = [max(9, min(23, max(map(len, coluna)))) for coluna in zip(*textos, strict=True)]
    quadro = LongTable(
        [[Paragraph(escape(valor), cabecalho if indice == 0 else corpo) for valor in linha]
         for indice, linha in enumerate(textos)],
        colWidths=[largura * peso / sum(pesos) for peso in pesos], repeatRows=1,
    )
    quadro.setStyle([
        ("BACKGROUND", (0, 0), (-1, 0), HexColor(FUNDO_CABECALHO)),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.3, HexColor("#C7D5DE")),
    ])
    for indice, coluna in enumerate(tabela.columns):
        cor = _cor(datas_colunas.get(coluna), locais)
        if cor:
            quadro.setStyle([("BACKGROUND", (indice, 0), (indice, -1), HexColor(cor))])
    if "Data" in tabela:
        for indice, dia in enumerate(tabela["Data"], 1):
            cor = _cor(dia, locais)
            if cor:
                quadro.setStyle([("BACKGROUND", (0, indice), (-1, indice), HexColor(cor))])
    return quadro


def escala_pdf(tabela: pd.DataFrame, titulo: str, periodo: str, locais: dict, datas_colunas: dict[str, date]) -> bytes:
    arquivo = BytesIO()
    doc = SimpleDocTemplate(arquivo, pagesize=landscape(A4), leftMargin=27, rightMargin=27, topMargin=65,
                            bottomMargin=36, title=titulo, author="Projeto Engenharia")

    def moldura(canvas, documento):
        altura = documento.pagesize[1]
        canvas.setFillColor(HexColor(AZUL))
        canvas.setFont("Helvetica-Bold", 16)
        canvas.drawString(33, altura - 31, titulo)
        canvas.setFont("Helvetica", 9)
        canvas.drawString(33, altura - 48, periodo)
        canvas.drawString(33, 20, "Projeto Engenharia | Dados fictícios")
        canvas.drawRightString(documento.pagesize[0] - 33, 20, f"Página {documento.page}")

    quadros = [tabela]
    if len(datas_colunas) > 7:
        fixas = [coluna for coluna in tabela if coluna not in datas_colunas]
        por_semana = {}
        for coluna, dia in datas_colunas.items():
            por_semana.setdefault(dia - timedelta(days=dia.weekday()), []).append(coluna)
        quadros = [tabela[fixas + colunas] for colunas in por_semana.values()]
    conteudo = []
    for quadro in quadros:
        conteudo.extend([_tabela_pdf(quadro, doc.width - 12, locais, datas_colunas), Spacer(1, 12)])
    doc.build(conteudo, onFirstPage=moldura, onLaterPages=moldura)
    return arquivo.getvalue()
