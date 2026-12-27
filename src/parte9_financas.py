"""Resultado, produtividade, cenários e orçamento gerencial da Parte 9."""

from dataclasses import dataclass
from datetime import date
from math import isfinite

import pandas as pd

from src.configuracao import PERIODO_FIM, PERIODO_INICIO
from src.formatadores import moeda_br, numero_br, percentual_br
from src.painel_etapas import Base, PainelOperacao, janela, series, taxa
from src.parte9_caixa import contas_a_receber, executado_a_faturar, fluxo_de_caixa, caixa_realizado, UM_DIA
from src.roadmap_prompts import PROMPTS_ENGENHARIA

ETAPAS_PARTE_9 = {p.codigo: p for p in PROMPTS_ENGENHARIA if p.parte == 9}
CUSTOS_VARIAVEIS = ["custo_materiais", "custo_mao_obra", "custo_terceiros", "custo_logistica", "despesa_variavel"]
VALORES_RESULTADO = ["valor_receita_bruta", "valor_deducoes", "valor_receita_liquida",
                     *CUSTOS_VARIAVEIS, "valor_custos_variaveis", "valor_contribuicao"]
ATIVIDADES_MIX = ("Serviços e comissões", "Comércio", "Locação")
INDICADORES_ANUAIS = {
    "valor_receita_liquida": "Receita líquida",
    "valor_custos_variaveis": "Custos e despesas variáveis",
    "valor_contribuicao": "Margem de contribuição (R$)",
    "margem_pct": "Margem de contribuição (%)",
}


@dataclass(frozen=True)
class PremissasCenario:
    preco: float = 0
    materiais: float = 0
    horas_extras: float = 0
    utilizacao_frota: float = 0
    volume_vendas: float = 0
    recebimento: float = 0.75
    pagamento: float = 0.90


def resultado_itens(base: Base, inicio: pd.Timestamp, corte: pd.Timestamp) -> pd.DataFrame:
    """Mantém o grão dos lançamentos gerenciais e calcula as medidas aditivas."""
    dados = janela(base["Itens_Resultado_Fin"], "data_competencia", inicio, corte + UM_DIA)
    dados["valor_receita_liquida"] = (dados["valor_receita_bruta"] - dados["valor_deducoes"]).round(2)
    dados["valor_custos_variaveis"] = dados[CUSTOS_VARIAVEIS].sum(axis=1).round(2)
    dados["valor_contribuicao"] = (dados["valor_receita_liquida"] - dados["valor_custos_variaveis"]).round(2)
    clientes = base["Contratos"][["contrato_id", "cliente_ficticio"]].rename(columns={"contrato_id": "cliente_referencia_id"})
    return dados.merge(clientes, on="cliente_referencia_id", validate="many_to_one")


def comparar_anos_financeiros(
    base: Base, contrato_id: str | None = None, segmentos: list[str] | None = None,
) -> pd.DataFrame:
    """Compara os mesmos meses por competência e calcula a margem sobre o total mensal."""
    dados = resultado_itens(base, pd.Timestamp(PERIODO_INICIO), pd.Timestamp(PERIODO_FIM))
    if contrato_id:
        dados = dados.loc[dados["cliente_referencia_id"].eq(contrato_id)]
    if segmentos:
        cadastro = base["Contratos"].set_index("contrato_id")["segmento"]
        dados = dados.loc[dados["cliente_referencia_id"].map(cadastro).isin(segmentos)]
    meses = pd.period_range(PERIODO_INICIO, PERIODO_FIM, freq="M")
    medidas = list(INDICADORES_ANUAIS)[:-1]
    totais = dados.groupby(dados["data_competencia"].dt.to_period("M"))[medidas].sum().reindex(meses, fill_value=0).round(2)
    totais["margem_pct"] = totais["valor_contribuicao"].div(totais["valor_receita_liquida"].where(totais["valor_receita_liquida"].gt(0)))
    totais = totais.assign(ano=meses.year, mes=meses.month)

    quadros = []
    for medida in INDICADORES_ANUAIS:
        quadro = totais.pivot(index="mes", columns="ano", values=medida).rename(columns={2027: "valor_2027", 2028: "valor_2028"})
        anterior, atual = quadro["valor_2027"], quadro["valor_2028"]
        diferenca = atual - anterior
        em_pontos = medida == "margem_pct"
        quadro["variacao"] = ((100 * diferenca) if em_pontos else diferenca).round(2)
        quadro["variacao_pct"] = float("nan") if em_pontos else diferenca.div(anterior.where(anterior.gt(0)))
        efeito = -quadro["variacao"] if medida == "valor_custos_variaveis" else quadro["variacao"]
        quadro["situacao"] = "Estável"
        quadro.loc[efeito.gt(0), "situacao"] = "Melhorou"
        quadro.loc[efeito.lt(0), "situacao"] = "Piorou"
        quadro.loc[efeito.isna(), "situacao"] = "Sem base"
        quadros.append(quadro.assign(indicador=medida).reset_index())
    return pd.concat(quadros, ignore_index=True)


def _margem_contrato(dados: pd.DataFrame, segmentos: pd.Series) -> PainelOperacao:
    contratos = dados.dropna(subset=["contrato_id"])
    resumo = contratos.groupby(["contrato_id", "cliente_ficticio"], as_index=False)[VALORES_RESULTADO].sum().round(2)
    resumo["segmento"] = resumo["contrato_id"].map(segmentos)
    resumo["margem_pct"] = resumo["valor_contribuicao"] / resumo["valor_receita_liquida"].where(resumo["valor_receita_liquida"].ne(0))
    receita, custos, margem = [resumo[c].sum() for c in ("valor_receita_liquida", "valor_custos_variaveis", "valor_contribuicao")]
    topo = resumo.nlargest(10, "valor_receita_liquida")
    campos = ["resultado_fin_id", "origem", "origem_id", "contrato_id", "cliente_ficticio", "data_competencia", *VALORES_RESULTADO]
    return PainelOperacao(
        resumo.sort_values("valor_contribuicao"),
        series(topo, "contrato_id", {"valor_receita_liquida": "Receita líquida", "valor_contribuicao": "Contribuição"}),
        (("Receita líquida", moeda_br(receita)), ("Custos e despesas variáveis", moeda_br(custos)),
         ("Margem de contribuição", moeda_br(margem)), ("Margem sobre receita", taxa(margem, receita))),
        "Contribuição nos contratos com maior receita líquida",
        "A margem deduz custos e despesas variáveis atribuídos ao contrato. Registros exibem os componentes "
        "em reais. Lançamentos sem contrato assinado entram na visão por cliente.", "R$", contratos[campos].sort_values("data_competencia"),
    )


def _resultado_cliente(
    base: Base, atuais: pd.DataFrame, inicio: pd.Timestamp, fim: pd.Timestamp, contrato_id: str | None,
) -> PainelOperacao:
    dias = (fim - inicio).days + 1
    de_anterior = inicio - pd.Timedelta(days=dias)
    anterior_disponivel = de_anterior >= pd.Timestamp(PERIODO_INICIO)
    cols = ["cliente_referencia_id", "cliente_ficticio"]
    resumo = atuais.groupby(cols, as_index=False)[["valor_receita_liquida", "valor_contribuicao"]].sum().round(2)
    origens = atuais.pivot_table(index=cols, columns="origem", values="valor_receita_liquida", aggfunc="sum", fill_value=0)
    origens = origens.reindex(columns=["Serviços", "Comércio", "Locação", "Comissão"], fill_value=0).rename(
        columns={"Serviços": "valor_servicos", "Comércio": "valor_vendas", "Locação": "valor_locacao", "Comissão": "valor_comissoes"},
    )
    resumo = resumo.merge(origens.reset_index(), on=cols, validate="one_to_one")
    resumo["contratos_com_resultado"] = resumo["cliente_referencia_id"].map(atuais.groupby("cliente_referencia_id")["contrato_id"].nunique())
    comparativos = ["valor_receita_anterior", "valor_contribuicao_anterior", "valor_variacao_receita", "valor_variacao_contribuicao"]
    if anterior_disponivel:
        anteriores = resultado_itens(base, de_anterior, inicio - UM_DIA)
        if contrato_id:
            anteriores = anteriores.loc[anteriores["cliente_referencia_id"].eq(contrato_id)]
        antes = anteriores.groupby(cols, as_index=False)[["valor_receita_liquida", "valor_contribuicao"]].sum().rename(
            columns={"valor_receita_liquida": comparativos[0], "valor_contribuicao": comparativos[1]},
        )
        resumo = resumo.merge(antes, on=cols, validate="one_to_one", how="outer")
        numericas = list(resumo.select_dtypes(include="number"))
        resumo[numericas] = resumo[numericas].fillna(0)
        resumo[comparativos[2]] = (resumo["valor_receita_liquida"] - resumo[comparativos[0]]).round(2)
        resumo[comparativos[3]] = (resumo["valor_contribuicao"] - resumo[comparativos[1]]).round(2)
        resumo["alerta"] = resumo[comparativos[2]].gt(0) & resumo[comparativos[3]].lt(0)
        comparacao = f"Compara com {de_anterior:%d/%m/%Y} a {inicio - UM_DIA:%d/%m/%Y}, mesma quantidade de dias."
    else:
        resumo[comparativos] = float("nan")
        resumo["alerta"] = False
        comparacao = "O intervalo anterior equivalente ultrapassa o histórico disponível."
    resumo["margem_pct"] = resumo["valor_contribuicao"] / resumo["valor_receita_liquida"].where(resumo["valor_receita_liquida"].ne(0))
    topo = resumo.sort_values(["alerta", "valor_receita_liquida"], ascending=False).head(10)
    colunas_detalhe = ["cliente_ficticio", "origem", "origem_id", "data_competencia", *VALORES_RESULTADO]
    return PainelOperacao(
        resumo.drop(columns="cliente_referencia_id").sort_values(["alerta", "valor_receita_liquida"], ascending=False),
        series(topo, "cliente_ficticio", {"valor_receita_liquida": "Receita líquida", "valor_contribuicao": "Contribuição"}),
        (("Clientes no comparativo", numero_br(len(resumo))), ("Receita líquida", moeda_br(resumo["valor_receita_liquida"].sum())),
         ("Contribuição", moeda_br(resumo["valor_contribuicao"].sum())),
         ("Receita subiu, contribuição caiu", numero_br(resumo["alerta"].sum()) if anterior_disponivel else "—")),
        "Resultado dos clientes, com prioridade para alertas",
        f"{comparacao} As linhas de serviço, comércio, locação e comissão mostram apenas receita própria.",
        "R$", atuais[colunas_detalhe].sort_values("data_competencia"),
    )


def _margem_hora(base: Base, dados: pd.DataFrame, equipe: str | None) -> PainelOperacao:
    servicos = dados.loc[dados["origem"].eq("Serviços")].copy()
    if equipe:
        servicos = servicos.loc[servicos["equipe_id"].eq(equipe)]
    servicos = servicos.merge(base["Equipes"][["equipe_id", "equipe"]], on="equipe_id", validate="many_to_one")
    medidas = ["valor_receita_liquida", "valor_contribuicao", "horas_tecnicas"]
    resumo = servicos.groupby(["tipo_servico", "equipe"], as_index=False)[medidas].sum().round(2)
    resumo["valor_margem_por_hora"] = (resumo["valor_contribuicao"] / resumo["horas_tecnicas"].where(resumo["horas_tecnicas"].gt(0))).round(2)
    por_tipo = servicos.groupby("tipo_servico", as_index=False)[medidas].sum()
    por_tipo["valor_margem_por_hora"] = (por_tipo["valor_contribuicao"] / por_tipo["horas_tecnicas"].where(por_tipo["horas_tecnicas"].gt(0))).round(2)
    horas = servicos["horas_tecnicas"].sum()
    contribuicao = servicos["valor_contribuicao"].sum()
    return PainelOperacao(
        resumo.sort_values("valor_margem_por_hora", ascending=False),
        series(por_tipo.sort_values("valor_margem_por_hora", ascending=False), "tipo_servico",
               {"valor_margem_por_hora": "Contribuição por hora técnica"}),
        (("Horas técnicas", numero_br(horas, 1)), ("Contribuição dos serviços", moeda_br(contribuicao)),
         ("Contribuição por hora técnica", moeda_br(contribuicao / horas) if horas else "—")),
        "Margem por hora técnica por tipo de serviço",
        "Usa a margem total dos serviços e as horas técnicas apontadas nas OS concluídas. A razão é ponderada "
        "pelas horas e o filtro de equipe permite comparar demandas pelo mesmo recurso.",
        "R$/h", servicos[["origem_id", "equipe", "tipo_servico", "data_competencia", *medidas]].sort_values("data_competencia"),
    )


def custo_mobilizacao(
    base: Base, inicio: pd.Timestamp, fim: pd.Timestamp, contrato_id: str | None, agrupamento: float,
) -> PainelOperacao:
    if not 0 <= agrupamento <= 1:
        raise ValueError("A parcela de rotas agrupadas deve estar entre 0% e 100%.")
    dados = janela(base["Mobilizacoes_Fin"], "data_mobilizacao", inicio, fim + UM_DIA)
    if contrato_id:
        dados = dados.loc[dados["contrato_id"].eq(contrato_id)]
    dados["valor_tempo_deslocamento"] = (dados["horas_deslocamento"] * dados["custo_hora_deslocamento"]).round(2)
    componentes = ["valor_transporte", "valor_diarias", "valor_hospedagem", "valor_tempo_deslocamento"]
    dados["valor_base"] = dados[componentes].sum(axis=1).round(2)
    campos = ["contrato_id", "equipe_id", "regiao", "data_mobilizacao"]
    rotas = dados.groupby(campos, as_index=False).agg(
        atendimentos=("mobilizacao_fin_id", "size"), valor_transporte=("valor_transporte", "sum"),
        valor_tempo_deslocamento=("valor_tempo_deslocamento", "sum"), maior_transporte=("valor_transporte", "max"),
        maior_tempo=("valor_tempo_deslocamento", "max"), valor_base=("valor_base", "sum"),
    )
    rotas["valor_economia_maxima"] = (
        rotas["valor_transporte"] + rotas["valor_tempo_deslocamento"] - rotas["maior_transporte"] - rotas["maior_tempo"]
    ).round(2)
    rotas["valor_economia_simulada"] = (rotas["valor_economia_maxima"] * agrupamento).round(2)
    rotas["valor_simulado"] = (rotas["valor_base"] - rotas["valor_economia_simulada"]).round(2)
    resumo = dados.groupby("contrato_id", as_index=False)[componentes].sum().merge(
        rotas.groupby("contrato_id", as_index=False)[["valor_base", "valor_economia_simulada", "valor_simulado"]].sum(),
        on="contrato_id", validate="one_to_one",
    )
    return PainelOperacao(
        resumo.sort_values("valor_base", ascending=False),
        series(resumo.nlargest(10, "valor_base"), "contrato_id", {"valor_base": "Custo atual", "valor_simulado": "Custo com rotas agrupadas"}),
        (("Custo de mobilização", moeda_br(rotas["valor_base"].sum())),
         ("Rotas com ganho potencial", numero_br(rotas["atendimentos"].gt(1).sum())),
         ("Economia simulada", moeda_br(rotas["valor_economia_simulada"].sum()))),
        "Mobilização dos contratos com maior custo",
        "O agrupamento reúne atendimentos do mesmo contrato, equipe, região e dia. Uma rota conjunta usa o maior "
        "transporte e o maior custo de tempo do grupo. Diárias e hospedagem continuam por atendimento.",
        "R$", rotas[[*campos, "atendimentos", "valor_base", "valor_economia_maxima", "valor_economia_simulada",
                     "valor_simulado"]].sort_values("valor_economia_maxima", ascending=False),
    )


def ponto_equilibrio(
    base: Base, inicio: pd.Timestamp, fim: pd.Timestamp, pesos: dict[str, float] | None = None,
) -> PainelOperacao:
    dados = resultado_itens(base, inicio, fim)
    dados["atividade_mix"] = dados["origem"].replace({"Serviços": ATIVIDADES_MIX[0], "Comissão": ATIVIDADES_MIX[0]})
    resumo = dados.groupby("atividade_mix")[["valor_receita_liquida", "valor_contribuicao"]].sum().reindex(
        ATIVIDADES_MIX, fill_value=0,
    )
    resumo["margem_pct"] = resumo["valor_contribuicao"] / resumo["valor_receita_liquida"].where(resumo["valor_receita_liquida"].gt(0))
    peso_bruto = resumo["valor_receita_liquida"].clip(lower=0) if pesos is None else pd.Series(
        [pesos[k] for k in ATIVIDADES_MIX], index=resumo.index, dtype=float,
    )
    if not all(isfinite(p) and p >= 0 for p in peso_bruto):
        raise ValueError("Use pesos numéricos não negativos.")
    total = peso_bruto.sum()
    if pesos is not None and total == 0:
        raise ValueError("Informe ao menos um peso positivo para simular o mix.")
    resumo["mix_pct"] = peso_bruto / total if total > 0 else 0.0
    resumo["contribuicao_ponderada_pct"] = (resumo["margem_pct"] * resumo["mix_pct"]).where(resumo["mix_pct"].gt(0), 0)
    conhecido = total > 0 and resumo["contribuicao_ponderada_pct"].notna().all()
    ponderada = resumo["contribuicao_ponderada_pct"].sum() if conhecido else None
    meses = pd.period_range(inicio, fim, freq="M")
    fixas = base["Saidas_Fin"].loc[lambda d: d["categoria"].eq("Despesas fixas")
                                 & d["data_compromisso"].dt.to_period("M").isin(meses)]
    fixo_mensal = fixas["valor_saida"].sum() / len(meses)
    receita_break_even = moeda_br(fixo_mensal / ponderada) if ponderada is not None and ponderada > 0 else "Indeterminado"
    resumo = resumo.reset_index()
    return PainelOperacao(
        resumo, series(resumo, "atividade_mix", {"mix_pct": "Participação da receita", "margem_pct": "Margem por atividade"}),
        (("Despesa fixa mensal média", moeda_br(fixo_mensal)),
         ("Margem ponderada", percentual_br(ponderada) if ponderada is not None else "Indeterminada"),
         ("Receita mensal de equilíbrio", receita_break_even)),
        "Composição da receita e margem por atividade",
        "Divide a média mensal de despesas fixas pela margem ponderada pelos pesos da atividade. Inclui comissões "
        "no grupo de serviços. Uma margem desconhecida no mix ou uma margem ponderada não positiva impede estimar o equilíbrio.", "%",
    )


def simular_cenario(
    base: Base, inicio: pd.Timestamp, fim: pd.Timestamp, cenario: PremissasCenario,
) -> PainelOperacao:
    variacoes = [cenario.preco, cenario.materiais, cenario.horas_extras, cenario.utilizacao_frota, cenario.volume_vendas]
    if not all(isfinite(v) and v >= -1 for v in variacoes) or not (0 <= cenario.recebimento <= 1 and 0 <= cenario.pagamento <= 1):
        raise ValueError("Use variações a partir de −100% e percentuais de caixa entre 0% e 100%.")
    dados = resultado_itens(base, inicio, fim)
    escala = dados["origem"].map({"Comércio": 1 + cenario.volume_vendas, "Locação": 1 + cenario.utilizacao_frota}).fillna(1)
    fator_preco = (dados["origem"].ne("Comissão").astype(float) * cenario.preco) + 1
    dados["valor_receita_simulada"] = (dados["valor_receita_liquida"] * escala * fator_preco).round(2)
    ajuste_materiais = dados["custo_materiais"] * cenario.materiais
    ajuste_extras = dados["custo_horas_extras"] * cenario.horas_extras
    dados["valor_custos_simulados"] = ((dados["valor_custos_variaveis"] + ajuste_materiais + ajuste_extras) * escala).round(2)
    dados["valor_contribuicao_simulada"] = (dados["valor_receita_simulada"] - dados["valor_custos_simulados"]).round(2)
    medidas = ["valor_receita_liquida", "valor_receita_simulada", "valor_custos_variaveis", "valor_custos_simulados",
               "valor_contribuicao", "valor_contribuicao_simulada"]
    grupos = dados.groupby("origem", as_index=False)[medidas].sum().round(2)
    totais = grupos[medidas].sum()
    extra_receita = totais["valor_receita_simulada"] - totais["valor_receita_liquida"]
    extra_custo = totais["valor_custos_simulados"] - totais["valor_custos_variaveis"]
    efeito_caixa = round(extra_receita * cenario.recebimento - extra_custo * cenario.pagamento, 2)
    entradas, saidas = caixa_realizado(base, inicio, fim)
    caixa_base = entradas - saidas
    quadro = pd.DataFrame({
        "medida": ["Receita líquida", "Margem de contribuição", "Caixa líquido"],
        "valor_base": [totais["valor_receita_liquida"], totais["valor_contribuicao"], caixa_base],
        "valor_simulado": [totais["valor_receita_simulada"], totais["valor_contribuicao_simulada"], caixa_base + efeito_caixa],
    })
    quadro["valor_variacao"] = (quadro["valor_simulado"] - quadro["valor_base"]).round(2)
    grupos["valor_variacao_contribuicao"] = (grupos["valor_contribuicao_simulada"] - grupos["valor_contribuicao"]).round(2)
    return PainelOperacao(
        quadro, series(quadro, "medida", {"valor_base": "Base", "valor_simulado": "Cenário"}),
        (("Variação na contribuição", moeda_br(quadro.loc[1, "valor_variacao"])),
         ("Variação líquida no caixa", moeda_br(efeito_caixa)),
         ("Margem simulada sobre receita", taxa(totais["valor_contribuicao_simulada"], totais["valor_receita_simulada"]))),
        "Resultado e caixa líquido no cenário",
        "Preço afeta serviços, comércio e locação. Volume e utilização escalam receitas e custos variáveis das "
        "respectivas origens. Horas extras alteram só a sua parcela da mão de obra. O caixa aplica as frações recebida e paga às variações.",
        "R$", grupos,
    )


def decompor_orcamento(dados: pd.DataFrame) -> pd.DataFrame:
    dados = dados.copy()
    comparavel = dados["natureza_desvio"].eq("Comparável")
    escopo = dados["natureza_desvio"].eq("Mudança de escopo")
    preco_base = dados["valor_previsto"] / dados["quantidade_prevista"].where(dados["quantidade_prevista"].gt(0))
    dados["valor_desvio"] = (dados["valor_realizado"] - dados["valor_previsto"]).round(2)
    dados["valor_desvio_quantidade"] = ((dados["quantidade_realizada"] - dados["quantidade_prevista"]) * preco_base).round(2).where(comparavel, 0)
    dados["valor_desvio_preco"] = (dados["valor_desvio"] - dados["valor_desvio_quantidade"]).round(2).where(comparavel, 0)
    dados["valor_desvio_escopo"] = dados["valor_desvio"].where(escopo, 0)
    dados["valor_desvio_sem_base"] = dados["valor_desvio"].where(~comparavel & ~escopo, 0)
    return dados


def _orcamento(base: Base, inicio: pd.Timestamp, fim: pd.Timestamp, centro: str | None) -> PainelOperacao:
    primeiro = inicio.to_period("M").to_timestamp()
    depois = (fim.to_period("M") + 1).to_timestamp()
    dados = janela(base["Orcamento_Fin_CC"], "competencia", primeiro, depois)
    if centro:
        dados = dados.loc[dados["centro_custo"].eq(centro)]
    dados = decompor_orcamento(dados)
    medidas = ["valor_previsto", "valor_realizado", "valor_desvio", "valor_desvio_preco", "valor_desvio_quantidade",
               "valor_desvio_escopo", "valor_desvio_sem_base"]
    resumo = dados.groupby(["competencia", "centro_custo"], as_index=False)[medidas].sum()
    resumo[medidas] = resumo[medidas].round(2)
    previsto, realizado, desvio = [resumo[c].sum() for c in medidas[:3]]
    return PainelOperacao(
        resumo,
        series(resumo, "competencia", {"valor_previsto": "Previsto", "valor_realizado": "Realizado"}),
        (("Despesa prevista", moeda_br(previsto)), ("Despesa realizada", moeda_br(realizado)),
         ("Desvio de despesa", moeda_br(desvio)), ("Desvio sobre previsto", taxa(desvio, previsto))),
        "Orçamento e realizado por competência",
        "A seleção inclui as competências inteiras. Nos itens comparáveis, atribui o efeito quantidade ao preço "
        "previsto e o efeito preço à quantidade real. Escopo é classificado pela origem e os itens sem unidade ficam em coluna própria.",
        "R$", dados.sort_values("valor_desvio", key=lambda d: d.abs(), ascending=False),
    )


def construir_etapa_financas(
    base: Base, codigo: str, inicio: date, fim: date, *, contrato_id: str | None = None,
    equipe: str | None = None, centro: str | None = None, semanas: int = 8, agrupamento: float = 1,
    pesos: dict[str, float] | None = None, cenario: PremissasCenario | None = None,
    segmentos: list[str] | None = None,
) -> PainelOperacao:
    de, ate = pd.Timestamp(inicio), pd.Timestamp(fim)
    if de > ate:
        raise ValueError("O início deve anteceder o fim.")
    if codigo == "P083":
        return executado_a_faturar(base, de, ate, contrato_id)
    if codigo == "P084":
        return contas_a_receber(base, ate, contrato_id)
    if codigo == "P085":
        return fluxo_de_caixa(base, ate, semanas)
    if codigo == "P087":
        return custo_mobilizacao(base, de, ate, contrato_id, agrupamento)
    if codigo == "P088":
        return ponto_equilibrio(base, de, ate, pesos)
    if codigo == "P089":
        return simular_cenario(base, de, ate, cenario or PremissasCenario())
    if codigo == "P090":
        return _orcamento(base, de, ate, centro)
    dados = resultado_itens(base, de, ate)
    if contrato_id:
        dados = dados.loc[dados["cliente_referencia_id"].eq(contrato_id)]
    if codigo == "P081":
        por_contrato = base["Contratos"].set_index("contrato_id")["segmento"]
        if segmentos:
            dados = dados[dados["contrato_id"].isin(por_contrato[por_contrato.isin(segmentos)].index)]
        return _margem_contrato(dados, por_contrato)
    if codigo == "P082":
        return _resultado_cliente(base, dados, de, ate, contrato_id)
    if codigo == "P086":
        return _margem_hora(base, dados, equipe)
    raise KeyError(f"Etapa financeira desconhecida: {codigo}")
