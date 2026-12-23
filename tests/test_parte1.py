"""Testes das dez etapas executivas da Parte 1."""

from datetime import date

from src.parte1_diretoria import (
    ETAPAS_PARTE_1,
    construir_etapa_parte1,
    ordens_enriquecidas,
)


def test_parte_1_tem_os_dez_primeiros_prompts_em_ordem():
    assert [etapa.codigo for etapa in ETAPAS_PARTE_1] == [
        f"P{numero:03d}" for numero in range(1, 11)
    ]
    assert ETAPAS_PARTE_1[0].rota == "/PAINEL_DIRETORIA"
    assert ETAPAS_PARTE_1[-1].rota == "/REUNIAO_OPERACIONAL"


def test_enriquecimento_nao_multiplica_ordens_ou_receita(base_demo):
    ordens = ordens_enriquecidas(base_demo)
    origem = base_demo["Ordens_Servico"]
    assert len(ordens) == len(origem)
    assert round(ordens["receita_os"].sum(), 2) == round(origem["receita_os"].sum(), 2)
    assert ordens["os_id"].is_unique


def test_todas_as_etapas_entregam_metricas_grafico_e_registros(base_demo):
    for etapa in ETAPAS_PARTE_1:
        resultado = construir_etapa_parte1(
            base_demo,
            etapa.codigo,
            date(2027, 1, 1),
            date(2028, 6, 30),
        )
        assert resultado["etapa"] == etapa
        assert len(resultado["metricas"]) >= 4
        assert not resultado["grafico"].empty
        assert not resultado["registros"].empty
        assert resultado["fontes"]
        assert resultado["nota"]


def test_carteira_a_executar_nunca_fica_negativa(base_demo):
    resultado = construir_etapa_parte1(
        base_demo, "P003", date(2027, 1, 1), date(2028, 6, 30)
    )
    assert resultado["registros"]["saldo_a_executar"].ge(0).all()


def test_fila_de_decisoes_mantem_origem_responsavel_e_acao(base_demo):
    resultado = construir_etapa_parte1(
        base_demo, "P008", date(2027, 1, 1), date(2028, 6, 30)
    )
    registros = resultado["registros"]
    assert registros[["origem", "responsavel", "proxima_acao"]].notna().all().all()
