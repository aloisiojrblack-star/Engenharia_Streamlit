"""Identidade do provedor e consultas de autorização no PostgreSQL."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from tempfile import TemporaryDirectory

VISITANTE = "visitante"
PERFIS = {"leitor": "Leitor", "desenvolvedor": "Desenvolvedor", "admin": "Admin"}


class ErroAcessos(RuntimeError):
    """Conexão ou operação de acesso indisponível."""


@dataclass(frozen=True)
class Identidade:
    emissor: str
    codigo: str


def identidade_valida(usuario, emissor: str, agora: float) -> Identidade | None:
    """Aceita somente as claims verificadas de uma sessão OIDC vigente."""
    if not usuario.is_logged_in or usuario.get("iss") != emissor:
        return None
    codigo = usuario.get("sub")
    vencimento = usuario.get("exp")
    if (isinstance(codigo, str) and codigo.strip() and len(codigo) <= 255
            and type(vencimento) is int and vencimento > agora):
        return Identidade(emissor, codigo)
    return None


@dataclass(frozen=True)
class BancoAcessos:
    emissor: str
    dsn: str = field(repr=False)
    certificado_ca: str = field(repr=False)

    @contextmanager
    def _conectar(self):
        try:
            import psycopg
        except ImportError:
            raise ErroAcessos("Driver PostgreSQL indisponível.") from None
        try:
            with TemporaryDirectory(prefix="engenharia-ca-") as pasta:
                certificado = Path(pasta) / "supabase-ca.crt"
                certificado.write_text(self.certificado_ca, encoding="ascii")
                with psycopg.connect(self.dsn, sslmode="verify-full", sslrootcert=str(certificado),
                                     gssencmode="disable", connect_timeout=5,
                                     options="-c statement_timeout=5000") as conexao:
                    yield conexao
        except (psycopg.Error, OSError, ValueError):
            raise ErroAcessos("Falha na operação do banco de acessos.") from None

    def perfil(self, identidade: Identidade) -> str:
        with self._conectar() as conexao:
            linha = conexao.execute("select engenharia_acessos.perfil(%s, %s)",
                                    (identidade.emissor, identidade.codigo)).fetchone()
        perfil = linha[0] if linha else None
        return perfil if perfil in PERFIS else VISITANTE

    def listar(self, autor: Identidade) -> list[tuple]:
        with self._conectar() as conexao:
            return conexao.execute("select * from engenharia_acessos.listar(%s, %s)",
                                   (autor.emissor, autor.codigo)).fetchall()

    def salvar(self, autor: Identidade, codigo: str, nome: str, perfil: str, ativo: bool) -> None:
        with self._conectar() as conexao:
            conexao.execute("select engenharia_acessos.salvar(%s, %s, %s, %s, %s, %s)",
                            (autor.emissor, autor.codigo, codigo, nome, perfil, ativo))
