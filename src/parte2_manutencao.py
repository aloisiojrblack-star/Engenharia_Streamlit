"""Regras da Parte 2: ordens de serviço e manutenção industrial (P011–P020)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Mapping

import numpy as np
import pandas as pd

from src.formatadores import moeda_br, numero_br, percentual_br
from src.roadmap_prompts import PROMPTS_ENGENHARIA


@dataclass(frozen=True)
class EtapaParte2:
    codigo: str
    rota: str
    titulo: str
    objetivo: str


ETAPAS_PARTE_2: tuple[EtapaParte2, ...] = tuple(
    EtapaParte2(prompt.codigo, prompt.rota, prompt.titulo, prompt.objetivo)
    for prompt in PROMPTS_ENGENHARIA[10:20]
)

STATUS_ABERTOS = {"Aberta", "Planejada", "Em execução", "Aguardando material"}


def _ts(valor: date | pd.Timestamp) -> pd.Timestamp:
    return pd.Timestamp(valor).normalize()


def _dividir(numerador: float, denominador: float) -> float:
    return float(numerador / denominador) if denominador else 0.0


def _moeda_compacta(valor: float) -> str:
    absoluto = abs(valor)
    sinal = "-" if valor < 0 else ""
    if absoluto >= 1_000_000:
        return f"{sinal}R$ {numero_br(absoluto / 1_000_000, 1)} mi"
    if absoluto >= 1_000:
        return f"{sinal}R$ {numero_br(absoluto / 1_000, 0)} mil"
    return moeda_br(valor)


def _metrica(
    rotulo: str,
    valor: str,
    *,
    icone: str,
    ajuda: str,
    delta: str | float | int | None = None,
    delta_color: str = "normal",
    tendencia: list[float] | None = None,
) -> dict[str, object]:
    return {
        "rotulo": rotulo,
        "valor": valor,
        "icone": icone,
        "ajuda": ajuda,
        "delta": delta,
        "delta_color": delta_color,
        "tendencia": tendencia,
    }


def _resultado(
    etapa: EtapaParte2,
    metricas: list[dict[str, object]],
    grafico: pd.DataFrame,
    especificacao_grafico: dict[str, object],
    registros: pd.DataFrame,
    *,
    nota: str,
    fontes: str,
) -> dict[str, object]:
    return {
        "etapa": etapa,
        "metricas": metricas,
        "grafico": grafico,
        "especificacao_grafico": especificacao_grafico,
        "registros": registros,
        "nota": nota,
        "fontes": fontes,
    }


def ordens_manutencao(base: Mapping[str, pd.DataFrame]) -> pd.DataFrame:
    """Enriquece somente OS vinculadas a ativo sem multiplicar registros."""

    ordens = base["Ordens_Servico"].copy()
    for coluna in ["data_abertura", "data_prevista", "data_conclusao", "data_aceite"]:
        ordens[coluna] = pd.to_datetime(ordens[coluna], errors="coerce")
    ordens = ordens[ordens["ativo_id"].notna()].copy()
    ordens = ordens.merge(
        base["Contratos"][["contrato_id", "cliente_ficticio", "gestor_contrato"]],
        how="left",
        on="contrato_id",
        validate="many_to_one",
    )
    ordens = ordens.merge(
        base["Equipes"][["equipe_id", "equipe", "especialidade"]],
        how="left",
        on="equipe_id",
        validate="many_to_one",
    )
    ordens = ordens.merge(
        base["Ativos"][["ativo_id", "equipamento_ficticio", "familia", "criticidade"]],
        how="left",
        on="ativo_id",
        validate="many_to_one",
    )
    ordens["horas_restantes"] = (
        ordens["horas_planejadas"] - ordens["horas_realizadas"]
    ).clip(lower=0)
    return ordens


def eventos_manutencao(base: Mapping[str, pd.DataFrame]) -> pd.DataFrame:
    """Consolida eventos, ativos e contexto da OS com cardinalidade validada."""

    eventos = base["Eventos_Manutencao"].copy()
    for coluna in ["data_prevista", "data_inicio", "data_fim"]:
        eventos[coluna] = pd.to_datetime(eventos[coluna], errors="coerce")
    eventos["custo_total"] = eventos[
        ["custo_mao_obra", "custo_pecas", "custo_externo"]
    ].sum(axis=1)
    eventos = eventos.merge(
        base["Ativos"][
            ["ativo_id", "equipamento_ficticio", "familia", "criticidade", "unidade_ficticia"]
        ],
        how="left",
        on="ativo_id",
        validate="many_to_one",
    )
    contexto = ordens_manutencao(base)[
        ["os_id", "cliente_ficticio", "equipe", "especialidade", "tecnico_ficticio"]
    ]
    return eventos.merge(contexto, how="left", on="os_id", validate="many_to_one")


def leituras_ativos(base: Mapping[str, pd.DataFrame]) -> pd.DataFrame:
    """Retorna leituras mensais identificadas pelo ativo."""

    leituras = base["Leituras_Ativos"].copy()
    leituras["mes_referencia"] = pd.to_datetime(leituras["mes_referencia"], errors="coerce")
    return leituras.merge(
        base["Ativos"][["ativo_id", "equipamento_ficticio", "familia", "criticidade"]],
        how="left",
        on="ativo_id",
        validate="many_to_one",
    )


def consolidar_paradas(
    eventos: pd.DataFrame, inicio: date | pd.Timestamp, fim: date | pd.Timestamp
) -> pd.DataFrame:
    """Une intervalos sobrepostos por ativo e preserva horas brutas para auditoria."""

    inicio_ts = _ts(inicio)
    fim_exclusivo = _ts(fim) + pd.Timedelta(days=1)
    linhas: list[dict[str, object]] = []
    for ativo_id, grupo in eventos.groupby("ativo_id"):
        intervalos: list[tuple[pd.Timestamp, pd.Timestamp]] = []
        bruto = 0.0
        for linha in grupo.itertuples():
            começo = pd.Timestamp(linha.data_inicio) if pd.notna(linha.data_inicio) else pd.NaT
            termino = pd.Timestamp(linha.data_fim) if pd.notna(linha.data_fim) else pd.NaT
            if pd.isna(começo) or pd.isna(termino):
                continue
            começo = max(começo, inicio_ts)
            termino = min(termino, fim_exclusivo)
            if termino <= começo:
                continue
            bruto += (termino - começo).total_seconds() / 3600
            intervalos.append((começo, termino))
        intervalos.sort(key=lambda item: item[0])
        consolidados: list[list[pd.Timestamp]] = []
        for começo, termino in intervalos:
            if not consolidados or começo > consolidados[-1][1]:
                consolidados.append([começo, termino])
            else:
                consolidados[-1][1] = max(consolidados[-1][1], termino)
        horas = sum((fim_i - inicio_i).total_seconds() / 3600 for inicio_i, fim_i in consolidados)
        linhas.append(
            {
                "ativo_id": ativo_id,
                "horas_parada_brutas": bruto,
                "horas_parada_consolidadas": horas,
                "horas_sobrepostas_eliminadas": bruto - horas,
            }
        )
    return pd.DataFrame(
        linhas,
        columns=[
            "ativo_id",
            "horas_parada_brutas",
            "horas_parada_consolidadas",
            "horas_sobrepostas_eliminadas",
        ],
    )


def _painel_os(base: Mapping[str, pd.DataFrame], inicio: date, fim: date, janela: int) -> dict[str, object]:
    ordens = ordens_manutencao(base)
    periodo = ordens[ordens["data_abertura"].between(_ts(inicio), _ts(fim), inclusive="both")].copy()
    periodo["mes"] = periodo["data_abertura"].dt.to_period("M").dt.to_timestamp()
    grafico = periodo.groupby(["mes", "status"], as_index=False).size().rename(
        columns={"status": "serie", "size": "valor"}
    )
    concluidas = periodo[periodo["status"].eq("Concluída")]
    sla = float(concluidas["data_conclusao"].le(concluidas["data_prevista"]).mean()) if len(concluidas) else 0
    registros = periodo[
        [
            "os_id", "cliente_ficticio", "equipamento_ficticio", "prioridade", "tecnico_ficticio",
            "status", "data_abertura", "data_prevista", "data_conclusao", "aceite_status",
            "motivo_bloqueio", "equipe", "atividade",
        ]
    ].sort_values(["prioridade", "data_prevista"], ascending=[False, True])
    metricas = [
        _metrica("OS do período", str(len(periodo)), icone=":material/construction:", ajuda="OS vinculadas a um ativo e abertas no período."),
        _metrica("Em backlog", str(int(periodo["status"].isin(STATUS_ABERTOS).sum())), icone=":material/pending_actions:", ajuda="OS ainda não concluídas."),
        _metrica("Conclusão no prazo", percentual_br(sla), icone=":material/alarm_on:", ajuda="OS concluídas até a data prevista."),
        _metrica("Com bloqueio", str(int(periodo["motivo_bloqueio"].notna().sum())), icone=":material/block:", ajuda="OS com motivo de bloqueio registrado."),
        _metrica("Aguardando aceite", str(int(periodo["aceite_status"].eq("Aguardando aceite").sum())), icone=":material/approval:", ajuda="Serviços concluídos sem aceite registrado."),
    ]
    return _resultado(
        ETAPAS_PARTE_2[0], metricas, grafico,
        {"tipo": "barra", "x": "mes", "y": "valor", "serie": "serie", "titulo": "OS abertas por mês e situação", "eixo_y": "Ordens", "formato_y": "d"},
        registros,
        nota="A tela mostra somente OS vinculadas a ativos fictícios. O aceite é uma etapa demonstrativa, não assinatura eletrônica.",
        fontes="Ordens_Servico, Ativos, Contratos e Equipes",
    )


def _backlog(base: Mapping[str, pd.DataFrame], inicio: date, fim: date, janela: int) -> dict[str, object]:
    corte = _ts(fim)
    ordens = ordens_manutencao(base)
    abertas = ordens[
        ordens["status"].isin(STATUS_ABERTOS) & ordens["data_abertura"].le(corte)
    ].copy()
    demanda = abertas.groupby("especialidade", as_index=False).agg(
        horas_backlog=("horas_restantes", "sum"), os_abertas=("os_id", "nunique")
    )
    escala = base["Escala_Equipes"].copy()
    escala["semana_inicio"] = pd.to_datetime(escala["semana_inicio"], errors="coerce")
    escala = escala[escala["semana_inicio"].between(corte - pd.Timedelta(days=27), corte)]
    escala = escala.merge(
        base["Equipes"][["equipe_id", "especialidade"]], how="left", on="equipe_id", validate="many_to_one"
    )
    semanal = escala.groupby(["semana_inicio", "especialidade"], as_index=False)["horas_disponiveis"].sum()
    capacidade = semanal.groupby("especialidade", as_index=False).agg(
        capacidade_semanal=("horas_disponiveis", "mean")
    )
    registros = demanda.merge(capacidade, how="left", on="especialidade")
    registros["capacidade_semanal"] = registros["capacidade_semanal"].fillna(0)
    registros["semanas_backlog"] = np.where(
        registros["capacidade_semanal"].gt(0),
        registros["horas_backlog"] / registros["capacidade_semanal"],
        np.nan,
    )
    registros = registros.sort_values("semanas_backlog", ascending=False)
    grafico = registros.rename(columns={"especialidade": "categoria", "semanas_backlog": "valor"}).copy()
    grafico["serie"] = "Semanas de backlog"
    maior = registros.iloc[0] if not registros.empty else None
    metricas = [
        _metrica("Horas acumuladas", numero_br(registros["horas_backlog"].sum(), 0), icone=":material/schedule:", ajuda="Horas planejadas restantes das OS abertas."),
        _metrica("OS abertas", str(int(registros["os_abertas"].sum())), icone=":material/pending_actions:", ajuda="Quantidade de OS no backlog."),
        _metrica("Maior fila", f"{numero_br(maior['semanas_backlog'], 1)} sem" if maior is not None else "0,0 sem", icone=":material/stacked_bar_chart:", ajuda="Maior razão entre demanda e capacidade semanal."),
        _metrica("Especialidade crítica", str(maior["especialidade"]) if maior is not None else "—", icone=":material/engineering:", ajuda="Especialidade com mais semanas acumuladas."),
        _metrica("Capacidade observada", numero_br(registros["capacidade_semanal"].sum(), 0), icone=":material/groups:", ajuda="Média semanal disponível nas quatro semanas anteriores ao corte."),
    ]
    return _resultado(
        ETAPAS_PARTE_2[1], metricas, grafico,
        {"tipo": "barra", "x": "categoria", "y": "valor", "serie": "serie", "titulo": "Semanas de backlog por especialidade", "eixo_y": "Semanas", "formato_y": ".1f"},
        registros,
        nota="Backlog usa horas planejadas menos horas realizadas, limitado a zero. A capacidade é a média das quatro semanas encerradas no corte.",
        fontes="Ordens_Servico, Escala_Equipes e Equipes",
    )


def _plano_preventivo(base: Mapping[str, pd.DataFrame], inicio: date, fim: date, janela: int) -> dict[str, object]:
    eventos = eventos_manutencao(base)
    periodo = eventos[
        eventos["tipo_intervencao"].eq("Preventiva")
        & eventos["data_prevista"].between(_ts(inicio), _ts(fim), inclusive="both")
    ].copy()
    concluida = periodo["status"].eq("Concluída")
    periodo["situacao"] = np.select(
        [
            concluida & periodo["data_inicio"].le(periodo["data_prevista"]),
            concluida,
            periodo["data_prevista"].lt(_ts(fim)),
        ],
        ["Realizada no prazo", "Realizada com atraso", "Vencida"],
        default="Planejada",
    )
    periodo["desvio_dias"] = (periodo["data_inicio"] - periodo["data_prevista"]).dt.total_seconds() / 86400
    periodo["mes"] = periodo["data_prevista"].dt.to_period("M").dt.to_timestamp()
    grafico = periodo.groupby(["mes", "situacao"], as_index=False).size().rename(
        columns={"situacao": "serie", "size": "valor"}
    )
    ativos = base["Ativos"].copy()
    ativos["proxima_preventiva_data"] = pd.to_datetime(ativos["proxima_preventiva_data"])
    ativos["proxima_janela_parada"] = pd.to_datetime(ativos["proxima_janela_parada"])
    antes_janela = ativos["proxima_preventiva_data"].lt(ativos["proxima_janela_parada"])
    registros = periodo[
        [
            "evento_id", "os_id", "equipamento_ficticio", "criticidade", "gatilho_preventivo",
            "data_prevista", "data_inicio", "status", "situacao", "desvio_dias",
            "horimetro_previsto", "horimetro_evento", "ciclos_previstos", "ciclos_evento",
        ]
    ].sort_values(["situacao", "data_prevista"])
    metricas = [
        _metrica("Preventivas previstas", str(len(periodo)), icone=":material/event_note:", ajuda="Intervenções preventivas com data prevista no período."),
        _metrica("Realizadas", str(int(concluida.sum())), icone=":material/task_alt:", ajuda="Preventivas com evento concluído."),
        _metrica("Cumprimento", percentual_br(_dividir(int(concluida.sum()), len(periodo))), icone=":material/percent:", ajuda="Realizadas divididas pelas previstas."),
        _metrica("Vencidas", str(int(periodo["situacao"].eq("Vencida").sum())), icone=":material/warning:", ajuda="Preventivas não concluídas antes do corte."),
        _metrica("Antes da janela", str(int(antes_janela.sum())), icone=":material/date_range:", ajuda="Ativos cuja próxima preventiva vence antes da próxima janela de parada."),
    ]
    return _resultado(
        ETAPAS_PARTE_2[2], metricas, grafico,
        {"tipo": "barra", "x": "mes", "y": "valor", "serie": "serie", "titulo": "Plano preventivo por situação", "eixo_y": "Intervenções", "formato_y": "d"},
        registros,
        nota="Datas, horímetros e ciclos são sintéticos. ‘Antes da janela’ compara o próximo vencimento cadastrado com a próxima parada do ativo.",
        fontes="Eventos_Manutencao e Ativos",
    )


def _falhas_recorrentes(base: Mapping[str, pd.DataFrame], inicio: date, fim: date, janela: int) -> dict[str, object]:
    eventos = eventos_manutencao(base)
    falhas = eventos[
        eventos["tipo_intervencao"].eq("Corretiva")
        & eventos["data_inicio"].between(_ts(inicio), _ts(fim) + pd.Timedelta(days=1), inclusive="left")
    ].copy()
    falhas["reincidente_30d"] = falhas["os_origem_reincidencia"].notna()
    registros = falhas.groupby(
        ["ativo_id", "equipamento_ficticio", "criticidade", "componente", "modo_falha"], as_index=False
    ).agg(
        ocorrencias=("evento_id", "nunique"),
        horas_paradas=("horas_parada", "sum"),
        reincidencias_30d=("reincidente_30d", "sum"),
        custo_total=("custo_total", "sum"),
    ).sort_values(["reincidencias_30d", "ocorrencias", "horas_paradas"], ascending=False)
    grafico = registros.head(15).copy()
    grafico["categoria"] = grafico["equipamento_ficticio"] + " · " + grafico["componente"]
    grafico["serie"] = grafico["modo_falha"]
    grafico["valor"] = grafico["ocorrencias"]
    principal = registros.iloc[0] if not registros.empty else None
    metricas = [
        _metrica("Falhas", str(len(falhas)), icone=":material/report:", ajuda="Eventos corretivos iniciados no período."),
        _metrica("Ativos afetados", str(falhas["ativo_id"].nunique()), icone=":material/precision_manufacturing:", ajuda="Ativos com pelo menos uma falha."),
        _metrica("Horas paradas", numero_br(falhas["horas_parada"].sum(), 0), icone=":material/timer_off:", ajuda="Soma informada antes da consolidação de sobreposições."),
        _metrica("Reincidência marcada", percentual_br(falhas["reincidente_30d"].mean() if len(falhas) else 0), icone=":material/replay:", ajuda="Falhas ligadas a uma OS anterior em até 30 dias."),
        _metrica("Modo principal", str(principal["modo_falha"]) if principal is not None else "—", icone=":material/troubleshoot:", ajuda="Primeiro item do ranking por reincidência e frequência."),
    ]
    return _resultado(
        ETAPAS_PARTE_2[3], metricas, grafico,
        {"tipo": "barra", "x": "categoria", "y": "valor", "serie": "serie", "titulo": "Falhas por equipamento e componente", "eixo_y": "Ocorrências", "formato_y": "d"},
        registros,
        nota="A reincidência cadastrada relaciona ativo, componente e modo de falha em uma janela demonstrativa de 30 dias.",
        fontes="Eventos_Manutencao e Ativos",
    )


def _tempo_entre_falhas(base: Mapping[str, pd.DataFrame], inicio: date, fim: date, janela: int) -> dict[str, object]:
    leituras = leituras_ativos(base)
    mes_inicio = _ts(inicio).to_period("M").to_timestamp()
    mes_fim = _ts(fim).to_period("M").to_timestamp()
    periodo = leituras[leituras["mes_referencia"].between(mes_inicio, mes_fim)].copy()
    periodo["valida"] = periodo["leitura_valida"].fillna(False).astype(bool)
    periodo["horas_validas"] = periodo["horas_operadas"].where(periodo["valida"], 0).fillna(0)
    operacao = periodo.groupby("ativo_id", as_index=False).agg(
        horas_operadas=("horas_validas", "sum"),
        leituras_validas=("valida", "sum"),
        meses_observados=("leitura_id", "nunique"),
    )
    operacao["leituras_ausentes"] = operacao["meses_observados"] - operacao["leituras_validas"]
    eventos = eventos_manutencao(base)
    falhas = eventos[
        eventos["tipo_intervencao"].eq("Corretiva")
        & eventos["data_inicio"].between(_ts(inicio), _ts(fim) + pd.Timedelta(days=1), inclusive="left")
    ]
    contagem = falhas.groupby("ativo_id").size().rename("falhas")
    registros = base["Ativos"][["ativo_id", "equipamento_ficticio", "familia", "criticidade"]].merge(
        operacao, how="left", on="ativo_id"
    ).merge(contagem, how="left", on="ativo_id")
    registros[["horas_operadas", "leituras_validas", "meses_observados", "leituras_ausentes", "falhas"]] = registros[
        ["horas_operadas", "leituras_validas", "meses_observados", "leituras_ausentes", "falhas"]
    ].fillna(0)
    registros["mtbf_horas"] = np.where(
        registros["falhas"].gt(0), registros["horas_operadas"] / registros["falhas"], np.nan
    )
    registros["situacao"] = np.where(registros["falhas"].eq(0), "Sem falha observada", "Com falha")
    registros = registros.sort_values(["situacao", "mtbf_horas"], ascending=[False, True])
    grafico = registros.head(15).copy()
    grafico["categoria"] = grafico["equipamento_ficticio"]
    grafico["serie"] = grafico["criticidade"]
    grafico["valor"] = grafico["mtbf_horas"].fillna(0)
    horas = float(registros["horas_operadas"].sum())
    numero_falhas = float(registros["falhas"].sum())
    metricas = [
        _metrica("MTBF da frota", f"{numero_br(_dividir(horas, numero_falhas), 0)} h", icone=":material/timelapse:", ajuda="Horas efetivas de operação divididas pelas falhas."),
        _metrica("Horas observadas", numero_br(horas, 0), icone=":material/schedule:", ajuda="Somente leituras mensais marcadas como válidas."),
        _metrica("Falhas observadas", numero_br(numero_falhas, 0), icone=":material/report:", ajuda="Eventos corretivos iniciados no período."),
        _metrica("Sem falha", str(int(registros["falhas"].eq(0).sum())), icone=":material/check_circle:", ajuda="Ativos sem falha observada; não significa risco zero."),
        _metrica("Leituras ausentes", str(int(registros["leituras_ausentes"].sum())), icone=":material/sensors_off:", ajuda="Meses sem leitura válida de operação."),
    ]
    return _resultado(
        ETAPAS_PARTE_2[4], metricas, grafico,
        {"tipo": "barra", "x": "categoria", "y": "valor", "serie": "serie", "titulo": "MTBF por ativo", "eixo_y": "Horas entre falhas", "formato_y": ".0f"},
        registros,
        nota="MTBF = horas operadas com leitura válida ÷ falhas. Ativos sem falha ficam sem MTBF numérico, em vez de receber infinito.",
        fontes="Leituras_Ativos, Eventos_Manutencao e Ativos",
    )


def _tempo_medio_reparo(base: Mapping[str, pd.DataFrame], inicio: date, fim: date, janela: int) -> dict[str, object]:
    eventos = eventos_manutencao(base)
    reparos = eventos[
        eventos["tipo_intervencao"].eq("Corretiva")
        & eventos["status"].eq("Concluída")
        & eventos["data_fim"].between(_ts(inicio), _ts(fim) + pd.Timedelta(days=1), inclusive="left")
    ].copy()
    registros = reparos.groupby(
        ["ativo_id", "equipamento_ficticio", "criticidade"], as_index=False
    ).agg(
        reparos=("evento_id", "nunique"),
        horas_reparo_ativo=("horas_reparo_ativo", "sum"),
        horas_espera_peca=("horas_espera_peca", "sum"),
        horas_liberacao_cliente=("horas_liberacao_cliente", "sum"),
        horas_deslocamento=("horas_deslocamento", "sum"),
    )
    registros["mttr_horas"] = np.where(
        registros["reparos"].gt(0), registros["horas_reparo_ativo"] / registros["reparos"], np.nan
    )
    registros = registros.sort_values("mttr_horas", ascending=False)
    grafico = registros.head(15).copy()
    grafico["categoria"] = grafico["equipamento_ficticio"]
    grafico["serie"] = grafico["criticidade"]
    grafico["valor"] = grafico["mttr_horas"]
    total_reparos = int(registros["reparos"].sum())
    metricas = [
        _metrica("MTTR da frota", f"{numero_br(_dividir(reparos['horas_reparo_ativo'].sum(), total_reparos), 1)} h", icone=":material/build_circle:", ajuda="Horas de reparo ativo divididas pelos reparos concluídos."),
        _metrica("Reparos concluídos", str(total_reparos), icone=":material/task_alt:", ajuda="Eventos corretivos concluídos no período."),
        _metrica("Espera por peça", f"{numero_br(reparos['horas_espera_peca'].sum(), 0)} h", icone=":material/inventory_2:", ajuda="Tempo separado do reparo ativo."),
        _metrica("Liberação do cliente", f"{numero_br(reparos['horas_liberacao_cliente'].sum(), 0)} h", icone=":material/approval:", ajuda="Espera por liberação separada do MTTR."),
        _metrica("Deslocamento", f"{numero_br(reparos['horas_deslocamento'].sum(), 0)} h", icone=":material/local_shipping:", ajuda="Horas de deslocamento informadas."),
    ]
    return _resultado(
        ETAPAS_PARTE_2[5], metricas, grafico,
        {"tipo": "barra", "x": "categoria", "y": "valor", "serie": "serie", "titulo": "MTTR por ativo", "eixo_y": "Horas de reparo ativo", "formato_y": ".1f"},
        registros,
        nota="MTTR inclui somente trabalho ativo em reparos corretivos concluídos. Esperas e deslocamento são exibidos separadamente.",
        fontes="Eventos_Manutencao e Ativos",
    )


def _disponibilidade(base: Mapping[str, pd.DataFrame], inicio: date, fim: date, janela: int) -> dict[str, object]:
    leituras = leituras_ativos(base)
    mes_inicio = _ts(inicio).to_period("M").to_timestamp()
    mes_fim = _ts(fim).to_period("M").to_timestamp()
    periodo = leituras[leituras["mes_referencia"].between(mes_inicio, mes_fim)].copy()
    programacao = periodo.groupby("ativo_id", as_index=False).agg(
        horas_programadas=("horas_programadas", "sum"),
        leituras_ausentes=("leitura_valida", lambda serie: int((~serie.fillna(False).astype(bool)).sum())),
    )
    eventos = eventos_manutencao(base)
    paradas = consolidar_paradas(eventos, inicio, fim)
    registros = base["Ativos"][["ativo_id", "equipamento_ficticio", "familia", "criticidade"]].merge(
        programacao, how="left", on="ativo_id"
    ).merge(paradas, how="left", on="ativo_id")
    numericas = [
        "horas_programadas", "leituras_ausentes", "horas_parada_brutas",
        "horas_parada_consolidadas", "horas_sobrepostas_eliminadas",
    ]
    registros[numericas] = registros[numericas].fillna(0)
    registros["horas_disponiveis"] = (
        registros["horas_programadas"] - registros["horas_parada_consolidadas"]
    ).clip(lower=0)
    registros["disponibilidade_pct"] = np.where(
        registros["horas_programadas"].gt(0),
        registros["horas_disponiveis"] / registros["horas_programadas"],
        np.nan,
    )
    registros = registros.sort_values("disponibilidade_pct")
    grafico = registros.head(15).copy()
    grafico["categoria"] = grafico["equipamento_ficticio"]
    grafico["serie"] = grafico["criticidade"]
    grafico["valor"] = grafico["disponibilidade_pct"]
    disponibilidade_frota = _dividir(registros["horas_disponiveis"].sum(), registros["horas_programadas"].sum())
    metricas = [
        _metrica("Disponibilidade", percentual_br(disponibilidade_frota), icone=":material/online_prediction:", ajuda="Horas disponíveis divididas pelas horas programadas."),
        _metrica("Parada consolidada", f"{numero_br(registros['horas_parada_consolidadas'].sum(), 0)} h", icone=":material/timer_off:", ajuda="Intervalos sobrepostos contados uma única vez por ativo."),
        _metrica("Sobreposição removida", f"{numero_br(registros['horas_sobrepostas_eliminadas'].sum(), 0)} h", icone=":material/content_copy:", ajuda="Horas que seriam duplicadas sem consolidação."),
        _metrica("Abaixo de 95%", str(int(registros["disponibilidade_pct"].lt(0.95).sum())), icone=":material/warning:", ajuda="Ativos abaixo da referência demonstrativa de 95%."),
        _metrica("Leituras ausentes", str(int(registros["leituras_ausentes"].sum())), icone=":material/sensors_off:", ajuda="Meses sem leitura válida, exibidos para qualidade do dado."),
    ]
    return _resultado(
        ETAPAS_PARTE_2[6], metricas, grafico,
        {"tipo": "barra", "x": "categoria", "y": "valor", "serie": "serie", "titulo": "Disponibilidade por ativo", "eixo_y": "Disponibilidade", "formato_y": ".0%"},
        registros,
        nota="Disponibilidade usa horas programadas mensais menos paradas consolidadas. Sobreposições do mesmo ativo são unidas antes do desconto.",
        fontes="Leituras_Ativos, Eventos_Manutencao e Ativos",
    )


def _custo_equipamento(base: Mapping[str, pd.DataFrame], inicio: date, fim: date, janela: int) -> dict[str, object]:
    eventos = eventos_manutencao(base)
    periodo = eventos[eventos["data_inicio"].between(_ts(inicio), _ts(fim) + pd.Timedelta(days=1), inclusive="left")].copy()
    registros = periodo.groupby(
        ["ativo_id", "equipamento_ficticio", "familia", "criticidade"], as_index=False
    ).agg(
        custo_mao_obra=("custo_mao_obra", "sum"),
        custo_pecas=("custo_pecas", "sum"),
        custo_externo=("custo_externo", "sum"),
        falhas=("modo_falha", lambda serie: int(serie.notna().sum())),
        eventos=("evento_id", "nunique"),
    )
    registros["custo_total"] = registros[["custo_mao_obra", "custo_pecas", "custo_externo"]].sum(axis=1)
    leituras = leituras_ativos(base)
    mes_inicio = _ts(inicio).to_period("M").to_timestamp()
    mes_fim = _ts(fim).to_period("M").to_timestamp()
    horas = leituras[
        leituras["mes_referencia"].between(mes_inicio, mes_fim)
        & leituras["leitura_valida"].fillna(False).astype(bool)
    ].groupby("ativo_id")["horas_operadas"].sum().rename("horas_operadas")
    registros = registros.merge(horas, how="left", on="ativo_id")
    registros["horas_operadas"] = registros["horas_operadas"].fillna(0)
    registros["custo_por_hora"] = np.where(
        registros["horas_operadas"].gt(0), registros["custo_total"] / registros["horas_operadas"], np.nan
    )
    registros = registros.sort_values("custo_total", ascending=False)
    periodo["mes"] = periodo["data_inicio"].dt.to_period("M").dt.to_timestamp()
    grafico = periodo.groupby(["mes", "tipo_intervencao"], as_index=False)["custo_total"].sum().rename(
        columns={"tipo_intervencao": "serie", "custo_total": "valor"}
    )
    maior = registros.iloc[0] if not registros.empty else None
    total = float(registros["custo_total"].sum())
    metricas = [
        _metrica("Custo de manutenção", _moeda_compacta(total), icone=":material/payments:", ajuda="Mão de obra, peças e serviços externos dos eventos."),
        _metrica("Custo por hora", moeda_br(_dividir(total, registros["horas_operadas"].sum())), icone=":material/price_check:", ajuda="Custo total dividido pelas horas operadas válidas."),
        _metrica("Maior custo", str(maior["equipamento_ficticio"]) if maior is not None else "—", icone=":material/precision_manufacturing:", ajuda="Ativo com maior custo acumulado."),
        _metrica("Serviços externos", _moeda_compacta(registros["custo_externo"].sum()), icone=":material/handyman:", ajuda="Parcela de terceiros nos eventos."),
        _metrica("Falhas", str(int(registros["falhas"].sum())), icone=":material/report:", ajuda="Eventos com modo de falha registrado."),
    ]
    return _resultado(
        ETAPAS_PARTE_2[7], metricas, grafico,
        {"tipo": "barra", "x": "mes", "y": "valor", "serie": "serie", "titulo": "Custo mensal por tipo de intervenção", "eixo_y": "Custo (R$)", "formato_y": "~s"},
        registros,
        nota="Custos são atribuídos diretamente ao evento/OS fictícia. Custo por hora usa somente meses com leitura válida.",
        fontes="Eventos_Manutencao, Leituras_Ativos e Ativos",
    )


def _criticidade(base: Mapping[str, pd.DataFrame], inicio: date, fim: date, janela: int) -> dict[str, object]:
    corte = _ts(fim)
    registros = base["Ativos"].copy()
    for coluna in ["proxima_preventiva_data", "proxima_janela_parada"]:
        registros[coluna] = pd.to_datetime(registros[coluna], errors="coerce")
    registros["preventiva_vencida"] = registros["proxima_preventiva_data"].lt(corte)
    registros["situacao_preventiva"] = np.where(registros["preventiva_vencida"], "Preventiva vencida", "No prazo")
    registros = registros.sort_values(
        ["pontuacao_criticidade", "preventiva_vencida"], ascending=False
    )
    grafico = registros.groupby(["criticidade", "situacao_preventiva"], as_index=False).size().rename(
        columns={"criticidade": "categoria", "situacao_preventiva": "serie", "size": "valor"}
    )
    criticos = registros["criticidade"].eq("Crítica")
    metricas = [
        _metrica("Ativos críticos", str(int(criticos.sum())), icone=":material/dangerous:", ajuda="Classificação baseada em impacto, redundância e reposição."),
        _metrica("Críticos vencidos", str(int((criticos & registros["preventiva_vencida"]).sum())), icone=":material/warning:", ajuda="Ativos críticos com próxima preventiva anterior ao corte."),
        _metrica("Sem redundância", str(int(registros["redundancia"].eq("Nenhuma").sum())), icone=":material/filter_none:", ajuda="Ativos sem equipamento redundante cadastrado."),
        _metrica("Reposição média", f"{numero_br(registros['tempo_reposicao_dias'].mean(), 0)} dias", icone=":material/local_shipping:", ajuda="Prazo médio fictício de reposição."),
        _metrica("Preventivas vencidas", str(int(registros["preventiva_vencida"].sum())), icone=":material/event_busy:", ajuda="Todos os ativos com preventiva anterior ao corte."),
    ]
    colunas = [
        "ativo_id", "equipamento_ficticio", "familia", "unidade_ficticia", "impacto_falha",
        "redundancia", "tempo_reposicao_dias", "pontuacao_criticidade", "criticidade",
        "proxima_preventiva_data", "proxima_janela_parada", "situacao_preventiva", "responsavel_tecnico",
    ]
    return _resultado(
        ETAPAS_PARTE_2[8], metricas, grafico,
        {"tipo": "barra", "x": "categoria", "y": "valor", "serie": "serie", "titulo": "Ativos por criticidade e situação preventiva", "eixo_y": "Ativos", "formato_y": "d"},
        registros[colunas],
        nota="Pontuação demonstrativa: impacto × 2, acrescido de risco por falta de redundância e prazo de reposição. Os critérios permanecem visíveis nos registros.",
        fontes="Ativos",
    )


def _eficacia_reparo(base: Mapping[str, pd.DataFrame], inicio: date, fim: date, janela: int) -> dict[str, object]:
    eventos = eventos_manutencao(base)
    falhas = eventos[eventos["tipo_intervencao"].eq("Corretiva")].sort_values(
        ["ativo_id", "componente", "modo_falha", "data_inicio"]
    ).copy()
    grupo = falhas.groupby(["ativo_id", "componente", "modo_falha"], dropna=False)
    falhas["os_original"] = grupo["os_id"].shift()
    falhas["data_falha_anterior"] = grupo["data_inicio"].shift()
    falhas["dias_ate_retorno"] = (
        falhas["data_inicio"] - falhas["data_falha_anterior"]
    ).dt.total_seconds() / 86400
    falhas["reincidente"] = falhas["dias_ate_retorno"].between(0, janela, inclusive="both")
    periodo = falhas[
        falhas["data_inicio"].between(_ts(inicio), _ts(fim) + pd.Timedelta(days=1), inclusive="left")
    ].copy()
    reincidencias = periodo[periodo["reincidente"]].copy()
    registros = reincidencias[
        [
            "ativo_id", "equipamento_ficticio", "criticidade", "componente", "modo_falha",
            "os_original", "os_id", "data_falha_anterior", "data_inicio", "dias_ate_retorno",
            "horas_parada", "custo_total", "tecnico_ficticio",
        ]
    ].sort_values("dias_ate_retorno")
    grafico = reincidencias.groupby(["equipamento_ficticio", "criticidade"], as_index=False).size().rename(
        columns={"equipamento_ficticio": "categoria", "criticidade": "serie", "size": "valor"}
    )
    reparos = len(periodo)
    retornos = len(reincidencias)
    eficacia = 1 - _dividir(retornos, reparos)
    metricas = [
        _metrica("Eficácia do reparo", percentual_br(eficacia), icone=":material/verified:", ajuda=f"Um menos reincidências em até {janela} dias divididas pelos reparos."),
        _metrica("Reparos observados", str(reparos), icone=":material/build:", ajuda="Eventos corretivos iniciados no período."),
        _metrica("Reincidências", str(retornos), icone=":material/replay:", ajuda=f"Mesmo ativo, componente e modo de falha em até {janela} dias."),
        _metrica("Ativos reincidentes", str(reincidencias["ativo_id"].nunique()), icone=":material/precision_manufacturing:", ajuda="Ativos com pelo menos um retorno."),
        _metrica("Custo do retorno", _moeda_compacta(reincidencias["custo_total"].sum()), icone=":material/payments:", ajuda="Custo dos eventos classificados como reincidência."),
    ]
    return _resultado(
        ETAPAS_PARTE_2[9], metricas, grafico,
        {"tipo": "barra", "x": "categoria", "y": "valor", "serie": "serie", "titulo": f"Reincidências em até {janela} dias", "eixo_y": "Retornos", "formato_y": "d"},
        registros,
        nota=f"A janela configurada é de {janela} dias. A relação exige o mesmo ativo, componente e modo de falha; correlação não prova causa raiz.",
        fontes="Eventos_Manutencao, Ordens_Servico e Ativos",
    )


CONSTRUTORES = {
    "P011": _painel_os,
    "P012": _backlog,
    "P013": _plano_preventivo,
    "P014": _falhas_recorrentes,
    "P015": _tempo_entre_falhas,
    "P016": _tempo_medio_reparo,
    "P017": _disponibilidade,
    "P018": _custo_equipamento,
    "P019": _criticidade,
    "P020": _eficacia_reparo,
}


def construir_etapa_parte2(
    base: Mapping[str, pd.DataFrame],
    codigo: str,
    inicio: date,
    fim: date,
    janela_reincidencia_dias: int = 30,
) -> dict[str, object]:
    """Monta os dados da etapa selecionada da Parte 2."""

    if inicio > fim:
        raise ValueError("A data inicial deve ser anterior ou igual à data final.")
    if not 1 <= janela_reincidencia_dias <= 180:
        raise ValueError("A janela de reincidência deve ficar entre 1 e 180 dias.")
    codigo_normalizado = codigo.strip().upper()
    if codigo_normalizado not in CONSTRUTORES:
        raise KeyError(f"Etapa da Parte 2 não encontrada: {codigo_normalizado}")
    return CONSTRUTORES[codigo_normalizado](
        base, inicio, fim, janela_reincidencia_dias
    )
