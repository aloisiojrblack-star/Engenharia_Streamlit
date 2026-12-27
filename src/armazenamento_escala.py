"""Histórico local de ajustes. Cada revisão é gravada em uma transação."""

from __future__ import annotations

from contextlib import closing
from datetime import date
import json
from pathlib import Path
import sqlite3

from src.ajustes_escala import Ajustes


class RevisaoDesatualizada(ValueError):
    """A escala foi alterada depois da prévia."""


def _carregar(conexao: sqlite3.Connection, escopo: str) -> tuple[int, Ajustes]:
    existe = conexao.execute(
        "SELECT 1 FROM sqlite_schema WHERE type = 'table' AND name = 'ajustes_escala'",
    ).fetchone()
    if not existe:
        return 0, {}
    linha = conexao.execute(
        "SELECT revisao, grade FROM ajustes_escala WHERE escopo = ? ORDER BY revisao DESC LIMIT 1", (escopo,),
    ).fetchone()
    if linha is None:
        return 0, {}
    revisao, grade = linha
    return revisao, {(pessoa, date.fromisoformat(dia)): trabalha for pessoa, dia, trabalha in json.loads(grade)}


def carregar_ajustes(caminho: Path, escopo: str) -> tuple[int, Ajustes]:
    if not caminho.exists():
        return 0, {}
    with closing(sqlite3.connect(caminho)) as conexao:
        return _carregar(conexao, escopo)


def salvar_ajustes(caminho: Path, escopo: str, revisao: int, alteracoes: Ajustes) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(caminho)) as conexao, conexao:
        conexao.execute("BEGIN IMMEDIATE")
        conexao.execute("""
            CREATE TABLE IF NOT EXISTS ajustes_escala (
                escopo TEXT NOT NULL,
                revisao INTEGER NOT NULL,
                grade TEXT NOT NULL,
                salvo_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (escopo, revisao)
            )
        """)
        revisao_atual, grade_atual = _carregar(conexao, escopo)
        if revisao_atual != revisao:
            raise RevisaoDesatualizada("A escala mudou após a prévia. Confira o calendário e gere outra prévia.")
        grade = json.dumps([(pessoa, dia.isoformat(), trabalha)
                            for (pessoa, dia), trabalha in (grade_atual | alteracoes).items()])
        conexao.execute("INSERT INTO ajustes_escala (escopo, revisao, grade) VALUES (?, ?, ?)",
                        (escopo, revisao + 1, grade))
