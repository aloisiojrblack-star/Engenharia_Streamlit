"""Controles, prévia e downloads do fechamento mensal da Diretoria."""

from datetime import date
from functools import partial

import altair as alt
import pandas as pd
import streamlit as st

from src.apresentacao_diretoria import (
    INDICADORES, REFERENCIAS, REVISAO_REFERENCIAS, fechar_mes, formatar_valor, rotulo_mes,
)
from src.configuracao import PERIODO_FIM, PERIODO_INICIO
from src.exportacao_apresentacao import exportar_apresentacao_pdf, exportar_apresentacao_pptx


def exibir_apresentacao_diretoria(base: dict[str, pd.DataFrame]) -> None:
    st.subheader("Apresentação mensal")
    meses = list(pd.period_range(PERIODO_INICIO, PERIODO_FIM, freq="M")[::-1])
    with st.container(horizontal=True, wrap=True, vertical_alignment="bottom", gap="small"):
        mes = st.selectbox("Mês de fechamento", meses, format_func=rotulo_mes, width=248,
                           key="apresentacao_mes", persist_state="page")
        formato = st.segmented_control("Formato do arquivo", ["PDF", "PowerPoint"], default="PDF",
                                       required=True, key="apresentacao_formato", persist_state="page")
        fechamento = fechar_mes(base, mes)
        if formato == "PDF":
            gerar, extensao, mime = exportar_apresentacao_pdf, "pdf", "application/pdf"
        else:
            gerar, extensao, mime = exportar_apresentacao_pptx, "pptx", "application/vnd.openxmlformats-officedocument.presentationml.presentation"
        st.download_button(f"Baixar apresentação ({extensao.upper()})", data=partial(gerar, fechamento),
                           file_name=f"fechamento_diretoria_{mes}.{extensao}", mime=mime,
                           icon=":material/download:", on_click="ignore", key="apresentacao_baixar")

    st.markdown(f"**{fechamento.resumo}**")
    visao = st.segmented_control("Ver no fechamento", ["Indicadores", "Tendências", "Decisões"],
                                  default="Indicadores", required=True, key="apresentacao_visao", persist_state="page")
    if visao == "Indicadores":
        tabela = pd.DataFrame([{
            "Indicador": INDICADORES[item.chave].nome,
            "Mês atual": formatar_valor(item.chave, item.atual),
            "Mês anterior": formatar_valor(item.chave, item.anterior),
            "Variação": item.variacao_formatada,
            "Leitura": item.leitura,
        } for item in fechamento.comparacoes])
        st.dataframe(tabela, hide_index=True, height=390, alt="Dez indicadores do fechamento mensal")
    elif visao == "Tendências":
        chave = st.selectbox("Indicador no gráfico", list(INDICADORES), format_func=lambda codigo: INDICADORES[codigo].nome,
                             width=280, key="apresentacao_indicador")
        dados = pd.DataFrame([{"Mês": periodo.strftime("%m/%Y"), "Valor": valores[chave],
                               "Exibição": formatar_valor(chave, valores[chave]), "Atual": periodo == mes}
                              for periodo, valores in fechamento.historico.items()])
        unidade = INDICADORES[chave].unidade
        eixo = alt.Y("Valor:Q", title=INDICADORES[chave].nome, axis=alt.Axis(format=".0%" if unidade == "%" else "~s"))
        grafico = alt.Chart(dados).mark_bar(size=49, cornerRadiusEnd=3).encode(
            x=alt.X("Mês:N", sort=dados["Mês"].tolist(), title=None, axis=alt.Axis(labelAngle=0)), y=eixo,
            color=alt.Color("Atual:N", scale=alt.Scale(domain=[False, True], range=["#8FB3B9", "#096E66"]), legend=None),
            tooltip=["Mês", alt.Tooltip("Exibição:N", title="Valor")],
        ).properties(height=275)
        st.altair_chart(grafico, alt=f"Evolução mensal de {INDICADORES[chave].nome}")
        st.caption("  ·  ".join(f"{periodo} {valor}" for periodo, valor in dados[["Mês", "Exibição"]].itertuples(index=False, name=None)))
    else:
        if not fechamento.prioridades:
            st.info("Nenhuma piora comparável sinalizada neste fechamento.")
        for item in fechamento.prioridades[:3]:
            indicador = INDICADORES[item.chave]
            with st.container(border=True):
                st.markdown(f"**{indicador.nome}** · {item.leitura} · {item.variacao_formatada}")
                st.caption(f"Área responsável sugerida · {indicador.area}")
                st.write(indicador.acao)

    with st.expander("Como os indicadores são comparados"):
        st.write("Os cálculos consideram meses completos da base fictícia. As taxas variam em pontos percentuais. "
                 "Nos demais indicadores, a variação é percentual. Base zero indica ausência de denominador comparável.")
        for indicador in INDICADORES.values():
            limite = f" Sinal de piora a partir de {indicador.limite_formatado} de variação adversa." if indicador.limite else ""
            st.markdown(f"**{indicador.nome}** · {indicador.definicao}{limite}")
        st.caption(f"Referências do formato revisadas em {REVISAO_REFERENCIAS:%d/%m/%Y}.")
        if (date.today() - REVISAO_REFERENCIAS).days >= 90:
            st.caption("A revisão das referências completou 90 dias.")
        for rotulo, url in REFERENCIAS:
            st.markdown(f"[{rotulo}]({url})")
