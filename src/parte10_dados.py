"""Evidências reproduzíveis e consolidação das etapas de dados."""

from contextlib import closing
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
import sqlite3

import pandas as pd

from src.atualizacao_os import aplicar_remessa, posicao_importada
from src.configuracao import RAIZ_PROJETO
from src.importacao_os import exemplo_remessa, validar_remessa_os
from src.painel_etapas import Base
from src.parte8_locacao import construir_etapa_locacao
from src.roadmap_prompts import PROMPTS_ENGENHARIA

ETAPAS_PARTE_10 = {p.codigo: p for p in PROMPTS_ENGENHARIA if p.parte == 10}
INICIO_SEMESTRE = date(2028, 1, 1)
FIM_SEMESTRE = date(2028, 6, 30)
MODELO = (
    ("Clientes_Comerciais", "cliente_id", "Um cliente comercial", "contrato_referencia_id"),
    ("Contratos", "contrato_id", "Um contrato", "Referência de cliente e OS"),
    ("Ativos", "ativo_id", "Um equipamento industrial", "contrato_id"),
    ("Ordens_Servico", "os_id", "Uma ordem de serviço", "contrato_id, equipe_id, ativo_id"),
    ("Eventos_Status_OS", "evento_status_id", "Uma alteração ou observação de status", "os_id"),
    ("Apontamentos", "apontamento_id", "Um registro de horas", "os_id, equipe_id e colaborador_id"),
    ("Requisicoes_OS", "requisicao_id", "Uma requisição de material com consumo e devolução", "os_id e posicao_id"),
    ("Medicoes_Fin", "medicao_fin_id", "Um item executado ou aprovado", "os_id, contrato_id"),
    ("Itens_Resultado_Fin", "resultado_fin_id", "Um lançamento de resultado por competência", "origem_id, cliente_referencia_id"),
    ("Eventos_Receber", "evento_receber_id", "Uma baixa ou alteração de vencimento", "titulo_id"),
)


def carregar_dicionario_indicadores() -> pd.DataFrame:
    dados = pd.read_csv(RAIZ_PROJETO / "docs" / "INDICADORES_REFERENCIA.csv", sep=";", keep_default_na=False)
    perguntas = dados["pergunta"].str.strip()
    esperado = [p.codigo for p in PROMPTS_ENGENHARIA]
    if dados["codigo"].tolist() != esperado or perguntas.eq("").any() or dados.eq("").any().any():
        raise ValueError("O dicionário precisa cobrir os 100 prompts e preencher todas as regras.")
    return dados


def _centavos(valor: object) -> int:
    return int(Decimal(str(valor)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) * 100)


def consolidar_custos_os(ordens: pd.DataFrame, mao_obra: pd.DataFrame, materiais: pd.DataFrame) -> pd.DataFrame:
    """Preserva o grão da OS mesmo quando cada origem tem várias linhas."""
    resultado = ordens[["os_id"]].copy()
    if resultado["os_id"].isna().any() or not resultado["os_id"].is_unique:
        raise ValueError("A consulta de OS deve ter uma linha por identificador.")
    chaves = resultado["os_id"]
    for nome, dados in [("custo_mao_obra", mao_obra), ("custo_materiais", materiais)]:
        selecionadas = dados.loc[dados["os_id"].isin(chaves), ["os_id", "valor"]]
        custo = selecionadas.assign(centavos=selecionadas["valor"].map(_centavos)).groupby("os_id")["centavos"].sum()
        resultado[nome] = chaves.map(custo).fillna(0).astype("int64")
    resultado["custo_total"] = resultado["custo_mao_obra"] + resultado["custo_materiais"]
    valores = ["custo_mao_obra", "custo_materiais", "custo_total"]
    resultado[valores] = resultado[valores] / 100
    return resultado


def caso_controle() -> pd.DataFrame:
    ordens = pd.DataFrame({"os_id": ["OS-CONTROLE", "OS-OUTRA"]})
    mao_obra = pd.DataFrame({"os_id": ["OS-CONTROLE"] * 2 + ["OS-OUTRA"], "valor": [100, 100, 80]})
    materiais = pd.DataFrame({"os_id": ["OS-CONTROLE"] * 3 + ["OS-OUTRA"], "valor": [50, 50, 50, 10]})
    esperado = pd.DataFrame({"os_id": ["OS-CONTROLE", "OS-OUTRA"], "valor_esperado": [350.0, 90.0]})
    apurado = consolidar_custos_os(ordens, mao_obra, materiais).merge(esperado, on="os_id", validate="one_to_one")
    filtrado = consolidar_custos_os(ordens.iloc[[0]], mao_obra, materiais).set_index("os_id")["custo_total"]
    apurado["valor_apos_filtro"] = apurado["os_id"].map(filtrado)
    apurado["diferenca"] = (apurado["custo_total"] - apurado["valor_esperado"]).round(2)
    return apurado


def casos_semestre(base: Base) -> pd.DataFrame:
    inicio, fim = pd.Timestamp(INICIO_SEMESTRE), pd.Timestamp(FIM_SEMESTRE)
    paradas = base["Eventos_Manutencao"].loc[lambda d: d["data_inicio"].ge(inicio)
        & d["data_fim"].le(fim + pd.Timedelta(days=1))
        & d["data_inicio"].dt.to_period("M").ne(d["data_fim"].dt.to_period("M"))]
    reaberturas = base["Eventos_Status_OS"].loc[lambda d: d["evento"].eq("Reabertura") & d["data_status"].between(inicio, fim)]
    medicoes = base["Medicoes_Fin"].loc[lambda d: d["data_execucao"].between(inicio, fim)
        & d["data_aprovacao"].le(fim) & d["valor_aprovado"].gt(0) & d["valor_aprovado"].lt(d["valor_executado"])]
    materiais = base["Requisicoes_OS"].loc[lambda d: d["data_devolucao"].between(inicio, fim) & d["quantidade_devolvida"].gt(0)]
    conflitos = construir_etapa_locacao(base, "P073", INICIO_SEMESTRE, FIM_SEMESTRE).detalhe
    conjuntos = [
        ("Parada em dois meses", paradas, "evento_id", "data_inicio"),
        ("OS reaberta", reaberturas, "os_id", "data_status"),
        ("Medição parcial", medicoes, "medicao_fin_id", "data_aprovacao"),
        ("Devolução de material", materiais, "requisicao_id", "data_devolucao"),
        ("Reserva conflitante", conflitos, "referencia", "inicio"),
    ]
    linhas = []
    for caso, dados, identificador, campo_data in conjuntos:
        if dados.empty:
            linhas.append((caso, None, pd.NaT, "Revisar"))
            continue
        exemplo = dados.iloc[0]
        referencia = exemplo[identificador]
        if caso == "Reserva conflitante":
            referencia = f"{referencia} × {exemplo['referencia_conflito']}"
        linhas.append((caso, referencia, exemplo[campo_data], "Evidência localizada"))
    return pd.DataFrame(linhas, columns=["caso", "referencia", "data_evidencia", "situacao"])


def exemplo_incremental(base: Base) -> tuple[pd.DataFrame, pd.DataFrame]:
    original = exemplo_remessa(base)
    revisao = original.iloc[[0]].copy()
    revisao["data_alteracao"] = "2028-07-01T09:00:00"
    revisao["horas_realizadas"] = revisao["horas_realizadas"] + 2
    lotes = [("Inicial", original), ("Correção retroativa", revisao), ("Reprocessamento", revisao)]
    with closing(sqlite3.connect(":memory:")) as conexao:
        partes = []
        for etapa, quadro in lotes:
            conteudo = quadro.to_csv(index=False, sep=";").encode("utf-8")
            remessa = validar_remessa_os(conteudo, "exemplo.csv", base)
            partes.append(aplicar_remessa(conexao, remessa, conteudo).assign(etapa=etapa))
        posicao = posicao_importada(conexao)
    return pd.concat(partes, ignore_index=True), posicao
