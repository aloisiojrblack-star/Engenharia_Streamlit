"""Testes dos parâmetros explícitos da simulação tributária."""

from datetime import date
from decimal import Decimal

import pytest

from src.tributacao import (
    calcular_creditos_fornecedor,
    calcular_nota_servico,
    comparar_antes_depois,
    obter_regra_tributaria,
)


def test_comparativo_separa_documento_carga_e_variacao_sem_base():
    quadro = comparar_antes_depois(10_000).set_index("Componente")
    assert quadro.loc["Total do documento", "Diferença"] == Decimal("1050.00")
    assert quadro.loc["Total do documento", "Variação %"] == Decimal("0.105")
    assert quadro.loc["Carga simulada", "Até 28/02/2027"] == Decimal("865.00")
    assert quadro.loc["Carga simulada", "Desde 01/03/2027"] == Decimal("1550.00")
    assert quadro.loc["PIS", "Variação %"] == Decimal("-1")
    assert quadro.loc["PIS", "Resultado"] == "Diminuiu"
    assert quadro.loc["CBS", "Variação %"] is None
    assert quadro.loc["CBS", "Resultado"] == "Aumentou"
    assert quadro.loc["ISS parametrizado", "Resultado"] == "Sem mudança"


def test_comparativo_usa_regime_iss_das_e_credito_informados():
    quadro = comparar_antes_depois(
        10_000, regime="simples_hibrido", aliquota_iss="0.02",
        aliquota_das_ou_outros="0.03", credito_cbs=1_500, credito_ibs=5,
    ).set_index("Componente")
    assert quadro.loc["Carga simulada", "Até 28/02/2027"] == Decimal("500.00")
    assert quadro.loc["Carga simulada", "Desde 01/03/2027"] == Decimal("505.00")
    assert quadro.loc["Crédito CBS aplicado", "Desde 01/03/2027"] == Decimal("1040.00")
    assert quadro.loc["Total do documento", "Desde 01/03/2027"] == Decimal("11050.00")
    assert comparar_antes_depois(0)["Variação %"].isna().all()


def test_corte_excepcional_em_primeiro_de_marco_de_2027():
    antes = obter_regra_tributaria(date(2027, 2, 28))
    depois = obter_regra_tributaria(date(2027, 3, 1))
    assert antes.cbs == Decimal("0")
    assert antes.pis == Decimal("0.0065")
    assert depois.cbs == Decimal("0.104")
    assert depois.ibs == Decimal("0.001")
    assert depois.pis == Decimal("0")


def test_cbs_e_ibs_sao_adicionados_por_fora_no_regime_regular():
    resultado = calcular_nota_servico(10_000, date(2027, 3, 1), aliquota_iss="0.05")
    assert resultado["cbs"] == Decimal("1040.00")
    assert resultado["ibs"] == Decimal("10.00")
    assert resultado["iss"] == Decimal("500.00")
    assert resultado["total_documento"] == Decimal("11050.00")
    assert resultado["carga_total_simulada"] == Decimal("1550.00")


def test_credito_exige_todas_as_condicoes_basicas():
    elegivel = calcular_creditos_fornecedor(
        5_000,
        date(2027, 3, 1),
        documento_idoneo=True,
        tributo_extinto=True,
        uso_empresarial=True,
    )
    bloqueado = calcular_creditos_fornecedor(
        5_000,
        date(2027, 3, 1),
        documento_idoneo=False,
        tributo_extinto=True,
        uso_empresarial=True,
    )
    assert elegivel == {"credito_cbs": Decimal("520.00"), "credito_ibs": Decimal("5.00")}
    assert bloqueado == {"credito_cbs": Decimal("0.00"), "credito_ibs": Decimal("0.00")}


def test_valor_negativo_e_rejeitado():
    with pytest.raises(ValueError, match="negativo"):
        calcular_nota_servico(-1, date(2027, 3, 1))

