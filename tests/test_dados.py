"""Testes de integridade da planilha fictícia entregue."""

import pandas as pd

from src.dados import ABAS_OBRIGATORIAS, base_valida, validar_base


def test_base_contem_abas_obrigatorias_e_passou_na_auditoria(base_demo):
    assert ABAS_OBRIGATORIAS.issubset(base_demo)
    auditoria = validar_base(base_demo)
    assert base_valida(base_demo)
    assert auditoria["status"].eq("OK").all(), auditoria.to_dict("records")


def test_base_cobre_dois_anos_completos_e_usa_identidades_ficticias(base_demo):
    ordens = base_demo["Ordens_Servico"]
    meses = pd.to_datetime(ordens["data_abertura"]).dt.to_period("M").nunique()
    assert meses == 24
    assert ordens["data_abertura"].min() == pd.Timestamp("2027-01-01")
    assert ordens["data_abertura"].max() == pd.Timestamp("2028-12-31")
    assert base_demo["Colaboradores"]["email_ficticio"].str.endswith("@example.com").all()
    assert base_demo["Fornecedores"]["email_ficticio"].str.endswith("@example.com").all()


def test_relacionamentos_principais_nao_tem_orfaos(base_demo):
    ordens = base_demo["Ordens_Servico"]
    assert set(ordens["contrato_id"]).issubset(set(base_demo["Contratos"]["contrato_id"]))
    assert set(ordens["equipe_id"]).issubset(set(base_demo["Equipes"]["equipe_id"]))
    assert set(base_demo["Compras"]["fornecedor_id"]).issubset(set(base_demo["Fornecedores"]["fornecedor_id"]))
    assert set(ordens["ativo_id"].dropna()).issubset(set(base_demo["Ativos"]["ativo_id"]))
    assert set(base_demo["Eventos_Manutencao"]["os_id"]).issubset(set(ordens["os_id"]))
    assert set(base_demo["Leituras_Ativos"]["ativo_id"]).issubset(set(base_demo["Ativos"]["ativo_id"]))

