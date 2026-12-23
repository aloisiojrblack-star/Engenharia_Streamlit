"""Formatação de valores sem depender da configuração regional do servidor."""

from __future__ import annotations

from decimal import Decimal


def moeda_br(valor: float | int | Decimal) -> str:
    """Formata um número no padrão monetário brasileiro."""

    texto = f"{float(valor):,.2f}"
    texto = texto.replace(",", "_").replace(".", ",").replace("_", ".")
    return f"R$ {texto}"


def numero_br(valor: float | int, casas: int = 0) -> str:
    """Formata um número com separadores brasileiros."""

    texto = f"{float(valor):,.{casas}f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def percentual_br(valor_decimal: float, casas: int = 1) -> str:
    """Formata uma taxa armazenada entre 0 e 1."""

    return f"{numero_br(valor_decimal * 100, casas)}%"

