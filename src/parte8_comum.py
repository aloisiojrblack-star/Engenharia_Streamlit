"""Catálogo e componentes tabulares usados por locação e suporte."""

from src.painel_etapas import Base, PainelOperacao, janela, series, taxa
from src.roadmap_prompts import PROMPTS_ENGENHARIA

ETAPAS_PARTE_8 = {p.codigo: p for p in PROMPTS_ENGENHARIA if p.parte == 8}
