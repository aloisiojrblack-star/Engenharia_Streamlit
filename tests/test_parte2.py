"""Testes das dez etapas de ordens e manutenção industrial da Parte 2."""

from datetime import date

import pandas as pd

from src.parte2_manutencao import (
    ETAPAS_PARTE_2,
    consolidar_paradas,
    construir_etapa_parte2,
    eventos_manutencao,
    ordens_manutencao,
)


INICIO = date(2027, 1, 1)
FIM = date(2028, 6, 30)


def test_parte_2_tem_os_dez_prompts_em_ordem():
    assert [etapa.codigo for etapa in ETAPAS_PARTE_2] == [
        f"P{numero:03d}" for numero in range(11, 21)
    ]
    assert ETAPAS_PARTE_2[0].rota == "/PAINEL_ORDENS_SERVICO"
    assert ETAPAS_PARTE_2[-1].rota == "/EFICACIA_DO_REPARO"


def test_base_de_manutencao_tem_chaves_e_vinculos_validos(base_demo):
    assert len(base_demo["Ativos"]) == 36
    assert len(base_demo["Eventos_Manutencao"]) == 480
    assert len(base_demo["Leituras_Ativos"]) == 864
    assert ordens_manutencao(base_demo)["os_id"].is_unique
    assert eventos_manutencao(base_demo)["evento_id"].is_unique
    assert set(base_demo["Eventos_Manutencao"]["ativo_id"]).issubset(
        set(base_demo["Ativos"]["ativo_id"])
    )


def test_consolidacao_remove_sobreposicao_sem_perder_intervalo():
    eventos = pd.DataFrame(
        {
            "ativo_id": ["A1", "A1", "A1"],
            "data_inicio": pd.to_datetime(
                ["2027-01-01 08:00", "2027-01-01 10:00", "2027-01-02 08:00"]
            ),
            "data_fim": pd.to_datetime(
                ["2027-01-01 12:00", "2027-01-01 14:00", "2027-01-02 10:00"]
            ),
        }
    )
    resultado = consolidar_paradas(eventos, INICIO, date(2027, 1, 2)).iloc[0]
    assert resultado["horas_parada_brutas"] == 10
    assert resultado["horas_parada_consolidadas"] == 8
    assert resultado["horas_sobrepostas_eliminadas"] == 2


def test_todas_as_etapas_entregam_metricas_grafico_e_registros(base_demo):
    for etapa in ETAPAS_PARTE_2:
        resultado = construir_etapa_parte2(base_demo, etapa.codigo, INICIO, FIM)
        assert resultado["etapa"] == etapa
        assert len(resultado["metricas"]) == 5
        assert not resultado["grafico"].empty
        assert not resultado["registros"].empty
        assert resultado["fontes"]
        assert resultado["nota"]


def test_backlog_e_confiabilidade_usam_denominadores_validos(base_demo):
    backlog = construir_etapa_parte2(base_demo, "P012", INICIO, FIM)["registros"]
    assert backlog["horas_backlog"].ge(0).all()
    assert backlog["capacidade_semanal"].gt(0).all()
    assert backlog["semanas_backlog"].notna().all()

    mtbf = construir_etapa_parte2(base_demo, "P015", INICIO, FIM)["registros"]
    com_falha = mtbf["falhas"].gt(0)
    assert mtbf.loc[com_falha, "mtbf_horas"].gt(0).all()
    assert mtbf.loc[~com_falha, "mtbf_horas"].isna().all()


def test_disponibilidade_consolida_paradas_e_reincidencia_tem_origem(base_demo):
    disponibilidade = construir_etapa_parte2(base_demo, "P017", INICIO, FIM)["registros"]
    assert disponibilidade["horas_parada_brutas"].ge(
        disponibilidade["horas_parada_consolidadas"]
    ).all()
    assert disponibilidade["disponibilidade_pct"].between(0, 1).all()

    eficacia = construir_etapa_parte2(
        base_demo, "P020", INICIO, FIM, janela_reincidencia_dias=30
    )["registros"]
    assert eficacia[["os_original", "os_id"]].notna().all().all()
    assert eficacia["dias_ate_retorno"].between(0, 30).all()
