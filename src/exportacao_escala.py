"""Gera arquivos da escala em memória para o recorte selecionado."""

from datetime import date, datetime, timedelta
from html import escape
from io import BytesIO
from itertools import zip_longest
from textwrap import wrap

import pandas as pd
from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, Spacer

from src.calendario_escala import CORES_DIAS, classificar_dia
from src.calendario_individual_escala import CalendarioIndividual, ESTADOS
from src.folgas_semanais import SemanaFolgas


AZUL = "#17324D"
FUNDO_CABECALHO = "#E6F0EE"
BORDA = "#C7D5DE"
PAGINA_PDF = landscape(A4)
MARGEM_PDF = 27
LARGURA_TABELA = PAGINA_PDF[0] - 2 * MARGEM_PDF - 12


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
        ("GRID", (0, 0), (-1, -1), 0.3, HexColor(BORDA)),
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


def _pdf_com_tabelas(titulo: str, periodo: str, tabelas: list[LongTable], *, legenda: str = "") -> bytes:
    arquivo = BytesIO()
    legenda_pdf = Paragraph(escape(legenda), ParagraphStyle("Legenda", fontSize=8, leading=10, textColor=HexColor(AZUL))) if legenda else None
    altura_legenda = legenda_pdf.wrap(LARGURA_TABELA, 40)[1] if legenda_pdf else 0
    doc = SimpleDocTemplate(arquivo, pagesize=PAGINA_PDF, leftMargin=MARGEM_PDF, rightMargin=MARGEM_PDF,
                            topMargin=65 + altura_legenda,
                            bottomMargin=36, title=titulo, author="Projeto Engenharia")

    def moldura(canvas, documento):
        altura = documento.pagesize[1]
        canvas.setFillColor(HexColor(AZUL))
        canvas.setFont("Helvetica-Bold", 16)
        canvas.drawString(33, altura - 31, titulo)
        canvas.setFont("Helvetica", 9)
        canvas.drawString(33, altura - 48, periodo)
        if legenda_pdf:
            legenda_pdf.drawOn(canvas, 33, altura - 55 - altura_legenda)
        canvas.drawString(33, 20, "Projeto Engenharia | Dados fictícios")
        canvas.drawRightString(documento.pagesize[0] - 33, 20, f"Página {documento.page}")

    conteudo = []
    for tabela in tabelas:
        conteudo.extend([tabela, Spacer(1, 12)])
    doc.build(conteudo, onFirstPage=moldura, onLaterPages=moldura)
    return arquivo.getvalue()


def escala_pdf(tabela: pd.DataFrame, titulo: str, periodo: str, locais: dict, datas_colunas: dict[str, date]) -> bytes:
    quadros = [tabela]
    if len(datas_colunas) > 7:
        fixas = [coluna for coluna in tabela if coluna not in datas_colunas]
        por_semana = {}
        for coluna, dia in datas_colunas.items():
            por_semana.setdefault(dia - timedelta(days=dia.weekday()), []).append(coluna)
        quadros = [tabela[fixas + colunas] for colunas in por_semana.values()]
    return _pdf_com_tabelas(titulo, periodo, [_tabela_pdf(quadro, LARGURA_TABELA, locais, datas_colunas) for quadro in quadros])


def folgas_pdf(semanas: list[SemanaFolgas], titulo: str, periodo: str) -> bytes:
    """Imprime as semanas lado a lado e repete seus títulos ao paginar equipes grandes."""
    texto = ParagraphStyle("Folgas", fontName="Helvetica", fontSize=8.5, leading=11, textColor=HexColor(AZUL))
    negrito = ParagraphStyle("Folgas título", parent=texto, fontName="Helvetica-Bold")
    largura = LARGURA_TABELA if len(semanas) == 1 else (LARGURA_TABELA - 12) / 2
    tabelas = []
    for esquerda, direita in zip_longest(semanas[::2], semanas[1::2]):
        pares = (esquerda, direita) if direita else (esquerda,)
        linhas = [[], []]
        larguras = []
        estilo = [("VALIGN", (0, 0), (-1, -1), "MIDDLE")]
        for i, semana in enumerate(pares):
            coluna = i * 3
            if i:
                larguras.append(12)
                linhas[0].append("")
                linhas[1].append("")
            rotulo = escape(semana.titulo)
            if semana.nota:
                rotulo += f"<br/>{escape(semana.nota)}"
            linhas[0].extend([Paragraph(rotulo, negrito), ""])
            linhas[1].extend([Paragraph("Colaborador", negrito), Paragraph("Folgas", negrito)])
            larguras.extend([largura * 0.31, largura * 0.69])
            estilo.extend([
                ("SPAN", (coluna, 0), (coluna + 1, 0)),
                ("BACKGROUND", (coluna, 0), (coluna + 1, 1), HexColor(FUNDO_CABECALHO)),
                ("BOX", (coluna, 0), (coluna + 1, len(semana.linhas) + 1), 0.5, HexColor(BORDA)),
                ("LINEBELOW", (coluna, 1), (coluna + 1, len(semana.linhas) + 1), 0.35, HexColor(BORDA)),
            ])
        for a, b in zip_longest(esquerda.linhas, direita.linhas if direita else (), fillvalue=("", "")):
            linha = [Paragraph(escape(a[0]), negrito), Paragraph(escape(a[1]), texto)]
            if direita:
                linha.extend(["", Paragraph(escape(b[0]), negrito), Paragraph(escape(b[1]), texto)])
            linhas.append(linha)
        tabela = LongTable(linhas, colWidths=larguras, repeatRows=2, hAlign="LEFT")
        tabela.setStyle(estilo)
        tabelas.append(tabela)
    return _pdf_com_tabelas(titulo, periodo, tabelas)


def folgas_xlsx(semanas: list[SemanaFolgas], titulo: str, periodo: str) -> bytes:
    """Grava blocos de duas colunas em pares, com a mesma ordem do PDF."""
    arquivo = BytesIO()
    pasta = Workbook()
    folha = pasta.active
    folha.title = "Folgas por semana"
    folha.sheet_view.showGridLines = False
    ultima_coluna = 2 if len(semanas) == 1 else 5
    folha.sheet_properties.pageSetUpPr.fitToPage = True
    folha.page_setup.orientation = "landscape"
    folha.page_setup.fitToWidth = 1
    folha.page_setup.fitToHeight = 0
    folha.print_title_rows = "1:2"
    for coluna, largura in {"A": 28, "B": 55, "C": 3, "D": 28, "E": 55}.items():
        folha.column_dimensions[coluna].width = largura

    def escrever(linha, coluna, valor, *, negrito=False, fundo=False):
        celula = folha.cell(linha, coluna, valor)
        celula.data_type = "s"
        celula.font = Font(name="Calibri", size=11, bold=negrito, color=AZUL[1:])
        celula.alignment = Alignment(wrap_text=True, vertical="center")
        celula.border = Border(bottom=Side(style="thin", color=BORDA[1:]))
        if fundo:
            celula.fill = PatternFill("solid", fgColor=FUNDO_CABECALHO[1:])

    for numero, valor in enumerate((titulo, periodo), start=1):
        folha.merge_cells(start_row=numero, end_row=numero, start_column=1, end_column=ultima_coluna)
        escrever(numero, 1, valor, negrito=numero == 1)
    fila = 4
    for esquerda, direita in zip_longest(semanas[::2], semanas[1::2]):
        for coluna, semana in ((1, esquerda), (4, direita)):
            if semana is None:
                continue
            folha.merge_cells(start_row=fila, end_row=fila, start_column=coluna, end_column=coluna + 1)
            cabecalho = f"{semana.titulo}\n{semana.nota}" if semana.nota else semana.titulo
            escrever(fila, coluna, cabecalho, negrito=True, fundo=True)
            folha.row_dimensions[fila].height = max(folha.row_dimensions[fila].height or 22, 36 if semana.nota else 22)
            escrever(fila + 1, coluna, "Colaborador", negrito=True, fundo=True)
            escrever(fila + 1, coluna + 1, "Folgas", negrito=True, fundo=True)
            for i, (pessoa, folgas) in enumerate(semana.linhas, start=fila + 2):
                escrever(i, coluna, pessoa, negrito=True)
                escrever(i, coluna + 1, folgas)
                altura = 15 * max(len(wrap(pessoa, width=24)), len(wrap(folgas, width=48)), 1) + 3
                folha.row_dimensions[i].height = max(folha.row_dimensions[i].height or 18, altura)
        fila += max(len(esquerda.linhas), len(direita.linhas) if direita else 0) + 3
    pasta.save(arquivo)
    return arquivo.getvalue()


def calendario_individual_pdf(calendario: CalendarioIndividual, titulo: str, periodo: str) -> bytes:
    """Imprime a grade por colaborador com cabeçalhos semanais repetidos nas páginas."""
    cor_texto = HexColor(AZUL)
    nome = ParagraphStyle("Colaborador", fontName="Helvetica-Bold", fontSize=8.5, leading=11, textColor=cor_texto)
    data = ParagraphStyle("Dia", fontName="Helvetica-Bold", fontSize=6, leading=8, alignment=1, textColor=cor_texto)
    semana = ParagraphStyle("Semana", parent=data, fontSize=7, leading=9)
    quantidade_dias = len(calendario.dias)
    coluna_total = quantidade_dias + 1
    cabecalho = ["Colaborador", *([""] * quantidade_dias), "Total"]
    for i, intervalo in enumerate(calendario.semanas):
        cabecalho[1 + i * 7] = Paragraph(f"Semana de<br/>{intervalo}", semana)
    rotulos = ["", *(Paragraph(f"{dia.numero}<br/>{dia.abreviacao}", data) for dia in calendario.dias), ""]
    linhas = [cabecalho, rotulos]
    linhas.extend([Paragraph(escape(pessoa), nome), *codigos, total] for pessoa, codigos, total in
                  zip(calendario.nomes, calendario.codigos, calendario.folgas_por_pessoa, strict=True))
    linhas.extend([rotulo, *totais, sum(totais)] for rotulo, totais in calendario.totais_diarios)
    primeira_linha_total = len(linhas) - len(calendario.totais_diarios)
    largura_nome, largura_total = 125, 31
    largura_dia = (LARGURA_TABELA - largura_nome - largura_total) / quantidade_dias
    tabela = LongTable(linhas, colWidths=[largura_nome, *([largura_dia] * quantidade_dias), largura_total], repeatRows=2)
    estilo = [
        ("SPAN", (0, 0), (0, 1)), ("SPAN", (coluna_total, 0), (coluna_total, 1)),
        ("BACKGROUND", (0, 0), (-1, 1), HexColor("#EAF1F5")),
        ("BACKGROUND", (coluna_total, 2), (coluna_total, -1), HexColor("#E0ECF3")),
        ("BACKGROUND", (0, primeira_linha_total), (-1, -1), HexColor("#E0ECF3")),
        ("GRID", (0, 0), (-1, -1), 0.35, HexColor(BORDA)),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("FONTSIZE", (0, 0), (-1, -1), 8), ("TEXTCOLOR", (0, 0), (-1, -1), cor_texto),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTNAME", (0, primeira_linha_total), (-1, -1), "Helvetica-Bold"),
        ("LEFTPADDING", (1, 0), (quantidade_dias, -1), 2), ("RIGHTPADDING", (1, 0), (quantidade_dias, -1), 2),
        ("LEFTPADDING", (1, 1), (quantidade_dias, 1), 0), ("RIGHTPADDING", (1, 1), (quantidade_dias, 1), 0),
        ("TOPPADDING", (0, 2), (-1, -1), 5), ("BOTTOMPADDING", (0, 2), (-1, -1), 5),
    ]
    for coluna, dia in enumerate(calendario.dias, 1):
        estilo.append(("BACKGROUND", (coluna, 1), (coluna, 1), HexColor(dia.cor)))
        if dia.data.weekday() == 0:
            estilo.append(("SPAN", (coluna, 0), (coluna + 6, 0)))
            estilo.append(("LINEBEFORE", (coluna, 0), (coluna, -1), 1, HexColor("#92ADBF")))
    for linha, codigos in enumerate(calendario.codigos, 2):
        for coluna, codigo in enumerate(codigos, 1):
            _, fundo, cor = ESTADOS[codigo]
            estilo.append(("BACKGROUND", (coluna, linha), (coluna, linha), HexColor(fundo)))
            estilo.append(("TEXTCOLOR", (coluna, linha), (coluna, linha), HexColor(cor)))
    tabela.setStyle(estilo)
    return _pdf_com_tabelas(titulo, periodo, [tabela], legenda=calendario.legenda)


def calendario_individual_xlsx(calendario: CalendarioIndividual, titulo: str, periodo: str) -> bytes:
    """Grava a matriz mantendo datas e totais tipados e os cabeçalhos congelados."""
    arquivo = BytesIO()
    pasta = Workbook()
    folha = pasta.active
    folha.title = "Calendário individual"
    folha.freeze_panes = "B7"
    folha.sheet_view.showGridLines = False
    folha.sheet_properties.pageSetUpPr.fitToPage = True
    folha.page_setup.orientation = "landscape"
    folha.page_setup.paperSize = folha.PAPERSIZE_A4
    folha.page_setup.fitToWidth = 1
    folha.page_setup.fitToHeight = 0
    folha.print_title_rows = "1:6"
    coluna_total = len(calendario.dias) + 2
    folha.column_dimensions["A"].width = 29
    folha.column_dimensions[get_column_letter(coluna_total)].width = 9
    borda = Side(style="thin", color=BORDA[1:])
    separador = Side(style="medium", color="92ADBF")

    def escrever(linha, coluna, valor, *, fundo=None, cor=AZUL, negrito=False, tamanho=10):
        celula = folha.cell(linha, coluna, valor)
        if isinstance(valor, str):
            celula.data_type = "s"
        celula.font = Font(name="Calibri", size=tamanho, bold=negrito, color=cor[1:])
        celula.alignment = Alignment(horizontal="left" if coluna == 1 else "center", vertical="center", wrap_text=True)
        if fundo:
            celula.fill = PatternFill("solid", fgColor=fundo[1:])
        if linha >= 4:
            inicio_semana = 2 <= coluna < coluna_total and (coluna - 2) % 7 == 0
            celula.border = Border(bottom=borda, right=borda, left=separador if inicio_semana else None)
        return celula

    for linha, texto in enumerate((titulo, periodo, calendario.legenda), 1):
        folha.merge_cells(start_row=linha, end_row=linha, start_column=1, end_column=coluna_total)
        escrever(linha, 1, texto, negrito=linha == 1, tamanho=15 if linha == 1 else 10)
    folha.row_dimensions[1].height = 23
    folha.row_dimensions[3].height = 27
    fundo_cabecalho = "#EAF1F5"
    fundo_total = "#E0ECF3"
    for coluna, rotulo in ((1, "Colaborador"), (coluna_total, "Total")):
        folha.merge_cells(start_row=4, end_row=6, start_column=coluna, end_column=coluna)
        escrever(4, coluna, rotulo, fundo=fundo_cabecalho, negrito=True)
    for i, intervalo in enumerate(calendario.semanas):
        coluna = 2 + i * 7
        folha.merge_cells(start_row=4, end_row=4, start_column=coluna, end_column=coluna + 6)
        escrever(4, coluna, f"Semana de {intervalo}", fundo=fundo_cabecalho, negrito=True)
    for coluna, dia in enumerate(calendario.dias, 2):
        folha.column_dimensions[get_column_letter(coluna)].width = 6
        celula = escrever(5, coluna, dia.data, fundo=dia.cor, negrito=True)
        celula.number_format = 'dd"*"' if dia.tipo == "feriado" else "dd"
        if dia.descricao:
            celula.comment = Comment(dia.descricao, "Calendário")
        escrever(6, coluna, dia.abreviacao, fundo=dia.cor, tamanho=8)

    pessoas = zip(calendario.nomes, calendario.codigos, calendario.folgas_por_pessoa, strict=True)
    for linha, (pessoa, codigos, total) in enumerate(pessoas, 7):
        escrever(linha, 1, pessoa, negrito=True)
        for coluna, codigo in enumerate(codigos, 2):
            _, fundo, cor = ESTADOS[codigo]
            escrever(linha, coluna, codigo, fundo=fundo, cor=cor)
        escrever(linha, coluna_total, total, fundo=fundo_total, negrito=True)
    for linha, (rotulo, totais) in enumerate(calendario.totais_diarios, len(calendario.nomes) + 7):
        for coluna, valor in enumerate((rotulo, *totais, sum(totais)), 1):
            escrever(linha, coluna, valor, fundo=fundo_total, negrito=True)
    pasta.save(arquivo)
    return arquivo.getvalue()
