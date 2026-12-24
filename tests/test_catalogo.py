"""Contrato de qualidade do catálogo dos dashboards."""

from src.catalogo_dashboards import CATALOGO, catalogo_como_dataframe, obter_dashboard


def test_catalogo_tem_exatamente_100_codigos_unicos():
    quadro = catalogo_como_dataframe()
    assert len(CATALOGO) == 100
    assert quadro["codigo"].is_unique
    assert quadro["codigo"].tolist() == [f"P{numero:03d}" for numero in range(1, 101)]


def test_catalogo_registra_as_dez_partes_implementadas():
    quadro = catalogo_como_dataframe()
    assert quadro["status"].eq("Implementado").sum() == 100
    assert obter_dashboard("p001").titulo == "Painel da diretoria"
    assert obter_dashboard("P020").titulo == "Eficácia do reparo"
    assert obter_dashboard("P030").titulo == "Entrega técnica"
    assert obter_dashboard("P040").titulo == "Previsão do custo final"
    assert obter_dashboard("P050").titulo == "Aceite do cliente"
    assert obter_dashboard("P060").titulo == "Previsão comercial"
    assert obter_dashboard("P070").status == "Implementado"
    assert obter_dashboard("P080").status == "Implementado"
    assert obter_dashboard("P090").status == "Implementado"
    assert obter_dashboard("P100").rota == "/TESTAR_E_RECONCILIAR"

