"""Cálculos da Parte 4 e escala demonstrativa dos dois canteiros."""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass
from datetime import date
from typing import Mapping

import pandas as pd

from src.ajustes_escala import APOIO, PLANTAO, TRABALHO
from src.escala_trabalho import DIAS_SEMANA, INICIO_OBRA, calcular_horarios, horas_liquidas_previstas
from src.formatadores import moeda_br, numero_br, percentual_br
from src.roadmap_prompts import PROMPTS_ENGENHARIA


ETAPAS_PARTE_4 = {p.codigo: p for p in PROMPTS_ENGENHARIA if p.parte == 4}
FOLGAS_ALVO_OBRAS = (2, 2, 2, 2, 2, 2, 4)


@dataclass(frozen=True)
class PainelObras:
    registros: pd.DataFrame
    dados_grafico: pd.DataFrame
    indicadores: tuple[tuple[str, str], ...]
    titulo_grafico: str
    nota: str
    tipo: str = "barras"
    unidade: str = "número"


def gerar_escala_obras(
    base: Mapping[str, pd.DataFrame], inicio: date, fim: date, obra_id: str | None = None, *, equilibrar: bool = False,
    semanas_legadas: Collection[date] = (),
) -> pd.DataFrame:
    """Aplica as folgas dos ciclos e a duração do turno vigente em cada data."""

    obras = base["Obras"]
    if obra_id is not None:
        obras = obras[obras["obra_id"].eq(obra_id)]
    calendarios = []
    for obra in obras.itertuples(index=False):
        datas = pd.date_range(max(pd.Timestamp(inicio), obra.data_inicio), min(pd.Timestamp(fim), obra.data_fim))
        calendarios.append(pd.DataFrame({
            "obra_id": obra.obra_id, "obra": obra.obra, "equipe_id": obra.equipe_id,
            "data": datas, "dia": datas.dayofweek.map(dict(enumerate(DIAS_SEMANA))),
            "fase": ((datas - obra.data_inicio).days // 7) % 2 + 1,
        }))
    if not calendarios:
        calendarios.append(pd.DataFrame(
            columns=["obra_id", "obra", "equipe_id", "dia", "fase"],
        ).assign(data=pd.Series(dtype="datetime64[ns]")))
    escala = pd.concat(calendarios, ignore_index=True).merge(base["Membros_Obras"], on="obra_id", how="inner")
    ciclos = base["Ciclos_Obra"][["fase", "turma", "folga_1", "folga_2"]]
    escala = escala.merge(ciclos, on=["fase", "turma"], how="left", validate="many_to_one")
    if equilibrar:
        segundas = (escala["data"] - pd.to_timedelta(escala["data"].dt.weekday, unit="D")).dt.date
        ciclo_novo = ~segundas.isin(semanas_legadas)
        for _, equipe in base["Membros_Obras"].groupby("obra_id"):
            if set(equipe["turma"]) != {"A", "B"} or equipe["funcao"].nunique() != 4 or (
                len(equipe) != 8 or equipe.duplicated(["turma", "funcao"]).any()
            ):
                continue
            pares = {funcao: ordem for ordem, funcao in enumerate(sorted(equipe["funcao"].unique()))}
            filtro = ciclo_novo & escala["membro_id"].isin(equipe["membro_id"])
            destaque = escala.loc[filtro]
            ordem = destaque["funcao"].map(pares)
            folga_domingo = destaque["turma"].eq("A").eq(destaque["fase"].eq(1))
            # Pares da mesma função se alternam aos domingos. Nos demais dias,
            # as folgas são disjuntas, inclusive na passagem entre as semanas.
            escala.loc[filtro, "folga_1"] = ordem.where(folga_domingo, (ordem + 1) % 4).map(dict(enumerate(DIAS_SEMANA)))
            escala.loc[filtro, "folga_2"] = ((ordem // 2) + 4).where(~folga_domingo, 6).map(dict(enumerate(DIAS_SEMANA)))
    folga = escala["dia"].eq(escala["folga_1"]) | escala["dia"].eq(escala["folga_2"])
    escala["situacao"] = "Trabalho"
    escala.loc[folga, "situacao"] = "Folga"
    horas_por_data = {dia: horas_liquidas_previstas(dia) for dia in escala["data"].drop_duplicates()}
    escala["horas_liquidas"] = escala["data"].map(horas_por_data).where(~folga, 0.0)
    horarios = {horas: calcular_horarios(INICIO_OBRA, horas) for horas in escala["horas_liquidas"].unique()}
    escala["hora_inicio"] = escala["horas_liquidas"].map({horas: par[0] for horas, par in horarios.items()})
    escala["hora_fim"] = escala["horas_liquidas"].map({horas: par[1] for horas, par in horarios.items()})
    return escala[[
        "obra_id", "obra", "equipe_id", "data", "dia", "membro_id",
        "nome_ficticio", "funcao", "turma", "fase", "situacao", "hora_inicio", "hora_fim", "horas_liquidas",
    ]].sort_values(["obra_id", "data", "turma", "membro_id"], ignore_index=True)


def cobertura_diaria_obras(escala: pd.DataFrame) -> pd.DataFrame:
    """Conta pessoas por turma e obra, preservando datas e folgas."""

    return (
        escala.assign(
            pessoas_trabalho=escala["situacao"].isin({TRABALHO, PLANTAO, APOIO}).astype(int),
            pessoas_folga=escala["situacao"].eq("Folga").astype(int),
        ).groupby(["obra_id", "obra", "equipe_id", "data", "dia"], as_index=False)
        .agg(pessoas_trabalho=("pessoas_trabalho", "sum"), pessoas_folga=("pessoas_folga", "sum"))
    )


def _no_periodo(dados: pd.DataFrame, coluna: str, inicio: pd.Timestamp, fim: pd.Timestamp) -> pd.DataFrame:
    return dados[dados[coluna].between(inicio, fim)].copy()


def _ultimo(dados: pd.DataFrame, chave: str) -> pd.DataFrame:
    return dados.sort_values("data_referencia").drop_duplicates(chave, keep="last").copy()


def _series(dados: pd.DataFrame, categoria: str, colunas: dict[str, str]) -> pd.DataFrame:
    return (
        dados[[categoria, *colunas]].rename(columns=colunas).melt(
            id_vars=categoria, var_name="serie", value_name="valor",
        ).rename(columns={categoria: "categoria"})
    )


def _cronograma(etapas: pd.DataFrame, inicio: pd.Timestamp, fim: pd.Timestamp) -> PainelObras:
    registros = etapas[
        etapas["data_inicio_base"].le(fim) & etapas["data_fim_previsao"].ge(inicio)
    ].copy()
    limite_real = registros["data_corte"].where(registros["data_corte"].le(fim), fim)
    registros["data_inicio_real"] = registros["data_inicio_real"].where(registros["data_inicio_real"].le(limite_real))
    registros["data_fim_real"] = registros["data_fim_real"].where(registros["data_fim_real"].le(limite_real))
    registros["desvio_dias"] = (
        registros["data_fim_real"].fillna(registros["data_fim_previsao"]) - registros["data_fim_base"]
    ).dt.days
    registros["afeta_sucessora"] = registros["desvio_dias"].gt(0) & registros["etapa_id"].isin(
        etapas["predecessora_id"].dropna()
    )
    registros["categoria"] = registros["unidade"] + " · " + registros["etapa"]
    registros["data_real_exibicao"] = registros["data_fim_real"].fillna(limite_real)
    faixas = []
    for serie, de, ate in [
        ("Linha de base", "data_inicio_base", "data_fim_base"),
        ("Previsão atual", "data_inicio_previsao", "data_fim_previsao"),
        ("Real", "data_inicio_real", "data_real_exibicao"),
    ]:
        linhas = registros.dropna(subset=[de, ate]).copy()
        linhas = linhas[linhas[de].le(fim) & linhas[ate].ge(inicio)]
        faixas.append(linhas.assign(
            serie=serie, comeco=linhas[de].clip(lower=inicio), termino=linhas[ate].clip(upper=fim) + pd.Timedelta(days=1),
        ))
    registros = registros.drop(columns=["categoria", "data_real_exibicao", "data_corte", "unidade"])
    return PainelObras(
        registros, pd.concat(faixas, ignore_index=True),
        (
            ("Etapas na janela", str(len(registros))),
            ("Marcos contratuais", str(int(registros["marco_contratual"].sum()))),
            ("Atrasos com sucessora", str(int(registros["afeta_sucessora"].sum()))),
            ("Etapas concluídas", str(registros["data_fim_real"].notna().sum())),
        ),
        "Linha de base, previsão e execução das etapas",
        "O losango marca o término previsto de um marco na janela. As bordas vermelhas destacam atraso com etapa sucessora. "
        "As barras reais em andamento terminam na data de corte da simulação ou no fim do filtro.",
        "gantt",
    )


def _curva(acomp: pd.DataFrame, inicio: pd.Timestamp, fim: pd.Timestamp) -> PainelObras:
    dados = _no_periodo(acomp, "data_referencia", inicio, fim)
    dados["planejado_peso"] = dados["fisico_planejado_pct"] * dados["valor_orcado"]
    dados["realizado_peso"] = dados["fisico_realizado_pct"] * dados["valor_orcado"]
    mensal = dados.groupby("data_referencia", as_index=False).agg(
        valor_orcado=("valor_orcado", "sum"), planejado_peso=("planejado_peso", "sum"),
        realizado_peso=("realizado_peso", lambda s: s.sum(min_count=1)),
        custo_incorrido=("custo_incorrido", lambda s: s.sum(min_count=1)),
    )
    mensal["planejado_pct"] = mensal["planejado_peso"] / mensal["valor_orcado"]
    mensal["realizado_pct"] = mensal["realizado_peso"] / mensal["valor_orcado"]
    mensal["financeiro_pct"] = mensal["custo_incorrido"] / mensal["valor_orcado"]
    mensal = mensal.drop(columns=["planejado_peso", "realizado_peso"])
    atual = mensal.dropna(subset=["realizado_pct"]).tail(1)
    cards = tuple(
        (rotulo, percentual_br(atual[coluna].iloc[0]) if not atual.empty else "—")
        for rotulo, coluna in [("Físico planejado", "planejado_pct"), ("Físico realizado", "realizado_pct"),
                               ("Orçamento consumido", "financeiro_pct")]
    )
    return PainelObras(
        mensal, _series(mensal, "data_referencia", {
            "planejado_pct": "Físico planejado", "realizado_pct": "Físico realizado",
            "financeiro_pct": "Financeiro · % do orçamento",
        }), cards, "Curva S acumulada por mês",
        "O avanço físico é ponderado pelo orçamento das etapas. A série financeira divide o custo incorrido pelo orçamento. "
        "Os cartões usam a última competência com realizado na janela.", "linha", "percentual",
    )


def _custos(acomp: pd.DataFrame, fim: pd.Timestamp, *, inicio_previsao: pd.Timestamp | None = None) -> PainelObras:
    registrados = acomp[acomp["data_referencia"].le(fim)].dropna(subset=["custo_incorrido"])
    atual = _ultimo(registrados, "etapa_id")
    atual["saldo_pedidos"] = atual["valor_pedidos"] - atual["valor_pedidos_apropriado"]
    atual["exposicao"] = atual["custo_incorrido"] + atual["saldo_pedidos"]
    atual["categoria"] = atual["unidade"] + " · " + atual["etapa"]
    if inicio_previsao is None:
        atual["saldo_orcamento"] = atual["valor_orcado"] - atual["exposicao"]
        indicadores = (
            ("Orçamento aprovado", "valor_orcado"), ("Custo incorrido", "custo_incorrido"),
            ("Pedidos em aberto", "saldo_pedidos"), ("Saldo após compromissos", "saldo_orcamento"),
        )
        colunas = {"valor_orcado": "Orçado", "custo_incorrido": "Incorrido", "exposicao": "Incorrido + aberto"}
        titulo = "Orçamento e exposição por etapa"
        nota = "Pedidos em aberto = total comprometido menos parcela já apropriada no custo. O saldo pós-compromissos usa essa exposição."
    else:
        atual["custo_final"] = atual["custo_incorrido"] + atual["estimativa_conclusao"]
        atual["desvio_orcamento"] = atual["custo_final"] - atual["valor_orcado"]
        historico = _ultimo(registrados[registrados["data_referencia"].lt(inicio_previsao)], "etapa_id")
        if historico.empty:
            historico = registrados.sort_values("data_referencia").drop_duplicates("etapa_id")
        projecao_anterior = historico.set_index("etapa_id").eval("custo_incorrido + estimativa_conclusao")
        atual["mudanca_projecao"] = atual["custo_final"] - atual["etapa_id"].map(projecao_anterior)
        atual = atual.sort_values("mudanca_projecao", key=lambda s: s.abs(), ascending=False)
        indicadores = (
            ("Orçamento aprovado", "valor_orcado"), ("Custo final previsto", "custo_final"),
            ("Desvio do orçamento", "desvio_orcamento"), ("Mudança da previsão", "mudanca_projecao"),
        )
        colunas = {"valor_orcado": "Orçado", "custo_final": "Custo final previsto"}
        titulo = "Previsão do custo final por etapa"
        nota = (
            "Previsão = custo incorrido + estimativa para concluir, que já inclui pedidos em aberto. "
            "A mudança é comparada com o fechamento anterior ao início do filtro ou com a primeira projeção disponível."
        )
    comuns = ["obra", "etapa", "data_referencia", "valor_orcado", "custo_incorrido"]
    detalhes = (
        ["valor_pedidos", "valor_pedidos_apropriado", "saldo_pedidos", "exposicao", "saldo_orcamento"]
        if inicio_previsao is None else ["estimativa_conclusao", "custo_final", "desvio_orcamento", "mudanca_projecao"]
    )
    return PainelObras(
        atual[comuns + detalhes], _series(atual, "categoria", colunas),
        tuple((rotulo, moeda_br(atual[coluna].sum()) if not atual.empty else "—") for rotulo, coluna in indicadores),
        titulo, "Valores acumulados até o fechamento disponível no fim do filtro. " + nota,
        unidade="moeda",
    )


def _medicoes(dados: pd.DataFrame, fim: pd.Timestamp) -> PainelObras:
    atuais = _ultimo(dados[dados["data_referencia"].le(fim)], "etapa_id")
    atuais["qtd_a_medir"] = atuais["qtd_executada"] - atuais["qtd_medida"]
    atuais["qtd_a_aprovar"] = atuais["qtd_medida"] - atuais["qtd_aprovada"]
    atuais["qtd_a_faturar"] = atuais["qtd_aprovada"] - atuais["qtd_faturada"]
    valores = (
        ("qtd_a_medir", "A medir"), ("qtd_a_aprovar", "A aprovar"), ("qtd_a_faturar", "A faturar"),
    )
    for campo, _ in valores:
        atuais[f"valor_{campo}"] = atuais[campo] * atuais["valor_unitario"]
    resumo = atuais.groupby("unidade_obra", as_index=False)[[f"valor_{campo}" for campo, _ in valores]].sum()
    return PainelObras(
        atuais.drop(columns=["unidade_obra", "etapa_id"]),
        _series(resumo, "unidade_obra", {f"valor_{campo}": rotulo for campo, rotulo in valores}),
        tuple((rotulo, moeda_br(atuais[f"valor_{campo}"].sum()) if not atuais.empty else "—") for campo, rotulo in valores),
        "Saldo estimado em medição, aprovação e faturamento",
        "Quantidades acumuladas por item até o fim do filtro. O gráfico converte os saldos pelo valor unitário "
        "para comparar itens em unidades de medida diferentes.", unidade="moeda",
    )


def _pintura(dados: pd.DataFrame, *, consumo: bool) -> PainelObras:
    dados = dados.copy()
    dados["frente_obra"] = dados["unidade_obra"] + " · " + dados["frente"]
    if consumo:
        fator = dados["demaos"].where(dados["modo_rendimento"].eq("Por demão"), 1)
        dados["litros_previstos"] = dados["area_aplicada_m2"] * fator / dados["rendimento_m2_l"] * (1 + dados["perda_pct"])
        dados["litros_desvio"] = dados["litros_consumidos"] - dados["litros_previstos"]
        dados["desvio_pct"] = dados["litros_desvio"] / dados["litros_previstos"]
        resumo = dados.groupby("produto", as_index=False)[["litros_previstos", "litros_consumidos"]].sum()
        return PainelObras(
            dados.drop(columns=["frente_obra", "unidade_obra", "etapa_id"]),
            _series(resumo, "produto", {"litros_previstos": "Previstos", "litros_consumidos": "Consumidos"}),
            (("Consumo previsto", f"{numero_br(dados['litros_previstos'].sum(), 1)} L"),
             ("Consumo real", f"{numero_br(dados['litros_consumidos'].sum(), 1)} L"),
             ("Desvio", f"{numero_br(dados['litros_desvio'].sum(), 1)} L")),
            "Consumo de tinta por produto",
            "Previsão = área × fator de demãos ÷ rendimento × (1 + perda). O fator é 1 no rendimento por sistema completo.",
            unidade="litros",
        )
    dados["produtividade_m2_h"] = dados["area_aceita_m2"] / dados["horas_equipe"]
    resumo = dados.groupby("frente_obra", as_index=False)[["area_aceita_m2", "horas_equipe"]].sum()
    resumo["produtividade"] = resumo["area_aceita_m2"] / resumo["horas_equipe"]
    horas = dados["horas_equipe"].sum()
    return PainelObras(
        dados[["obra", "frente", "data_execucao", "superficie", "preparacao", "faixa_altura",
               "demaos", "area_aceita_m2", "horas_equipe", "produtividade_m2_h"]],
        _series(resumo, "frente_obra", {"produtividade": "m² aceitos por hora de equipe"}),
        (("Área aceita", f"{numero_br(dados['area_aceita_m2'].sum(), 1)} m²"),
         ("Horas de equipe", f"{numero_br(horas)} h"),
         ("Produtividade", f"{numero_br(dados['area_aceita_m2'].sum() / horas, 1)} m²/h" if horas else "—")),
        "Produtividade das frentes em condições equivalentes",
        "As comparações usam a mesma superfície, preparação, altura e número de demãos. "
        "Produtividade é área aceita dividida pelo tempo efetivo da equipe.", unidade="m²/h",
    )


def condicoes_pintura(dados: pd.DataFrame) -> pd.Series:
    return (dados["superficie"] + " · " + dados["preparacao"] + " · " + dados["faixa_altura"]
            + " · " + dados["demaos"].astype(str) + " demãos")


def _diario(dados: pd.DataFrame, escala: pd.DataFrame) -> PainelObras:
    registros = dados.merge(
        cobertura_diaria_obras(escala)[["obra_id", "data", "pessoas_trabalho"]],
        on=["obra_id", "data"], how="left", validate="one_to_one",
    ).sort_values("data", ascending=False)
    registros = registros.rename(columns={"pessoas_trabalho": "efetivo_planejado"})
    diarios = registros.groupby("data", as_index=False)[["efetivo_registrado", "efetivo_planejado"]].sum()
    return PainelObras(
        registros[["diario_id", "obra", "equipe", "data", "efetivo_planejado", "efetivo_registrado",
                   "servico", "clima", "entrega", "frente_parada", "impedimento", "evidencia_id"]],
        _series(diarios, "data", {"efetivo_planejado": "Escalados", "efetivo_registrado": "Registrados"}),
        (("Registros diários", str(len(registros))), ("Frentes com parada", str(int(registros["frente_parada"].sum()))),
         ("Domingos registrados", str(registros.loc[registros["data"].dt.dayofweek.eq(6), "data"].nunique()))),
        "Efetivo escalado e registrado por dia",
        "Uma frente pode parar com a obra operando em outra área. A opção Escala 7 dias mostra a cobertura planejada e as folgas individuais.",
        "linha", "pessoas",
    )


def _aditivos(dados: pd.DataFrame, fim: pd.Timestamp) -> PainelObras:
    dados = dados.copy()
    dados["situacao"] = dados["situacao"].where(dados["data_decisao"].le(fim), "Em análise")
    dados["valor_executado"] = dados["valor_executado"].where(dados["data_execucao"].le(fim), 0)
    dados["valor_sem_aprovacao"] = dados["valor_executado"].where(dados["situacao"].ne("Aprovado"), 0)
    resumo = dados.groupby("situacao", as_index=False)[["valor_estimado", "valor_executado"]].sum()
    return PainelObras(
        dados.drop(columns=["etapa_id", "unidade_obra"]),
        _series(resumo, "situacao", {"valor_estimado": "Impacto estimado", "valor_executado": "Executado"}),
        (("Solicitações", str(len(dados))), ("Em análise", str(int(dados["situacao"].eq("Em análise").sum()))),
         ("Executado sem aprovação", moeda_br(dados["valor_sem_aprovacao"].sum()))),
        "Impacto financeiro dos aditivos por situação",
        "Situação e execução são apuradas na data final do filtro. Mudanças pendentes aparecem em separado do orçamento original.",
        unidade="moeda",
    )


def _documentos(dados: pd.DataFrame, fim: pd.Timestamp) -> PainelObras:
    dados = dados[dados["data_emissao"].le(fim)].copy()
    aprovados = dados[dados["data_aprovacao"].le(fim)]
    vigentes = aprovados.groupby("documento_codigo")["revisao"].max()
    dados["revisao_vigente"] = dados["documento_codigo"].map(vigentes).astype("Int64")
    dados["em_uso"] = dados["data_vinculo"].le(fim)
    dados["situacao"] = "Em revisão"
    dados.loc[dados["data_aprovacao"].le(fim), "situacao"] = "Aprovado"
    dados.loc[dados["revisao"].lt(dados["revisao_vigente"]).fillna(False), "situacao"] = "Substituído"
    dados["frente_desatualizada"] = dados["em_uso"] & dados["situacao"].eq("Substituído")
    resumo = dados.groupby(["tipo_documento", "situacao"], as_index=False).size().rename(
        columns={"tipo_documento": "categoria", "situacao": "serie", "size": "valor"},
    )
    return PainelObras(
        dados.drop(columns=["etapa_id", "unidade_obra"]).sort_values("frente_desatualizada", ascending=False),
        resumo,
        (("Documentos", str(dados["documento_codigo"].nunique())), ("Revisões emitidas", str(len(dados))),
         ("Frentes em revisão substituída", str(int(dados["frente_desatualizada"].sum())))),
        "Revisões por tipo de documento e situação",
        "A revisão vigente é a maior revisão aprovada até a data final. O alerta cruza a revisão substituída com o vínculo ativo da frente.",
    )


def construir_etapa_parte4(
    base: Mapping[str, pd.DataFrame], codigo: str, inicio: date, fim: date,
    obra_id: str | None = None, *, condicao: str | None = None, somente_paradas: bool = False,
) -> PainelObras:
    """Prepara os registros e indicadores da etapa para o mesmo conjunto de filtros."""

    if inicio > fim:
        raise ValueError("A data inicial deve ser anterior ou igual à data final.")
    de, ate = pd.Timestamp(inicio), pd.Timestamp(fim)
    obras = base["Obras"]
    if obra_id is not None:
        obras = obras[obras["obra_id"].eq(obra_id)]
    etapas = base["Etapas_Obras"].merge(
        obras[["obra_id", "obra", "unidade", "data_corte"]], on="obra_id", how="inner", validate="many_to_one",
    )

    def por_etapa(aba: str, campos: list[str] | None = None) -> pd.DataFrame:
        campos = ["etapa_id", "obra", "unidade", *(campos or [])]
        contexto = etapas[campos]
        if "unidade" in base[aba]:
            contexto = contexto.rename(columns={"unidade": "unidade_obra"})
        return base[aba].merge(contexto, on="etapa_id", how="inner", validate="many_to_one")

    if codigo == "P031":
        return _cronograma(etapas, de, ate)
    if codigo in {"P032", "P033", "P040"}:
        acomp = por_etapa("Acompanhamento_Obras", ["etapa", "valor_orcado"])
        if codigo == "P032":
            return _curva(acomp, de, ate)
        return _custos(acomp, ate, inicio_previsao=de if codigo == "P040" else None)
    if codigo == "P034":
        return _medicoes(por_etapa("Medicoes_Obras"), ate)
    if codigo in {"P035", "P036"}:
        pintura = _no_periodo(por_etapa("Pintura_Obras").rename(columns={"unidade": "unidade_obra"}), "data_execucao", de, ate)
        if condicao and codigo == "P035":
            pintura = pintura[condicoes_pintura(pintura).eq(condicao)]
        return _pintura(pintura, consumo=codigo == "P036")
    if codigo == "P037":
        diario = _no_periodo(base["Diario_Obras"], "data", de, ate).merge(
            obras[["obra_id", "obra", "equipe_id"]], on="obra_id", validate="many_to_one",
        ).merge(base["Equipes"][["equipe_id", "equipe"]], on="equipe_id", validate="many_to_one")
        if somente_paradas:
            diario = diario[diario["frente_parada"]]
        return _diario(diario, gerar_escala_obras(base, inicio, fim, obra_id))
    if codigo == "P038":
        dados = por_etapa("Aditivos_Obras").rename(columns={"unidade": "unidade_obra"})
        return _aditivos(_no_periodo(dados, "data_solicitacao", de, ate), ate)
    if codigo == "P039":
        dados = por_etapa("Documentos_Obras", ["etapa"]).rename(columns={"unidade": "unidade_obra"})
        return _documentos(dados, ate)
    raise KeyError(f"Etapa de obras desconhecida: {codigo}")
