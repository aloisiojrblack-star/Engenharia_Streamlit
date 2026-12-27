"""Apresentação compacta da escala de obras, compartilhada por duas páginas."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Mapping

import pandas as pd
import streamlit as st

from src.configuracao import FONTES_OFICIAIS
from src.escala_trabalho import DIAS_SEMANA
from src.parte4_obras import cobertura_diaria_obras, gerar_escala_obras
from src.ui import csv_para_download
from src.ui_ajustes_escala import aplicar_na_visualizacao


def exibir_escala_obras(
    base: Mapping[str, pd.DataFrame], semana: date, inicio: date, fim: date,
    obra_id: str | None = None, *, chave: str,
) -> None:
    """Mostra a semana selecionada dentro do intervalo disponível."""

    segunda = semana - timedelta(days=semana.weekday())
    escala = gerar_escala_obras(base, max(segunda, inicio), min(segunda + timedelta(days=6), fim), obra_id)
    if escala.empty:
        st.info("Não há equipes de obra escaladas nesta semana.")
        return
    escala = aplicar_na_visualizacao(escala, obras=True)
    escala = escala.merge(base["Equipes"][["equipe_id", "equipe"]], on="equipe_id", validate="many_to_one")
    escala["canteiro"] = escala["obra_id"].map(base["Obras"].set_index("obra_id")["unidade"])
    cobertura = cobertura_diaria_obras(escala)
    domingo = cobertura[cobertura["dia"].eq("Domingo")]
    with st.container(horizontal=True, wrap=True):
        st.metric("Obras com escala", escala["obra_id"].nunique(), border=True)
        st.metric("Mínimo diário por obra", int(cobertura["pessoas_trabalho"].min()), border=True)
        st.metric("Pessoas escaladas no domingo", int(domingo["pessoas_trabalho"].sum()) if not domingo.empty else "—", border=True)
    with st.container(horizontal=True, wrap=True, vertical_alignment="bottom"):
        modo = st.segmented_control("Detalhamento", ["Por turma", "Por pessoa"], default="Por turma",
                                   required=True, key=f"{chave}_nivel")
        st.download_button("Baixar escala da semana", csv_para_download(escala), "escala_obras.csv", "text/csv",
                           icon=":material/download:", key=f"{chave}_csv")
    indice = ["canteiro", "equipe", "turma"]
    if modo == "Por pessoa":
        indice += ["nome_ficticio", "funcao"]
    grade = escala.pivot_table(index=indice, columns="dia", values="situacao",
                               aggfunc=lambda dias: dias.iloc[0] if dias.nunique() == 1 else "Parcial")
    grade = grade.reindex(columns=DIAS_SEMANA).reset_index()
    st.dataframe(
        grade, hide_index=True, height=305 if modo == "Por pessoa" else "auto",
        column_config={"canteiro": "Canteiro", "equipe": "Equipe", "turma": "Turma",
                       "nome_ficticio": "Pessoa fictícia", "funcao": "Função"},
        alt="Trabalho e folgas nas duas obras por dia da semana",
    )
    st.caption(
        f"Semana de {segunda:%d/%m/%Y} · 5 dias de 8 h líquidas por pessoa e 2 folgas. "
        "A cobertura 7 dias corresponde a um turno diário. Consulte Por pessoa para conferir trocas confirmadas."
    )
    with st.popover("Premissas do domingo", icon=":material/info:"):
        st.write("Cenário de planejamento. A aplicação real depende de autorização aplicável, "
                 "instrumentos coletivos, descansos, intervalos e regras locais.")
        st.link_button("Consultar orientações do MTE", FONTES_OFICIAIS["escala_5x2"])
