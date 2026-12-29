"""Edição e confirmação de um plantão na Escala 5x2."""

from collections.abc import Callable
from datetime import date, timedelta
from sqlite3 import Error as ErroSQLite

import pandas as pd
import streamlit as st

from src.ajustes_escala import FERIADO, PLANTAO
from src.armazenamento_escala import RevisaoDesatualizada
from src.calendario_escala import classificar_dia
from src.plantoes_feriados import DOBRA, FOLGA_COMPENSATORIA, Plantao, Plantoes, validar_plantoes


def _descricao(plantao: Plantao | None) -> str:
    if plantao is None:
        return FERIADO
    extra = f" em {plantao.compensacao:%d/%m/%Y}" if plantao.compensacao else ""
    banco = f" · Banco de horas {plantao.referencia_banco}" if plantao.referencia_banco else ""
    return f"{PLANTAO} · {plantao.tratamento}{extra}{banco}"


@st.dialog("Confirmar plantão em feriado", width="medium", dismissible=False)
def _confirmar(dia: date, nomes: dict, atual: Plantoes, propostas: Plantoes, salvar: Callable[[Plantoes], None]) -> None:
    registros = [{"Pessoa": nome, "Como era": _descricao(atual.get((pessoa, dia))),
                  "Como fica": _descricao(propostas.get((pessoa, dia)))}
                 for pessoa, nome in nomes.items() if atual.get((pessoa, dia)) != propostas.get((pessoa, dia))]
    st.caption(f"Escala de {dia:%d/%m/%Y}")
    st.dataframe(pd.DataFrame(registros), hide_index=True, alt="Plantão atual e proposto")
    with st.container(horizontal=True, wrap=True):
        if st.button("Voltar sem salvar", key="plantao_voltar"):
            st.session_state.pop("plantao_previa", None)
            st.rerun()
        if st.button("Confirmar e salvar", type="primary", key="plantao_salvar"):
            try:
                salvar(propostas)
            except RevisaoDesatualizada as erro:
                st.warning(str(erro))
            except (OSError, ErroSQLite, ValueError):
                st.error("Falha ao salvar o plantão. Confira a revisão e tente novamente.")
            else:
                st.session_state.pop("plantao_previa", None)
                st.session_state["escala_ajuste_salvo"] = True
                st.rerun()


def exibir_plantoes(
    grade: pd.DataFrame, nomes: dict, atual: Plantoes, ocorrencias: dict, locais: dict, salvar: Callable[[Plantoes], None],
    *, escopo: str, cota: int, consecutivos: int, minimo: int, funcoes: dict | None,
) -> None:
    st.caption("O feriado encerra o expediente por padrão. Inclua um plantão somente após conferir a autorização, a norma coletiva e os descansos.")
    feriados = [dia for dia in grade.index if classificar_dia(dia, locais)[0] == "feriado"]
    if not feriados:
        st.info("A equipe não tem feriado confirmado no calendário disponível.")
        return
    dia = st.selectbox("Feriado", feriados, width=390, key=f"plantao_data_{escopo}",
                       format_func=lambda d: f"{d:%d/%m/%Y} · {classificar_dia(d, locais)[1]}")
    pessoas = [pessoa for pessoa in nomes if grade.at[dia, pessoa] and (pessoa, dia) not in ocorrencias]
    vigentes = [pessoa for pessoa, data in atual if data == dia]
    if vigentes:
        st.caption("Plantão vigente · " + " | ".join(f"{nomes[p]} · {_descricao(atual[p, dia])}" for p in vigentes))
    propostas = {chave: plantao for chave, plantao in atual.items() if chave[1] != dia}
    primeiro = atual.get((vigentes[0], dia)) if vigentes else None
    ocupadas = {(pessoa, plantao.compensacao) for (pessoa, _), plantao in propostas.items() if plantao.compensacao}
    opcoes = [data for data in grade.loc[dia + timedelta(days=1):].index
              if classificar_dia(data, locais)[0] != "feriado" and any(
                  grade.at[data, p] and (p, data) not in ocorrencias and (p, data) not in ocupadas for p in pessoas)]
    with st.form(f"plantao_form_{escopo}_{dia}", border=False):
        escolher_pessoas = st.pills if len(pessoas) <= 8 else st.multiselect
        modo_selecao = {"selection_mode": "multi"} if escolher_pessoas == st.pills else {}
        selecionadas = escolher_pessoas(
            "Colaboradores do plantão", pessoas, format_func=nomes.get,
            default=[p for p in vigentes if p in pessoas], key=f"plantao_pessoas_{escopo}_{dia}",
            help="A lista traz quem tem jornada normal no dia e está disponível. Os demais descansos são preservados.",
            **modo_selecao,
        )
        with st.container(horizontal=True, wrap=True, vertical_alignment="bottom"):
            tratamentos = (DOBRA, FOLGA_COMPENSATORIA)
            tratamento = st.selectbox("Tratamento do feriado", tratamentos, width=242,
                                       index=tratamentos.index(primeiro.tratamento) if primeiro else 0,
                                       key=f"plantao_tratamento_{escopo}_{dia}")
            fundamento = st.text_input("Referência da autorização ou norma coletiva", max_chars=140, width=360,
                                        value=primeiro.fundamento if primeiro else "", key=f"plantao_fundamento_{escopo}_{dia}",
                                        help="Identifique o ato, acordo ou convenção aplicável ao plantão. Use dados fictícios na demonstração.")
        with st.container(horizontal=True, wrap=True, vertical_alignment="bottom"):
            antiga = primeiro.compensacao if primeiro else None
            compensacao = st.selectbox("Dia da folga compensatória", opcoes, width=240,
                                        format_func=lambda d: d.strftime("%d/%m/%Y"),
                                        index=opcoes.index(antiga) if antiga in opcoes else None,
                                        key=f"plantao_compensacao_{escopo}_{dia}",
                                        help="Preencha somente para folga compensatória, no prazo previsto pela regra aplicável.")
            banco = st.text_input("Referência do banco de horas, se aplicável", max_chars=100, width=340,
                                  value=primeiro.referencia_banco if primeiro else "", key=f"plantao_banco_{escopo}_{dia}",
                                  help="A referência do instrumento válido acompanha a folga e não lança horas na folha.").strip()
        st.caption("Para cancelar o plantão, retire todos os nomes e revise o retorno ao feriado sem expediente.")
        revisar = st.form_submit_button("Revisar plantão", type="primary", key="plantao_revisar")
    if selecionadas:
        propostas.update({(pessoa, dia): Plantao(tratamento, fundamento.strip(), compensacao, banco) for pessoa in selecionadas})
    chave_previa = escopo, dia
    if revisar and propostas == atual:
        st.info("A proposta corresponde à escala vigente do feriado.")
    elif revisar:
        erros = validar_plantoes(grade, dia, nomes, propostas, ocorrencias, locais, cota=cota, consecutivos=consecutivos,
                                minimo=minimo, funcoes=funcoes)
        if erros:
            for erro in erros:
                st.warning(erro)
        else:
            st.session_state["plantao_previa"] = (chave_previa, propostas)
    previa = st.session_state.get("plantao_previa")
    if previa and previa[0] == chave_previa:
        _confirmar(dia, nomes, atual, previa[1], salvar)
