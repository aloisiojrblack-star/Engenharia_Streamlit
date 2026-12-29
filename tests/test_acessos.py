"""Contratos de autorização e ausência de dados nas páginas bloqueadas."""

from pathlib import Path
from unittest.mock import Mock

from streamlit.testing.v1 import AppTest

from src import ui_acessos
from src.acessos import Identidade, identidade_valida
from src.navegacao_engenharia import organizar_menu


PAGINAS = Path(__file__).resolve().parents[1] / "app_pages"
EMISSOR = "https://provedor.invalid"


class Usuario(dict):
    is_logged_in = True


def test_identidade_exige_provedor_correto_e_token_vigente():
    conta = Usuario(iss=EMISSOR, sub="teste-admin", exp=100, role="admin")
    assert identidade_valida(conta, EMISSOR, 99) == Identidade(EMISSOR, "teste-admin")
    assert identidade_valida(conta, EMISSOR, 100) is None
    assert identidade_valida(conta, "https://outro.invalid", 99) is None
    conta.pop("sub")
    assert identidade_valida(conta, EMISSOR, 99) is None


def test_menu_respeita_o_perfil_e_remove_paginas_repetidas():
    for perfil in ("visitante", "leitor", "desenvolvedor", "admin"):
        menu = organizar_menu(perfil)
        assert "Análises atuais" not in menu
        entradas = [arquivo for grupo in menu.values() for arquivo, _, _ in grupo]
        assert "app_pages/inicio.py" not in entradas and "app_pages/margem_contratos.py" not in entradas
        assert "app_pages/ordens_servico.py" in entradas and "app_pages/capacidade_equipes.py" in entradas
        assert ("app_pages/integridade_base.py" in entradas) == (perfil in {"admin", "desenvolvedor"})
        assert ("app_pages/acessos.py" in entradas) == (perfil == "admin")
        assert ("app_pages/parte_10_dados.py" in entradas) == (perfil == "admin")


def test_desenvolvedor_pode_ver_integridade_mas_nao_gerenciar_acessos(monkeypatch):
    banco = Mock()
    identidade = Identidade(EMISSOR, "perfil-desenvolvimento")
    monkeypatch.setattr(ui_acessos, "perfil_atual", lambda: ("desenvolvedor", banco, identidade))
    auditoria = AppTest.from_file(PAGINAS / "integridade_base.py").run(timeout=30)
    assert auditoria.title[0].value == "Integridade da Base" and auditoria.dataframe
    bloqueado = AppTest.from_file(PAGINAS / "acessos.py").run(timeout=25)
    assert bloqueado.error and not bloqueado.dataframe
    banco.listar.assert_not_called()


def test_admin_pode_vincular_outro_usuario_sem_editar_o_proprio_acesso(monkeypatch):
    banco = Mock()
    banco.listar.return_value = [("autor", "Admin teste", "admin", True)]
    autor = Identidade(EMISSOR, "autor")
    monkeypatch.setattr(ui_acessos, "perfil_atual", lambda: ("admin", banco, autor))
    app = AppTest.from_file(PAGINAS / "acessos.py").run(timeout=25)
    app.text_input[0].set_value("autor")
    app.text_input[1].set_value("Pessoa teste")
    app.button[0].click().run(timeout=25)
    banco.salvar.assert_not_called()
    app.text_input[0].set_value("novo-leitor")
    app.button[0].click().run(timeout=25)
    assert not app.exception
    banco.salvar.assert_called_once_with(autor, "novo-leitor", "Pessoa teste", "leitor", True)
