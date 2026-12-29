from io import BytesIO

import pandas as pd
import pytest
from pptx import Presentation

from src.apresentacao_diretoria import Comparacao, fechar_mes
from src.exportacao_apresentacao import exportar_apresentacao_pdf, exportar_apresentacao_pptx


def test_fechamento_confere_valores_datas_e_mes_anterior(base_demo):
    mes = pd.Period("2028-12", "M")
    fechamento = fechar_mes(base_demo, mes)
    assert list(fechamento.historico) == [mes - 2, mes - 1, mes]
    assert len(fechamento.comparacoes) == 10
    ordens = base_demo["Ordens_Servico"]
    abertas = ordens[pd.to_datetime(ordens["data_abertura"]).dt.to_period("M") == mes]
    entregas = ordens[pd.to_datetime(ordens["data_conclusao"]).dt.to_period("M") == mes]
    assert fechamento.historico[mes]["receita"] == pytest.approx(abertas["receita_os"].sum())
    assert fechamento.historico[mes]["entregas"] == len(entregas)
    assert fechamento.comparacoes[0].anterior == fechamento.historico[mes - 1]["receita"]
    primeiro = fechar_mes(base_demo, pd.Period("2027-01", "M"))
    assert all(item.leitura == "Sem comparação" for item in primeiro.comparacoes)


def test_variacoes_e_alertas_respeitam_unidade_e_sentido():
    assert Comparacao("prazo", .40, .50).variacao_formatada == "-10,0 p.p."
    assert Comparacao("prazo", .40, .50).leitura == "Piora preocupante"
    assert Comparacao("atrasos", 7, 10).leitura == "Melhora"
    assert Comparacao("atrasos", 4, 0).variacao_formatada == "Base zero"
    assert Comparacao("atrasos", 4, 0).leitura == "Piora preocupante"
    assert Comparacao("horas_livres", 5, 10).leitura == "Acompanhar"


def test_downloads_executivos_geram_cinco_paginas_e_slides_editaveis(base_demo):
    fechamento = fechar_mes(base_demo, pd.Period("2028-12", "M"))
    pdf = exportar_apresentacao_pdf(fechamento)
    assert pdf.startswith(b"%PDF-") and b"/Count 5" in pdf
    pptx = Presentation(BytesIO(exportar_apresentacao_pptx(fechamento)))
    assert len(pptx.slides) == 5
    textos = [forma.text for slide in pptx.slides for forma in slide.shapes if forma.has_text_frame]
    assert "Fechamento executivo" in textos and "OS em atraso no fechamento" in textos
