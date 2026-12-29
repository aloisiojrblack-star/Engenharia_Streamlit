"""Sessão Streamlit e bloqueio das páginas administrativas."""

from time import time

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

from src.acessos import BancoAcessos, ErroAcessos, Identidade, PERFIS, VISITANTE, identidade_valida


def banco_configurado() -> BancoAcessos | None:
    try:
        if not st.secrets.get("auth"):
            return None
        config = st.secrets.get("acessos", {})
        if all(isinstance(config.get(chave), str) and config[chave].strip()
               for chave in ("emissor", "dsn", "certificado_ca")):
            return BancoAcessos(config["emissor"], config["dsn"], config["certificado_ca"])
    except (StreamlitSecretNotFoundError, ValueError):
        pass
    return None


def perfil_atual() -> tuple[str, BancoAcessos | None, Identidade | None]:
    banco = banco_configurado()
    identidade = identidade_valida(st.user, banco.emissor, time()) if banco else None
    if identidade:
        try:
            return banco.perfil(identidade), banco, identidade
        except ErroAcessos:
            return VISITANTE, banco, identidade
    return VISITANTE, banco, None


def exigir_perfil(*permitidos: str) -> tuple[BancoAcessos, Identidade]:
    perfil, banco, identidade = perfil_atual()
    if perfil not in permitidos or banco is None or identidade is None:
        st.error("Acesso restrito. Entre com uma conta autorizada para abrir esta página.")
        st.stop()
    return banco, identidade


def mostrar_sessao(perfil: str, banco: BancoAcessos | None, identidade: Identidade | None) -> None:
    if banco is None:
        return
    with st.sidebar:
        if not st.user.is_logged_in:
            if st.button("Entrar", icon=":material/login:"):
                st.login()
            return
        with st.popover("Minha conta"):
            if identidade is None:
                st.info("Sessão expirada ou conta de outro provedor. Saia e entre novamente.")
            else:
                st.caption(f"Perfil · {PERFIS.get(perfil, 'Visitante')}")
                if perfil == VISITANTE:
                    st.write("Se precisar de acesso, compartilhe seu código de vínculo com o Admin.")
                    st.code(identidade.codigo, language=None)
            if st.button("Sair", icon=":material/logout:"):
                st.logout()
