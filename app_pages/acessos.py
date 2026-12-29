"""Cadastro de vínculos de acesso para contas autenticadas pelo provedor."""

import pandas as pd
import streamlit as st

from src.acessos import ErroAcessos, PERFIS
from src.ui_acessos import exigir_perfil


banco, administrador = exigir_perfil("admin")
st.title("Acessos", icon=":material/manage_accounts:")
st.caption("Vincule uma conta do provedor e defina as permissões do aplicativo.")
if st.session_state.pop("acesso_salvo", False):
    st.success("Acesso atualizado.")
try:
    usuarios = {codigo: (nome, perfil, ativo) for codigo, nome, perfil, ativo in banco.listar(administrador)}
except ErroAcessos:
    st.error("Não foi possível consultar os acessos agora.")
    st.stop()

st.dataframe(pd.DataFrame(
    [(nome, PERFIS[perfil], "Ativo" if ativo else "Suspenso") for nome, perfil, ativo in usuarios.values()],
    columns=["Usuário", "Perfil", "Situação"],
), hide_index=True, height=220, alt="Usuários e permissões cadastrados")

with st.expander("Permissões por perfil"):
    st.markdown("- **Leitor** · painéis e simulações da base fictícia.\n"
                "- **Desenvolvedor** · painéis e Integridade da Base.\n"
                "- **Admin** · painéis, Integridade da Base, Dados e Automações e gestão de acessos.")

codigo_atual = st.selectbox("Usuário", [None, *(c for c in usuarios if c != administrador.codigo)],
                            format_func=lambda c: f"{usuarios[c][0]} · {c[-6:]}" if c else "Vincular nova conta", width=360)
nome_atual, perfil_atual, ativo_atual = usuarios.get(codigo_atual, ("", "leitor", True))
with st.form(f"editar_acesso_{codigo_atual or 'novo'}"):
    codigo = codigo_atual if codigo_atual else st.text_input(
        "Código de vínculo", max_chars=255, width=370,
        help="Peça à pessoa que entre pelo provedor e copie o código em Minha conta.",
    )
    with st.container(horizontal=True, wrap=True, vertical_alignment="bottom"):
        nome = st.text_input("Nome de exibição", value=nome_atual, max_chars=100, width=300)
        perfil = st.selectbox("Perfil", list(PERFIS), index=list(PERFIS).index(perfil_atual),
                             format_func=PERFIS.get, width=175)
        ativo = st.checkbox("Acesso ativo", value=ativo_atual)
    confirmar = st.form_submit_button("Salvar acesso", type="primary")

if confirmar:
    codigo, nome = codigo.strip(), nome.strip()
    if not codigo or not nome:
        st.warning("Informe o código de vínculo e o nome de exibição.")
    elif codigo == administrador.codigo or (codigo_atual is None and codigo in usuarios):
        st.warning("Selecione uma conta diferente ou edite o cadastro existente pelo seletor.")
    else:
        try:
            banco.salvar(administrador, codigo, nome, perfil, ativo)
        except ErroAcessos:
            st.error("O acesso não foi salvo. Confira a permissão e tente novamente.")
        else:
            st.session_state["acesso_salvo"] = True
            st.rerun()
