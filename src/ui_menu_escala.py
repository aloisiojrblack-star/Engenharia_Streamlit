"""Menus da Escala 5x2 com ajuda em cada botão."""

import streamlit as st


VISOES = {
    "consultar": ("Consultar Escala", "Veja a escala por semana ou mês e baixe a grade da equipe."),
    "ajustar": ("Ajustar Escala", "Monte escalas, troque dias ou organize plantões e remanejamentos."),
    "pessoas": ("Pessoas e Ocorrências", "Consulte o cadastro, as férias e os afastamentos da equipe."),
    "salario": ("Salário-hora", "Simule o valor da hora e da hora extra pela vigência da jornada."),
    "cobertura": ("Cobertura", "Confira o efetivo diário das equipes gerais por turma."),
    "individual": ("Escala individual", "Veja os horários e as folgas de cada integrante das equipes gerais."),
    "obras": ("Obras 7 dias", "Consulte os turnos e a cobertura semanal dos canteiros."),
}

ACOES = {
    "trocar": ("Trocar dias", "Troque trabalho e folga entre colaboradores da mesma equipe."),
    "semana": ("Montar semana", "Organize e revise as folgas de uma semana de segunda a domingo."),
    "mes": ("Montar mês", "Organize e revise as folgas nas semanas que integram o mês."),
    "plantao": ("Plantão em feriado", "Selecione quem trabalhará no feriado e registre o tratamento aplicável."),
    "remanejar": ("Remanejar entre obras", "Selecione um apoio temporário e confira o impacto nas duas equipes."),
}


def menu_escala(titulo: str, chave: str, opcoes: dict[str, tuple[str, str]], *, padrao: str) -> str:
    selecionada = st.session_state.get(chave, padrao)
    if selecionada not in opcoes:
        selecionada = padrao
    with st.container(key=f"barra_{chave}"):
        st.markdown(f"**{titulo}**")
        with st.container(horizontal=True, wrap=True, gap="xsmall"):
            for codigo, (rotulo, ajuda) in opcoes.items():
                st.button(rotulo, key=f"{chave}_{codigo}", help=ajuda,
                          type="primary" if codigo == selecionada else "secondary",
                          on_click=st.session_state.__setitem__, args=(chave, codigo))
    return selecionada
