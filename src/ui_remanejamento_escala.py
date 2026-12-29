"""Prévia e confirmação de apoio temporário entre duas obras."""

from collections.abc import Callable
from datetime import date, timedelta
from sqlite3 import Error as ErroSQLite

import pandas as pd
import streamlit as st

from src.armazenamento_escala import RevisaoDesatualizada
from src.escala_trabalho import DIAS_SEMANA
from src.remanejamento_escala import Canteiro, Remanejamentos, avaliar_remanejamento


@st.dialog("Confirmar remanejamento entre obras", width="large", dismissible=False)
def _confirmar(
    nome: str, origem: str, destino: str, tabela: pd.DataFrame, proposta: Remanejamentos,
    salvar: Callable[[Remanejamentos], None],
) -> None:
    st.write(f"**{nome}** · {origem} → {destino}")
    st.caption("Antes → depois em cada turno. A jornada e os descansos da pessoa permanecem na escala de origem.")
    st.dataframe(tabela, hide_index=True, alt="Cobertura das duas obras antes e depois")
    with st.container(horizontal=True, wrap=True):
        if st.button("Voltar sem salvar", key="remanejamento_voltar"):
            st.session_state.pop("remanejamento_previa", None)
            st.rerun()
        if st.button("Confirmar e salvar", type="primary", key="remanejamento_salvar"):
            try:
                salvar(proposta)
            except RevisaoDesatualizada as erro:
                st.warning(str(erro))
            except (OSError, ErroSQLite, ValueError):
                st.error("Não foi possível gravar o remanejamento das duas obras.")
            else:
                st.session_state.pop("remanejamento_previa", None)
                st.session_state["escala_ajuste_salvo"] = "Remanejamento salvo nas duas obras."
                st.rerun()


def exibir_remanejamento(
    origem: Canteiro, destino: Canteiro, inicio: date, obras: dict[str, str], colaboradores: dict[str, str],
    funcoes: dict[str, str], locais: dict[date, str], salvar: Callable[[Remanejamentos], None], *, revisoes: tuple[int, int],
) -> None:
    st.caption("Escolha a função e quem pode prestar apoio. O remanejamento aproveita turnos da escala atual e preserva as duas folgas.")
    dias = [inicio + timedelta(days=i) for i in range(7)]
    funcoes_comuns = sorted(set(origem.funcoes.values()) & set(destino.funcoes.values()))
    if not funcoes_comuns:
        st.info("As duas obras não têm uma função em comum para remanejamento.")
        return
    chave = (origem.codigo, destino.codigo, inicio, revisoes)
    chave_controles = f"{origem.codigo}_{destino.codigo}_{inicio:%Y-%m-%d}_{revisoes[0]}_{revisoes[1]}"
    with st.container(horizontal=True, wrap=True, vertical_alignment="bottom"):
        preferida = funcoes_comuns.index("Auxiliar de obra") if "Auxiliar de obra" in funcoes_comuns else 0
        funcao = st.selectbox("Função no destino", funcoes_comuns, index=preferida, width=230,
                             key=f"remanejamento_funcao_{chave_controles}")
        candidatos = [pessoa for pessoa, cargo in origem.funcoes.items() if cargo == funcao]
        pessoa = st.selectbox("Colaborador da obra de origem", candidatos, format_func=colaboradores.get, width=330,
                              key=f"remanejamento_pessoa_{chave_controles}_{funcao}")
    impactos, _ = avaliar_remanejamento(origem, destino, pessoa, dias, locais, funcoes_obras=funcoes)
    faltas = [item.dia for item in impactos if item.funcao_destino[0] == 0]
    sugestao = [item.dia for item in impactos if item.dia in faltas and not item.pendencia]
    selecionados = st.multiselect("Dias para remanejar", dias, default=sugestao or faltas, width=505,
                                   format_func=lambda dia: f"{DIAS_SEMANA[dia.weekday()]} {dia:%d/%m}",
                                   key=f"remanejamento_dias_{chave_controles}_{pessoa}",
                                   help="Veja os impedimentos antes de incluir um turno. Os dias de folga continuam na origem.")
    _, proposta = avaliar_remanejamento(origem, destino, pessoa, selecionados, locais, funcoes_obras=funcoes)

    def antes_depois(valores: tuple[int, int], dia: date) -> str:
        return f"{valores[0]} → {valores[1] if dia in selecionados else valores[0]}"

    tabela = pd.DataFrame([{
        "Dia": f"{DIAS_SEMANA[item.dia.weekday()]} {item.dia:%d/%m}",
        "Origem · equipe": antes_depois(item.pessoas_origem, item.dia),
        "Origem · função": antes_depois(item.funcao_origem, item.dia),
        "Destino · equipe": antes_depois(item.pessoas_destino, item.dia),
        "Destino · função": antes_depois(item.funcao_destino, item.dia),
        "Disponibilidade": item.pendencia or ("Apoio proposto" if item.dia in selecionados else "Disponível"),
    } for item in impactos])
    st.caption(f"Origem · {obras[origem.codigo]}  |  Destino · {obras[destino.codigo]}  |  Função · {funcao}")
    st.dataframe(tabela, hide_index=True, height=288, alt="Efetivo e função antes e depois nas duas equipes")
    if faltas:
        dias_pendentes = [dia for dia in faltas if dia not in selecionados or not proposta]
        if dias_pendentes:
            st.caption("Dias ainda sem cobertura da função no destino · " + ", ".join(f"{dia:%d/%m}" for dia in dias_pendentes))
    if selecionados and not proposta:
        st.warning("Revise os impedimentos nos dias escolhidos. A origem precisa manter o efetivo mínimo e as funções obrigatórias.")
    if st.button("Revisar remanejamento", type="primary", disabled=not proposta, key="remanejamento_revisar"):
        st.session_state["remanejamento_previa"] = (chave, pessoa, tabela, proposta)
    previa = st.session_state.get("remanejamento_previa")
    if previa and previa[0] == chave and previa[1] == pessoa:
        _confirmar(colaboradores[pessoa], obras[origem.codigo], obras[destino.codigo], previa[2], previa[3], salvar)
