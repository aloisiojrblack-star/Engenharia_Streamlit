"""Parâmetros centrais e caminhos seguros do projeto."""

from __future__ import annotations

from datetime import date
from pathlib import Path


RAIZ_PROJETO = Path(__file__).resolve().parents[1]
BANNER_APLICATIVO = RAIZ_PROJETO / "assets" / "engenharia_05_gestao_estrategica.jpg"
MANUAL_ESCALA_PDF = RAIZ_PROJETO / "output" / "pdf" / "manual_escala_5x2.pdf"
CALENDARIO_ESCALA_PDF = RAIZ_PROJETO / "output" / "pdf" / "calendario_feriados_2027_2028.pdf"
ARQUIVO_BASE_DEMO = (
    RAIZ_PROJETO
    / "outputs"
    / "projeto_engenharia_v1"
    / "base_dados_engenharia_24_meses.xlsx"
)

PERIODO_INICIO = date(2027, 1, 1)
PERIODO_FIM = date(2028, 12, 31)
DATA_INICIO_CBS_IBS_2027 = date(2027, 3, 1)
DATA_INICIO_ESCALA_5X2 = date(2026, 12, 16)
EXIBIR_VISOES_COMPLEMENTARES_ESCALA = False
DATA_INICIO_JORNADA_40H = date(2027, 12, 16)

NOME_APLICATIVO = "Engenharia e Gestão Estratégica"
VERSAO_APLICATIVO = "1.0.0"
MODO_DEMONSTRACAO = True


FONTES_OFICIAIS = {
    "reforma_cronograma": (
        "https://www.gov.br/receitafederal/pt-br/acesso-a-informacao/"
        "acoes-e-programas/reforma-tributaria-do-consumo/entenda/"
        "entenda-a-reforma-tributaria-do-consumo/"
    ),
    "reforma_adiamento": (
        "https://www.gov.br/agu/pt-br/comunicacao/noticias/"
        "ministro-toffoli-homologa-acordo-e-adia-inicio-da-reforma-tributaria"
    ),
    "cbs_2027": (
        "https://www.gov.br/fazenda/pt-br/assuntos/noticias/2026/dezembro/"
        "cartilha-da-receita-federal-tira-duvidas-sobre-a-cbs-e-desmonta-"
        "boatos-sobre-a-reforma-tributaria/"
    ),
    "escala_5x2": (
        "https://www.gov.br/trabalho-e-emprego/pt-br/assuntos/"
        "fim-da-escala-6-x-1"
    ),
    "emenda_141": (
        "https://www.planalto.gov.br/ccivil_03/constituicao/emendas/emc/"
        "emc141.htm"
    ),
}

