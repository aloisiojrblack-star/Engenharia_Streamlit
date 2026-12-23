"""Regras da Parte 1: visão executiva e gestão de contratos (prompts 01–10).

O arquivo de prompts é tratado como catálogo de requisitos. As funções abaixo
usam apenas a base sintética do projeto e deixam explícitas as aproximações
necessárias quando o modelo ainda não possui uma entidade solicitada.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Mapping

import numpy as np
import pandas as pd

from src.formatadores import moeda_br, numero_br, percentual_br
from src.roadmap_prompts import PROMPTS_ENGENHARIA


@dataclass(frozen=True)
class EtapaParte1:
    codigo: str
    rota: str
    titulo: str
    objetivo: str


ETAPAS_PARTE_1: tuple[EtapaParte1, ...] = tuple(
    EtapaParte1(prompt.codigo, prompt.rota, prompt.titulo, prompt.objetivo)
    for prompt in PROMPTS_ENGENHARIA[:10]
)


MAPA_ATIVIDADES = {
    "Manutenção de máquina industrial": "Manutenção",
    "Inspeção de equipamento": "Manutenção",
    "Instalação de equipamento": "Instalações",
    "Manutenção elétrica": "Instalações",
    "Comissionamento": "Instalações",
    "Pintura de edificação": "Obras",
    "Administração de obra": "Obras",
    "Suporte técnico de TI": "TI",
    "Limpeza técnica": "Limpeza",
    "Projeto de engenharia": "Engenharia",
}

ATIVIDADES_DEMONSTRATIVAS = [
    "Manutenção",
    "Instalações",
    "Obras",
    "TI",
    "Limpeza",
    "Engenharia",
    "Comércio",
    "Representação",
    "Locação",
]

STATUS_ABERTOS = {"Aberta", "Planejada", "Em execução", "Aguardando material"}


def _como_timestamp(valor: date | pd.Timestamp) -> pd.Timestamp:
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


def _variacao(atual: float, anterior: float) -> float:
    if anterior == 0:
        return 0.0
    return atual / anterior - 1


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
    etapa: EtapaParte1,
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


def ordens_enriquecidas(base: Mapping[str, pd.DataFrame]) -> pd.DataFrame:
    """Consolida dimensões sem multiplicar os valores das ordens."""

    ordens = base["Ordens_Servico"].copy()
    contratos = base["Contratos"][
        ["contrato_id", "cliente_ficticio", "segmento", "gestor_contrato", "margem_meta_pct"]
    ]
    equipes = base["Equipes"][["equipe_id", "equipe", "especialidade", "gestor_ficticio"]]
    ordens = ordens.merge(contratos, how="left", on="contrato_id", validate="many_to_one")
    ordens = ordens.merge(equipes, how="left", on="equipe_id", validate="many_to_one")
    for coluna in ["data_abertura", "data_prevista", "data_conclusao"]:
        ordens[coluna] = pd.to_datetime(ordens[coluna], errors="coerce")
    ordens["custo_total"] = ordens[
        ["custo_mao_obra", "custo_materiais", "custo_terceiros"]
    ].sum(axis=1)
    ordens["margem_valor"] = ordens["receita_os"] - ordens["custo_total"]
    ordens["margem_pct"] = np.where(
        ordens["receita_os"].ne(0), ordens["margem_valor"] / ordens["receita_os"], 0
    )
    ordens["atividade_grupo"] = ordens["atividade"].map(MAPA_ATIVIDADES).fillna("Outros")
    return ordens


def _filtrar_ordens(ordens: pd.DataFrame, inicio: date, fim: date) -> pd.DataFrame:
    return ordens[
        ordens["data_abertura"].between(_como_timestamp(inicio), _como_timestamp(fim), inclusive="both")
    ].copy()


def _contratos_com_execucao(
    base: Mapping[str, pd.DataFrame], corte: date | pd.Timestamp
) -> pd.DataFrame:
    corte_ts = _como_timestamp(corte)
    ordens = ordens_enriquecidas(base)
    executadas = ordens[ordens["data_abertura"].le(corte_ts)]
    realizado = executadas.groupby("contrato_id", as_index=False).agg(
        receita_executada=("receita_os", "sum"),
        custo_incorrido=("custo_total", "sum"),
        horas_realizadas=("horas_realizadas", "sum"),
        ordens=("os_id", "nunique"),
    )
    contratos = base["Contratos"].copy()
    contratos["data_inicio"] = pd.to_datetime(contratos["data_inicio"], errors="coerce")
    contratos["data_fim"] = pd.to_datetime(contratos["data_fim"], errors="coerce")
    contratos = contratos.merge(realizado, how="left", on="contrato_id")
    colunas_zero = ["receita_executada", "custo_incorrido", "horas_realizadas", "ordens"]
    contratos[colunas_zero] = contratos[colunas_zero].fillna(0)
    contratos["saldo_a_executar"] = (
        contratos["valor_referencia"] - contratos["receita_executada"]
    ).clip(lower=0)
    contratos["margem_realizada"] = contratos["receita_executada"] - contratos["custo_incorrido"]
    contratos["margem_realizada_pct"] = np.where(
        contratos["receita_executada"].ne(0),
        contratos["margem_realizada"] / contratos["receita_executada"],
        0,
    )
    contratos["avanco_financeiro"] = np.where(
        contratos["valor_referencia"].ne(0),
        contratos["receita_executada"] / contratos["valor_referencia"],
        0,
    ).clip(0, 1.5)
    duracao = (contratos["data_fim"] - contratos["data_inicio"]).dt.days.clip(lower=1)
    contratos["prazo_consumido"] = (
        (corte_ts - contratos["data_inicio"]).dt.days / duracao
    ).clip(0, 1.5)

    abertas = ordens[
        ordens["status"].isin(STATUS_ABERTOS)
        & ordens["data_abertura"].le(corte_ts)
        & ordens["data_prevista"].lt(corte_ts)
    ]
    atrasos = abertas.groupby("contrato_id").size().rename("os_atrasadas")
    contratos = contratos.merge(atrasos, how="left", on="contrato_id")
    contratos["os_atrasadas"] = contratos["os_atrasadas"].fillna(0).astype(int)

    def classificar(linha: pd.Series) -> tuple[str, str]:
        motivos: list[str] = []
        if linha["margem_realizada_pct"] < 0.15:
            motivos.append("margem abaixo de 15%")
        if linha["os_atrasadas"] >= 4:
            motivos.append("quatro ou mais OS atrasadas")
        if linha["prazo_consumido"] - linha["avanco_financeiro"] > 0.30:
            motivos.append("prazo avançou mais que a execução")
        if motivos:
            return "Crítico", "; ".join(motivos)
        if linha["margem_realizada_pct"] < linha["margem_meta_pct"]:
            motivos.append("margem abaixo da meta")
        if linha["os_atrasadas"] > 0:
            motivos.append("há OS atrasadas")
        if linha["prazo_consumido"] - linha["avanco_financeiro"] > 0.15:
            motivos.append("execução atrás do prazo consumido")
        return ("Atenção", "; ".join(motivos)) if motivos else ("Saudável", "sem gatilho de atenção")

    classificacao = contratos.apply(classificar, axis=1, result_type="expand")
    contratos[["situacao", "motivo_situacao"]] = classificacao
    return contratos


def _fila_decisoes(
    base: Mapping[str, pd.DataFrame], corte: date | pd.Timestamp
) -> pd.DataFrame:
    corte_ts = _como_timestamp(corte)
    ordens = ordens_enriquecidas(base)
    itens: list[dict[str, object]] = []

    vencidas = ordens[
        ordens["status"].isin(STATUS_ABERTOS)
        & ordens["data_abertura"].le(corte_ts)
        & ordens["data_prevista"].lt(corte_ts)
    ].copy()
    vencidas["dias_em_atraso"] = (corte_ts - vencidas["data_prevista"]).dt.days
    for linha in vencidas.nlargest(20, "dias_em_atraso").to_dict("records"):
        prioridade = "Crítica" if linha["prioridade"] == "Crítica" or linha["dias_em_atraso"] > 20 else "Alta"
        itens.append(
            {
                "prioridade": prioridade,
                "tipo": "Serviço vencido",
                "registro": linha["os_id"],
                "contrato_id": linha["contrato_id"],
                "motivo": f"{linha['dias_em_atraso']} dias de atraso · {linha['status']}",
                "responsavel": linha["gestor_ficticio"],
                "proxima_acao": "Replanejar equipe/material e confirmar nova data",
                "origem": "Ordens_Servico",
            }
        )

    saude = _contratos_com_execucao(base, corte_ts)
    for linha in saude[saude["situacao"].isin(["Crítico", "Atenção"])].to_dict("records"):
        itens.append(
            {
                "prioridade": "Crítica" if linha["situacao"] == "Crítico" else "Média",
                "tipo": "Saúde contratual",
                "registro": linha["cliente_ficticio"],
                "contrato_id": linha["contrato_id"],
                "motivo": linha["motivo_situacao"],
                "responsavel": linha["gestor_contrato"],
                "proxima_acao": "Revisar plano de recuperação e projeção de margem",
                "origem": "Contratos + Ordens_Servico",
            }
        )

    faturas = base["Faturamento"].copy()
    faturas["data_emissao"] = pd.to_datetime(faturas["data_emissao"], errors="coerce")
    pendentes = faturas[
        faturas["status_recebimento"].eq("A receber")
        & faturas["data_emissao"].le(corte_ts)
    ].copy()
    pendentes["dias_desde_emissao"] = (corte_ts - pendentes["data_emissao"]).dt.days
    for linha in pendentes[pendentes["dias_desde_emissao"].gt(30)].nlargest(15, "dias_desde_emissao").to_dict("records"):
        itens.append(
            {
                "prioridade": "Alta" if linha["dias_desde_emissao"] > 45 else "Média",
                "tipo": "Faturamento pendente",
                "registro": linha["fatura_id"],
                "contrato_id": linha["contrato_id"],
                "motivo": f"{linha['dias_desde_emissao']} dias desde a emissão",
                "responsavel": "Financeiro fictício",
                "proxima_acao": "Confirmar aceite, cobrança e previsão de recebimento",
                "origem": "Faturamento",
            }
        )

    if not itens:
        return pd.DataFrame(
            columns=["prioridade", "tipo", "registro", "contrato_id", "motivo", "responsavel", "proxima_acao", "origem"]
        )
    fila = pd.DataFrame(itens)
    ranking = {"Crítica": 0, "Alta": 1, "Média": 2, "Baixa": 3}
    fila["_ordem"] = fila["prioridade"].map(ranking).fillna(9)
    return fila.sort_values(["_ordem", "tipo", "registro"]).drop(columns="_ordem").reset_index(drop=True)


def _painel_diretoria(base: Mapping[str, pd.DataFrame], inicio: date, fim: date) -> dict[str, object]:
    ordens = ordens_enriquecidas(base)
    periodo = _filtrar_ordens(ordens, inicio, fim)
    contratos = _contratos_com_execucao(base, fim)
    receita = float(periodo["receita_os"].sum())
    margem = float(periodo["margem_valor"].sum())
    margem_pct = _dividir(margem, receita)
    carteira = float(contratos["saldo_a_executar"].sum())
    corte = _como_timestamp(fim)
    atrasadas = ordens[
        ordens["status"].isin(STATUS_ABERTOS)
        & ordens["data_abertura"].le(corte)
        & ordens["data_prevista"].lt(corte)
    ]

    escala = base["Escala_Equipes"].copy()
    escala["semana_inicio"] = pd.to_datetime(escala["semana_inicio"], errors="coerce")
    capacidade = escala[
        escala["semana_inicio"].between(_como_timestamp(inicio), corte, inclusive="both")
    ]["horas_disponiveis"].sum()
    apontamentos = base["Apontamentos"].copy()
    apontamentos["data_apontamento"] = pd.to_datetime(apontamentos["data_apontamento"], errors="coerce")
    trabalhadas = apontamentos[
        apontamentos["data_apontamento"].between(_como_timestamp(inicio), corte, inclusive="both")
    ]["horas_trabalhadas"].sum()
    horas_livres = max(float(capacidade - trabalhadas), 0)

    mensal = (
        periodo.assign(mes=periodo["data_abertura"].dt.to_period("M").dt.to_timestamp())
        .groupby("mes", as_index=False)
        .agg(receita=("receita_os", "sum"), margem=("margem_valor", "sum"))
    )
    grafico = mensal.melt("mes", var_name="serie", value_name="valor")
    registros = periodo[
        ["os_id", "contrato_id", "cliente_ficticio", "atividade_grupo", "status", "data_prevista", "receita_os", "custo_total", "margem_valor", "margem_pct"]
    ].sort_values(["data_prevista", "margem_pct"]).head(40)
    tendencia = mensal["receita"].tolist()
    metricas = [
        _metrica("Receita reconhecida", _moeda_compacta(receita), icone=":material/payments:", ajuda="Receita das OS abertas no período selecionado.", tendencia=tendencia),
        _metrica("Margem de contribuição", _moeda_compacta(margem), icone=":material/trending_up:", ajuda="Receita menos mão de obra, materiais e terceiros.", delta=percentual_br(margem_pct)),
        _metrica("Carteira a executar", _moeda_compacta(carteira), icone=":material/inventory_2:", ajuda="Valor contratual de referência menos receita executada até o corte."),
        _metrica("OS em atraso", str(len(atrasadas)), icone=":material/warning:", ajuda="OS abertas com prazo anterior à data de corte.", delta_color="inverse"),
        _metrica("Horas livres", numero_br(horas_livres, 0), icone=":material/schedule:", ajuda="Capacidade semanal cadastrada menos horas apontadas no período."),
    ]
    return _resultado(
        ETAPAS_PARTE_1[0], metricas, grafico,
        {"tipo": "linha", "x": "mes", "y": "valor", "serie": "serie", "titulo": "Receita e margem por mês", "eixo_y": "Valor (R$)", "formato_y": "~s"},
        registros,
        nota="Receita reconhecida é uma definição demonstrativa baseada na data de abertura da OS; uma implantação real deve usar o evento contábil aprovado.",
        fontes="Ordens_Servico, Contratos, Escala_Equipes e Apontamentos",
    )


def _resultado_atividade(base: Mapping[str, pd.DataFrame], inicio: date, fim: date) -> dict[str, object]:
    periodo = _filtrar_ordens(ordens_enriquecidas(base), inicio, fim)
    resumo = periodo.groupby("atividade_grupo", as_index=False).agg(
        receita=("receita_os", "sum"),
        custo=("custo_total", "sum"),
        margem=("margem_valor", "sum"),
        ordens=("os_id", "nunique"),
        horas=("horas_realizadas", "sum"),
    )
    resumo = resumo.set_index("atividade_grupo").reindex(ATIVIDADES_DEMONSTRATIVAS, fill_value=0).rename_axis("atividade").reset_index()
    resumo["margem_pct"] = np.where(resumo["receita"].ne(0), resumo["margem"] / resumo["receita"], 0)
    resumo["receita_por_hora"] = np.where(resumo["horas"].ne(0), resumo["receita"] / resumo["horas"], 0)
    ativas = resumo[resumo["receita"].gt(0)]
    lider_receita = ativas.loc[ativas["receita"].idxmax(), "atividade"] if not ativas.empty else "—"
    lider_margem = ativas.loc[ativas["margem_pct"].idxmax(), "atividade"] if not ativas.empty else "—"
    receita = float(resumo["receita"].sum())
    margem = float(resumo["margem"].sum())
    grafico = resumo.melt("atividade", ["receita", "margem"], var_name="serie", value_name="valor")
    metricas = [
        _metrica("Receita total", _moeda_compacta(receita), icone=":material/payments:", ajuda="Receita das OS no período."),
        _metrica("Margem consolidada", percentual_br(_dividir(margem, receita)), icone=":material/percent:", ajuda="Margem total dividida pela receita total."),
        _metrica("Maior receita", lider_receita, icone=":material/leaderboard:", ajuda="Atividade com maior receita no filtro atual."),
        _metrica("Maior margem %", lider_margem, icone=":material/workspaces:", ajuda="Atividade ativa com maior margem percentual."),
    ]
    return _resultado(
        ETAPAS_PARTE_1[1], metricas, grafico,
        {"tipo": "barra", "x": "atividade", "y": "valor", "serie": "serie", "titulo": "Receita e margem por atividade", "eixo_y": "Valor (R$)", "formato_y": "~s"},
        resumo.sort_values("receita", ascending=False),
        nota="Comércio, representação e locação aparecem com zero porque a base da Parte 1 ainda não contém fatos específicos dessas atividades.",
        fontes="Ordens_Servico",
    )


def _carteira_executar(base: Mapping[str, pd.DataFrame], inicio: date, fim: date) -> dict[str, object]:
    contratos = _contratos_com_execucao(base, fim)
    inicio_proj = _como_timestamp(fim) + pd.offsets.MonthBegin(1)
    meses = pd.date_range(inicio_proj, periods=12, freq="MS")
    projecoes: list[dict[str, object]] = []
    for contrato in contratos.to_dict("records"):
        saldo = float(contrato["saldo_a_executar"])
        if saldo <= 0:
            continue
        fim_contrato = pd.Timestamp(contrato["data_fim"]).to_period("M").to_timestamp()
        elegiveis = [mes for mes in meses if mes <= fim_contrato]
        if not elegiveis:
            elegiveis = [meses[0]]
        parcela = saldo / max(
            1,
            (fim_contrato.year - inicio_proj.year) * 12 + fim_contrato.month - inicio_proj.month + 1,
        )
        for mes in elegiveis:
            projecoes.append({"mes": mes, "serie": "Saldo previsto", "valor": parcela})
    grafico = pd.DataFrame(projecoes)
    if not grafico.empty:
        grafico = grafico.groupby(["mes", "serie"], as_index=False)["valor"].sum()
    contratado = float(contratos["valor_referencia"].sum())
    executado = float(contratos["receita_executada"].sum())
    saldo = float(contratos["saldo_a_executar"].sum())
    tres_meses = float(grafico[grafico["mes"].lt(inicio_proj + pd.offsets.MonthBegin(3))]["valor"].sum()) if not grafico.empty else 0
    metricas = [
        _metrica("Valor contratado", _moeda_compacta(contratado), icone=":material/contract:", ajuda="Soma dos valores de referência dos contratos."),
        _metrica("Receita executada", _moeda_compacta(executado), icone=":material/task_alt:", ajuda="Receita acumulada das OS até o corte."),
        _metrica("Saldo a executar", _moeda_compacta(saldo), icone=":material/pending_actions:", ajuda="Valor contratado menos receita executada, limitado a zero."),
        _metrica("Próximos 3 meses", _moeda_compacta(tres_meses), icone=":material/calendar_month:", ajuda="Parcela linear demonstrativa do saldo nos três primeiros meses projetados."),
        _metrica("Contratos com saldo", str(int(contratos["saldo_a_executar"].gt(0).sum())), icone=":material/folder_open:", ajuda="Contratos com saldo positivo no corte."),
    ]
    registros = contratos[
        ["contrato_id", "cliente_ficticio", "data_fim", "valor_referencia", "receita_executada", "saldo_a_executar", "gestor_contrato"]
    ].sort_values("saldo_a_executar", ascending=False)
    return _resultado(
        ETAPAS_PARTE_1[2], metricas, grafico,
        {"tipo": "linha", "x": "mes", "y": "valor", "serie": "serie", "titulo": "Distribuição demonstrativa da carteira — próximos 12 meses", "eixo_y": "Saldo previsto (R$)", "formato_y": "~s"},
        registros,
        nota="Como a base não possui cronograma contratual detalhado, o saldo é distribuído linearmente até o fim de cada contrato.",
        fontes="Contratos e Ordens_Servico",
    )


def _saude_contratos(base: Mapping[str, pd.DataFrame], inicio: date, fim: date) -> dict[str, object]:
    contratos = _contratos_com_execucao(base, fim)
    contagem = contratos["situacao"].value_counts()
    receita = float(contratos["receita_executada"].sum())
    margem = float(contratos["margem_realizada"].sum())
    grafico = contratos.nlargest(14, "receita_executada")[
        ["cliente_ficticio", "margem_realizada_pct", "situacao"]
    ].rename(columns={"cliente_ficticio": "contrato", "margem_realizada_pct": "valor", "situacao": "serie"})
    metricas = [
        _metrica("Saudáveis", str(int(contagem.get("Saudável", 0))), icone=":material/check_circle:", ajuda="Sem gatilho demonstrativo de atenção."),
        _metrica("Em atenção", str(int(contagem.get("Atenção", 0))), icone=":material/error:", ajuda="Margem, prazo ou atraso exige acompanhamento."),
        _metrica("Críticos", str(int(contagem.get("Crítico", 0))), icone=":material/warning:", ajuda="Um gatilho crítico foi atingido."),
        _metrica("Margem da carteira", percentual_br(_dividir(margem, receita)), icone=":material/percent:", ajuda="Margem realizada consolidada dos contratos."),
        _metrica("OS atrasadas", numero_br(contratos["os_atrasadas"].sum(), 0), icone=":material/schedule:", ajuda="OS abertas e vencidas por contrato."),
    ]
    registros = contratos[
        ["contrato_id", "cliente_ficticio", "situacao", "motivo_situacao", "prazo_consumido", "avanco_financeiro", "margem_realizada_pct", "os_atrasadas", "gestor_contrato"]
    ].sort_values(["situacao", "margem_realizada_pct"])
    return _resultado(
        ETAPAS_PARTE_1[3], metricas, grafico,
        {"tipo": "barra", "x": "contrato", "y": "valor", "serie": "serie", "titulo": "Margem realizada dos contratos com maior receita", "eixo_y": "Margem", "formato_y": "%"},
        registros,
        nota="Avanço físico e pendências formais de aceite ainda não existem na base; o MVP usa avanço financeiro e OS atrasadas como aproximações identificadas.",
        fontes="Contratos e Ordens_Servico",
    )


def _concentracao_clientes(base: Mapping[str, pd.DataFrame], inicio: date, fim: date) -> dict[str, object]:
    contratos = _contratos_com_execucao(base, fim)
    clientes = contratos.groupby("cliente_ficticio", as_index=False).agg(
        receita=("receita_executada", "sum"),
        carteira_futura=("saldo_a_executar", "sum"),
        contratos=("contrato_id", "nunique"),
    )
    clientes["participacao_receita"] = clientes["receita"] / max(clientes["receita"].sum(), 1)
    clientes["participacao_carteira"] = clientes["carteira_futura"] / max(clientes["carteira_futura"].sum(), 1)
    top5_receita = clientes.nlargest(5, "receita")["receita"].sum()
    top5_carteira = clientes.nlargest(5, "carteira_futura")["carteira_futura"].sum()
    maior = clientes.loc[clientes["receita"].idxmax(), "cliente_ficticio"] if not clientes.empty else "—"
    grafico = clientes.nlargest(10, "receita").melt(
        "cliente_ficticio", ["receita", "carteira_futura"], var_name="serie", value_name="valor"
    ).rename(columns={"cliente_ficticio": "cliente"})
    metricas = [
        _metrica("Top 5 na receita", percentual_br(_dividir(top5_receita, clientes["receita"].sum())), icone=":material/pie_chart:", ajuda="Participação dos cinco maiores clientes na receita executada."),
        _metrica("Top 5 na carteira", percentual_br(_dividir(top5_carteira, clientes["carteira_futura"].sum())), icone=":material/donut_large:", ajuda="Participação dos cinco maiores clientes no saldo a executar."),
        _metrica("Maior cliente", maior, icone=":material/account_balance:", ajuda="Cliente fictício com maior receita acumulada."),
        _metrica("Clientes ativos", str(int(clientes["receita"].gt(0).sum())), icone=":material/groups:", ajuda="Clientes com receita executada até o corte."),
    ]
    return _resultado(
        ETAPAS_PARTE_1[4], metricas, grafico,
        {"tipo": "barra", "x": "cliente", "y": "valor", "serie": "serie", "titulo": "Receita e carteira dos dez maiores clientes", "eixo_y": "Valor (R$)", "formato_y": "~s"},
        clientes.sort_values("receita", ascending=False),
        nota="Clientes e contratos são fictícios. A concentração deve ser analisada junto com risco de crédito, margem e prazo.",
        fontes="Contratos e Ordens_Servico",
    )


def _mapa_operacoes(base: Mapping[str, pd.DataFrame], inicio: date, fim: date) -> dict[str, object]:
    ordens = ordens_enriquecidas(base)
    corte = _como_timestamp(fim)
    abertas = ordens[
        ordens["status"].isin(STATUS_ABERTOS)
        & ordens["data_abertura"].le(corte)
    ].copy()
    resumo = abertas.groupby("municipio_ficticio", as_index=False).agg(
        servicos_abertos=("os_id", "nunique"),
        horas_pendentes=("horas_planejadas", "sum"),
        proxima_visita=("data_prevista", "min"),
    )
    criticas = abertas[abertas["prioridade"].eq("Crítica")].groupby("municipio_ficticio").size().rename("servicos_criticos")
    resumo = resumo.merge(criticas, how="left", on="municipio_ficticio").fillna({"servicos_criticos": 0})
    grafico = resumo.melt("municipio_ficticio", ["servicos_abertos", "servicos_criticos"], var_name="serie", value_name="valor").rename(columns={"municipio_ficticio": "local"})
    mais_demandado = resumo.loc[resumo["servicos_abertos"].idxmax(), "municipio_ficticio"] if not resumo.empty else "—"
    proximos7 = abertas[abertas["data_prevista"].between(corte, corte + pd.Timedelta(days=7), inclusive="both")]
    metricas = [
        _metrica("Locais atendidos", str(resumo["municipio_ficticio"].nunique()), icone=":material/location_on:", ajuda="Municípios fictícios com serviços abertos."),
        _metrica("Serviços abertos", str(len(abertas)), icone=":material/construction:", ajuda="OS em estado aberto no corte."),
        _metrica("Críticos", str(int(abertas["prioridade"].eq("Crítica").sum())), icone=":material/warning:", ajuda="OS abertas de prioridade crítica."),
        _metrica("Próximos 7 dias", str(len(proximos7)), icone=":material/event_upcoming:", ajuda="Visitas previstas na semana seguinte."),
        _metrica("Maior demanda", mais_demandado, icone=":material/map:", ajuda="Local com maior quantidade de OS abertas."),
    ]
    registros = abertas[
        ["os_id", "municipio_ficticio", "cliente_ficticio", "atividade_grupo", "equipe", "gestor_ficticio", "data_prevista", "prioridade", "status"]
    ].sort_values(["prioridade", "data_prevista"]).head(50)
    return _resultado(
        ETAPAS_PARTE_1[5], metricas, grafico,
        {"tipo": "barra", "x": "local", "y": "valor", "serie": "serie", "titulo": "Operações abertas por município fictício", "eixo_y": "Serviços", "formato_y": "d"},
        registros,
        nota="A base ainda não possui latitude/longitude, ativos locados ou unidades do cliente; por isso o mapa é uma visão operacional por município, sem geolocalização real.",
        fontes="Ordens_Servico e Equipes",
    )


def _metas_mensais(base: Mapping[str, pd.DataFrame], inicio: date, fim: date) -> pd.DataFrame:
    ordens = _filtrar_ordens(ordens_enriquecidas(base), inicio, fim)
    meses = pd.date_range(_como_timestamp(inicio).to_period("M").to_timestamp(), _como_timestamp(fim).to_period("M").to_timestamp(), freq="MS")
    realizado = (
        ordens.assign(mes=ordens["data_abertura"].dt.to_period("M").dt.to_timestamp())
        .groupby("mes", as_index=False)
        .agg(receita_realizada=("receita_os", "sum"), margem_realizada=("margem_valor", "sum"), horas_realizadas=("horas_realizadas", "sum"))
    )
    quadro = pd.DataFrame({"mes": meses}).merge(realizado, how="left", on="mes").fillna(0)
    contratos = base["Contratos"].copy()
    contratos["data_inicio"] = pd.to_datetime(contratos["data_inicio"], errors="coerce")
    contratos["data_fim"] = pd.to_datetime(contratos["data_fim"], errors="coerce")

    metas: list[float] = []
    metas_margem: list[float] = []
    for mes in meses:
        fim_mes = mes + pd.offsets.MonthEnd(0)
        ativos = contratos[(contratos["data_inicio"].le(fim_mes)) & (contratos["data_fim"].ge(mes))].copy()
        if ativos.empty:
            metas.append(0)
            metas_margem.append(0)
            continue
        duracao_meses = (
            (ativos["data_fim"].dt.year - ativos["data_inicio"].dt.year) * 12
            + ativos["data_fim"].dt.month
            - ativos["data_inicio"].dt.month
            + 1
        ).clip(lower=1)
        metas.append(float((ativos["valor_referencia"] / duracao_meses).sum()))
        metas_margem.append(float(np.average(ativos["margem_meta_pct"], weights=ativos["valor_referencia"])))
    quadro["meta_receita"] = metas
    quadro["meta_margem_pct"] = metas_margem
    quadro["margem_realizada_pct"] = np.where(
        quadro["receita_realizada"].ne(0), quadro["margem_realizada"] / quadro["receita_realizada"], 0
    )
    quadro["desvio_receita"] = quadro["receita_realizada"] - quadro["meta_receita"]
    quadro["desvio_margem_pp"] = (quadro["margem_realizada_pct"] - quadro["meta_margem_pct"]) * 100
    return quadro


def _metas_desvios(base: Mapping[str, pd.DataFrame], inicio: date, fim: date) -> dict[str, object]:
    mensal = _metas_mensais(base, inicio, fim)
    receita = float(mensal["receita_realizada"].sum())
    meta = float(mensal["meta_receita"].sum())
    margem = _dividir(mensal["margem_realizada"].sum(), receita)
    meta_margem = float(mensal["meta_margem_pct"].mean()) if not mensal.empty else 0
    meses_meta = int(mensal["desvio_receita"].ge(0).sum())
    grafico = mensal.melt("mes", ["receita_realizada", "meta_receita"], var_name="serie", value_name="valor")
    metricas = [
        _metrica("Receita realizada", _moeda_compacta(receita), icone=":material/payments:", ajuda="Receita das OS no período.", delta=_moeda_compacta(receita - meta)),
        _metrica("Meta de referência", _moeda_compacta(meta), icone=":material/flag:", ajuda="Valor contratual distribuído pelos meses ativos."),
        _metrica("Margem realizada", percentual_br(margem), icone=":material/percent:", ajuda="Margem de contribuição consolidada.", delta=f"{(margem - meta_margem) * 100:+.1f} p.p."),
        _metrica("Meses na meta", f"{meses_meta}/{len(mensal)}", icone=":material/calendar_month:", ajuda="Meses com receita igual ou superior à referência."),
    ]
    return _resultado(
        ETAPAS_PARTE_1[6], metricas, grafico,
        {"tipo": "linha", "x": "mes", "y": "valor", "serie": "serie", "titulo": "Receita realizada versus referência", "eixo_y": "Valor (R$)", "formato_y": "~s"},
        mensal,
        nota="A meta demonstrativa distribui o valor de referência do contrato ao longo de sua vigência; não substitui orçamento aprovado por filial ou área.",
        fontes="Contratos e Ordens_Servico",
    )


def _fila_painel(base: Mapping[str, pd.DataFrame], inicio: date, fim: date) -> dict[str, object]:
    fila = _fila_decisoes(base, fim)
    contagem = fila.groupby(["tipo", "prioridade"], as_index=False).size().rename(columns={"size": "valor", "tipo": "categoria", "prioridade": "serie"})
    metricas = [
        _metrica("Decisões abertas", str(len(fila)), icone=":material/checklist:", ajuda="Exceções priorizadas no corte."),
        _metrica("Críticas", str(int(fila["prioridade"].eq("Crítica").sum())), icone=":material/warning:", ajuda="Itens na prioridade mais alta."),
        _metrica("Serviços vencidos", str(int(fila["tipo"].eq("Serviço vencido").sum())), icone=":material/build:", ajuda="OS abertas após o prazo."),
        _metrica("Contratos em risco", str(int(fila["tipo"].eq("Saúde contratual").sum())), icone=":material/contract:", ajuda="Contratos classificados em atenção ou críticos."),
        _metrica("Faturas pendentes", str(int(fila["tipo"].eq("Faturamento pendente").sum())), icone=":material/receipt_long:", ajuda="Faturas abertas há mais de 30 dias."),
    ]
    return _resultado(
        ETAPAS_PARTE_1[7], metricas, contagem,
        {"tipo": "barra", "x": "categoria", "y": "valor", "serie": "serie", "titulo": "Decisões por tipo e prioridade", "eixo_y": "Itens", "formato_y": "d"},
        fila.head(50),
        nota="A base não possui medições de obra; a fila usa OS vencidas, saúde contratual e faturamento pendente disponíveis no modelo atual.",
        fontes="Ordens_Servico, Contratos e Faturamento",
    )


def _resumo_periodo(ordens: pd.DataFrame, inicio: pd.Timestamp, fim: pd.Timestamp) -> dict[str, float]:
    quadro = ordens[ordens["data_abertura"].between(inicio, fim, inclusive="both")]
    receita = float(quadro["receita_os"].sum())
    margem = float(quadro["margem_valor"].sum())
    return {
        "receita": receita,
        "margem": margem,
        "margem_pct": _dividir(margem, receita),
        "concluidas": float(quadro["status"].eq("Concluída").sum()),
        "horas": float(quadro["horas_realizadas"].sum()),
        "dias_uteis": float(len(pd.bdate_range(inicio, fim))),
    }


def _comparar_periodos(base: Mapping[str, pd.DataFrame], inicio: date, fim: date) -> dict[str, object]:
    ordens = ordens_enriquecidas(base)
    inicio_ts = _como_timestamp(inicio)
    fim_ts = _como_timestamp(fim)
    duracao = fim_ts - inicio_ts
    fim_anterior = inicio_ts - pd.Timedelta(days=1)
    inicio_anterior = fim_anterior - duracao
    atual = _resumo_periodo(ordens, inicio_ts, fim_ts)
    anterior = _resumo_periodo(ordens, inicio_anterior, fim_anterior)
    grafico = pd.DataFrame(
        [
            {"indicador": "Receita", "serie": "Período anterior", "valor": anterior["receita"]},
            {"indicador": "Receita", "serie": "Período atual", "valor": atual["receita"]},
            {"indicador": "Margem", "serie": "Período anterior", "valor": anterior["margem"]},
            {"indicador": "Margem", "serie": "Período atual", "valor": atual["margem"]},
        ]
    )
    registros = pd.DataFrame(
        [
            {"indicador": "Receita", "unidade": "R$", "periodo_anterior": anterior["receita"], "periodo_atual": atual["receita"], "variacao_pct": _variacao(atual["receita"], anterior["receita"])},
            {"indicador": "Margem", "unidade": "R$", "periodo_anterior": anterior["margem"], "periodo_atual": atual["margem"], "variacao_pct": _variacao(atual["margem"], anterior["margem"])},
            {"indicador": "Margem percentual", "unidade": "%", "periodo_anterior": anterior["margem_pct"], "periodo_atual": atual["margem_pct"], "variacao_pct": atual["margem_pct"] - anterior["margem_pct"]},
            {"indicador": "OS concluídas", "unidade": "OS", "periodo_anterior": anterior["concluidas"], "periodo_atual": atual["concluidas"], "variacao_pct": _variacao(atual["concluidas"], anterior["concluidas"])},
            {"indicador": "Horas realizadas", "unidade": "h", "periodo_anterior": anterior["horas"], "periodo_atual": atual["horas"], "variacao_pct": _variacao(atual["horas"], anterior["horas"])},
            {"indicador": "Dias úteis", "unidade": "dias", "periodo_anterior": anterior["dias_uteis"], "periodo_atual": atual["dias_uteis"], "variacao_pct": _variacao(atual["dias_uteis"], anterior["dias_uteis"])},
        ]
    )
    metricas = [
        _metrica("Receita atual", _moeda_compacta(atual["receita"]), icone=":material/payments:", ajuda="Receita no período selecionado.", delta=percentual_br(_variacao(atual["receita"], anterior["receita"]))),
        _metrica("Margem atual", percentual_br(atual["margem_pct"]), icone=":material/percent:", ajuda="Margem percentual no período selecionado.", delta=f"{(atual['margem_pct'] - anterior['margem_pct']) * 100:+.1f} p.p."),
        _metrica("OS concluídas", numero_br(atual["concluidas"], 0), icone=":material/task_alt:", ajuda="Ordens concluídas abertas dentro do período.", delta=numero_br(atual["concluidas"] - anterior["concluidas"], 0)),
        _metrica("Horas realizadas", numero_br(atual["horas"], 0), icone=":material/schedule:", ajuda="Horas das OS abertas no período.", delta=percentual_br(_variacao(atual["horas"], anterior["horas"]))),
        _metrica("Dias úteis", numero_br(atual["dias_uteis"], 0), icone=":material/date_range:", ajuda="Dias de segunda a sexta, sem calendário de feriados.", delta=numero_br(atual["dias_uteis"] - anterior["dias_uteis"], 0)),
    ]
    return _resultado(
        ETAPAS_PARTE_1[8], metricas, grafico,
        {"tipo": "barra", "x": "indicador", "y": "valor", "serie": "serie", "titulo": "Período atual versus janela anterior equivalente", "eixo_y": "Valor (R$)", "formato_y": "~s"},
        registros,
        nota=f"Comparação atual: {inicio_ts:%d/%m/%Y}–{fim_ts:%d/%m/%Y}; anterior: {inicio_anterior:%d/%m/%Y}–{fim_anterior:%d/%m/%Y}. Dias úteis não descontam feriados.",
        fontes="Ordens_Servico",
    )


def _reuniao_operacional(base: Mapping[str, pd.DataFrame], inicio: date, fim: date) -> dict[str, object]:
    corte = _como_timestamp(fim)
    inicio_semana = corte - pd.Timedelta(days=6)
    ordens = ordens_enriquecidas(base)
    semana = ordens[ordens["data_abertura"].between(inicio_semana, corte, inclusive="both")]
    fila = _fila_decisoes(base, fim)
    grafico = fila.groupby(["tipo", "prioridade"], as_index=False).size().rename(columns={"tipo": "categoria", "prioridade": "serie", "size": "valor"})
    receita = float(semana["receita_os"].sum())
    metricas = [
        _metrica("OS abertas na semana", str(len(semana)), icone=":material/add_task:", ajuda="OS abertas nos sete dias encerrados no corte."),
        _metrica("OS concluídas", str(int(semana["status"].eq("Concluída").sum())), icone=":material/task_alt:", ajuda="OS do recorte semanal com status concluído."),
        _metrica("Receita da semana", _moeda_compacta(receita), icone=":material/payments:", ajuda="Receita das OS abertas na semana."),
        _metrica("Decisões pendentes", str(len(fila)), icone=":material/checklist:", ajuda="Itens da fila de decisão no corte."),
        _metrica("Itens críticos", str(int(fila["prioridade"].eq("Crítica").sum())), icone=":material/warning:", ajuda="Decisões classificadas como críticas."),
    ]
    return _resultado(
        ETAPAS_PARTE_1[9], metricas, grafico,
        {"tipo": "barra", "x": "categoria", "y": "valor", "serie": "serie", "titulo": "Pauta semanal por origem e prioridade", "eixo_y": "Itens", "formato_y": "d"},
        fila.head(20),
        nota=f"Resumo dos sete dias encerrados em {corte:%d/%m/%Y}. Cada decisão informa o registro e a aba de origem para reconciliação.",
        fontes="Ordens_Servico, Contratos e Faturamento",
    )


CONSTRUTORES = {
    "P001": _painel_diretoria,
    "P002": _resultado_atividade,
    "P003": _carteira_executar,
    "P004": _saude_contratos,
    "P005": _concentracao_clientes,
    "P006": _mapa_operacoes,
    "P007": _metas_desvios,
    "P008": _fila_painel,
    "P009": _comparar_periodos,
    "P010": _reuniao_operacional,
}


def construir_etapa_parte1(
    base: Mapping[str, pd.DataFrame], codigo: str, inicio: date, fim: date
) -> dict[str, object]:
    """Monta dados prontos para a tela compacta de uma etapa da Parte 1."""

    if inicio > fim:
        raise ValueError("A data inicial deve ser anterior ou igual à data final.")
    codigo_normalizado = codigo.strip().upper()
    if codigo_normalizado not in CONSTRUTORES:
        raise KeyError(f"Etapa da Parte 1 não encontrada: {codigo_normalizado}")
    return CONSTRUTORES[codigo_normalizado](base, inicio, fim)
