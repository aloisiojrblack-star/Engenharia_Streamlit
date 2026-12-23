"""Testes das dez etapas de instalações e comissionamento da Parte 3."""

from datetime import date

import numpy as np

from src.parte3_instalacoes import (
    ETAPAS_PARTE_3,
    construir_etapa_parte3,
    instalacoes_enriquecidas,
)


INICIO = date(2027, 1, 1)
FIM = date(2028, 6, 30)


def test_parte_3_tem_os_dez_prompts_em_ordem():
    assert [etapa.codigo for etapa in ETAPAS_PARTE_3] == [
        f"P{numero:03d}" for numero in range(21, 31)
    ]
    assert ETAPAS_PARTE_3[0].rota == "/CARTEIRA_DE_INSTALACOES"
    assert ETAPAS_PARTE_3[-1].rota == "/ENTREGA_TECNICA"


def test_base_da_parte_3_tem_volumes_e_relacionamentos_validos(base_demo):
    esperados = {
        "Instalacoes": 24,
        "Prontidao_Instalacoes": 144,
        "Janelas_Parada": 48,
        "Avanco_Montagem": 96,
        "Ativos_Eletricos": 72,
        "Inspecoes_Eletricas": 108,
        "Testes_Aceitacao": 96,
        "Pendencias_Comissionamento": 72,
        "Horas_Instalacao": 96,
        "Entregas_Tecnicas": 96,
    }
    for aba, quantidade in esperados.items():
        assert len(base_demo[aba]) == quantidade

    instalacoes = set(base_demo["Instalacoes"]["instalacao_id"])
    assert set(base_demo["Prontidao_Instalacoes"]["instalacao_id"]).issubset(instalacoes)
    assert set(base_demo["Testes_Aceitacao"]["instalacao_id"]).issubset(instalacoes)
    assert instalacoes_enriquecidas(base_demo)["instalacao_id"].is_unique


def test_todas_as_etapas_entregam_metricas_grafico_e_registros(base_demo):
    for etapa in ETAPAS_PARTE_3:
        resultado = construir_etapa_parte3(base_demo, etapa.codigo, INICIO, FIM)
        assert resultado["etapa"] == etapa
        assert len(resultado["metricas"]) == 5
        assert not resultado["grafico"].empty
        assert not resultado["registros"].empty
        assert resultado["fontes"]
        assert resultado["nota"]


def test_avanco_preserva_quantidades_e_pesos(base_demo):
    avanco = base_demo["Avanco_Montagem"]
    assert avanco["quantidade_aceita"].le(avanco["quantidade_instalada"]).all()
    assert avanco["quantidade_instalada"].le(avanco["quantidade_prevista"]).all()
    pesos = avanco.groupby("instalacao_id")["peso_planejamento"].sum()
    assert np.allclose(pesos, 1.0)


def test_janelas_e_testes_mantem_regras_explicitas(base_demo):
    janelas = base_demo["Janelas_Parada"]
    assert (
        janelas["ultrapassa_janela"].astype(bool)
        == janelas["duracao_prevista_horas"].gt(janelas["horas_autorizadas"])
    ).all()

    testes = base_demo["Testes_Aceitacao"]
    assert not (
        testes["primeira_aprovacao"].astype(bool)
        & testes["aprovacao_apos_correcao"].astype(bool)
    ).any()


def test_horas_e_entrega_tecnica_reconciliam(base_demo):
    horas = construir_etapa_parte3(base_demo, "P029", INICIO, FIM)["registros"]
    assert np.allclose(
        horas["desvio_horas"], horas["horas_apontadas"] - horas["horas_orcadas"]
    )

    entrega = construir_etapa_parte3(base_demo, "P030", INICIO, FIM)["registros"]
    completos = entrega.groupby("instalacao_id")["status_item"].apply(
        lambda serie: serie.eq("Entregue").all()
    )
    assert completos.any()
    assert (~completos).any()
