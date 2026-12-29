"""Histórico local de ajustes. Cada revisão é gravada em uma transação."""

from __future__ import annotations

from contextlib import closing
from dataclasses import dataclass, field, replace
from datetime import date, timedelta
import json
from pathlib import Path
import sqlite3

from src.ajustes_escala import Ajustes
from src.plantoes_feriados import Plantao, Plantoes
from src.remanejamento_escala import Alocacao, Remanejamentos


class RevisaoDesatualizada(ValueError):
    """A escala foi alterada depois da prévia."""


@dataclass(frozen=True)
class RevisaoEscala:
    numero: int = 0
    ajustes: Ajustes = field(default_factory=dict)
    plantoes: Plantoes = field(default_factory=dict)
    equilibrada: bool = True
    semanas_legadas: frozenset[date] | None = None
    remanejamentos: Remanejamentos = field(default_factory=dict)

    @property
    def semanas_do_ciclo_anterior(self) -> frozenset[date]:
        if self.semanas_legadas is not None:
            return self.semanas_legadas
        if self.equilibrada:
            return frozenset()
        return frozenset(dia - timedelta(days=dia.weekday()) for _, dia in self.ajustes)


def _carregar(conexao: sqlite3.Connection, escopo: str) -> RevisaoEscala:
    existe = conexao.execute(
        "SELECT 1 FROM sqlite_schema WHERE type = 'table' AND name = 'ajustes_escala'",
    ).fetchone()
    if not existe:
        return RevisaoEscala()
    linha = conexao.execute(
        "SELECT revisao, grade FROM ajustes_escala WHERE escopo = ? ORDER BY revisao DESC LIMIT 1", (escopo,),
    ).fetchone()
    if linha is None:
        return RevisaoEscala()
    numero, grade = linha
    dados = json.loads(grade)
    if isinstance(dados, list):
        dados = {"ajustes": dados, "plantoes": [], "equilibrada": False}
    ajustes = {(pessoa, date.fromisoformat(dia)): trabalha for pessoa, dia, trabalha in dados["ajustes"]}
    plantoes = {(pessoa, date.fromisoformat(dia)): Plantao(tratamento, fundamento,
                date.fromisoformat(compensacao) if compensacao else None, banco)
                for pessoa, dia, tratamento, fundamento, compensacao, banco in dados["plantoes"]}
    semanas = dados.get("semanas_legadas")
    remanejamentos = {(pessoa, date.fromisoformat(dia)): Alocacao(origem, destino)
                      for pessoa, dia, origem, destino in dados.get("remanejamentos", [])}
    return RevisaoEscala(numero, ajustes, plantoes, dados["equilibrada"],
                         frozenset(map(date.fromisoformat, semanas)) if semanas is not None else None, remanejamentos)


def carregar_revisao(caminho: Path, escopo: str) -> RevisaoEscala:
    if not caminho.exists():
        return RevisaoEscala()
    with closing(sqlite3.connect(caminho)) as conexao:
        return _carregar(conexao, escopo)


def carregar_ajustes(caminho: Path, escopo: str) -> tuple[int, Ajustes]:
    revisao = carregar_revisao(caminho, escopo)
    return revisao.numero, revisao.ajustes


def _iniciar_gravacao(conexao: sqlite3.Connection) -> None:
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


def _gravar_revisao(conexao: sqlite3.Connection, escopo: str, revisao: RevisaoEscala) -> None:
    grade = json.dumps({
        "ajustes": [(pessoa, dia.isoformat(), trabalha) for (pessoa, dia), trabalha in revisao.ajustes.items()],
        "plantoes": [(pessoa, dia.isoformat(), plantao.tratamento, plantao.fundamento,
                      plantao.compensacao.isoformat() if plantao.compensacao else None, plantao.referencia_banco)
                     for (pessoa, dia), plantao in revisao.plantoes.items()],
        "equilibrada": revisao.equilibrada,
        "semanas_legadas": sorted(semana.isoformat() for semana in revisao.semanas_do_ciclo_anterior),
        "remanejamentos": [(pessoa, dia.isoformat(), alocacao.origem, alocacao.destino)
                           for (pessoa, dia), alocacao in revisao.remanejamentos.items()],
    })
    conexao.execute("INSERT INTO ajustes_escala (escopo, revisao, grade) VALUES (?, ?, ?)",
                    (escopo, revisao.numero, grade))


def salvar_ajustes(caminho: Path, escopo: str, revisao: int, alteracoes: Ajustes, *, plantoes: Plantoes | None = None) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(caminho)) as conexao, conexao:
        _iniciar_gravacao(conexao)
        atual = _carregar(conexao, escopo)
        if atual.numero != revisao:
            raise RevisaoDesatualizada("A escala mudou após a prévia. Confira o calendário e gere outra prévia.")
        agenda = atual.plantoes if plantoes is None else plantoes
        _gravar_revisao(conexao, escopo, replace(atual, numero=revisao + 1, ajustes=atual.ajustes | alteracoes,
                                               plantoes=agenda, semanas_legadas=atual.semanas_do_ciclo_anterior))


def registrar_remanejamento(atual: RevisaoEscala, esperada: int, turnos: Remanejamentos) -> RevisaoEscala:
    if atual.numero != esperada or atual.remanejamentos.keys() & turnos.keys():
        raise RevisaoDesatualizada("Uma das equipes mudou após a prévia. Confira as duas escalas e revise o remanejamento.")
    return replace(atual, numero=esperada + 1, remanejamentos=atual.remanejamentos | turnos,
                   semanas_legadas=atual.semanas_do_ciclo_anterior)


def salvar_remanejamento(caminho: Path, revisoes: dict[str, int], turnos: Remanejamentos) -> None:
    if len(revisoes) != 2 or not turnos:
        raise ValueError("O remanejamento precisa de origem, destino e pelo menos um turno.")
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(caminho)) as conexao, conexao:
        _iniciar_gravacao(conexao)
        novas = {escopo: registrar_remanejamento(_carregar(conexao, escopo), numero, turnos)
                 for escopo, numero in revisoes.items()}
        for escopo, revisao in novas.items():
            _gravar_revisao(conexao, escopo, revisao)
