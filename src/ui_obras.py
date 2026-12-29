"""Apresentação compacta da escala de obras, compartilhada por duas páginas."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Mapping

import pandas as pd
import streamlit as st

from src.ajustes_escala import APOIO, PLANTAO, TRABALHO
from src.calendario_escala import classificar_dia, rotulo_data
from src.configuracao import FONTES_OFICIAIS
from src.escala_trabalho import DIAS_SEMANA, INICIO_OBRA, calcular_horarios, horas_liquidas_previstas
from src.parte4_obras import cobertura_diaria_obras, gerar_escala_obras
from src.pessoas_escala import aplicar_disponibilidade
from src.remanejamento_escala import projetar_remanejamentos
from src.ui_exportacao_escala import baixar_escala
from src.ui_ajustes_escala import aplicar_na_visualizacao, plantoes_na_visualizacao, remanejamentos_na_visualizacao
from src.ui_calendario_escala import destacar_colunas, exibir_grade, informar_feriados


def exibir_escala_obras(
    base: Mapping[str, pd.DataFrame], semana: date, inicio: date, fim: date,
    obra_id: str | None = None, *, chave: str, feriados_locais: dict[date, str] | None = None,
) -> None:
    """Mostra a semana selecionada dentro do intervalo disponível."""

    segunda = semana - timedelta(days=semana.weekday())
    escala = gerar_escala_obras(base, max(segunda, inicio), min(segunda + timedelta(days=6), fim), obra_id, equilibrar=True)
    if escala.empty:
        st.info("Não há equipes de obra escaladas nesta semana.")
        return
    locais = feriados_locais or {}
    escala = aplicar_na_visualizacao(escala, obras=True, base=base)
    plantoes = plantoes_na_visualizacao(escala, obras=True)
    escala = aplicar_disponibilidade(escala, base, obras=True, locais=locais, plantoes=plantoes)
    membros = base["Membros_Obras"].set_index("membro_id")
    escala = projetar_remanejamentos(escala, membros, remanejamentos_na_visualizacao(escala), locais)
    escala["cargo"] = escala["membro_id"].map(membros.get("cargo", membros["funcao"]))
    escala = escala.merge(base["Equipes"][["equipe_id", "equipe"]], on="equipe_id", validate="many_to_one")
    escala["canteiro"] = escala["obra_id"].map(base["Obras"].set_index("obra_id")["unidade"])
    escala["tipo_dia"] = escala["data"].map(lambda dia: classificar_dia(dia.date(), locais)[1])
    cobertura = cobertura_diaria_obras(escala)
    domingo = cobertura[cobertura["dia"].eq("Domingo")]
    efetivo = cobertura["obra_id"].map(base["Obras"].set_index("obra_id")["efetivo_minimo"])
    abaixo = cobertura["pessoas_trabalho"].lt(efetivo)
    trabalhando = escala["situacao"].isin({TRABALHO, PLANTAO, APOIO})
    funcoes_ativas = escala[trabalhando].groupby(["obra_id", "data"])["funcao"].nunique()
    funcoes_exigidas = membros.groupby("obra_id")["funcao"].nunique()
    falta_funcao = funcoes_ativas.reindex(pd.MultiIndex.from_frame(cobertura[["obra_id", "data"]]), fill_value=0).to_numpy() < (
        cobertura["obra_id"].map(funcoes_exigidas).to_numpy()
    )
    expediente_normal = cobertura["data"].map(lambda dia: classificar_dia(dia.date(), locais)[0] != "feriado")
    pendencias = cobertura.loc[expediente_normal & (abaixo | falta_funcao), "data"].drop_duplicates().sort_values()
    if not pendencias.empty:
        datas_pendentes = ", ".join(pendencias.dt.strftime("%d/%m"))
        st.warning(f"Cobertura ou função insuficiente em {datas_pendentes}. Confira a escala por pessoa.")
    with st.container(horizontal=True, wrap=True):
        st.metric("Obras com escala", escala["obra_id"].nunique(), border=True)
        minimo_normal = cobertura.loc[expediente_normal, "pessoas_trabalho"]
        st.metric("Mínimo em dia normal", int(minimo_normal.min()) if not minimo_normal.empty else "—", border=True)
        st.metric("Pessoas escaladas no domingo", int(domingo["pessoas_trabalho"].sum()) if not domingo.empty else "—", border=True)
    with st.container(horizontal=True, wrap=True, vertical_alignment="bottom"):
        modo = st.segmented_control("Detalhamento", ["Por turma", "Por pessoa"], default="Por turma",
                                   required=True, key=f"{chave}_nivel")
        colunas = {
            "data": "Data", "dia": "Dia", "canteiro": "Canteiro", "equipe": "Equipe", "turma": "Turma",
            "nome_ficticio": "Pessoa", "cargo": "Cargo", "funcao": "Função", "situacao": "Escala", "hora_inicio": "Hora de início", "hora_fim": "Hora de fim",
            "horas_liquidas": "Horas líquidas", "tipo_dia": "Tipo de dia",
        }
        tabela = escala[list(colunas)].rename(columns=colunas)
        baixar_escala("Baixar escala da semana", tabela, f"escala_obras_{segunda:%Y-%m-%d}",
                      escala["data"].min().date(), escala["data"].max().date(), locais,
                      chave=chave, titulo="Escala semanal dos canteiros")
    indice = ["canteiro", "equipe", "turma"]
    if modo == "Por pessoa":
        indice += ["nome_ficticio", "cargo", "funcao"]
    grade = escala.pivot_table(index=indice, columns="dia", values="situacao",
                               aggfunc=lambda dias: dias.iloc[0] if dias.nunique() == 1 else "Parcial")
    horarios = escala.loc[trabalhando].groupby(indice).agg(
        hora_inicio=("hora_inicio", "min"), hora_fim=("hora_fim", lambda valores: " / ".join(sorted(valores.unique()))),
    )
    grade = horarios.reindex(grade.index).join(grade.reindex(columns=DIAS_SEMANA)).reset_index()
    datas = {dia: segunda + timedelta(days=i) for i, dia in enumerate(DIAS_SEMANA)}
    rotulos = {dia: rotulo_data(data, locais) for dia, data in datas.items()}
    duracoes = {dia: horas_liquidas_previstas(data) for dia, data in datas.items()}
    if len(set(duracoes.values())) == 1:
        horas = next(iter(duracoes.values()))
        inteiras, minutos = divmod(round(horas * 60), 60)
        duracao = f"{inteiras}h{minutos:02d}" if minutos else f"{inteiras} h"
        entrada, saida = calcular_horarios(INICIO_OBRA, horas)
        jornada = f"5 dias de {duracao} líquidas e 2 folgas por pessoa. Turno das {entrada} às {saida}."
    else:
        for dia, horas in duracoes.items():
            entrada, saida = calcular_horarios(INICIO_OBRA, horas)
            rotulos[dia] += f" · {entrada}–{saida}"
        jornada = "A jornada muda nesta semana. Os cabeçalhos mostram o turno aplicável a cada dia."
    identidade = {"canteiro": "Canteiro", "equipe": "Equipe", "turma": "Turma", "nome_ficticio": "Pessoa fictícia", "cargo": "Cargo",
                  "funcao": "Função", "hora_inicio": "Hora de início", "hora_fim": "Hora de fim"}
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
    st.caption(f"Semana de {segunda:%d/%m/%Y} · Referência do ciclo. {jornada} Os horários incluem 1 h de intervalo. "
               "O expediente em feriado exige plantão confirmado.")
    with st.popover("Premissas do domingo", icon=":material/info:"):
        st.write("Cenário de planejamento. A aplicação real depende de autorização aplicável, "
                 "instrumentos coletivos, descansos, intervalos e regras locais.")
        st.link_button("Consultar orientações do MTE", FONTES_OFICIAIS["escala_5x2"])
