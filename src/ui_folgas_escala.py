"""Quadros semanais de folgas e arquivos da equipe selecionada."""

from datetime import date
from functools import partial
from html import escape

import streamlit as st

from src.exportacao_escala import folgas_pdf, folgas_xlsx
from src.folgas_semanais import SemanaFolgas
from src.ui_exportacao_escala import baixar_formatos_escala


def exibir_folgas_semanais(
    semanas: list[SemanaFolgas], equipe: str, inicio: date, fim: date, revisao: int,
) -> None:
    titulo = "Folgas por semana"
    periodo = f"{inicio:%d/%m/%Y} a {fim:%d/%m/%Y}"
    referencia = f"Revisão {revisao}" if revisao else "Escala de referência"
    subtitulo = f"{equipe} | {periodo} | {referencia}"
    st.caption(subtitulo)
    if (inicio.weekday(), fim.weekday()) != (0, 6):
        st.caption("As semanas incluem os dias dos meses vizinhos quando há escala disponível.")
    baixar_formatos_escala(
        "Baixar folgas do período", f"folgas_equipe_{inicio:%Y-%m-%d}", chave="escala_consulta_exportar",
        pdf=partial(folgas_pdf, semanas, titulo, subtitulo), xlsx=partial(folgas_xlsx, semanas, titulo, subtitulo),
    )
    for indice in range(0, len(semanas), 2):
        par = semanas[indice:indice + 2]
        colunas = st.columns(2, gap="small", wrap=True) if len(semanas) > 1 else [st.container()]
        for semana, coluna in zip(par, colunas):
            with coluna, st.container(border=True, gap="xsmall"):
                st.markdown(f"**{semana.titulo}**")
                if semana.nota:
                    st.caption(semana.nota)
                linhas = "".join(
                    f'<tr><th scope="row" style="text-align:left;padding:5px 8px 5px 0;vertical-align:top;'
                    f'border-top:1px solid #C7D5DE;width:34%">{escape(pessoa)}</th>'
                    f'<td style="padding:5px 0;vertical-align:top;border-top:1px solid #C7D5DE">{escape(folgas)}</td></tr>'
                    for pessoa, folgas in semana.linhas
                )
                st.html(f'<table aria-label="{escape(semana.titulo)}" style="width:100%;border-collapse:collapse;'
                        f'font-size:0.875rem;overflow-wrap:anywhere"><tbody>{linhas}</tbody></table>')
