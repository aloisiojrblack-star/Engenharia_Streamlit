"""Comparação visual de competências mensais em Finanças e Rentabilidade."""

import altair as alt
import streamlit as st

from src.formatadores import moeda_br, numero_br, percentual_br
from src.parte9_financas import INDICADORES_ANUAIS, comparar_anos_financeiros
from src.ui import csv_para_download


MESES = ("Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez")


def exibir_comparacao_financeira(base, **filtros) -> None:
    with st.container(horizontal=True, wrap=True, vertical_alignment="bottom", gap="xsmall"):
        medida = st.selectbox("Indicador", list(INDICADORES_ANUAIS), format_func=INDICADORES_ANUAIS.get,
                              width=270, key="parte9_indicador_anual")
        modo = st.segmented_control("Comparar", ["Valores dos anos", "Variações", "Registros"],
                                    default="Valores dos anos", required=True, key="parte9_vista_anual")
    st.caption("Meses completos por competência, com os mesmos filtros nos dois anos. "
               "Para custos, a classificação indica melhora quando o valor diminui.")
    dados = comparar_anos_financeiros(base, **filtros).loc[lambda d: d["indicador"].eq(medida)].copy()
    dados["mes_nome"] = dados["mes"].map(dict(enumerate(MESES, 1)))
    percentual = medida == "margem_pct"
    formata = percentual_br if percentual else moeda_br
    formata_delta = (lambda v: f"{numero_br(v, 2)} p.p.") if percentual else moeda_br
    unidade = "%" if percentual else "R$"
    delta_unidade = "p.p." if percentual else "R$"

    with st.container(horizontal=True, wrap=True, gap="xsmall"):
        for situacao in ("Melhorou", "Piorou", "Estável", "Sem base"):
            quantidade = dados["situacao"].eq(situacao).sum()
            if situacao != "Sem base" or quantidade:
                st.metric(situacao, f"{quantidade} {'mês' if quantidade == 1 else 'meses'}", border=True, width=145)

    if modo == "Registros":
        colunas = ["mes_nome", "valor_2027", "valor_2028", "variacao", "situacao"]
        if not percentual:
            colunas.insert(-1, "variacao_pct")
        rotulos = {"mes_nome": "Mês", "valor_2027": f"2027 ({unidade})", "valor_2028": f"2028 ({unidade})",
                   "variacao": f"Variação ({delta_unidade})", "variacao_pct": "Variação relativa (%)",
                   "situacao": "Resultado"}
        registros = dados[colunas].rename(columns=rotulos)
        estilo = registros.style.format({rotulos["valor_2027"]: formata, rotulos["valor_2028"]: formata,
                                         rotulos["variacao"]: formata_delta, rotulos["variacao_pct"]: percentual_br}, na_rep="—")
        st.dataframe(estilo, hide_index=True, height=340, alt="Valores de 2027 e 2028 e classificação por mês")
        st.download_button("Baixar comparação mensal", csv_para_download(registros), "comparacao_2027_2028.csv", "text/csv")
        return

    dados["anterior_texto"] = dados["valor_2027"].map(formata, na_action="ignore").fillna("—")
    dados["atual_texto"] = dados["valor_2028"].map(formata, na_action="ignore").fillna("—")
    dados["delta_texto"] = dados["variacao"].map(formata_delta, na_action="ignore").fillna("—")
    dica = [alt.Tooltip("mes_nome:N", title="Mês"), alt.Tooltip("anterior_texto:N", title="2027"),
            alt.Tooltip("atual_texto:N", title="2028"), alt.Tooltip("delta_texto:N", title="Variação"),
            alt.Tooltip("situacao:N", title="Resultado")]
    meses = alt.X("mes_nome:N", title=None, sort=list(MESES), axis=alt.Axis(labelAngle=0, labelOverlap="greedy"))
    legenda = alt.Legend(orient="bottom", title=None)

    if modo == "Variações":
        grafico = alt.Chart(dados).mark_bar(cornerRadius=2).encode(
            x=meses, y=alt.Y("variacao:Q", title=delta_unidade, axis=alt.Axis(format="~s")), tooltip=dica,
            color=alt.Color("situacao:N", legend=legenda, scale=alt.Scale(
                domain=["Melhorou", "Piorou", "Estável", "Sem base"], range=["#0F766E", "#B91C1C", "#64748B", "#94A3B8"],
            )),
        )
    else:
        longo = dados.melt(id_vars=["mes_nome", "anterior_texto", "atual_texto", "delta_texto", "situacao"],
                           value_vars=["valor_2027", "valor_2028"], var_name="ano", value_name="valor")
        longo["ano"] = longo["ano"].str[-4:]
        grafico = alt.Chart(longo).mark_bar(cornerRadius=2).encode(
            x=meses, xOffset="ano:N",
            y=alt.Y("valor:Q", title=unidade, axis=alt.Axis(format=".0%" if percentual else "~s")), tooltip=dica,
            color=alt.Color("ano:N", legend=legenda, scale=alt.Scale(domain=["2027", "2028"], range=["#456986", "#0F766E"])),
        )
    titulo = f"{INDICADORES_ANUAIS[medida]} · {modo}"
    st.altair_chart(grafico.properties(title=titulo, height=270), alt=titulo)
