"""Tela de escala 5x2 e impacto do divisor do salário-hora."""

from __future__ import annotations

from datetime import date, timedelta

import pandas as pd
import streamlit as st

from src.calendario_escala import classificar_dia
from src.escala_trabalho import (
    DIAS_SEMANA,
    MODELOS_ESCALA,
    REGRA_ANTERIOR,
    auditar_escala,
    calcular_hora_extra_50,
    calcular_salario_hora,
    gerar_escala_semanal,
    inicio_colaborador,
    obter_regra_jornada,
)
from src.configuracao import (
    CALENDARIO_ESCALA_PDF, DATA_INICIO_ESCALA_5X2, FONTES_OFICIAIS, MANUAL_ESCALA_PDF, PERIODO_FIM, PERIODO_INICIO,
)
from src.formatadores import moeda_br, numero_br
from src.pessoas_escala import aplicar_disponibilidade
from src.ui import cabecalho_pagina, carregar_base_ou_parar
from src.ui_ajustes_escala import aplicar_na_visualizacao, exibir_ajustes_escala
from src.ui_calendario_escala import calendario_local, destacar_linhas, exibir_orientacao, legenda_dias
from src.ui_exportacao_escala import baixar_escala
from src.ui_obras import exibir_escala_obras
from src.ui_periodo_escala import selecionar_periodo
from src.ui_pessoas_escala import exibir_pessoas_escala


cabecalho_pagina(
    "Escala de trabalho 5x2",
    "Cobertura semanal, folgas e mudança dos divisores 220 → 210 → 200",
    "JORNADA 2027–2028",
)
with st.container(horizontal=True, wrap=True):
    if MANUAL_ESCALA_PDF.is_file():
        st.download_button("Baixar manual da Escala 5x2 (PDF)", MANUAL_ESCALA_PDF.read_bytes(),
                           MANUAL_ESCALA_PDF.name, "application/pdf", icon=":material/download:", on_click="ignore")
    if CALENDARIO_ESCALA_PDF.is_file():
        st.download_button("Baixar feriados 2027–2028 (PDF)", CALENDARIO_ESCALA_PDF.read_bytes(),
                           CALENDARIO_ESCALA_PDF.name, "application/pdf", icon=":material/event:", on_click="ignore")
    locais = calendario_local()
st.warning(
    "Planejamento demonstrativo. Convenções coletivas, turnos especiais, intervalos, feriados, "
    "banco de horas e situações individuais exigem validação trabalhista.",
    icon="⚖️",
)
exibir_orientacao()
legenda_dias()
st.caption("Turnos de referência com início às 07:00 nas obras e às 08:00 no escritório. "
           "O horário de fim inclui 1 h de intervalo nas jornadas acima de 6 h deste cenário.")
base = carregar_base_ou_parar()
colaboradores = base["Colaboradores"].copy()
equipes = base["Equipes"]
mapa_equipes = dict(zip(equipes["equipe_id"], equipes["equipe"], strict=False))
equipes_gerais = equipes[equipes["equipe_id"].isin(colaboradores["equipe_id"])]

with st.container(border=True):
    with st.container(horizontal=True, wrap=True, vertical_alignment="bottom"):
        abas = ["Cobertura", "Escala individual", "Salário-hora"]
        if "Obras" in base:
            abas.append("Obras 7 dias")
        abas.extend(["Consultar escala", "Ajustar escala", "Pessoas e ocorrências"])
        modo = st.segmented_control(
            "Veja", abas,
            default="Cobertura", required=True, key="exibicao_escala",
        )
        if modo in {"Cobertura", "Escala individual"}:
            semana = selecionar_periodo("escala_geral", inicio=DATA_INICIO_ESCALA_5X2.replace(day=1))
            modelo = st.selectbox(
                "Modelo 5x2", MODELOS_ESCALA.keys(),
                format_func=lambda codigo: MODELOS_ESCALA[codigo].nome,
                key="modelo_escala",
                width=260,
            )
            equipe_id = st.selectbox(
                "Equipe geral", ["Todas", *equipes_gerais["equipe_id"]],
                format_func=lambda item: "Todas as equipes" if item == "Todas" else mapa_equipes[item],
                width=200,
            )
        if modo == "Obras 7 dias":
            semana = selecionar_periodo("escala_obras")
            obras = base["Obras"].set_index("obra_id")["obra"].to_dict()
            obra = st.selectbox("Canteiro", ["Todas", *obras], format_func=lambda c: obras.get(c, "As duas obras"),
                               key="escala_obra", width=285)

if modo in {"Ajustar escala", "Consultar escala"}:
    exibir_ajustes_escala(base, locais, consulta=modo == "Consultar escala")
elif modo == "Pessoas e ocorrências":
    exibir_pessoas_escala(base)
elif modo == "Obras 7 dias":
    exibir_escala_obras(base, semana, PERIODO_INICIO, PERIODO_FIM,
                       None if obra == "Todas" else obra, chave="guia_obras", feriados_locais=locais)
elif modo == "Salário-hora":
    with st.container(horizontal=True, wrap=True):
        with st.container(width=220):
            salario = st.number_input("Salário mensal preservado (R$)", min_value=0.0, value=4400.0, step=100.0)
        with st.container(width=205):
            referencia = st.date_input("Data para o cálculo", value=date(2027, 1, 1), format="DD/MM/YYYY", key="data_salario_hora")
    with st.container(horizontal=True, wrap=True):
        regra_calculo = obter_regra_jornada(referencia)
        st.metric("Divisor aplicável", regra_calculo.divisor_salario_hora)
        st.metric("Salário-hora", moeda_br(calcular_salario_hora(salario, referencia)))
        st.metric("Hora extra 50%", moeda_br(calcular_hora_extra_50(salario, referencia)))
    st.caption("O salário mensal é preservado na simulação. O divisor altera o valor-hora.")
else:
    inicio = semana - timedelta(days=semana.weekday())
    fim = inicio + timedelta(days=6)
    if equipe_id != "Todas":
        colaboradores = colaboradores[colaboradores["equipe_id"].eq(equipe_id)]
    escala = gerar_escala_semanal(colaboradores, inicio, modelo=modelo)
    inicios = {linha["colaborador_id"]: inicio_colaborador(linha, modelo) for linha in colaboradores.to_dict("records")}
    nominal = aplicar_na_visualizacao(escala, obras=False, modelo=modelo, inicios=inicios)
    auditoria = auditar_escala(nominal)
    escala = aplicar_disponibilidade(nominal, base, obras=False)
    regra_inicio = obter_regra_jornada(inicio)
    regra_fim = obter_regra_jornada(fim)
    transicao_na_semana = regra_inicio != regra_fim
    st.caption(f"{inicio:%d/%m/%Y} a {fim:%d/%m/%Y} · equipe e horários demonstrativos")
    if transicao_na_semana:
        st.info("A semana atravessa uma mudança de jornada. A grade aplica a referência de cada dia.")
    elif regra_fim == REGRA_ANTERIOR:
        st.caption("Referência histórica 6x1 com 8 h de segunda a sexta, 4 h no sábado e folga no domingo.")
    else:
        st.caption(MODELOS_ESCALA[modelo].descricao)

    horas_dia = int(regra_fim.horas_diarias_referencia * 60)
    conferidos = auditoria["status"].eq("Conforme").sum()
    pessoas = len(auditoria)
    with st.container(horizontal=True, wrap=True):
        st.metric("Jornada semanal de referência", f"{numero_br(regra_fim.horas_semanais)} h")
        if not transicao_na_semana and regra_fim != REGRA_ANTERIOR:
            st.metric("Horas líquidas por dia", f"{horas_dia // 60}h{horas_dia % 60:02d}")
        st.metric("Pessoas escaladas", pessoas)
        st.metric("Conferência do modelo", "Transição" if transicao_na_semana else f"{conferidos}/{pessoas}")

    if modo == "Cobertura":
        por_dia = pd.crosstab(escala["dia_semana"], escala["situacao"]).reindex(DIAS_SEMANA, fill_value=0)
        por_dia["Indisponíveis"] = por_dia.drop(columns=["Trabalho", "Folga remunerada"], errors="ignore").sum(axis=1)
        por_dia = por_dia.reindex(columns=["Trabalho", "Folga remunerada", "Indisponíveis"], fill_value=0)
        turmas = nominal.pivot_table(
            index="dia_semana", columns="turma", values="situacao",
            aggfunc=lambda dias: dias.iloc[0] if dias.nunique() == 1 else "Parcial", sort=True,
        ).reindex(DIAS_SEMANA).replace("Folga remunerada", "Folga")
        turmas = turmas.rename(columns=lambda turma: turma if turma == "Histórica" else f"Turma {turma}")
        horarios = escala.loc[escala["situacao"].eq("Trabalho")].groupby("dia_semana").agg(
            **{"Hora de início": ("hora_inicio", "min"), "Hora de fim": ("hora_fim", "max")},
        )
        grade = turmas.join(horarios).join(por_dia.rename(columns={"Trabalho": "Trabalham", "Folga remunerada": "Folgam"}))
        grade.index.name = "Dia"
        grade = grade.reset_index()
        datas = [inicio + timedelta(days=i) for i in range(7)]
        grade.insert(0, "Data", datas)
        grade.insert(2, "Tipo de dia", [classificar_dia(dia, locais)[1] for dia in datas])
        st.caption("As turmas mostram o ciclo 5x2. A contagem diária já considera afastamentos, férias e treinamento.")
        st.dataframe(destacar_linhas(grade, datas, locais), hide_index=True, placeholder="—",
                     column_config={"Data": st.column_config.DateColumn(format="DD/MM/YYYY"),
                                    "Hora de início": st.column_config.TextColumn(help="Primeira entrada do dia."),
                                    "Hora de fim": st.column_config.TextColumn(help="Última saída do dia.")},
                     alt="Dias de trabalho, folgas e cobertura por turma")
        baixar_escala("Baixar escala da semana", grade, f"cobertura_5x2_{inicio:%Y-%m-%d}", inicio, fim, locais,
                      chave="escala_cobertura", titulo="Cobertura semanal 5x2")
    else:
        campos = colaboradores.set_index("colaborador_id")
        escala = escala.assign(cargo=escala["colaborador_id"].map(campos.get("cargo", campos["funcao"])))
        escala["equipe"] = escala["equipe_id"].map(mapa_equipes)
        detalhe = escala[["data", "dia_semana", "nome_ficticio", "cargo", "equipe", "turma", "situacao",
                          "hora_inicio", "hora_fim", "horas_planejadas"]].copy()
        detalhe.insert(2, "Tipo de dia", [classificar_dia(dia.date(), locais)[1] for dia in detalhe["data"]])
        st.dataframe(
            destacar_linhas(detalhe, detalhe["data"], locais), hide_index=True, height=355, placeholder="—",
            column_config={
                "data": st.column_config.DateColumn("Data", format="DD/MM/YYYY"),
                "dia_semana": "Dia",
                "nome_ficticio": "Pessoa fictícia",
                "cargo": "Cargo",
                "equipe": "Equipe",
                "turma": "Turma",
                "situacao": "Escala",
                "hora_inicio": "Hora de início",
                "hora_fim": "Hora de fim",
                "horas_planejadas": st.column_config.NumberColumn("Horas líquidas", format="localized", step=0.1),
            },
            alt="Escala diária por pessoa e equipe",
        )
        tabela = detalhe.rename(columns={
            "data": "Data", "dia_semana": "Dia", "nome_ficticio": "Pessoa", "cargo": "Cargo", "equipe": "Equipe", "turma": "Turma",
            "situacao": "Escala", "hora_inicio": "Hora de início", "hora_fim": "Hora de fim",
            "horas_planejadas": "Horas líquidas",
        })
        baixar_escala("Baixar escala da semana", tabela, f"escala_5x2_{inicio:%Y-%m-%d}", inicio, fim, locais,
                      chave="escala_individual", titulo="Escala individual 5x2")

with st.expander("Vigências e fonte oficial"):
    st.markdown(
        "- Até 15/12/2026: referência 6x1, 44 h e divisor 220.\n"
        "- De 16/12/2026 a 15/12/2027: transição 5x2, 42 h e divisor 210.\n"
        "- Desde 16/12/2027: referência 5x2, 40 h e divisor 200."
    )
    st.link_button("Guia do Ministério do Trabalho e Emprego", FONTES_OFICIAIS["escala_5x2"])

