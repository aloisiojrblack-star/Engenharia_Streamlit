"""Gera o PDF de referência distribuído com a aplicação Streamlit."""

from datetime import date

from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

from src.calendario_escala import DATAS_MOVEIS, FERIADOS_ESTADUAIS_SP, FERIADOS_MUNICIPAIS_CAPITAL_SP, FERIADOS_NACIONAIS
from src.configuracao import CALENDARIO_ESCALA_PDF, PERIODO_FIM, PERIODO_INICIO
from src.escala_trabalho import DIAS_SEMANA


MARINHO = HexColor("#17324D")
VERDE = HexColor("#0F766E")
LINHA = HexColor("#C7D5DE")
CORES = {
    "Nacional": "#E4F4EC", "Estadual SP": "#C2E7D9", "Ponto facultativo": "#D2EDEA",
    "Conferir localmente": "#EDF5E9", "Municipal · São Paulo": "#C2E7D9", "Municipal (exemplo)": "#EDF5E9",
}
FONTES = (
    ("Feriados nacionais — Lei nº 10.607/2002", "https://www.planalto.gov.br/ccivil_03/leis/2002/l10607.htm"),
    ("Nossa Senhora Aparecida — Lei nº 6.802/1980", "https://www.planalto.gov.br/ccivil_03/leis/l6802.htm"),
    ("Consciência Negra — Lei nº 14.759/2023", "https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2023/lei/l14759.htm"),
    ("Nove de Julho — Lei estadual nº 9.497/1997", "https://www.al.sp.gov.br/repositorio/legislacao/lei/1997/compilacao-lei-9497-05.03.1997.html"),
    ("Aniversário da capital — Lei municipal nº 14.485/2007, art. 10", "https://legislacao.prefeitura.sp.gov.br/lei-20000-de-19-de-julho-de-2007/consolidado"),
    ("Calendário das repartições de SP em 2027 — Decreto nº 71.128/2026", "https://normas.sp.gov.br/id/urn%3Alex%3Abr%3Bsao.paulo%3Aestadual%3Adecreto%3A2026-12-21%3B71128"),
    ("Datas móveis de 2028 — planejamento do STJ", "https://www.stj.jus.br/sites/portalp/SiteAssets/documentos/77025_calendario_stj_2027_Decisoes_21-10-2026%20%281%29.pdf#page=30"),
    ("Feriados religiosos municipais — Lei nº 9.093/1995", "https://www.planalto.gov.br/ccivil_03/leis/l9093.htm"),
    ("Aniversário de Guarulhos — Diário Oficial do município", "https://diariooficial.guarulhos.sp.gov.br/uploads/pdf/1539999038.pdf#page=1"),
)


def linhas_ano(ano: int) -> list[tuple[date, str, str]]:
    linhas = [(date(ano, mes, dia), nome, "Nacional") for (mes, dia), nome in FERIADOS_NACIONAIS.items()]
    linhas.extend((date(ano, mes, dia), nome, "Estadual SP") for (mes, dia), nome in FERIADOS_ESTADUAIS_SP.items())
    linhas.extend((date(ano, mes, dia), nome, "Municipal · São Paulo")
                  for (mes, dia), nome in FERIADOS_MUNICIPAIS_CAPITAL_SP.items())
    linhas.extend((dia, nome.split(" · ")[0], "Ponto facultativo" if tipo == "facultativo" else "Conferir localmente")
                  for dia, (tipo, nome) in DATAS_MOVEIS.items() if dia.year == ano)
    linhas.append((date(ano, 12, 8), "Aniversário de Guarulhos", "Municipal (exemplo)"))
    return sorted(linhas)


def pagina(pdf: Canvas, ano: int) -> None:
    largura, altura = A4
    margem = 40
    area = largura - 2 * margem
    pdf.setFillColor(VERDE)
    pdf.rect(0, altura - 10, largura, 10, stroke=0, fill=1)
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(margem, 795, "PROJETO ENGENHARIA  /  ESCALA 5x2")
    pdf.setFillColor(MARINHO)
    pdf.setFont("Helvetica-Bold", 28)
    pdf.drawString(margem, 759, f"Calendário de feriados {ano}")
    pdf.setFont("Helvetica", 11)
    pdf.drawString(margem, 738, "Brasil e Estado de São Paulo · Referência para planejar escalas")

    y = 716
    posicoes = (margem + 10, margem + 84, margem + 158, margem + 376)
    pdf.setFillColor(MARINHO)
    pdf.roundRect(margem, y - 24, area, 24, 4, stroke=0, fill=1)
    pdf.setFillColor(white)
    pdf.setFont("Helvetica-Bold", 9)
    for x, coluna in zip(posicoes, ("Data", "Dia da semana", "Ocasião", "Abrangência"), strict=True):
        pdf.drawString(x, y - 16, coluna)
    y -= 24
    for dia, nome, categoria in linhas_ano(ano):
        pdf.setFillColor(HexColor(CORES[categoria]))
        pdf.rect(margem, y - 22, area, 22, stroke=0, fill=1)
        pdf.setStrokeColor(white)
        pdf.line(margem, y - 22, largura - margem, y - 22)
        pdf.setFillColor(MARINHO)
        pdf.setFont("Helvetica-Bold", 9)
        pdf.drawString(posicoes[0], y - 14, f"{dia:%d/%m/%Y}")
        pdf.setFont("Helvetica", 9)
        for x, valor in zip(posicoes[1:], (DIAS_SEMANA[dia.weekday()], nome, categoria), strict=True):
            pdf.drawString(x, y - 14, valor)
        y -= 22

    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(margem, y - 24, "Expediente e folgas")
    pdf.setFont("Helvetica", 9)
    texto = (
        "Carnaval e Cinzas são referências de ponto facultativo. Confira o horário de Cinzas, a regra municipal",
        "e o acordo aplicável à unidade. A Sexta-feira da Paixão e Corpus Christi exigem conferência local.",
        "Use Feriados municipais na guia Escala 5x2 para cadastrar as datas da sua unidade.",
    )
    for i, frase in enumerate(texto):
        pdf.drawString(margem, y - 39 - 13 * i, frase)

    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(margem, 216, "Fontes para conferência")
    pdf.setFont("Helvetica", 9)
    pdf.setFillColor(VERDE)
    for i, (titulo, url) in enumerate(FONTES):
        linha = 199 - 15 * i
        pdf.drawString(margem, linha, titulo)
        pdf.linkURL(url, (margem, linha - 2, margem + pdf.stringWidth(titulo), linha + 9))

    pdf.setStrokeColor(LINHA)
    pdf.line(margem, 49, largura - margem, 49)
    pdf.setFillColor(MARINHO)
    pdf.drawString(margem, 32, "Calendário de referência · Confira os feriados do município da sua unidade.")
    pdf.showPage()


def main() -> None:
    CALENDARIO_ESCALA_PDF.parent.mkdir(parents=True, exist_ok=True)
    pdf = Canvas(str(CALENDARIO_ESCALA_PDF), pagesize=A4, invariant=True)
    pdf.setTitle("Calendário de feriados 2027 e 2028")
    pdf.setAuthor("Projeto Engenharia")
    for ano in range(PERIODO_INICIO.year, PERIODO_FIM.year + 1):
        pagina(pdf, ano)
    pdf.save()


if __name__ == "__main__":
    main()
