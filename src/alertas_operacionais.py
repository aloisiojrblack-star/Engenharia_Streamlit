"""Observação e histórico local de alertas operacionais."""

from datetime import date
import sqlite3

import pandas as pd

from src.configuracao import PERIODO_INICIO
from src.painel_etapas import Base
from src.parte7_estoque import construir_etapa_parte7

COLUNAS_ALERTA = ["regra", "referencia", "descricao"]
COLUNAS_HISTORICO = ["regra", "referencia", "descricao", "aberto_em", "observado_em", "resolvido_em"]


def detectar_alertas(base: Base, data: date, antecedencia: int = 30) -> pd.DataFrame:
    if not 1 <= antecedencia <= 365:
        raise ValueError("A antecedência deve estar entre 1 e 365 dias.")
    corte = pd.Timestamp(data)
    eventos = base["Eventos_Status_OS"].loc[lambda d: d["data_status"].le(corte)]
    situacao = eventos.sort_values(["data_status", "evento_status_id"]).drop_duplicates("os_id", keep="last")
    ordens = base["Ordens_Servico"][["os_id", "data_prevista"]].merge(situacao[["os_id", "status"]], on="os_id", validate="one_to_one")
    ordens = ordens.loc[ordens["data_prevista"].lt(corte) & ~ordens["status"].isin(["Concluída", "Cancelada"])]
    contratos = base["Contratos"].loc[lambda c: c["data_inicio"].le(corte)
                                      & c["data_fim"].between(corte, corte + pd.Timedelta(days=antecedencia))]
    saldos = construir_etapa_parte7(base, "P062", PERIODO_INICIO, data).registros
    posicoes = base["Posicoes_Estoque"].merge(base["Depositos"][["deposito_id", "deposito"]], on="deposito_id", validate="many_to_one")
    estoque = saldos.merge(posicoes[["item_id", "deposito", "posicao_id", "estoque_seguranca"]],
                           on=["item_id", "deposito"], validate="one_to_one")
    estoque = estoque.loc[estoque["estoque_seguranca"].gt(0) & estoque["saldo_disponivel"].le(estoque["estoque_seguranca"])]
    linhas = [
        ("OS vencida", r.os_id, f"Prazo em {r.data_prevista:%d/%m/%Y}") for r in ordens.itertuples(index=False)
    ]
    linhas.extend(("Contrato a expirar", r.contrato_id, f"Vence em {r.data_fim:%d/%m/%Y}") for r in contratos.itertuples(index=False))
    linhas.extend(("Estoque crítico", r.posicao_id, f"{r.item} em {r.deposito}. Disponível {r.saldo_disponivel:g} de segurança {r.estoque_seguranca:g}")
                  for r in estoque.itertuples(index=False))
    return pd.DataFrame(linhas, columns=COLUNAS_ALERTA)


def registrar_alertas(conexao: sqlite3.Connection, detectados: pd.DataFrame, data: date) -> dict[str, int]:
    """Mantém um alerta ativo por regra e referência. Uma reincidência inicia novo episódio."""
    conexao.execute(
        """CREATE TABLE IF NOT EXISTS historico_alertas (
        regra TEXT, referencia TEXT, descricao TEXT, aberto_em TEXT, observado_em TEXT, resolvido_em TEXT)"""
    )
    conexao.execute(
        """CREATE UNIQUE INDEX IF NOT EXISTS alerta_ativo
        ON historico_alertas (regra, referencia) WHERE resolvido_em IS NULL"""
    )
    conexao.execute("CREATE TABLE IF NOT EXISTS corte_alertas (id INTEGER PRIMARY KEY CHECK (id = 1), data TEXT)")
    corte = data.isoformat()
    registros = {(r.regra, r.referencia): r.descricao for r in detectados.itertuples(index=False)}
    with conexao:
        conexao.execute("BEGIN IMMEDIATE")
        ultimo = conexao.execute("SELECT data FROM corte_alertas WHERE id = 1").fetchone()
        if ultimo and ultimo[0] > corte:
            raise ValueError("Use uma data igual ou posterior à última execução registrada.")
        anteriores = set(conexao.execute("SELECT regra, referencia FROM historico_alertas WHERE resolvido_em IS NULL"))
        novos = sorted(registros.keys() - anteriores)
        mantidos = sorted(registros.keys() & anteriores)
        resolvidos = sorted(anteriores - registros.keys())
        conexao.executemany("INSERT INTO historico_alertas VALUES (?, ?, ?, ?, ?, NULL)",
                            [(regra, ref, registros[regra, ref], corte, corte) for regra, ref in novos])
        conexao.executemany(
            "UPDATE historico_alertas SET observado_em = ?, descricao = ? WHERE regra = ? AND referencia = ? AND resolvido_em IS NULL",
            [(corte, registros[regra, ref], regra, ref) for regra, ref in mantidos],
        )
        conexao.executemany(
            "UPDATE historico_alertas SET resolvido_em = ? WHERE regra = ? AND referencia = ? AND resolvido_em IS NULL",
            [(corte, regra, ref) for regra, ref in resolvidos],
        )
        conexao.execute("INSERT INTO corte_alertas VALUES (1, ?) ON CONFLICT (id) DO UPDATE SET data = excluded.data", (corte,))
    return {"novos": len(novos), "ativos_mantidos": len(mantidos), "resolvidos": len(resolvidos)}


def historico_alertas(conexao: sqlite3.Connection) -> pd.DataFrame:
    return pd.read_sql_query(
        "SELECT regra, referencia, descricao, aberto_em, observado_em, resolvido_em FROM historico_alertas "
        "ORDER BY aberto_em DESC, regra, referencia", conexao,
    )
