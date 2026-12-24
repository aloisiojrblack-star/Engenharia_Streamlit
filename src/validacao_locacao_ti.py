"""Valida as chaves e regras da frota e do suporte de TI."""

from collections.abc import Callable

import pandas as pd

from src.configuracao import PERIODO_FIM, PERIODO_INICIO
from src.parte8_comum import Base
from src.parte8_locacao import detectar_conflitos, intervalos_frota


CHAVES_LOCACAO_TI = {
    "Frota_Locacao": "frota_id", "Reservas_Locacao": "locacao_id", "Paradas_Frota": "parada_frota_id",
    "Vistorias_Locacao": "vistoria_frota_id", "Contratos_SLA_TI": "sla_ti_id", "Excecoes_SLA_TI": "excecao_sla_id",
    "Ativos_Suporte_TI": "ativo_ti_id", "Chamados_TI": "chamado_id", "Pausas_Chamados_TI": "pausa_ti_id",
    "Franquias_Suporte_TI": "franquia_ti_id", "Atendimentos_TI": "atendimento_ti_id",
}


def _sequencia(dados: pd.DataFrame, *colunas: str) -> bool:
    return all((dados[b].isna() | dados[b].ge(dados[a])).all() for a, b in zip(colunas, colunas[1:]))


def validar_locacao_ti(base: Base, adicionar: Callable[[str, bool, str], None]) -> None:
    frota = base["Frota_Locacao"].set_index("frota_id")
    reservas = base["Reservas_Locacao"]
    paradas = base["Paradas_Frota"]
    adicionar("Reservas e manutenção da frota com datas válidas", (
        reservas["frota_id"].isin(frota.index).all()
        and reservas["contrato_id"].isin(base["Contratos"]["contrato_id"]).all()
        and reservas["data_preparo"].ge(reservas["frota_id"].map(frota["data_entrada_frota"])).all()
        and _sequencia(reservas, "data_solicitacao", "data_preparo", "data_entrega", "data_inicio_locacao",
                       "data_fim_locacao", "data_liberacao")
        and reservas["data_fim_locacao"].gt(reservas["data_inicio_locacao"]).all()
        and (reservas["data_confirmacao"].isna() | reservas["data_confirmacao"].le(reservas["data_preparo"])).all()
        and _sequencia(reservas, "data_solicitacao", "data_confirmacao")
        and reservas[["valor_diaria_contratada", "valor_logistica_ida", "valor_logistica_volta"]].ge(0).all().all()
        and paradas["frota_id"].isin(frota.index).all() and paradas["data_registro"].le(paradas["data_inicio"]).all()
        and paradas["data_fim"].gt(paradas["data_inicio"]).all() and paradas["valor_manutencao"].ge(0).all()
        and frota[["valor_diaria", "valor_depreciacao_mensal"]].gt(0).all().all()
    ), "Vínculos, fluxos de entrega e retirada e despesas demonstrativas")
    adicionar("Frota sem conflito entre compromissos confirmados", detectar_conflitos(
        intervalos_frota(base, pd.Timestamp(PERIODO_FIM))
    ).empty, "A agenda pode mostrar conflitos entre propostas e compromissos existentes")

    vistorias = base["Vistorias_Locacao"]
    retornadas = reservas.loc[reservas["data_confirmacao"].notna() & reservas["data_liberacao"].le(pd.Timestamp(PERIODO_FIM))]
    adicionar("Vistorias vinculadas aos retornos e avarias", (
        set(vistorias["locacao_id"]) == set(retornadas["locacao_id"])
        and vistorias["locacao_id"].is_unique
        and vistorias["data_vistoria"].eq(vistorias["locacao_id"].map(retornadas.set_index("locacao_id")["data_liberacao"])).all()
        and vistorias["horimetro_retorno"].ge(vistorias["horimetro_saida"]).all()
        and vistorias["acessorios_retorno"].between(0, vistorias["acessorios_saida"]).all()
        and vistorias["valor_avaria_estimado"].ge(0).all()
        and vistorias["evidencia"].notna().eq(vistorias["valor_avaria_estimado"].gt(0)).all()
        and vistorias["data_decisao"].notna().eq(vistorias["decisao_avaria"].notna()).all()
        and _sequencia(vistorias, "data_vistoria", "data_decisao")
    ), "Horímetro, acessórios e evidência de toda avaria estimada")

    sla = base["Contratos_SLA_TI"]
    excecoes = base["Excecoes_SLA_TI"]
    ativos = base["Ativos_Suporte_TI"]
    adicionar("Calendários, metas e ativos de suporte válidos", (
        sla["contrato_id"].isin(base["Contratos"]["contrato_id"]).all() and sla["contrato_id"].is_unique
        and sla["calendario"].isin(["24x7", "Segunda a sexta"]).all()
        and sla["hora_inicio"].between(0, 23).all() and sla["hora_fim"].between(1, 24).all()
        and sla["hora_fim"].gt(sla["hora_inicio"]).all()
        and sla[["meta_resposta_min", "meta_resolucao_min", "dias_janela_reabertura"]].gt(0).all().all()
        and sla["limite_alerta_pct"].between(0, 1, inclusive="neither").all()
        and excecoes["sla_ti_id"].isin(sla["sla_ti_id"]).all()
        and not excecoes.duplicated(["sla_ti_id", "data_excecao"]).any()
        and ativos["sla_ti_id"].isin(sla["sla_ti_id"]).all()
    ), "Regras de expediente por contrato e exceções específicas")
    chamados = base["Chamados_TI"]
    pausas = base["Pausas_Chamados_TI"]
    regras_por_chamado = chamados.set_index("chamado_id")["ativo_ti_id"].map(ativos.set_index("ativo_ti_id")["sla_ti_id"])
    autorizacao = pausas["chamado_id"].map(regras_por_chamado).map(sla.set_index("sla_ti_id")["permite_pausa_cliente"])
    adicionar("Cronologia e pausas dos chamados conciliadas", (
        chamados["ativo_ti_id"].isin(ativos["ativo_ti_id"]).all()
        and chamados["data_abertura"].between(
            pd.Timestamp(PERIODO_INICIO), pd.Timestamp(PERIODO_FIM) + pd.Timedelta(days=1), inclusive="left",
        ).all()
        and _sequencia(chamados, "data_abertura", "data_primeira_resposta", "data_resolucao_inicial",
                       "data_reabertura", "data_resolucao_final")
        and _sequencia(chamados, "data_abertura", "data_inicio_indisponibilidade", "data_restabelecimento")
        and chamados["data_inicio_indisponibilidade"].notna().eq(chamados["impacto"].eq("Interrupção")).all()
        and pausas["chamado_id"].isin(chamados["chamado_id"]).all()
        and pausas["data_inicio_pausa"].ge(
            pausas["chamado_id"].map(chamados.set_index("chamado_id")["data_primeira_resposta"]),
        ).all()
        and _sequencia(pausas, "data_inicio_pausa", "data_fim_pausa")
        and autorizacao.loc[pausas["autorizada"]].eq(True).all()
    ), "Eventos por chamado e pausa autorizada pelo contrato")

    franquias = base["Franquias_Suporte_TI"]
    atendimento = base["Atendimentos_TI"]
    data_abertura = atendimento["chamado_id"].map(chamados.set_index("chamado_id")["data_abertura"])
    competencia = atendimento["data_atendimento"].dt.to_period("M").dt.to_timestamp()
    contratos = atendimento["chamado_id"].map(regras_por_chamado)
    cobertos = pd.MultiIndex.from_arrays([contratos, competencia]).isin(
        pd.MultiIndex.from_frame(franquias[["sla_ti_id", "competencia"]])
    )
    adicionar("Franquias e atendimentos vinculados ao mês correto", (
        franquias["sla_ti_id"].isin(sla["sla_ti_id"]).all()
        and not franquias.duplicated(["sla_ti_id", "competencia"]).any()
        and franquias["minutos_contratados"].gt(0).all()
        and atendimento["data_atendimento"].ge(data_abertura).all()
        and atendimento["minutos_registrados"].gt(0).all() and cobertos.all()
        and _sequencia(atendimento, "data_atendimento", "data_aprovacao_excedente")
    ), "Horas contratadas, lançamentos por chamado e decisão de excedente no corte")
