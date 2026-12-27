"""Contratos do inicializador local do aplicativo."""

from pathlib import Path
import tomllib


RAIZ = Path(__file__).resolve().parents[1]


def test_configuracao_local_permite_abrir_navegador():
    configuracao = tomllib.loads(
        (RAIZ / ".streamlit" / "config.toml").read_text(encoding="utf-8")
    )
    assert configuracao["server"]["headless"] is False


def test_launcher_verifica_ambiente_base_e_forca_modo_local():
    launcher = (RAIZ / "ABRIR_APLICATIVO.bat").read_text(encoding="utf-8")
    assert ".venv\\Scripts\\python.exe" in launcher
    assert "base_dados_engenharia_24_meses.xlsx" in launcher
    assert "--server.headless=false" in launcher
    assert "--check" in launcher


def test_instalador_e_launcher_estao_disponiveis():
    assert (RAIZ / "INSTALAR_AMBIENTE.bat").is_file()
    assert (RAIZ / "ABRIR_APLICATIVO.bat").is_file()
