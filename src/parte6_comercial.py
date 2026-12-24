"""Cálculos comerciais dos prompts P051–P060 sobre a base sintética."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Mapping

import pandas as pd

from src.formatadores import moeda_br, numero_br, percentual_br
from src.roadmap_prompts import PROMPTS_ENGENHARIA

ETAPAS_PARTE_6 = {p.codigo: p for p in PROMPTS_ENGENHARIA if p.parte == 6}
ETAPAS_ABERTAS = ("Prospecção", "Qualificação", "Proposta", "Negociação")
MODALIDADES = ("Serviços", "Venda própria", "Representação", "Intermediação")
CENTAVO = Decimal("0.01")
Base = Mapping[str, pd.DataFrame]


@dataclass(frozen=True)
class PainelComercial:
    registros: pd.DataFrame
    grafico: pd.DataFrame
    indicadores: tuple[tuple[str, str], ...]
    titulo: str
    nota: str
    unidade: str = "R$"
    detalhe: pd.DataFrame | None = None


@dataclass(frozen=True)
class ResultadoOrcamento:
    itens: pd.DataFrame
    custo: Decimal
    preco_liquido: Decimal
    margem_valor: Decimal
    margem_pct: Decimal | None
    parcelas: tuple[Decimal, ...]


def _decimal(valor: object) -> Decimal:
    try:
        numero = Decimal(str(valor))
    except (InvalidOperation, ValueError) as erro:
        raise ValueError("Informe valores numéricos em todos os campos do orçamento.") from erro
    if not numero.is_finite() or numero < 0:
        raise ValueError("Use valores finitos e não negativos no orçamento.")
    return numero


def _moeda(valor: Decimal) -> Decimal:
    return valor.quantize(CENTAVO, rounding=ROUND_HALF_UP)


def calcular_orcamento(
    itens: pd.DataFrame, valor_bruto: float | Decimal, desconto_pct: float | Decimal, parcelas: int = 1,
) -> ResultadoOrcamento:
    """Calcula preço, custo, margem e parcelas em reais, com arredondamento em centavos."""

    if itens.empty:
        raise ValueError("Inclua pelo menos um item para calcular a proposta.")
    bruto, desconto = _decimal(valor_bruto), _decimal(desconto_pct)
    if desconto > 1 or not 1 <= parcelas <= 24 or int(parcelas) != parcelas:
        raise ValueError("Use desconto de 0% a 100% e de 1 a 24 parcelas inteiras.")
    detalhe = itens.copy()
    subtotais = [_moeda(_decimal(qtd) * _decimal(custo)) for qtd, custo in zip(
        detalhe["quantidade"], detalhe["custo_unitario"], strict=True,
    )]
    detalhe["valor_custo_item"] = [float(valor) for valor in subtotais]
    custo = sum(subtotais, Decimal("0.00"))
    liquido = _moeda(bruto * (1 - desconto))
    margem = liquido - custo
    centavos, sobra = divmod(int(liquido * 100), int(parcelas))
    pagamentos = tuple(Decimal(centavos + (i < sobra)) / 100 for i in range(int(parcelas)))
    return ResultadoOrcamento(detalhe, custo, liquido, margem, margem / liquido if liquido else None, pagamentos)


def _periodo(dados: pd.DataFrame, coluna: str, inicio: pd.Timestamp, fim: pd.Timestamp) -> pd.DataFrame:
    return dados[dados[coluna].between(inicio, fim)].copy()


def _pct(numerador: float, denominador: float) -> str:
    return percentual_br(numerador / denominador) if denominador else "—"


def _series(dados: pd.DataFrame, categoria: str, colunas: dict[str, str]) -> pd.DataFrame:
    return dados[[categoria, *colunas]].rename(columns=colunas).melt(
        id_vars=categoria, var_name="serie", value_name="valor",
    ).rename(columns={categoria: "categoria"})


def _contagem(dados: pd.DataFrame, categoria: str, serie: str) -> pd.DataFrame:
    return dados.groupby([categoria, serie], as_index=False).size().rename(
        columns={categoria: "categoria", serie: "serie", "size": "valor"},
    )


def posicao_funil(oportunidades: pd.DataFrame, corte: date | pd.Timestamp) -> pd.DataFrame:
    """Obtém a etapa conhecida no dia do corte, sem antecipar eventos posteriores."""

    ate = pd.Timestamp(corte)
    dados = oportunidades[oportunidades["data_abertura"].le(ate)].copy()
    dados["etapa"] = "Prospecção"
    dados["data_ultimo_avanco"] = dados["data_abertura"]
    for coluna, etapa in [
        ("data_qualificacao", "Qualificação"), ("data_envio_proposta", "Proposta"), ("data_negociacao", "Negociação"),
    ]:
        conhecida = dados[coluna].le(ate)
        dados.loc[conhecida, "etapa"] = etapa
        dados.loc[conhecida, "data_ultimo_avanco"] = dados.loc[conhecida, coluna]
    decidida = dados["data_decisao"].le(ate)
    dados.loc[decidida, "etapa"] = dados.loc[decidida, "resultado"]
    dados["aberta"] = ~decidida
    dados["data_decisao"] = dados["data_decisao"].where(decidida)
    dados["motivo_perda"] = dados["motivo_perda"].where(dados["etapa"].eq("Perdida"))
    dados["proxima_acao"] = dados["etapa"].map({
        "Prospecção": "Agendar contato", "Qualificação": "Validar necessidade", "Proposta": "Retornar proposta",
        "Negociação": "Confirmar decisão", "Ganha": "Organizar transição", "Perdida": "Registrar aprendizado",
    })
    prazos = dados["etapa"].map({"Prospecção": 4, "Qualificação": 5, "Proposta": 7, "Negociação": 5})
    dados["data_proxima_acao"] = dados["data_ultimo_avanco"] + pd.to_timedelta(prazos, unit="D")
    return dados


def _oportunidades(base: Base) -> pd.DataFrame:
    return base["Oportunidades_Comerciais"].merge(
        base["Clientes_Comerciais"][["cliente_id", "cliente_ficticio", "segmento"]], on="cliente_id", validate="many_to_one",
    ).merge(base["Representadas"], on="representada_id", how="left", validate="many_to_one")


def _funil(dados: pd.DataFrame, fim: pd.Timestamp) -> PainelComercial:
    abertas = dados[dados["aberta"]]
    resumo = abertas.groupby(["etapa", "modalidade"], as_index=False)["valor_receita_empresa"].sum()
    grafico = resumo.rename(columns={"etapa": "categoria", "modalidade": "serie", "valor_receita_empresa": "valor"})
    campos = ["oportunidade_id", "cliente_ficticio", "atividade", "modalidade", "etapa", "data_abertura",
              "data_fechamento_previsto", "valor_negocio", "valor_receita_empresa", "proxima_acao", "data_proxima_acao"]
    return PainelComercial(
        dados.sort_values(["aberta", "data_proxima_acao"], ascending=[False, True])[campos], grafico,
        (("Oportunidades abertas", str(len(abertas))), ("Receita potencial da empresa", moeda_br(abertas["valor_receita_empresa"].sum())),
         ("Próximas ações vencidas", str(int(abertas["data_proxima_acao"].lt(fim).sum())))),
        "Receita potencial por etapa e modalidade",
        "O período seleciona pela abertura e mostra a etapa conhecida no último dia. "
        "A receita potencial usa comissão na representação, honorários na intermediação e preço próprio nas demais modalidades.",
    )


def _conversao(dados: pd.DataFrame) -> PainelComercial:
    dados["situacao_proposta"] = dados["etapa"].where(dados["etapa"].isin(["Ganha", "Perdida"]), "Em aberto")
    resumo = _contagem(dados, "segmento", "situacao_proposta")
    perdas = dados[dados["situacao_proposta"].eq("Perdida")].groupby(["segmento", "motivo_perda"], as_index=False).size()
    perdas = perdas.rename(columns={"size": "propostas_perdidas"})
    ganhas = dados["situacao_proposta"].eq("Ganha").sum()
    perdidas = dados["situacao_proposta"].eq("Perdida").sum()
    campos = ["oportunidade_id", "cliente_ficticio", "segmento", "modalidade", "data_envio_proposta",
              "data_decisao", "situacao_proposta", "motivo_perda", "valor_receita_empresa"]
    return PainelComercial(
        dados.sort_values("data_envio_proposta")[campos], resumo,
        (("Conversão das decididas", _pct(ganhas, ganhas + perdidas)),
         ("Ganhas", str(int(ganhas))), ("Perdidas", str(int(perdidas))),
         ("Em aberto", str(int(dados["situacao_proposta"].eq("Em aberto").sum())))),
        "Propostas por situação e segmento",
        "Considera propostas enviadas no período. A conversão divide ganhas por ganhas mais perdidas até o fim do filtro.",
        "propostas", perdas,
    )


def _orcamentos(base: Base, oportunidades: pd.DataFrame) -> pd.DataFrame:
    dados = base["Orcamentos_Comerciais"].merge(
        oportunidades[["oportunidade_id", "cliente_ficticio", "atividade", "etapa"]], on="oportunidade_id", validate="one_to_one",
    )
    grupos = {identificador: linhas for identificador, linhas in base["Itens_Orcamentos"].groupby("orcamento_id")}
    resultados = [
        calcular_orcamento(grupos[d.orcamento_id], d.valor_bruto, d.desconto_pct, d.parcelas)
        for d in dados.itertuples(index=False)
    ]
    dados["valor_custo_estimado"] = [float(r.custo) for r in resultados]
    dados["valor_liquido"] = [float(r.preco_liquido) for r in resultados]
    dados["valor_margem"] = [float(r.margem_valor) for r in resultados]
    dados["margem_pct"] = [float(r.margem_pct) if r.margem_pct is not None else float("nan") for r in resultados]
    return dados


def _painel_orcamentos(dados: pd.DataFrame) -> PainelComercial:
    totais = dados.groupby("atividade", as_index=False)[["valor_custo_estimado", "valor_liquido"]].sum()
    registros = dados.sort_values("data_orcamento").drop(columns="oportunidade_id")
    return PainelComercial(
        registros, _series(totais, "atividade", {"valor_custo_estimado": "Custo estimado", "valor_liquido": "Preço após desconto"}),
        (("Orçamentos", str(len(dados))), ("Custo estimado", moeda_br(dados["valor_custo_estimado"].sum())),
         ("Preço após descontos", moeda_br(dados["valor_liquido"].sum())),
         ("Margem prevista", _pct(dados["valor_margem"].sum(), dados["valor_liquido"].sum()))),
        "Custo estimado e preço líquido por atividade",
        "Em Simular, edite quantidades, custos, desconto e condições. A margem divide a diferença entre preço líquido e custo pelo preço líquido. "
        "O parcelamento distribui apenas o valor comercial, sem juros ou tributos.",
    )


def _precisao(dados: pd.DataFrame, itens: pd.DataFrame) -> PainelComercial:
    previstas = itens.pivot_table(index="orcamento_id", columns="unidade", values="quantidade", aggfunc="sum", fill_value=0)
    previstas = previstas.reindex(columns=["h", "kg", "viagem"], fill_value=0).rename(
        columns={"h": "horas_orcadas", "kg": "material_kg_orcado", "viagem": "viagens_orcadas"},
    )
    dados = dados.merge(previstas, on="orcamento_id", validate="one_to_one")
    mapa = {
        "horas_subestimadas": ("horas_realizadas", "horas_orcadas", "Horas"),
        "material_subestimado": ("material_kg_real", "material_kg_orcado", "Materiais"),
        "viagens_subestimadas": ("viagens_realizadas", "viagens_orcadas", "Viagens"),
    }
    for coluna, (real, estimado, _) in mapa.items():
        dados[coluna] = dados[real].gt(dados[estimado])
    dados["desvio_custo"] = (dados["custo_real"] - dados["valor_custo_estimado"]).round(2)
    resumo = dados.groupby("atividade", as_index=False)[list(mapa)].sum()
    campos = ["orcamento_id", "cliente_ficticio", "atividade", "data_medicao", "horas_orcadas", "horas_realizadas",
              "material_kg_orcado", "material_kg_real", "viagens_orcadas", "viagens_realizadas",
              "valor_custo_estimado", "custo_real", "desvio_custo", *mapa]
    return PainelComercial(
        dados.sort_values("data_medicao")[campos], _series(resumo, "atividade", {c: p[2] for c, p in mapa.items()}),
        (("Propostas executadas", str(len(dados))),
         ("Com subestimação", str(int(dados[list(mapa)].any(axis=1).sum()))),
         ("Desvio total de custo", moeda_br(dados["desvio_custo"].sum()))),
        "Propostas com premissas subestimadas por atividade",
        "Seleciona medições de propostas ganhas. Um indicador conta cada proposta em que o consumo real ultrapassou o estimado.",
        "propostas",
    )


def _representacao(dados: pd.DataFrame) -> PainelComercial:
    resumo = dados.groupby("fabricante", as_index=False)["valor_receita_empresa"].sum()
    campos = ["oportunidade_id", "cliente_ficticio", "fabricante", "categoria_bem", "etapa", "data_abertura",
              "valor_negocio", "taxa_comissao_pct", "valor_receita_empresa", "evento_comissao"]
    return PainelComercial(
        dados.sort_values(["fabricante", "data_abertura"])[campos],
        _series(resumo, "fabricante", {"valor_receita_empresa": "Comissão potencial"}),
        (("Oportunidades", str(len(dados))), ("Valor dos bens", moeda_br(dados["valor_negocio"].sum())),
         ("Comissão potencial", moeda_br(dados["valor_receita_empresa"].sum()))),
        "Comissão potencial por fabricante",
        "O valor do bem pertence ao negócio representado. A receita potencial da empresa é a comissão deste cenário.",
    )


def apurar_comissoes(parcelas: pd.DataFrame, corte: date | pd.Timestamp) -> pd.DataFrame:
    """Distribui comissão em centavos e reconhece seu direito pelo evento acordado."""

    dados = parcelas.sort_values(["oportunidade_id", "parcela"]).copy()
    valores = {}
    for _, grupo in dados.groupby("oportunidade_id", sort=False):
        base = Decimal("0")
        anterior = Decimal("0")
        for linha in grupo.itertuples():
            base += _decimal(linha.valor_base)
            acumulada = _moeda(base * _decimal(linha.taxa_comissao_pct))
            valores[linha.Index] = float(acumulada - anterior)
            anterior = acumulada
    dados["valor_previsto"] = pd.Series(valores, dtype=float)
    evento = dados["data_faturamento"].where(dados["evento_comissao"].eq("Faturamento"), dados["data_recebimento"])
    ate = pd.Timestamp(corte)
    adquirida = evento.le(ate)
    paga = adquirida & dados["data_pagamento_comissao"].between(evento, ate)
    dados["data_aquisicao"] = evento.where(adquirida)
    dados["valor_adquirido"] = dados["valor_previsto"].where(adquirida, 0)
    dados["valor_pago_corte"] = dados["valor_pago"].where(paga, 0)
    dados["valor_a_receber"] = (dados["valor_adquirido"] - dados["valor_pago_corte"]).round(2)
    dados["data_pagamento_comissao"] = dados["data_pagamento_comissao"].where(paga)
    return dados


def _comissoes(dados: pd.DataFrame) -> PainelComercial:
    mapa = {"valor_previsto": "Prevista", "valor_adquirido": "Adquirida", "valor_pago_corte": "Paga"}
    resumo = dados.groupby("fabricante", as_index=False)[list(mapa)].sum()
    campos = ["oportunidade_id", "fabricante", "cliente_ficticio", "parcela", "valor_base", "taxa_comissao_pct",
              "evento_comissao", "data_prevista", "data_aquisicao", "data_pagamento_comissao", *mapa, "valor_a_receber"]
    indicadores = tuple((rotulo, moeda_br(dados[campo].sum())) for campo, rotulo in mapa.items())
    return PainelComercial(
        dados.sort_values("data_prevista")[campos], _series(resumo, "fabricante", mapa),
        indicadores + (("Adquirida a receber", moeda_br(dados["valor_a_receber"].sum())),),
        "Comissões previstas, adquiridas e pagas",
        "A posição usa a data prevista da parcela e o evento de aquisição pactuado, faturamento ou recebimento. "
        "A comissão de cada parcela é a diferença entre o valor acumulado arredondado e o anterior.",
    )


def _intermediacao(dados: pd.DataFrame, fim: pd.Timestamp, somente_pendentes: bool) -> PainelComercial:
    concluida = dados["data_conclusao"].le(fim)
    recebida = dados["data_recebimento"].le(fim)
    dados["valor_recebido_corte"] = dados["valor_recebido"].where(recebida, 0)
    dados["valor_honorario_devido"] = dados["valor_honorario"].where(concluida, 0)
    dados["valor_pendente"] = (dados["valor_honorario_devido"] - dados["valor_recebido_corte"]).round(2)
    dados["situacao"] = dados["etapa"]
    dados.loc[dados["etapa"].eq("Ganha"), "situacao"] = "Contratado"
    dados.loc[concluida, "situacao"] = "Concluído · recebido"
    dados.loc[concluida & dados["valor_pendente"].gt(0), "situacao"] = "Concluído · pendente"
    dados["data_conclusao"] = dados["data_conclusao"].where(concluida)
    dados["data_recebimento"] = dados["data_recebimento"].where(recebida)
    if somente_pendentes:
        dados = dados[dados["valor_pendente"].gt(0)].copy()
        concluida = dados["data_conclusao"].notna()
    cols = {"valor_recebido_corte": "Recebido", "valor_pendente": "Pendente"}
    resumo = dados.groupby("prestador_ficticio", as_index=False)[list(cols)].sum()
    campos = ["intermediacao_id", "oportunidade_id", "cliente_ficticio", "prestador_ficticio", "objeto", "situacao",
              "data_conclusao", "data_recebimento", "valor_negocio", "valor_honorario", *cols]
    return PainelComercial(
        dados.sort_values(["valor_pendente", "data_conclusao"], ascending=[False, True])[campos],
        _series(resumo, "prestador_ficticio", cols),
        (("Negócios concluídos", str(int(concluida.sum()))),
         ("Honorários devidos", moeda_br(dados["valor_honorario_devido"].sum())),
         ("Honorários pendentes", moeda_br(dados["valor_pendente"].sum()))),
        "Honorários recebidos e pendentes por prestador",
        "Os honorários tornam-se devidos na conclusão, conforme o cenário demonstrativo. "
        "O saldo pendente considera os recebimentos registrados até o fim do filtro.",
    )


def _renovacao(base: Base, dados: pd.DataFrame, corte: pd.Timestamp) -> PainelComercial:
    dados = dados.merge(base["Contratos"][["contrato_id", "cliente_ficticio"]], on="contrato_id", validate="many_to_one")
    dados["data_limite_contato"] = dados["data_vencimento_ciclo"] - pd.to_timedelta(dados["dias_aviso"], unit="D")
    dados["data_contato"] = dados["data_contato"].where(dados["data_contato"].le(corte))
    dados["dias_ate_limite"] = (dados["data_limite_contato"] - corte).dt.days
    dados["situacao"] = "A contatar"
    dados.loc[dados["dias_ate_limite"].lt(0), "situacao"] = "Aviso vencido"
    dados.loc[dados["data_contato"].notna(), "situacao"] = "Contatado"
    os = _periodo(base["Ordens_Servico"], "data_abertura", corte - pd.Timedelta(days=89), corte)
    os["fora_prazo"] = os["data_prevista"].lt(corte) & (
        os["data_conclusao"].isna() | os["data_conclusao"].gt(os["data_prevista"])
    )
    historico = os.groupby("contrato_id")[["fora_prazo"]].sum().rename(columns={"fora_prazo": "os_fora_prazo"})
    historico["os_90_dias"] = os.groupby("contrato_id").size()
    dados = dados.merge(historico, on="contrato_id", how="left", validate="many_to_one")
    dados[["os_fora_prazo", "os_90_dias"]] = dados[["os_fora_prazo", "os_90_dias"]].fillna(0).astype(int)
    dados["valor_margem_mensal"] = (dados["valor_receita_mensal"] * dados["margem_referencia_pct"]).round(2)
    grafico = _contagem(dados.assign(categoria=dados["data_vencimento_ciclo"].dt.to_period("M").dt.to_timestamp()), "categoria", "situacao")
    return PainelComercial(
        dados.sort_values(["data_limite_contato", "contrato_id"]), grafico,
        (("Ciclos selecionados", str(len(dados))),
         ("Avisos vencidos", str(int(dados["situacao"].eq("Aviso vencido").sum()))),
         ("Ciclos a contatar", str(int(dados["situacao"].ne("Contatado").sum())))),
        "Ciclos recorrentes por mês de vencimento",
        "Os vencimentos são de ciclos demonstrativos de renovação. O limite de contato desconta o aviso em dias corridos. "
        "O histórico usa OS abertas nos 90 dias até o corte.",
        "ciclos",
    )


def _venda_cruzada(base: Base, inicio: pd.Timestamp, fim: pd.Timestamp) -> PainelComercial:
    clientes = base["Clientes_Comerciais"].set_index("contrato_referencia_id")
    coberturas = base["Coberturas_Comerciais"]
    vigentes = coberturas[coberturas["data_inicio"].le(fim) & coberturas["data_fim"].ge(fim)]
    manutencao = set(vigentes[vigentes["tipo_cobertura"].eq("Manutenção")][["cliente_id", "ativo_id"]].itertuples(index=False, name=None))
    suporte = set(vigentes.loc[vigentes["tipo_cobertura"].eq("Suporte"), "cliente_id"])
    instalacoes = base["Instalacoes"].loc[base["Instalacoes"]["data_fim_real"].le(fim)].copy()
    instalacoes["cliente_id"] = instalacoes["contrato_id"].map(clientes["cliente_id"])
    instalacoes = instalacoes.sort_values("data_fim_real").drop_duplicates(["cliente_id", "ativo_id"], keep="last")
    equipamentos = base["Ativos"].set_index("ativo_id")["equipamento_ficticio"]
    linhas = [
        {"cliente_id": i.cliente_id, "tipo_oportunidade": "Manutenção de ativo instalado", "evidencia": i.instalacao_id,
         "bem_ou_referencia": equipamentos[i.ativo_id], "data_evidencia": i.data_fim_real, "os_suporte": 0,
         "ordens_suporte_referencia": None}
        for i in instalacoes.itertuples(index=False) if (i.cliente_id, i.ativo_id) not in manutencao
    ]
    atendimentos = _periodo(base["Ordens_Servico"], "data_abertura", inicio, fim)
    atendimentos = atendimentos[atendimentos["atividade"].eq("Suporte técnico de TI")].copy()
    atendimentos["cliente_id"] = atendimentos["contrato_id"].map(clientes["cliente_id"])
    historico = atendimentos.sort_values("data_abertura").groupby("cliente_id").agg(
        os_suporte=("os_id", "size"), ultima_abertura=("data_abertura", "max"),
        ordens_recentes=("os_id", lambda ids: ", ".join(ids.tail(2))),
    )
    locacoes = vigentes[vigentes["tipo_cobertura"].eq("Locação")].sort_values("data_inicio").drop_duplicates("cliente_id", keep="last")
    for locacao in locacoes.itertuples(index=False):
        c = locacao.cliente_id
        if c in suporte or c not in historico.index or historico.at[c, "os_suporte"] < 2:
            continue
        linhas.append({"cliente_id": c, "tipo_oportunidade": "Suporte para locatário", "evidencia": locacao.referencia,
                       "bem_ou_referencia": "Suporte recorrente", "data_evidencia": historico.at[c, "ultima_abertura"],
                       "os_suporte": int(historico.at[c, "os_suporte"]),
                       "ordens_suporte_referencia": historico.at[c, "ordens_recentes"]})
    dados = pd.DataFrame(linhas, columns=[
        "cliente_id", "tipo_oportunidade", "evidencia", "bem_ou_referencia",
        "data_evidencia", "os_suporte", "ordens_suporte_referencia",
    ])
    dados["data_evidencia"] = pd.to_datetime(dados["data_evidencia"])
    dados = dados.merge(base["Clientes_Comerciais"][["cliente_id", "cliente_ficticio", "segmento"]], on="cliente_id", validate="many_to_one")
    resumo = _contagem(dados, "segmento", "tipo_oportunidade")
    return PainelComercial(
        dados.sort_values(["tipo_oportunidade", "data_evidencia"], ascending=[True, False]), resumo,
        (("Clientes com sinal", str(dados["cliente_id"].nunique())),
         ("Instalações sem cobertura", str(int(dados["tipo_oportunidade"].eq("Manutenção de ativo instalado").sum()))),
         ("Locatários com suporte recorrente", str(int(dados["tipo_oportunidade"].eq("Suporte para locatário").sum())))),
        "Sinais de venda cruzada por segmento",
        "Na data final, procura instalações entregues sem manutenção do mesmo ativo e locatários ativos "
        "com duas ou mais OS de suporte no período e sem cobertura específica vigente.",
        "oportunidades",
    )


def _previsao(base: Base, dados: pd.DataFrame, inicio: pd.Timestamp, fim: pd.Timestamp, corte: pd.Timestamp) -> PainelComercial:
    abertas = dados[dados["aberta"]].copy()
    vencidas = abertas["data_fechamento_previsto"].le(corte)
    projetadas = _periodo(abertas.loc[~vencidas], "data_fechamento_previsto", inicio, fim)
    projetadas = projetadas.merge(base["Probabilidades_Funil"], on="etapa", validate="many_to_one")
    projetadas["valor_ponderado"] = (projetadas["valor_receita_empresa"] * projetadas["probabilidade_pct"]).round(2)
    projetadas["mes"] = projetadas["data_fechamento_previsto"].dt.to_period("M").dt.to_timestamp()
    ganhas = dados[dados["etapa"].eq("Ganha")][["oportunidade_id", "cliente_ficticio", "modalidade", "data_decisao"]]
    carteira = _periodo(base["Carteira_Comercial"], "data_programada", inicio, fim).merge(
        ganhas, on="oportunidade_id", validate="many_to_one",
    )
    carteira = carteira[carteira["data_programada"].gt(corte) & ~carteira["data_faturamento"].le(corte)].copy()
    carteira["mes"] = carteira["data_programada"].dt.to_period("M").dt.to_timestamp()
    meses = pd.period_range(inicio, fim, freq="M").to_timestamp()
    mensal = pd.DataFrame(index=meses)
    mensal["valor_ponderado"] = projetadas.groupby("mes")["valor_ponderado"].sum()
    mensal["valor_carteira"] = carteira.groupby("mes")["valor_carteira"].sum()
    mensal = mensal.fillna(0).rename_axis("mes").reset_index()
    campos = ["oportunidade_id", "cliente_ficticio", "modalidade", "etapa", "data_fechamento_previsto",
              "valor_receita_empresa", "probabilidade_pct", "valor_ponderado"]
    detalhe = ["oportunidade_id", "cliente_ficticio", "modalidade", "data_decisao", "data_programada", "parcela", "valor_carteira"]
    return PainelComercial(
        projetadas.sort_values("data_fechamento_previsto")[campos],
        _series(mensal, "mes", {"valor_ponderado": "Funil ponderado", "valor_carteira": "Carteira contratada"}),
        (("Funil ponderado", moeda_br(projetadas["valor_ponderado"].sum())),
         ("Carteira futura contratada", moeda_br(carteira["valor_carteira"].sum())),
         ("Previsões vencidas no corte", str(int(vencidas.sum())))),
        "Funil ponderado e carteira assinada por mês",
        "O funil multiplica a receita das oportunidades abertas pela probabilidade da etapa no corte. "
        "A carteira inclui parcelas já assinadas, programadas após o corte e ainda sem faturamento nesse dia. "
        "Fechamentos previstos são distintos de datas de faturamento.",
        "R$", carteira.sort_values("data_programada")[detalhe],
    )


def construir_etapa_parte6(
    base: Base, codigo: str, inicio: date, fim: date, modalidade: str | None = None,
    *, data_corte: date | None = None, segmento: str | None = None, somente_pendentes: bool = False,
) -> PainelComercial:
    de, ate = pd.Timestamp(inicio), pd.Timestamp(fim)
    if de > ate:
        raise ValueError("O início do período deve anteceder o fim.")
    corte = pd.Timestamp(data_corte) if data_corte and codigo in {"P058", "P060"} else ate
    if codigo == "P058":
        return _renovacao(base, _periodo(base["Ciclos_Renovacao"], "data_vencimento_ciclo", de, ate), corte)
    if codigo == "P059":
        return _venda_cruzada(base, de, ate)

    oportunidades = _oportunidades(base)
    if modalidade:
        oportunidades = oportunidades[oportunidades["modalidade"].eq(modalidade)]
    if segmento:
        oportunidades = oportunidades[oportunidades["segmento"].eq(segmento)]
    dados = posicao_funil(oportunidades, corte)
    if codigo == "P051":
        return _funil(_periodo(dados, "data_abertura", de, ate), ate)
    if codigo == "P052":
        return _conversao(_periodo(dados, "data_envio_proposta", de, ate))
    if codigo in {"P053", "P054"}:
        orcamentos = _orcamentos(base, dados)
        if codigo == "P053":
            return _painel_orcamentos(_periodo(orcamentos, "data_orcamento", de, ate))
        executadas = _periodo(base["Execucao_Propostas"], "data_medicao", de, ate).merge(
            orcamentos[orcamentos["etapa"].eq("Ganha")], on="orcamento_id", validate="one_to_one",
        )
        return _precisao(executadas, base["Itens_Orcamentos"])
    if codigo == "P055":
        return _representacao(_periodo(dados[dados["modalidade"].eq("Representação")], "data_abertura", de, ate))
    if codigo == "P056":
        parcelas = base["Parcelas_Comissao"].merge(
            dados[dados["etapa"].eq("Ganha")], on="oportunidade_id", validate="many_to_one",
        )
        return _comissoes(_periodo(apurar_comissoes(parcelas, ate), "data_prevista", de, ate))
    if codigo == "P057":
        negocios = base["Negocios_Intermediados"].merge(dados, on="oportunidade_id", validate="one_to_one")
        return _intermediacao(_periodo(negocios, "data_abertura", de, ate), ate, somente_pendentes)
    if codigo == "P060":
        return _previsao(base, dados, de, ate, corte)
    raise KeyError(f"Etapa comercial desconhecida: {codigo}")
