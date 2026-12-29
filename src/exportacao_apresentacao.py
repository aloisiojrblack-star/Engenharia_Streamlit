"""Gera o fechamento executivo em PDF e slides com elementos editáveis."""

from dataclasses import dataclass
from io import BytesIO

from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

from src.apresentacao_diretoria import (
    INDICADORES, REFERENCIAS, REVISAO_REFERENCIAS, Comparacao, FechamentoMensal, formatar_valor, rotulo_mes,
)


LARGURA, ALTURA = 960, 540
TINTA = "173047"
AZUL = "132F45"
VERDE = "096E66"
CINZA = "486275"
GELO = "EAF3F4"
BRANCO = "FFFFFF"
CORES_LEITURA = {"Melhora": VERDE, "Piora preocupante": "9E352D", "Atenção": "875518"}


@dataclass(frozen=True)
class Elemento:
    x: float
    y: float
    largura: float
    altura: float = 0
    cor: str = TINTA
    texto: str = ""
    tamanho: int = 12
    negrito: bool = False
    link: str = ""


def _texto(x, y, largura, texto, tamanho=12, *, cor=TINTA, negrito=False, link=""):
    return Elemento(x, y, largura, cor=cor, texto=texto, tamanho=tamanho, negrito=negrito, link=link)


def _retangulo(x, y, largura, altura, cor):
    return Elemento(x, y, largura, altura, cor)


def _cabecalho(mes, numeracao, titulo, subtitulo):
    return [
        _retangulo(0, 0, LARGURA, ALTURA, "F7FAFA"), _retangulo(0, 0, 13, ALTURA, VERDE),
        _texto(43, 32, 880, f"DIRETORIA E CONTRATOS  /  {rotulo_mes(mes).upper()}", 11, cor=VERDE, negrito=True),
        _texto(43, 62, 880, titulo, 32, negrito=True),
        _texto(43, 110, 880, subtitulo, 14, cor=CINZA),
        _retangulo(43, 502, 874, 1, "B6C9D0"),
        _texto(43, 514, 760, "PROJETO ENGENHARIA  /  BASE FICTÍCIA DE DEMONSTRAÇÃO", 9, cor=CINZA),
        _texto(882, 514, 40, f"{numeracao} / 5", 9, cor=CINZA),
    ]


def _grafico(fechamento, chave, topo):
    valores = [(mes, historico[chave]) for mes, historico in fechamento.historico.items()]
    limite = max((abs(valor) for _, valor in valores if valor is not None), default=0) or 1
    tem_negativo = any(valor is not None and valor < 0 for _, valor in valores)
    x_origem, escala = (765, 104) if tem_negativo else (675, 180)
    elementos = [_texto(615, topo, 295, INDICADORES[chave].nome, 13, negrito=True),
                 _retangulo(x_origem - 0.5, topo + 25, 1, 79, "B6C9D0")]
    for i, (mes, valor) in enumerate(valores):
        y = topo + 28 + i * 25
        elementos.append(_texto(615, y, 55, f"{mes.month:02d}/{mes.year}", 9, cor=CINZA))
        if valor:
            tamanho = escala * abs(valor) / limite
            elementos.append(_retangulo(x_origem - tamanho if valor < 0 else x_origem, y - 1, tamanho, 11,
                                        VERDE if mes == fechamento.mes else "A6C9CC"))
        elementos.append(_texto(675, y + 11, 228, formatar_valor(chave, valor), 9, cor=CINZA))
    return elementos


def _tabela(indicadores: tuple[Comparacao, ...]) -> list[Elemento]:
    elementos = []
    for x, largura, rotulo in ((52, 194, "Indicador"), (250, 122, "Mês atual"),
                                (374, 103, "Mês anterior"), (480, 111, "Variação / leitura")):
        elementos.append(_texto(x, 154, largura, rotulo, 11, negrito=True))
    for i, item in enumerate(indicadores):
        y = 181 + i * 53
        elementos += [
            _retangulo(43, y - 7, 550, 46, GELO if i % 2 == 0 else BRANCO),
            _texto(52, y, 194, INDICADORES[item.chave].nome, 12, negrito=True),
            _texto(250, y, 122, formatar_valor(item.chave, item.atual), 12),
            _texto(374, y, 103, formatar_valor(item.chave, item.anterior), 11, cor=CINZA),
            _texto(480, y, 111, item.variacao_formatada, 11, negrito=True),
            _texto(480, y + 17, 111, item.leitura, 10, cor=CORES_LEITURA.get(item.leitura, CINZA)),
        ]
    return elementos


def _paginas(fechamento):
    mes = fechamento.mes
    primeira = _cabecalho(mes, 1, "Fechamento executivo", fechamento.resumo)
    for i, indice in enumerate((0, 2, 6, 7)):
        item = fechamento.comparacoes[indice]
        x = 43 + 220 * i
        primeira += [
            _retangulo(x, 154, 209, 115, GELO),
            _texto(x + 12, 169, 186, INDICADORES[item.chave].nome, 12, negrito=True),
            _texto(x + 12, 196, 186, formatar_valor(item.chave, item.atual), 22, negrito=True),
            _texto(x + 12, 233, 186, f"{item.leitura}  ·  {item.variacao_formatada}", 10,
                   cor=CORES_LEITURA.get(item.leitura, CINZA)),
        ]
    primeira.append(_texto(43, 308, 874, "Onde concentrar a reunião", 20, negrito=True))
    if fechamento.prioridades:
        foco = fechamento.prioridades[0]
        indicador = INDICADORES[foco.chave]
        primeira += [_texto(43, 348, 874, f"{indicador.nome}  ·  {foco.leitura}  ·  {foco.variacao_formatada}", 16,
                            cor=CORES_LEITURA[foco.leitura], negrito=True),
                     _texto(43, 385, 874, indicador.acao, 15)]
    else:
        primeira.append(_texto(43, 348, 874, "Revise os indicadores de receita, margem, entregas e prazos do fechamento.", 16))

    comparacao = f"Comparação com {rotulo_mes(mes - 1).lower()}" if mes - 1 in fechamento.historico else "Primeiro fechamento disponível"
    financeiro = _cabecalho(mes, 2, "Receita, margem e carteira", comparacao)
    financeiro += _tabela(fechamento.comparacoes[:5]) + _grafico(fechamento, "receita", 152) + _grafico(fechamento, "margem", 292)
    operacao = _cabecalho(mes, 3, "Entregas, atrasos e capacidade", comparacao)
    operacao += _tabela(fechamento.comparacoes[5:]) + _grafico(fechamento, "entregas", 152) + _grafico(fechamento, "atrasos", 292)

    acoes = _cabecalho(mes, 4, "Decisões para o próximo ciclo", "Comece pelos maiores desvios em relação aos limites de atenção.")
    for i, item in enumerate(fechamento.prioridades[:3]):
        y = 150 + 109 * i
        indicador = INDICADORES[item.chave]
        acoes += [_retangulo(43, y, 874, 94, GELO),
                  _texto(57, y + 12, 843, f"{indicador.area}  /  {indicador.nome}", 17, negrito=True),
                  _texto(57, y + 41, 843, f"{formatar_valor(item.chave, item.anterior)} → {formatar_valor(item.chave, item.atual)}  ·  {item.leitura}",
                         13, cor=CORES_LEITURA[item.leitura]),
                  _texto(57, y + 65, 843, indicador.acao, 12)]
    if not fechamento.prioridades:
        acoes.append(_texto(43, 162, 874, "Nenhuma piora comparável sinalizada. Registre os encaminhamentos da reunião para o próximo fechamento.", 17))

    metodo = _cabecalho(mes, 5, "Como interpretar os números", "Taxas variam em pontos percentuais. Os demais indicadores usam variação percentual.")
    for i, indicador in enumerate(INDICADORES.values()):
        x, y = 43 + 449 * (i // 5), 151 + 46 * (i % 5)
        limite = f" Alerta a partir de {indicador.limite_formatado} de piora." if indicador.limite else ""
        metodo += [_texto(x, y, 424, indicador.nome, 12, negrito=True),
                   _texto(x, y + 16, 419, indicador.definicao + limite, 10, cor=CINZA)]
    metodo += [_texto(43, 394, 874, f"Referências do formato  /  Revisão em {REVISAO_REFERENCIAS:%d/%m/%Y}", 13, negrito=True)]
    for i, (rotulo, url) in enumerate(REFERENCIAS):
        metodo.append(_texto(43, 421 + 21 * i, 874, rotulo, 11, cor=VERDE, link=url))
    return [primeira, financeiro, operacao, acoes, metodo]


def exportar_apresentacao_pdf(fechamento: FechamentoMensal) -> bytes:
    arquivo = BytesIO()
    pdf = Canvas(arquivo, pagesize=(LARGURA, ALTURA))
    pdf.setTitle(f"Fechamento executivo · {rotulo_mes(fechamento.mes)}")
    for elementos in _paginas(fechamento):
        for item in elementos:
            pdf.setFillColor(HexColor(f"#{item.cor}"))
            if not item.texto:
                pdf.rect(item.x, ALTURA - item.y - item.altura, item.largura, item.altura, stroke=0, fill=1)
                continue
            fonte = "Helvetica-Bold" if item.negrito else "Helvetica"
            pdf.setFont(fonte, item.tamanho)
            for i, linha in enumerate(simpleSplit(item.texto.replace("→", "para"), fonte, item.tamanho, item.largura)):
                pdf.drawString(item.x, ALTURA - item.y - item.tamanho * (0.82 + i * 1.22), linha)
            if item.link:
                pdf.linkURL(item.link, (item.x, ALTURA - item.y - item.tamanho, item.x + item.largura, ALTURA - item.y))
        pdf.showPage()
    pdf.save()
    return arquivo.getvalue()


def exportar_apresentacao_pptx(fechamento: FechamentoMensal) -> bytes:
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.util import Pt

    arquivo = BytesIO()
    apresentacao = Presentation()
    apresentacao.slide_width, apresentacao.slide_height = Pt(LARGURA), Pt(ALTURA)
    apresentacao.core_properties.title = f"Fechamento executivo · {rotulo_mes(fechamento.mes)}"
    for elementos in _paginas(fechamento):
        slide = apresentacao.slides.add_slide(apresentacao.slide_layouts[6])
        for item in elementos:
            cor = RGBColor.from_string(item.cor)
            if not item.texto:
                forma = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Pt(item.x), Pt(item.y), Pt(item.largura), Pt(item.altura))
                forma.fill.solid()
                forma.fill.fore_color.rgb = cor
                forma.line.fill.background()
                continue
            caixa = slide.shapes.add_textbox(Pt(item.x), Pt(item.y - 2), Pt(item.largura), Pt(item.tamanho * 2.5))
            quadro = caixa.text_frame
            quadro.margin_left = quadro.margin_right = quadro.margin_top = quadro.margin_bottom = 0
            quadro.word_wrap = True
            trecho = quadro.paragraphs[0].add_run()
            trecho.text = item.texto
            if item.link:
                trecho.hyperlink.address = item.link
            trecho.font.name = "Arial"
            trecho.font.size = Pt(item.tamanho)
            trecho.font.bold = item.negrito
            trecho.font.color.rgb = cor
    apresentacao.save(arquivo)
    return arquivo.getvalue()
