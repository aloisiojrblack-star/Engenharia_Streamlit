"""Atualização incremental e auditoria transacional em SQLite."""

from hashlib import sha256
import json
import sqlite3

import pandas as pd

from src.importacao_os import COLUNAS_IMPORTACAO, RemessaOS

COLUNAS_AUDITORIA = ["linha", "origem", "os_id", "resultado", "motivo"]


def aplicar_remessa(conexao: sqlite3.Connection, remessa: RemessaOS, identidade: bytes) -> pd.DataFrame:
    """Uma chave por origem e OS. Só versões mais recentes alteram o estado."""
    conexao.execute("CREATE TABLE IF NOT EXISTS lotes (id TEXT PRIMARY KEY)")
    conexao.execute(
        """CREATE TABLE IF NOT EXISTS os_atual (
        origem TEXT, os_id TEXT, data_alteracao TEXT NOT NULL, conteudo TEXT NOT NULL, PRIMARY KEY (origem, os_id))"""
    )
    conexao.execute(
        """CREATE TABLE IF NOT EXISTS auditoria_importacao (
        lote TEXT, linha INTEGER, origem TEXT, os_id TEXT, resultado TEXT, motivo TEXT)"""
    )
    lote = sha256(identidade).hexdigest()
    log = []
    with conexao:
        conexao.execute("BEGIN IMMEDIATE")
        if conexao.execute("INSERT OR IGNORE INTO lotes (id) VALUES (?)", (lote,)).rowcount == 0:
            return pd.DataFrame([(None, None, None, "Lote repetido", "A remessa já foi processada.")], columns=COLUNAS_AUDITORIA)
        ordenadas = remessa.aceitas.sort_values(["origem", "os_id", "data_alteracao", "linha"])
        conflitos = set()
        chave_versao = ["origem", "os_id", "data_alteracao"]
        duplicadas = ordenadas.loc[ordenadas.duplicated(chave_versao, keep=False)]
        for chave, grupo in duplicadas.groupby(chave_versao):
            if len(grupo.drop(columns="linha").drop_duplicates()) > 1:
                conflitos.add(chave)
        for registro in ordenadas.to_dict("records"):
            origem, os_id, versao = (registro[c] for c in chave_versao)
            conteudo = json.dumps({c: None if pd.isna(registro[c]) else registro[c] for c in COLUNAS_IMPORTACAO},
                                  ensure_ascii=False, sort_keys=True, allow_nan=False)
            atual = conexao.execute("SELECT data_alteracao, conteudo FROM os_atual WHERE origem = ? AND os_id = ?",
                                    (origem, os_id)).fetchone()
            if (origem, os_id, versao) in conflitos or (atual and versao == atual[0] and conteudo != atual[1]):
                resultado, motivo = "Conflito", "Mesma chave e versão com conteúdo divergente."
            elif atual and versao < atual[0]:
                resultado, motivo = "Versão anterior", "A posição possui revisão mais recente."
            elif atual and versao == atual[0]:
                resultado, motivo = "Sem alteração", "A versão e os valores coincidem."
            else:
                conexao.execute(
                    """INSERT INTO os_atual VALUES (?, ?, ?, ?)
                    ON CONFLICT(origem, os_id) DO UPDATE SET data_alteracao=excluded.data_alteracao, conteudo=excluded.conteudo""",
                    (origem, os_id, versao, conteudo),
                )
                resultado = "Corrigida" if atual else "Incluída"
                motivo = "Versão aplicada à posição consolidada."
            log.append((registro["linha"], origem, os_id, resultado, motivo))
        log.extend((r.linha, None, None, "Rejeitada", r.motivo) for r in remessa.rejeitadas.itertuples(index=False))
        conexao.executemany("INSERT INTO auditoria_importacao VALUES (?, ?, ?, ?, ?, ?)", [(lote, *r) for r in log])
    return pd.DataFrame(log, columns=COLUNAS_AUDITORIA).sort_values("linha").reset_index(drop=True)


def posicao_importada(conexao: sqlite3.Connection) -> pd.DataFrame:
    registros = conexao.execute("SELECT conteudo FROM os_atual ORDER BY origem, os_id")
    return pd.DataFrame([json.loads(c[0]) for c in registros], columns=COLUNAS_IMPORTACAO)
