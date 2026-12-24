"""Rastreabilidade dos valores gerenciais, documentos e baixas de caixa."""

from collections.abc import Callable

import pandas as pd

from src.configuracao import PERIODO_FIM, PERIODO_INICIO
from src.painel_etapas import Base
from src.parte9_financas import CUSTOS_VARIAVEIS, decompor_orcamento
from src.parte9_caixa import posicao_titulos


CHAVES_FINANCAS = {
    "Itens_Resultado_Fin": "resultado_fin_id", "Medicoes_Fin": "medicao_fin_id", "Itens_Notas_Fin": "nota_item_id",
    "Titulos_Receber": "titulo_id", "Eventos_Receber": "evento_receber_id", "Saidas_Fin": "saida_fin_id",
    "Mobilizacoes_Fin": "mobilizacao_fin_id", "Orcamento_Fin_CC": "orcamento_fin_id", "Parametros_Fin": "parametro_fin",
}


def validar_financas(base: Base, adicionar: Callable[[str, bool, str], None]) -> None:
    itens = base["Itens_Resultado_Fin"]
    os = base["Ordens_Servico"].set_index("os_id")
    contratos = base["Contratos"]["contrato_id"]
    servicos = itens.loc[itens["origem"].eq("Serviços")].set_index("origem_id")
    fim = pd.Timestamp(PERIODO_FIM)
    inicio = pd.Timestamp(PERIODO_INICIO)
    concluidas = os.loc[os["data_conclusao"].between(inicio, fim)]
    adicionar("Resultado de serviços vinculado às OS concluídas", (
        itens["cliente_referencia_id"].isin(contratos).all()
        and itens["contrato_id"].dropna().isin(contratos).all()
        and itens["origem"].isin(["Serviços", "Comércio", "Comissão", "Locação"]).all()
        and itens["data_competencia"].between(inicio, fim).all()
        and itens["custo_horas_extras"].ge(0).all()
        and itens["custo_horas_extras"].le(itens["custo_mao_obra"]).all()
        and servicos.index.is_unique
        and set(servicos.index) == set(concluidas.index)
        and servicos["valor_receita_bruta"].eq(concluidas["receita_os"].reindex(servicos.index)).all()
        and servicos["contrato_id"].eq(concluidas["contrato_id"].reindex(servicos.index)).all()
    ), "Mesma receita bruta executada e mesma OS, com despesas gerenciais atribuídas")

    lojas = itens["origem"].eq("Comércio")
    locacao = itens["origem"].eq("Locação")
    comissao = itens["origem"].eq("Comissão")
    adicionar("Resultado por origem sem duplicação", (
        itens.loc[lojas, "origem_id"].isin(base["Vendas_Varejo"]["venda_estoque_id"]).all()
        and itens.loc[locacao, "origem_id"].isin(base["Reservas_Locacao"]["locacao_id"]).all()
        and itens.loc[comissao, "origem_id"].isin(base["Parcelas_Comissao"]["parcela_comissao_id"]).all()
        and not itens.duplicated(["origem", "origem_id", "data_competencia"]).any()
        and itens.loc[comissao, "contrato_id"].isna().all()
    ), "Identificadores de venda, comissão e frota conciliados no grão de cada origem")

    medicoes = base["Medicoes_Fin"]
    notas = base["Itens_Notas_Fin"]
    titulos = base["Titulos_Receber"]
    total_executado = medicoes.groupby("os_id")["valor_executado"].sum().round(2)
    total_itens = notas.groupby("medicao_fin_id")["valor_faturado"].sum().round(2)
    por_titulo = notas.groupby("titulo_id")["valor_faturado"].sum().round(2)
    nota = notas.merge(titulos[["titulo_id", "data_emissao"]], on="titulo_id", validate="many_to_one")
    medicao = medicoes.set_index("medicao_fin_id")
    adicionar("Execução, medições e títulos faturados conciliados", (
        set(total_executado.index) == set(servicos.index)
        and total_executado.eq(servicos["valor_receita_bruta"].reindex(total_executado.index)).all()
        and medicoes["contrato_id"].eq(medicoes["os_id"].map(os["contrato_id"])).all()
        and medicoes["valor_aprovado"].between(0, medicoes["valor_executado"]).all()
        and medicoes["data_aprovacao"].notna().eq(medicoes["valor_aprovado"].gt(0)).all()
        and (medicoes["data_aprovacao"].isna() | medicoes["data_aprovacao"].ge(medicoes["data_execucao"])).all()
        and notas["medicao_fin_id"].isin(medicao.index).all()
        and notas["titulo_id"].isin(titulos["titulo_id"]).all()
        and nota["data_emissao"].ge(nota["medicao_fin_id"].map(medicao["data_aprovacao"])).all()
        and total_itens.le(medicao["valor_aprovado"].reindex(total_itens.index)).all()
        and set(por_titulo.index) == set(titulos.loc[titulos["origem"].eq("Serviços"), "titulo_id"])
        and por_titulo.eq(titulos.set_index("titulo_id")["valor_titulo"].reindex(por_titulo.index)).all()
    ), "Cada nota está vinculada ao item aprovado e ao título correspondente")

    posicao, eventos = posicao_titulos(base, fim)
    bruto = base["Eventos_Receber"]
    data_emissao = bruto["titulo_id"].map(titulos.set_index("titulo_id")["data_emissao"])
    reneg = bruto["tipo"].eq("Renegociação")
    adicionar("Títulos, eventos e saldo aberto válidos", (
        titulos["valor_titulo"].gt(0).all()
        and titulos["cliente_referencia_id"].isin(contratos).all()
        and titulos["data_vencimento_original"].ge(titulos["data_emissao"]).all()
        and bruto["tipo"].isin(["Pagamento", "Crédito", "Renegociação"]).all()
        and bruto["titulo_id"].isin(titulos["titulo_id"]).all()
        and bruto["data_evento"].ge(data_emissao).all() and bruto["data_evento"].le(fim).all()
        and bruto.loc[reneg, "valor_evento"].eq(0).all() and bruto.loc[~reneg, "valor_evento"].gt(0).all()
        and bruto.loc[reneg, "data_novo_vencimento"].ge(bruto.loc[reneg, "data_evento"]).all()
        and bruto.loc[~reneg, "data_novo_vencimento"].isna().all()
        and len(bruto) == len(eventos) and posicao["valor_aberto"].ge(0).all()
    ), "Baixas reduzem saldo. Renegociação altera só o vencimento")

    saidas = base["Saidas_Fin"]
    parametros = base["Parametros_Fin"].set_index("parametro_fin")["valor"]
    taxas_caixa = ["recebimento_cenario_pct", "pagamento_cenario_pct"]
    adicionar("Posição e compromissos de caixa rastreáveis", (
        saidas["valor_saida"].gt(0).all()
        and saidas["data_vencimento"].ge(saidas["data_compromisso"]).all()
        and (saidas["data_pagamento"].isna() | saidas["data_pagamento"].between(saidas["data_compromisso"], fim)).all()
        and parametros.reindex(taxas_caixa).between(0, 1).all()
        and parametros.reindex(["saldo_caixa_abertura", "piso_caixa"]).ge(0).all()
    ), "Despesas comprometidas e premissas de variação em caixa")

    rotas = base["Mobilizacoes_Fin"].copy()
    direto = (rotas["valor_transporte"] + rotas["valor_diarias"] + rotas["valor_hospedagem"]
              + rotas["horas_deslocamento"] * rotas["custo_hora_deslocamento"]).round(2)
    adicionar("Mobilização atribuída a OS e contrato", (
        rotas["os_id"].is_unique and set(rotas["os_id"]) == set(servicos.index)
        and rotas["contrato_id"].eq(rotas["os_id"].map(os["contrato_id"])).all()
        and rotas["equipe_id"].eq(rotas["os_id"].map(os["equipe_id"])).all()
        and direto.eq(rotas["os_id"].map(servicos["custo_logistica"])).all()
    ), "Transporte, diárias, hospedagem e tempo imputados ao resultado do serviço")

    orcamento = decompor_orcamento(base["Orcamento_Fin_CC"])
    explicacoes = ["valor_desvio_preco", "valor_desvio_quantidade", "valor_desvio_escopo", "valor_desvio_sem_base"]
    comparaveis = orcamento.loc[orcamento["natureza_desvio"].eq("Comparável")]
    reais = itens.assign(competencia=itens["data_competencia"].dt.to_period("M").dt.to_timestamp()).groupby(
        ["competencia", "centro_custo"],
    )[CUSTOS_VARIAVEIS].sum().sum(axis=1).round(2)
    apurado = orcamento.loc[orcamento["centro_custo"].ne("Administração")].groupby(
        ["competencia", "centro_custo"],
    )["valor_realizado"].sum().round(2)
    adicionar("Orçamento e ponte de desvios reconciliados", (
        comparaveis[["quantidade_prevista", "quantidade_realizada"]].gt(0).all().all()
        and orcamento[explicacoes].sum(axis=1).round(2).eq(orcamento["valor_desvio"]).all()
        and apurado.eq(reais.reindex(apurado.index)).all()
        and abs(reais.reindex(apurado.index).sum() - reais.sum()) < 0.01
    ), "Realizado por centro e efeitos de preço, quantidade, escopo e ausência de base")
