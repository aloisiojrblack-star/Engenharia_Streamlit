"""Fixtures compartilhadas para a suíte do projeto."""

from __future__ import annotations

import pytest

from src.dados import carregar_base_excel


@pytest.fixture(scope="session")
def base_demo():
    """Carrega a planilha demonstrativa uma única vez por sessão."""

    return carregar_base_excel()

