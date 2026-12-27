"""Apresentação compacta da escala de obras, compartilhada por duas páginas."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Mapping

import pandas as pd
import streamlit as st

from src.calendario_escala import classificar_dia, rotulo_data
from src.configuracao import FONTES_OFICIAIS
from src.escala_trabalho import DIAS_SEMANA
from src.parte4_obras import cobertura_diaria_obras, gerar_escala_obras
from src.ui import csv_para_download
from src.ui_ajustes_escala import aplicar_na_visualizacao
from src.ui_calendario_escala import destacar_colunas, exibir_grade, informar_feriados


def exibir_escala_obras(
    base: Mapping[str, pd.DataFrame], semana: date, inicio: date, fim: date,
    obra_id: str | None = None, *, chave: str, feriados_locais: dict[date, str] | None = None,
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
    locais = feriados_locais or {}
    escala["tipo_dia"] = escala["data"].map(lambda dia: classificar_dia(dia.date(), locais)[1])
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
    datas = {dia: segunda + timedelta(days=i) for i, dia in enumerate(DIAS_SEMANA)}
    rotulos = {dia: rotulo_data(data, locais) for dia, data in datas.items()}
    identidade = {"canteiro": "Canteiro", "equipe": "Equipe", "turma": "Turma",
                  "nome_ficticio": "Pessoa fictícia", "funcao": "Função"}
    descricao = "Trabalho e folgas nas obras por dia da semana"
    if feriados_locais is not None:
        informar_feriados(datas.values(), locais)
        destaque = destacar_colunas(grade.rename(columns=identidade | rotulos),
                                     {rotulos[dia]: data for dia, data in datas.items()}, locais)
        exibir_grade(destaque, altura=305, descricao=descricao)
    else:
        config_dias = {dia: st.column_config.TextColumn(rotulos[dia], help=classificar_dia(data, locais)[1] or None)
                       for dia, data in datas.items()}
        st.dataframe(destacar_colunas(grade, datas, locais), hide_index=True, height=305 if modo == "Por pessoa" else "auto",
                     column_config=identidade | config_dias, alt=descricao)
    st.caption(
        f"Semana de {segunda:%d/%m/%Y} · 5 dias de 8 h líquidas por pessoa e 2 folgas. "
        "A cobertura 7 dias corresponde a um turno diário. Consulte Por pessoa para conferir trocas confirmadas."
    )
    with st.popover("Premissas do domingo", icon=":material/info:"):
        st.write("Cenário de planejamento. A aplicação real depende de autorização aplicável, "
                 "instrumentos coletivos, descansos, intervalos e regras locais.")
        st.link_button("Consultar orientações do MTE", FONTES_OFICIAIS["escala_5x2"])
