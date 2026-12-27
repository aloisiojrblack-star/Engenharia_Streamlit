"""Parte 2 — dashboard compacto para os prompts P011 a P020."""

from __future__ import annotations

from datetime import datetime

import altair as alt
import pandas as pd
import streamlit as st

from src.configuracao import ARQUIVO_BASE_DEMO
from src.parte2_manutencao import ETAPAS_PARTE_2, construir_etapa_parte2
from src.ui import LARGURA_FILTRO_PRINCIPAL, ROTULOS_REGISTROS, carregar_base_ou_parar, csv_para_download, rotulo_registro


st.title("OS e Manutenção Industrial", icon=":material/precision_manufacturing:")
st.caption(
    "Prompts 11–20 · dados fictícios · backlog, preventiva, confiabilidade, custo e eficácia."
)

base = carregar_base_ou_parar()
ordens = base["Ordens_Servico"]
data_minima = pd.to_datetime(ordens["data_abertura"]).min().date()
data_maxima = pd.to_datetime(ordens["data_abertura"]).max().date()
mapa_etapas = {etapa.codigo: etapa for etapa in ETAPAS_PARTE_2}

with st.container(
    horizontal=True,
    wrap=True,
    vertical_alignment="bottom",
    gap="xsmall",
    key="parte2_barra_filtros",
):
    codigo = st.selectbox(
        "Etapa",
        options=list(mapa_etapas),
        format_func=lambda item: f"{item} · {mapa_etapas[item].titulo}",
        key="parte2_etapa",
        width=LARGURA_FILTRO_PRINCIPAL,
    )
    periodo = st.date_input(
        "Período",
        value=(data_minima, data_maxima),
        min_value=data_minima,
        max_value=data_maxima,
        format="DD/MM/YYYY",
        key="parte2_periodo",
        width=LARGURA_FILTRO_PRINCIPAL,
    )
    janela_reincidencia = 30
    if codigo == "P020":
        janela_reincidencia = st.number_input(
            "Janela de retorno (dias)",
            min_value=1,
            max_value=180,
            value=30,
            step=5,
            key="parte2_janela_reincidencia",
            width=190,
        )
    exibicao = st.segmented_control(
        "Exibição",
        options=["Gráfico", "Registros"],
        default="Gráfico",
        required=True,
        key="parte2_exibicao",
        width="content",
    )

if not isinstance(periodo, tuple) or len(periodo) != 2:
    st.warning("Selecione a data inicial e a data final.", icon=":material/date_range:")
    st.stop()

inicio, fim = periodo
resultado = construir_etapa_parte2(
    base,
    codigo,
    inicio,
    fim,
    janela_reincidencia_dias=int(janela_reincidencia),
)
etapa = resultado["etapa"]

with st.container(horizontal=True, wrap=True, vertical_alignment="center", gap="xsmall"):
    st.badge(etapa.codigo, icon=":material/view_timeline:", color="blue")
    st.markdown(f"**{etapa.titulo}** — {etapa.objetivo}")
    with st.popover("Premissas", icon=":material/info:"):
        st.markdown(resultado["nota"])
        st.caption(f"Fontes internas: {resultado['fontes']}")
        st.caption("Dados integralmente fictícios; valide definições e cadastros antes de uso real.")

with st.container(
    horizontal=True,
    wrap=True,
    vertical_alignment="distribute",
    gap="xsmall",
    key="parte2_metricas",
):
    for metrica in resultado["metricas"]:
        st.metric(
            metrica["rotulo"],
            metrica["valor"],
            delta=metrica["delta"],
            delta_color=metrica["delta_color"],
            help=metrica["ajuda"],
            icon=metrica["icone"],
            border=True,
            width=190,
            height="stretch",
            chart_data=metrica["tendencia"],
            chart_type="line",
        )

grafico = resultado["grafico"]
especificacao = resultado["especificacao_grafico"]

if exibicao == "Gráfico":
    with st.container(border=True, key="parte2_visual_principal"):
        if grafico.empty:
            st.info("Não há dados para o gráfico no período selecionado.", icon=":material/info:")
        else:
            campo_x = str(especificacao["x"])
            campo_y = str(especificacao["y"])
            campo_serie = str(especificacao["serie"])
            temporal = pd.api.types.is_datetime64_any_dtype(grafico[campo_x])
            tipo_x = "T" if temporal else "N"
            eixo_x = alt.X(
                f"{campo_x}:{tipo_x}",
                title=None,
                axis=alt.Axis(format="%b/%y") if temporal else alt.Axis(labelAngle=-24),
                sort=None if temporal else "-y",
            )
            formato_y = str(especificacao.get("formato_y", "~s"))
            eixo_y = alt.Y(
                f"{campo_y}:Q",
                title=str(especificacao["eixo_y"]),
                axis=alt.Axis(format=formato_y),
            )
            cor = alt.Color(f"{campo_serie}:N", title="Série")
            tooltip_x = (
                alt.Tooltip(f"{campo_x}:{tipo_x}", title="Período", format="%m/%Y")
                if temporal
                else alt.Tooltip(f"{campo_x}:{tipo_x}", title="Categoria")
            )
            tooltip = [
                tooltip_x,
                alt.Tooltip(f"{campo_serie}:N", title="Série"),
                alt.Tooltip(f"{campo_y}:Q", title="Valor", format=",.2f"),
            ]
            if especificacao["tipo"] == "linha":
                visual = alt.Chart(grafico).mark_line(point=True, strokeWidth=3).encode(
                    x=eixo_x, y=eixo_y, color=cor, tooltip=tooltip
                )
            else:
                visual = alt.Chart(grafico).mark_bar(
                    cornerRadiusTopLeft=3, cornerRadiusTopRight=3
                ).encode(
                    x=eixo_x,
                    y=eixo_y,
                    color=cor,
                    xOffset=alt.XOffset(f"{campo_serie}:N"),
                    tooltip=tooltip,
                )
            visual = visual.properties(height=330, title=str(especificacao["titulo"]))
            st.altair_chart(
                visual,
                width="stretch",
                alt=f"{etapa.titulo}: {especificacao['titulo']}",
            )
else:
    registros = resultado["registros"].copy()
    configuracao_colunas: dict[str, object] = {}
    for coluna in registros.columns:
        nome = rotulo_registro(coluna)
        if pd.api.types.is_datetime64_any_dtype(registros[coluna]):
            configuracao_colunas[coluna] = st.column_config.DatetimeColumn(
                nome, format="DD/MM/YYYY HH:mm"
            )
        elif coluna.endswith("_pct") or coluna in {"disponibilidade_pct"}:
            configuracao_colunas[coluna] = st.column_config.NumberColumn(nome, format="percent")
        elif any(chave in coluna for chave in ("custo", "valor")):
            configuracao_colunas[coluna] = st.column_config.NumberColumn(nome, format="R$ %.2f")
        elif any(chave in coluna for chave in ("horas", "mtbf", "mttr")):
            configuracao_colunas[coluna] = st.column_config.NumberColumn(nome, format="%.1f")
        elif coluna in ROTULOS_REGISTROS:
            configuracao_colunas[coluna] = st.column_config.Column(nome)

    evento = st.dataframe(
        registros,
        width="stretch",
        height=355,
        hide_index=True,
        column_config=configuracao_colunas,
        on_select="rerun",
        selection_mode="single-row",
        key=f"parte2_registros_{codigo}",
        alt=f"Registros que explicam os indicadores de {etapa.titulo}",
    )
    selecionadas = evento.selection.rows
    with st.container(horizontal=True, wrap=True, vertical_alignment="center", gap="xsmall"):
        st.download_button(
            "Baixar registros",
            data=csv_para_download(registros),
            file_name=f"{codigo.lower()}_registros.csv",
            mime="text/csv",
            icon=":material/download:",
        )
        if selecionadas:
            linha = registros.iloc[selecionadas[0]]
            with st.popover("Abrir registro selecionado", icon=":material/open_in_new:"):
                detalhe = pd.DataFrame(
                    {
                        "Campo": [rotulo_registro(coluna) for coluna in linha.index],
                        "Valor": [
                            valor.strftime("%d/%m/%Y %H:%M")
                            if isinstance(valor, (pd.Timestamp, datetime))
                            else "—" if pd.isna(valor) else str(valor)
                            for valor in linha.values
                        ],
                    }
                )
                st.dataframe(
                    detalhe,
                    width="stretch",
                    height=280,
                    hide_index=True,
                    alt="Detalhes do registro de manutenção selecionado",
                )

atualizado_em = ARQUIVO_BASE_DEMO.stat().st_mtime
st.caption(
    f"Atualização da base: {datetime.fromtimestamp(atualizado_em):%d/%m/%Y %H:%M} · "
    f"Período filtrado: {inicio:%d/%m/%Y} a {fim:%d/%m/%Y} · {resultado['fontes']}"
)
