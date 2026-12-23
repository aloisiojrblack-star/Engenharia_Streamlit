"""Simulações transparentes da transição tributária do consumo em 2027.

Os cálculos são educacionais e usam parâmetros explícitos. Eles não substituem
a apuração do contador, a classificação NBS/NCM, o regulamento municipal ou a
análise do documento fiscal eletrônico aplicável à operação.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP

import pandas as pd

from src.configuracao import DATA_INICIO_CBS_IBS_2027


CENTAVOS = Decimal("0.01")


def _decimal(valor: Decimal | float | int | str) -> Decimal:
    return Decimal(str(valor))


def _moeda(valor: Decimal) -> Decimal:
    return valor.quantize(CENTAVOS, rounding=ROUND_HALF_UP)


def _data(valor: date | datetime | pd.Timestamp) -> date:
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, pd.Timestamp):
        return valor.date()
    return valor


@dataclass(frozen=True)
class RegraTributaria:
    nome: str
    inicio: date | None
    fim: date | None
    pis: Decimal
    cofins: Decimal
    cbs: Decimal
    ibs: Decimal
    descricao: str


REGRA_ATE_FEVEREIRO_2027 = RegraTributaria(
    nome="Regime preservado até 28/02/2027",
    inicio=None,
    fim=date(2027, 2, 28),
    pis=Decimal("0.0065"),
    cofins=Decimal("0.0300"),
    cbs=Decimal("0"),
    ibs=Decimal("0"),
    descricao=(
        "Premissa demonstrativa de PIS 0,65% e Cofins 3,00%. O acordo homologado "
        "no STF preservou até 28/02/2027 o regime vigente em 31/12/2026."
    ),
)
REGRA_DESDE_MARCO_2027 = RegraTributaria(
    nome="Transição CBS/IBS desde 01/03/2027",
    inicio=DATA_INICIO_CBS_IBS_2027,
    fim=None,
    pis=Decimal("0"),
    cofins=Decimal("0"),
    cbs=Decimal("0.104"),
    ibs=Decimal("0.001"),
    descricao=(
        "CBS padrão de 10,4% e IBS de transição de 0,1%. PIS e Cofins deixam de "
        "ser usados nesta simulação. ISS continua como parâmetro separado."
    ),
)


def obter_regra_tributaria(referencia: date | datetime | pd.Timestamp) -> RegraTributaria:
    """Seleciona a regra por data, incluindo o adiamento excepcional para março."""

    return (
        REGRA_ATE_FEVEREIRO_2027
        if _data(referencia) < DATA_INICIO_CBS_IBS_2027
        else REGRA_DESDE_MARCO_2027
    )


def calcular_creditos_fornecedor(
    valor_base_compra: Decimal | float | int | str,
    referencia: date | datetime | pd.Timestamp,
    *,
    documento_idoneo: bool,
    tributo_extinto: bool,
    uso_empresarial: bool,
) -> dict[str, Decimal]:
    """Simula créditos de CBS/IBS sujeitos a condições básicas explicitadas."""

    base = _decimal(valor_base_compra)
    if base < 0:
        raise ValueError("O valor da compra não pode ser negativo.")
    regra = obter_regra_tributaria(referencia)
    elegivel = all((documento_idoneo, tributo_extinto, uso_empresarial))
    if regra.cbs == 0 or not elegivel:
        return {"credito_cbs": Decimal("0.00"), "credito_ibs": Decimal("0.00")}
    return {
        "credito_cbs": _moeda(base * regra.cbs),
        "credito_ibs": _moeda(base * regra.ibs),
    }


def calcular_nota_servico(
    valor_base: Decimal | float | int | str,
    referencia: date | datetime | pd.Timestamp,
    *,
    aliquota_iss: Decimal | float | int | str = "0.05",
    regime: str = "regular",
    aliquota_das_ou_outros: Decimal | float | int | str = "0",
    credito_cbs: Decimal | float | int | str = "0",
    credito_ibs: Decimal | float | int | str = "0",
) -> dict[str, object]:
    """Calcula uma prévia de tributos e documento para serviços fictícios.

    ``valor_base`` representa o valor da operação antes da CBS e do IBS. No
    regime regular, CBS e IBS são destacados por fora após a data de corte.
    O ISS permanece um parâmetro separado durante a transição.
    """

    base = _decimal(valor_base)
    iss_pct = _decimal(aliquota_iss)
    outros_pct = _decimal(aliquota_das_ou_outros)
    if base < 0:
        raise ValueError("O valor base não pode ser negativo.")
    for nome, taxa in {"ISS": iss_pct, "DAS/outros": outros_pct}.items():
        if taxa < 0 or taxa > 1:
            raise ValueError(f"A alíquota de {nome} deve ficar entre 0 e 1.")

    regra = obter_regra_tributaria(referencia)
    regime_normalizado = regime.strip().lower()
    if regime_normalizado not in {"regular", "simples_tradicional", "simples_hibrido"}:
        raise ValueError("Regime inválido para a simulação.")

    pis = _moeda(base * regra.pis) if regime_normalizado == "regular" else Decimal("0.00")
    cofins = (
        _moeda(base * regra.cofins) if regime_normalizado == "regular" else Decimal("0.00")
    )
    iss = _moeda(base * iss_pct)
    das_ou_outros = _moeda(base * outros_pct)

    usa_cbs_ibs_fora = regra.cbs > 0 and regime_normalizado in {
        "regular",
        "simples_hibrido",
    }
    cbs = _moeda(base * regra.cbs) if usa_cbs_ibs_fora else Decimal("0.00")
    ibs = _moeda(base * regra.ibs) if usa_cbs_ibs_fora else Decimal("0.00")
    total_documento = _moeda(base + cbs + ibs)

    credito_cbs_valor = min(_decimal(credito_cbs), cbs)
    credito_ibs_valor = min(_decimal(credito_ibs), ibs)
    debito_consumo = pis + cofins + cbs + ibs
    saldo_consumo = _moeda(debito_consumo - credito_cbs_valor - credito_ibs_valor)
    carga_total = _moeda(saldo_consumo + iss + das_ou_outros)

    return {
        "regra": regra.nome,
        "regime": regime_normalizado,
        "valor_base": _moeda(base),
        "pis": pis,
        "cofins": cofins,
        "cbs": cbs,
        "ibs": ibs,
        "iss": iss,
        "das_ou_outros": das_ou_outros,
        "credito_cbs": _moeda(credito_cbs_valor),
        "credito_ibs": _moeda(credito_ibs_valor),
        "saldo_tributos_consumo": saldo_consumo,
        "carga_total_simulada": carga_total,
        "total_documento": total_documento,
        "aliquota_efetiva_simulada": (
            (carga_total / base).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
            if base
            else Decimal("0")
        ),
        "descricao_regra": regra.descricao,
    }


def comparar_antes_depois(
    valor_base: Decimal | float | int | str,
    *,
    aliquota_iss: Decimal | float | int | str = "0.05",
    regime: str = "regular",
    aliquota_das_ou_outros: Decimal | float | int | str = "0",
    credito_cbs: Decimal | float | int | str = "0",
    credito_ibs: Decimal | float | int | str = "0",
) -> pd.DataFrame:
    """Compara a mesma operação nos dois períodos, com diferença e variação relativa."""

    parametros = {
        "aliquota_iss": aliquota_iss,
        "regime": regime,
        "aliquota_das_ou_outros": aliquota_das_ou_outros,
        "credito_cbs": credito_cbs,
        "credito_ibs": credito_ibs,
    }
    corte = DATA_INICIO_CBS_IBS_2027
    antes = calcular_nota_servico(valor_base, corte - timedelta(days=1), **parametros)
    depois = calcular_nota_servico(valor_base, corte, **parametros)
    campos = [
        ("Total do documento", "total_documento"),
        ("Carga simulada", "carga_total_simulada"),
        ("Valor base", "valor_base"),
        ("PIS", "pis"),
        ("Cofins", "cofins"),
        ("CBS", "cbs"),
        ("IBS", "ibs"),
        ("ISS parametrizado", "iss"),
        ("DAS/outros", "das_ou_outros"),
        ("Crédito CBS aplicado", "credito_cbs"),
        ("Crédito IBS aplicado", "credito_ibs"),
    ]
    linhas = []
    for rotulo, chave in campos:
        anterior = antes[chave]
        atual = depois[chave]
        diferenca = atual - anterior
        linhas.append({
            "Componente": rotulo,
            "Até 28/02/2027": anterior,
            "Desde 01/03/2027": atual,
            "Diferença": diferenca,
            "Variação %": diferenca / anterior if anterior else None,
            "Resultado": "Aumentou" if diferenca > 0 else "Diminuiu" if diferenca < 0 else "Sem mudança",
        })
    return pd.DataFrame(linhas)


def regra_como_dict(referencia: date) -> dict[str, object]:
    """Expõe a regra em formato serializável para auditoria e testes."""

    return asdict(obter_regra_tributaria(referencia))

