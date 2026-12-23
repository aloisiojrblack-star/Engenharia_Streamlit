"""Regras da Parte 3: instalações, elétrica e comissionamento (P021–P030)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Mapping

import numpy as np
import pandas as pd

from src.formatadores import numero_br, percentual_br
from src.roadmap_prompts import PROMPTS_ENGENHARIA


@dataclass(frozen=True)
class EtapaParte3:
    codigo: str
    rota: str
    titulo: str
    objetivo: str


ETAPAS_PARTE_3: tuple[EtapaParte3, ...] = tuple(
    EtapaParte3(prompt.codigo, prompt.rota, prompt.titulo, prompt.objetivo)
    for prompt in PROMPTS_ENGENHARIA[20:30]
)


def _ts(valor: date | pd.Timestamp) -> pd.Timestamp:
    return pd.Timestamp(valor).normalize()


def _dividir(numerador: float, denominador: float) -> float:
    return float(numerador / denominador) if denominador else 0.0


def _metrica(
    rotulo: str,
    valor: str,
    *,
    icone: str,
    ajuda: str,
    delta: str | float | int | None = None,
    delta_color: str = "normal",
) -> dict[str, object]:
    return {
        "rotulo": rotulo,
        "valor": valor,
        "icone": icone,
        "ajuda": ajuda,
        "delta": delta,
        "delta_color": delta_color,
        "tendencia": None,
    }


def _resultado(
    etapa: EtapaParte3,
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


def instalacoes_enriquecidas(base: Mapping[str, pd.DataFrame]) -> pd.DataFrame:
    """Adiciona cliente e equipamento com junções muitos-para-um validadas."""

    instalacoes = base["Instalacoes"].copy()
    for coluna in ["data_inicio_prevista", "data_inicio_real", "data_fim_prevista", "data_fim_real"]:
        instalacoes[coluna] = pd.to_datetime(instalacoes[coluna], errors="coerce")
    instalacoes = instalacoes.merge(
        base["Contratos"][["contrato_id", "cliente_ficticio", "gestor_contrato", "valor_referencia"]],
        how="left",
        on="contrato_id",
        validate="many_to_one",
    )
    return instalacoes.merge(
        base["Ativos"][["ativo_id", "equipamento_ficticio", "familia", "criticidade"]],
        how="left",
        on="ativo_id",
        validate="many_to_one",
    )


def _instalacoes_periodo(
    base: Mapping[str, pd.DataFrame], inicio: date, fim: date
) -> pd.DataFrame:
    quadro = instalacoes_enriquecidas(base)
    return quadro[
        quadro["data_inicio_prevista"].between(_ts(inicio), _ts(fim), inclusive="both")
    ].copy()


def _carteira_instalacoes(
    base: Mapping[str, pd.DataFrame], inicio: date, fim: date
) -> dict[str, object]:
    periodo = _instalacoes_periodo(base, inicio, fim)
    periodo["desvio_fim_dias"] = (
        periodo["data_fim_real"] - periodo["data_fim_prevista"]
    ).dt.days
    grafico = periodo.groupby(["etapa_atual", "status"], as_index=False).size().rename(
        columns={"etapa_atual": "categoria", "status": "serie", "size": "valor"}
    )
    concluidas = periodo[periodo["status"].eq("Concluída")]
    no_prazo = concluidas["data_fim_real"].le(concluidas["data_fim_prevista"])
    registros = periodo[
        [
            "instalacao_id", "projeto_ficticio", "cliente_ficticio", "equipamento_ficticio",
            "unidade_ficticia", "etapa_atual", "status", "data_inicio_prevista",
            "data_inicio_real", "data_fim_prevista", "data_fim_real", "desvio_fim_dias",
            "requisito_bloqueador", "responsavel_ficticio",
        ]
    ].sort_values(["status", "data_fim_prevista"])
    metricas = [
        _metrica("Instalações", str(len(periodo)), icone=":material/factory:", ajuda="Instalações com início previsto no período."),
        _metrica("Em andamento", str(int(periodo["status"].eq("Em andamento").sum())), icone=":material/construction:", ajuda="Instalações ainda em execução."),
        _metrica("Concluídas", str(len(concluidas)), icone=":material/task_alt:", ajuda="Instalações com etapa final concluída."),
        _metrica("Com bloqueio", str(int(periodo["requisito_bloqueador"].notna().sum())), icone=":material/block:", ajuda="Instalações com requisito que impede a próxima etapa."),
        _metrica("Conclusão no prazo", percentual_br(float(no_prazo.mean()) if len(concluidas) else 0), icone=":material/event_available:", ajuda="Concluídas até a data final prevista."),
    ]
    return _resultado(
        ETAPAS_PARTE_3[0], metricas, grafico,
        {"tipo": "barra", "x": "categoria", "y": "valor", "serie": "serie", "titulo": "Carteira por etapa e situação", "eixo_y": "Instalações", "formato_y": "d"},
        registros,
        nota="A etapa atual representa o último marco registrado. O requisito bloqueador é informativo e precisa de validação do responsável antes do replanejamento.",
        fontes="Instalacoes, Contratos e Ativos",
    )


def _prontidao_local(
    base: Mapping[str, pd.DataFrame], inicio: date, fim: date
) -> dict[str, object]:
    instalacoes = _instalacoes_periodo(base, inicio, fim)
    prontidao = base["Prontidao_Instalacoes"].copy()
    for coluna in ["data_limite", "data_verificacao"]:
        prontidao[coluna] = pd.to_datetime(prontidao[coluna], errors="coerce")
    contexto = instalacoes[["instalacao_id", "projeto_ficticio", "cliente_ficticio", "data_inicio_prevista", "status"]]
    registros = prontidao.merge(contexto, how="inner", on="instalacao_id", validate="many_to_one")
    registros["vencido"] = registros["status_item"].eq("Pendente") & registros["data_limite"].lt(_ts(fim))
    resumo = registros.groupby(["instalacao_id", "projeto_ficticio"], as_index=False).agg(
        requisitos=("prontidao_id", "nunique"),
        prontos=("status_item", lambda serie: int(serie.eq("Pronto").sum())),
        pendentes=("status_item", lambda serie: int(serie.eq("Pendente").sum())),
    )
    resumo["prontidao_pct"] = np.where(
        resumo["requisitos"].gt(0), resumo["prontos"] / resumo["requisitos"], np.nan
    )
    grafico = registros.groupby(["requisito", "status_item"], as_index=False).size().rename(
        columns={"requisito": "categoria", "status_item": "serie", "size": "valor"}
    )
    metricas = [
        _metrica("Requisitos", str(len(registros)), icone=":material/checklist:", ajuda="Itens de prontidão avaliados nas instalações do período."),
        _metrica("Prontidão geral", percentual_br(_dividir(registros["status_item"].eq("Pronto").sum(), len(registros))), icone=":material/percent:", ajuda="Itens prontos divididos pelos requisitos avaliados."),
        _metrica("Locais prontos", str(int(resumo["prontidao_pct"].eq(1).sum())), icone=":material/domain_verification:", ajuda="Instalações com todos os requisitos prontos."),
        _metrica("Pendências", str(int(registros["status_item"].eq("Pendente").sum())), icone=":material/pending_actions:", ajuda="Requisitos que ainda precisam ser resolvidos."),
        _metrica("Pendências vencidas", str(int(registros["vencido"].sum())), icone=":material/event_busy:", ajuda="Itens pendentes após a data limite."),
    ]
    return _resultado(
        ETAPAS_PARTE_3[1], metricas, grafico,
        {"tipo": "barra", "x": "categoria", "y": "valor", "serie": "serie", "titulo": "Matriz de prontidão por requisito", "eixo_y": "Instalações", "formato_y": "d"},
        registros.sort_values(["status_item", "data_limite"]),
        nota="Prontidão exige base, acesso, alimentação, documentação, materiais e liberação. O painel não autoriza mobilização automaticamente.",
        fontes="Prontidao_Instalacoes e Instalacoes",
    )


def _janelas_parada(
    base: Mapping[str, pd.DataFrame], inicio: date, fim: date
) -> dict[str, object]:
    janelas = base["Janelas_Parada"].copy()
    for coluna in ["data_inicio_autorizada", "data_fim_autorizada"]:
        janelas[coluna] = pd.to_datetime(janelas[coluna], errors="coerce")
    periodo = janelas[
        janelas["data_inicio_autorizada"].between(_ts(inicio), _ts(fim) + pd.Timedelta(days=1), inclusive="left")
    ].copy()
    contexto = instalacoes_enriquecidas(base)[
        ["instalacao_id", "projeto_ficticio", "cliente_ficticio", "equipamento_ficticio"]
    ]
    periodo = periodo.merge(contexto, how="left", on="instalacao_id", validate="many_to_one")
    periodo = periodo.merge(
        base["Equipes"][["equipe_id", "equipe", "especialidade"]],
        how="left", on="equipe_id", validate="many_to_one",
    )
    periodo["folga_horas"] = periodo["horas_autorizadas"] - periodo["duracao_prevista_horas"]
    grafico = periodo.groupby(["situacao", "especialidade"], as_index=False).size().rename(
        columns={"situacao": "categoria", "especialidade": "serie", "size": "valor"}
    )
    metricas = [
        _metrica("Janelas", str(len(periodo)), icone=":material/calendar_month:", ajuda="Janelas com início autorizado no período."),
        _metrica("Aptas", str(int(periodo["situacao"].eq("Apta").sum())), icone=":material/check_circle:", ajuda="Autorizadas, com materiais e duração compatível."),
        _metrica("Excedem duração", str(int(periodo["ultrapassa_janela"].astype(bool).sum())), icone=":material/timer_off:", ajuda="Duração prevista maior que as horas autorizadas."),
        _metrica("Sem materiais", str(int((~periodo["materiais_disponiveis"].astype(bool)).sum())), icone=":material/inventory_2:", ajuda="Janelas sem materiais disponíveis."),
        _metrica("Sem autorização", str(int((~periodo["autorizada_cliente"].astype(bool)).sum())), icone=":material/no_accounts:", ajuda="Janelas ainda não autorizadas pelo cliente."),
    ]
    colunas = [
        "janela_id", "instalacao_id", "projeto_ficticio", "cliente_ficticio", "equipamento_ficticio",
        "data_inicio_autorizada", "data_fim_autorizada", "horas_autorizadas", "duracao_prevista_horas",
        "folga_horas", "equipe", "especialidade", "materiais_disponiveis", "autorizada_cliente", "situacao",
    ]
    return _resultado(
        ETAPAS_PARTE_3[2], metricas, grafico,
        {"tipo": "barra", "x": "categoria", "y": "valor", "serie": "serie", "titulo": "Viabilidade das janelas de parada", "eixo_y": "Janelas", "formato_y": "d"},
        periodo[colunas].sort_values(["situacao", "data_inicio_autorizada"]),
        nota="Uma janela é apta somente quando há autorização, materiais e duração prevista dentro do período concedido. Não substitui PT ou procedimento de bloqueio.",
        fontes="Janelas_Parada, Instalacoes e Equipes",
    )


def _avanco_montagem(
    base: Mapping[str, pd.DataFrame], inicio: date, fim: date
) -> dict[str, object]:
    avanco = base["Avanco_Montagem"].copy()
    avanco["data_corte"] = pd.to_datetime(avanco["data_corte"], errors="coerce")
    periodo = avanco[avanco["data_corte"].between(_ts(inicio), _ts(fim), inclusive="both")].copy()
    contexto = instalacoes_enriquecidas(base)[
        ["instalacao_id", "projeto_ficticio", "equipamento_ficticio", "status"]
    ]
    periodo = periodo.merge(contexto, how="left", on="instalacao_id", validate="many_to_one")
    periodo["avanco_instalado_etapa"] = np.where(
        periodo["quantidade_prevista"].gt(0),
        periodo["quantidade_instalada"] / periodo["quantidade_prevista"], np.nan,
    )
    periodo["avanco_aceito_etapa"] = np.where(
        periodo["quantidade_prevista"].gt(0),
        periodo["quantidade_aceita"] / periodo["quantidade_prevista"], np.nan,
    )
    periodo["parcela_ponderada_aceita"] = periodo["avanco_aceito_etapa"] * periodo["peso_planejamento"]
    resumo = periodo.groupby(["instalacao_id", "projeto_ficticio", "equipamento_ficticio"], as_index=False).agg(
        peso_total=("peso_planejamento", "sum"),
        parcela_aceita=("parcela_ponderada_aceita", "sum"),
    )
    resumo["avanco_ponderado_aceito"] = np.where(
        resumo["peso_total"].gt(0), resumo["parcela_aceita"] / resumo["peso_total"], np.nan
    )
    resumo = resumo.sort_values("avanco_ponderado_aceito")
    grafico = resumo.head(15).copy()
    grafico["categoria"] = grafico["projeto_ficticio"]
    grafico["serie"] = "Avanço aceito"
    grafico["valor"] = grafico["avanco_ponderado_aceito"]
    metricas = [
        _metrica("Avanço aceito", percentual_br(_dividir(periodo["parcela_ponderada_aceita"].sum(), periodo["peso_planejamento"].sum())), icone=":material/monitoring:", ajuda="Média ponderada do avanço aceito."),
        _metrica("Quantidade prevista", numero_br(periodo["quantidade_prevista"].sum(), 0), icone=":material/format_list_numbered:", ajuda="Conjuntos previstos nas etapas."),
        _metrica("Quantidade instalada", numero_br(periodo["quantidade_instalada"].sum(), 0), icone=":material/handyman:", ajuda="Conjuntos instalados registrados."),
        _metrica("Quantidade aceita", numero_br(periodo["quantidade_aceita"].sum(), 0), icone=":material/verified:", ajuda="Conjuntos aceitos pelo critério demonstrativo."),
        _metrica("Aguardando aceite", numero_br((periodo["quantidade_instalada"] - periodo["quantidade_aceita"]).sum(), 0), icone=":material/pending_actions:", ajuda="Instalado menos aceito, sem permitir quantidade negativa."),
    ]
    colunas = [
        "avanco_id", "instalacao_id", "projeto_ficticio", "equipamento_ficticio", "etapa",
        "quantidade_prevista", "quantidade_instalada", "quantidade_aceita", "peso_planejamento",
        "avanco_instalado_etapa", "avanco_aceito_etapa", "parcela_ponderada_aceita", "data_corte",
    ]
    return _resultado(
        ETAPAS_PARTE_3[3], metricas, grafico,
        {"tipo": "barra", "x": "categoria", "y": "valor", "serie": "serie", "titulo": "Instalações com menor avanço aceito", "eixo_y": "Avanço ponderado", "formato_y": ".0%"},
        periodo[colunas].sort_values(["instalacao_id", "etapa"]),
        nota="A memória mostra quantidade aceita ÷ prevista × peso por etapa. Pesos somam 100% por instalação na base demonstrativa.",
        fontes="Avanco_Montagem, Instalacoes e Ativos",
    )


def _ativos_eletricos(
    base: Mapping[str, pd.DataFrame], inicio: date, fim: date
) -> dict[str, object]:
    instalacoes = _instalacoes_periodo(base, inicio, fim)
    ativos = base["Ativos_Eletricos"].copy().merge(
        instalacoes[["instalacao_id", "projeto_ficticio", "cliente_ficticio"]],
        how="inner", on="instalacao_id", validate="many_to_one",
    )
    inspecoes = base["Inspecoes_Eletricas"].copy()
    resumo_inspecoes = inspecoes.groupby("ativo_eletrico_id", as_index=False).agg(
        inspecoes=("inspecao_id", "nunique"),
        anomalias=("anomalia", lambda serie: int(serie.ne("Nenhuma").sum())),
        anomalias_abertas=("status", lambda serie: int(serie.ne("Encerrada").sum())),
    )
    eventos = base["Eventos_Manutencao"].groupby("ativo_id").size().rename("intervencoes_manutencao")
    registros = ativos.merge(resumo_inspecoes, how="left", on="ativo_eletrico_id").merge(
        eventos, how="left", on="ativo_id"
    )
    numericas = ["inspecoes", "anomalias", "anomalias_abertas", "intervencoes_manutencao"]
    registros[numericas] = registros[numericas].fillna(0).astype(int)
    # Um ativo industrial pode alimentar mais de um cadastro elétrico. A métrica
    # executiva conta cada evento uma única vez, sem repetir o histórico por
    # componente elétrico; o detalhe por linha continua disponível na memória.
    ativos_industriais = set(registros["ativo_id"].dropna().astype(str))
    intervencoes_unicas = int(
        base["Eventos_Manutencao"]["ativo_id"].astype(str).isin(ativos_industriais).sum()
    )
    grafico = registros.groupby(["tipo_ativo", "status"], as_index=False).size().rename(
        columns={"tipo_ativo": "categoria", "status": "serie", "size": "valor"}
    )
    metricas = [
        _metrica("Ativos elétricos", str(len(registros)), icone=":material/electrical_services:", ajuda="Ativos elétricos vinculados às instalações do período."),
        _metrica("Energizados", str(int(registros["status"].eq("Energizado").sum())), icone=":material/power:", ajuda="Ativos com status energizado."),
        _metrica("Inspeções", str(int(registros["inspecoes"].sum())), icone=":material/fact_check:", ajuda="Inspeções vinculadas aos ativos."),
        _metrica("Anomalias abertas", str(int(registros["anomalias_abertas"].sum())), icone=":material/warning:", ajuda="Inspeções ainda não encerradas."),
        _metrica("Intervenções", str(intervencoes_unicas), icone=":material/build:", ajuda="Eventos únicos de manutenção ligados aos ativos industriais."),
    ]
    return _resultado(
        ETAPAS_PARTE_3[4], metricas, grafico,
        {"tipo": "barra", "x": "categoria", "y": "valor", "serie": "serie", "titulo": "Ativos elétricos por tipo e situação", "eixo_y": "Ativos", "formato_y": "d"},
        registros.sort_values(["anomalias_abertas", "inspecoes"], ascending=False),
        nota="Ativos elétricos são registros fictícios associados a instalações. O histórico de manutenção vem do ativo industrial relacionado.",
        fontes="Ativos_Eletricos, Inspecoes_Eletricas, Eventos_Manutencao e Instalacoes",
    )


def _inspecoes_eletricas(
    base: Mapping[str, pd.DataFrame], inicio: date, fim: date
) -> dict[str, object]:
    inspecoes = base["Inspecoes_Eletricas"].copy()
    for coluna in ["data_inspecao", "prazo_correcao"]:
        inspecoes[coluna] = pd.to_datetime(inspecoes[coluna], errors="coerce")
    periodo = inspecoes[
        inspecoes["data_inspecao"].between(_ts(inicio), _ts(fim), inclusive="both")
    ].copy()
    ativos = base["Ativos_Eletricos"][
        ["ativo_eletrico_id", "tag_ficticia", "tipo_ativo", "unidade_ficticia", "localizacao_ficticia", "responsavel_tecnico"]
    ]
    periodo = periodo.merge(ativos, how="left", on="ativo_eletrico_id", validate="many_to_one")
    periodo["vencida"] = periodo["status"].ne("Encerrada") & periodo["prazo_correcao"].lt(_ts(fim))
    grafico = periodo.groupby(["gravidade_atribuida", "status"], as_index=False).size().rename(
        columns={"gravidade_atribuida": "categoria", "status": "serie", "size": "valor"}
    )
    anomalias = periodo["anomalia"].ne("Nenhuma")
    metricas = [
        _metrica("Inspeções", str(len(periodo)), icone=":material/fact_check:", ajuda="Inspeções realizadas no período."),
        _metrica("Anomalias", str(int(anomalias.sum())), icone=":material/electric_bolt:", ajuda="Inspeções com anomalia registrada."),
        _metrica("Críticas abertas", str(int((periodo["gravidade_atribuida"].eq("Crítica") & periodo["status"].ne("Encerrada")).sum())), icone=":material/dangerous:", ajuda="Anomalias críticas ainda abertas."),
        _metrica("Correções vencidas", str(int(periodo["vencida"].sum())), icone=":material/event_busy:", ajuda="Anomalias não encerradas após o prazo."),
        _metrica("Encerramento", percentual_br(_dividir(periodo["status"].eq("Encerrada").sum(), len(periodo))), icone=":material/task_alt:", ajuda="Inspeções encerradas divididas pelas realizadas."),
    ]
    return _resultado(
        ETAPAS_PARTE_3[5], metricas, grafico,
        {"tipo": "barra", "x": "categoria", "y": "valor", "serie": "serie", "titulo": "Inspeções por gravidade e situação", "eixo_y": "Inspeções", "formato_y": "d"},
        periodo.sort_values(["vencida", "gravidade_atribuida", "prazo_correcao"], ascending=[False, False, True]),
        nota="Gravidade é atribuída no registro sintético por profissional fictício. A tela não realiza diagnóstico nem substitui inspeção habilitada.",
        fontes="Inspecoes_Eletricas e Ativos_Eletricos",
    )


def _testes_aceitacao(
    base: Mapping[str, pd.DataFrame], inicio: date, fim: date
) -> dict[str, object]:
    testes = base["Testes_Aceitacao"].copy()
    for coluna in ["data_prevista", "data_execucao"]:
        testes[coluna] = pd.to_datetime(testes[coluna], errors="coerce")
    periodo = testes[testes["data_prevista"].between(_ts(inicio), _ts(fim), inclusive="both")].copy()
    contexto = instalacoes_enriquecidas(base)[
        ["instalacao_id", "projeto_ficticio", "equipamento_ficticio", "cliente_ficticio"]
    ]
    periodo = periodo.merge(contexto, how="left", on="instalacao_id", validate="many_to_one")
    grafico = periodo.groupby(["tipo_teste", "resultado"], as_index=False).size().rename(
        columns={"tipo_teste": "categoria", "resultado": "serie", "size": "valor"}
    )
    executados = periodo["data_execucao"].notna()
    metricas = [
        _metrica("Testes previstos", str(len(periodo)), icone=":material/science:", ajuda="Testes com data prevista no período."),
        _metrica("Executados", str(int(executados.sum())), icone=":material/play_circle:", ajuda="Testes com data de execução registrada."),
        _metrica("Primeira aprovação", percentual_br(_dividir(periodo["primeira_aprovacao"].astype(bool).sum(), executados.sum())), icone=":material/verified:", ajuda="Aprovados na primeira tentativa entre testes executados."),
        _metrica("Após correção", str(int(periodo["aprovacao_apos_correcao"].astype(bool).sum())), icone=":material/replay:", ajuda="Testes aprovados em tentativa posterior."),
        _metrica("Reprovados ou pendentes", str(int(periodo["resultado"].isin(["Reprovado", "Pendente"]).sum())), icone=":material/pending_actions:", ajuda="Testes que ainda impedem conclusão."),
    ]
    return _resultado(
        ETAPAS_PARTE_3[6], metricas, grafico,
        {"tipo": "barra", "x": "categoria", "y": "valor", "serie": "serie", "titulo": "Testes de aceitação por resultado", "eixo_y": "Testes", "formato_y": "d"},
        periodo.sort_values(["resultado", "data_prevista"]),
        nota="Critérios e resultados são fictícios. Primeira aprovação e aprovação após correção são mutuamente exclusivas no modelo.",
        fontes="Testes_Aceitacao, Instalacoes e Ativos",
    )


def _pendencias_comissionamento(
    base: Mapping[str, pd.DataFrame], inicio: date, fim: date
) -> dict[str, object]:
    pendencias = base["Pendencias_Comissionamento"].copy()
    for coluna in ["data_registro", "prazo", "data_encerramento"]:
        pendencias[coluna] = pd.to_datetime(pendencias[coluna], errors="coerce")
    periodo = pendencias[
        pendencias["data_registro"].between(_ts(inicio), _ts(fim), inclusive="both")
    ].copy()
    contexto = instalacoes_enriquecidas(base)[
        ["instalacao_id", "projeto_ficticio", "equipamento_ficticio", "cliente_ficticio"]
    ]
    periodo = periodo.merge(contexto, how="left", on="instalacao_id", validate="many_to_one")
    periodo["vencida"] = periodo["status"].ne("Encerrada") & periodo["prazo"].lt(_ts(fim))
    periodo["dias_em_aberto"] = np.where(
        periodo["status"].eq("Encerrada"),
        (periodo["data_encerramento"] - periodo["data_registro"]).dt.days,
        (_ts(fim) - periodo["data_registro"]).dt.days,
    )
    grafico = periodo.groupby(["disciplina", "impacto_entrega"], as_index=False).size().rename(
        columns={"disciplina": "categoria", "impacto_entrega": "serie", "size": "valor"}
    )
    abertas = periodo["status"].ne("Encerrada")
    metricas = [
        _metrica("Pendências abertas", str(int(abertas.sum())), icone=":material/pending_actions:", ajuda="Pendências ainda não encerradas."),
        _metrica("Bloqueiam aceite", str(int((abertas & periodo["impacto_entrega"].eq("Bloqueia aceite")).sum())), icone=":material/block:", ajuda="Pendências abertas classificadas como bloqueadoras."),
        _metrica("Vencidas", str(int(periodo["vencida"].sum())), icone=":material/event_busy:", ajuda="Pendências abertas após o prazo."),
        _metrica("Dias médios abertos", numero_br(periodo.loc[abertas, "dias_em_aberto"].mean() if abertas.any() else 0, 1), icone=":material/today:", ajuda="Idade média das pendências ainda abertas."),
        _metrica("Instalações afetadas", str(periodo.loc[abertas, "instalacao_id"].nunique()), icone=":material/factory:", ajuda="Instalações com pelo menos uma pendência aberta."),
    ]
    return _resultado(
        ETAPAS_PARTE_3[7], metricas, grafico,
        {"tipo": "barra", "x": "categoria", "y": "valor", "serie": "serie", "titulo": "Pendências por disciplina e impacto", "eixo_y": "Pendências", "formato_y": "d"},
        periodo.sort_values(["status", "impacto_entrega", "prazo"], ascending=[True, False, True]),
        nota="Impacto e prazo são atributos cadastrados. Somente ‘Bloqueia aceite’ impede a entrega no indicador demonstrativo.",
        fontes="Pendencias_Comissionamento, Instalacoes e Ativos",
    )


def _horas_instalacao(
    base: Mapping[str, pd.DataFrame], inicio: date, fim: date
) -> dict[str, object]:
    horas = base["Horas_Instalacao"].copy()
    horas["data_referencia"] = pd.to_datetime(horas["data_referencia"], errors="coerce")
    periodo = horas[horas["data_referencia"].between(_ts(inicio), _ts(fim), inclusive="both")].copy()
    periodo = periodo.merge(
        instalacoes_enriquecidas(base)[["instalacao_id", "projeto_ficticio", "equipamento_ficticio"]],
        how="left", on="instalacao_id", validate="many_to_one",
    ).merge(
        base["Equipes"][["equipe_id", "equipe", "especialidade"]],
        how="left", on="equipe_id", validate="many_to_one",
    )
    periodo["desvio_horas"] = periodo["horas_apontadas"] - periodo["horas_orcadas"]
    periodo["desvio_pct"] = np.where(
        periodo["horas_orcadas"].gt(0), periodo["desvio_horas"] / periodo["horas_orcadas"], np.nan
    )
    grafico = periodo.groupby("etapa", as_index=False)[["horas_orcadas", "horas_apontadas"]].sum().melt(
        id_vars="etapa", var_name="serie", value_name="valor"
    ).rename(columns={"etapa": "categoria"})
    etapa_resumo = periodo.groupby("etapa")["desvio_horas"].sum().sort_values(ascending=False)
    maior = etapa_resumo.index[0] if len(etapa_resumo) else "—"
    orcadas = float(periodo["horas_orcadas"].sum())
    apontadas = float(periodo["horas_apontadas"].sum())
    metricas = [
        _metrica("Horas orçadas", numero_br(orcadas, 0), icone=":material/history_toggle_off:", ajuda="Horas previstas para as etapas no período."),
        _metrica("Horas apontadas", numero_br(apontadas, 0), icone=":material/schedule:", ajuda="Horas registradas na execução."),
        _metrica("Desvio", percentual_br(_dividir(apontadas - orcadas, orcadas)), icone=":material/compare_arrows:", ajuda="Apontadas menos orçadas, dividido pelas orçadas."),
        _metrica("Etapas acima", str(int(periodo["desvio_horas"].gt(0).sum())), icone=":material/trending_up:", ajuda="Registros com horas apontadas acima do orçamento."),
        _metrica("Maior desvio", str(maior), icone=":material/priority_high:", ajuda="Etapa com maior desvio acumulado em horas."),
    ]
    return _resultado(
        ETAPAS_PARTE_3[8], metricas, grafico,
        {"tipo": "barra", "x": "categoria", "y": "valor", "serie": "serie", "titulo": "Horas orçadas e apontadas por etapa", "eixo_y": "Horas", "formato_y": ".0f"},
        periodo.sort_values("desvio_horas", ascending=False),
        nota="Horas são comparadas por etapa e equipe. Planejadas ainda sem execução permanecem com zero apontado, não como ausência.",
        fontes="Horas_Instalacao, Instalacoes e Equipes",
    )


def _entrega_tecnica(
    base: Mapping[str, pd.DataFrame], inicio: date, fim: date
) -> dict[str, object]:
    instalacoes = instalacoes_enriquecidas(base)
    instalacoes = instalacoes[
        instalacoes["data_fim_prevista"].between(_ts(inicio), _ts(fim), inclusive="both")
    ]
    entregas = base["Entregas_Tecnicas"].copy()
    entregas["data_entrega"] = pd.to_datetime(entregas["data_entrega"], errors="coerce")
    contexto = instalacoes[
        ["instalacao_id", "projeto_ficticio", "equipamento_ficticio", "cliente_ficticio", "data_fim_prevista", "status"]
    ]
    registros = entregas.merge(contexto, how="inner", on="instalacao_id", validate="many_to_one")
    resumo = registros.groupby(["instalacao_id", "projeto_ficticio"], as_index=False).agg(
        itens_previstos=("entrega_item_id", "nunique"),
        itens_entregues=("status_item", lambda serie: int(serie.eq("Entregue").sum())),
        itens_pendentes=("status_item", lambda serie: int(serie.eq("Pendente").sum())),
    )
    resumo["completude_pct"] = np.where(
        resumo["itens_previstos"].gt(0), resumo["itens_entregues"] / resumo["itens_previstos"], np.nan
    )
    grafico = registros.groupby(["item_entrega", "status_item"], as_index=False).size().rename(
        columns={"item_entrega": "categoria", "status_item": "serie", "size": "valor"}
    )
    metricas = [
        _metrica("Entregas avaliadas", str(len(resumo)), icone=":material/local_shipping:", ajuda="Instalações com fim previsto no período."),
        _metrica("Completas", str(int(resumo["completude_pct"].eq(1).sum())), icone=":material/task_alt:", ajuda="Instalações com todos os itens previstos entregues."),
        _metrica("Itens pendentes", str(int(registros["status_item"].eq("Pendente").sum())), icone=":material/pending_actions:", ajuda="Documentos, testes, treinamento ou aceite ainda pendentes."),
        _metrica("Treinamentos pendentes", str(int((registros["item_entrega"].eq("Treinamento") & registros["status_item"].eq("Pendente")).sum())), icone=":material/school:", ajuda="Treinamentos previstos ainda não entregues."),
        _metrica("Aceites pendentes", str(int((registros["item_entrega"].eq("Aceite do cliente") & registros["status_item"].eq("Pendente")).sum())), icone=":material/approval:", ajuda="Aceites contratuais ainda pendentes."),
    ]
    return _resultado(
        ETAPAS_PARTE_3[9], metricas, grafico,
        {"tipo": "barra", "x": "categoria", "y": "valor", "serie": "serie", "titulo": "Itens da entrega técnica", "eixo_y": "Instalações", "formato_y": "d"},
        registros.sort_values(["status_item", "data_fim_prevista"]),
        nota="Uma entrega só é completa quando documentação, testes, treinamento e aceite previstos estão marcados como entregues.",
        fontes="Entregas_Tecnicas, Instalacoes, Contratos e Ativos",
    )


CONSTRUTORES = {
    "P021": _carteira_instalacoes,
    "P022": _prontidao_local,
    "P023": _janelas_parada,
    "P024": _avanco_montagem,
    "P025": _ativos_eletricos,
    "P026": _inspecoes_eletricas,
    "P027": _testes_aceitacao,
    "P028": _pendencias_comissionamento,
    "P029": _horas_instalacao,
    "P030": _entrega_tecnica,
}


def construir_etapa_parte3(
    base: Mapping[str, pd.DataFrame], codigo: str, inicio: date, fim: date
) -> dict[str, object]:
    """Monta os dados reconciliáveis da etapa selecionada da Parte 3."""

    if inicio > fim:
        raise ValueError("A data inicial deve ser anterior ou igual à data final.")
    codigo_normalizado = codigo.strip().upper()
    if codigo_normalizado not in CONSTRUTORES:
        raise KeyError(f"Etapa da Parte 3 não encontrada: {codigo_normalizado}")
    return CONSTRUTORES[codigo_normalizado](base, inicio, fim)
