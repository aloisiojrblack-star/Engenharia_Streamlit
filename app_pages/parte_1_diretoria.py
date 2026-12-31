"""Parte 1 — dashboard compacto para os prompts 01 a 10."""

from __future__ import annotations

from datetime import datetime

import altair as alt
import pandas as pd
import streamlit as st

from src.configuracao import ARQUIVO_BASE_DEMO, BANNER_APLICATIVO
from src.parte1_diretoria import ETAPAS_PARTE_1, construir_etapa_parte1
from src.formatadores import moeda_br
from src.ui import LARGURA_FILTRO_PRINCIPAL, ROTULOS_REGISTROS, carregar_base_ou_parar, csv_para_download, rotulo_registro, selecionar_ano_mes
from src.ui_apresentacao_diretoria import exibir_apresentacao_diretoria


em_apresentacao = st.session_state.get("parte1_em_apresentacao", False)
with st.container(horizontal=True, wrap=True, gap="medium", vertical_alignment="center", key="parte1_cabecalho"):
    with st.container(key="banner_inicio"):
        st.image(BANNER_APLICATIVO, width="stretch",
                 alt="Capacete, plantas e indicadores de engenharia com uma instalação industrial ao fundo.")
    with st.container(gap="xxsmall", horizontal_alignment="center"):
        st.title("Diretoria e Contratos", icon=":material/dashboard:", text_alignment="center")
        if st.button(
            "Voltar ao painel" if em_apresentacao else "Apresentação",
            key="parte1_apresentacao",
            icon=":material/arrow_back:" if em_apresentacao else ":material/slideshow:",
        ):
            st.session_state["parte1_em_apresentacao"] = not em_apresentacao
            st.rerun()
        st.caption("Receita, margem, carteira e prazos com dados fictícios.")

base = carregar_base_ou_parar()
if em_apresentacao:
    exibir_apresentacao_diretoria(base)
    st.stop()

mapa_etapas = {etapa.codigo: etapa for etapa in ETAPAS_PARTE_1}

with st.container(
    horizontal=True,
    wrap=True,
    vertical_alignment="bottom",
    gap="xsmall",
    key="parte1_barra_filtros",
):
    codigo = st.selectbox(
        "Etapa",
        options=list(mapa_etapas),
        format_func=lambda item: f"{item} · {mapa_etapas[item].titulo}",
        key="parte1_etapa",
        persist_state="page",
        width=LARGURA_FILTRO_PRINCIPAL,
    )
    inicio, fim = selecionar_ano_mes("parte1")
    exibicao = st.segmented_control(
        "Exibição",
        options=["Gráfico", "Registros"],
        default="Gráfico",
        required=True,
        key="parte1_exibicao",
        persist_state="page",
        width="content",
    )
resultado = construir_etapa_parte1(base, codigo, inicio, fim)
etapa = resultado["etapa"]

with st.container(horizontal=True, wrap=True, vertical_alignment="center", gap="xsmall"):
    st.badge(etapa.codigo, icon=":material/view_timeline:", color="blue")
    st.markdown(f"**{etapa.titulo}** — {etapa.objetivo}")
    with st.popover("Premissas", icon=":material/info:"):
        st.markdown(resultado["nota"])
        st.caption(f"Fontes internas: {resultado['fontes']}")
        atualizado_em = datetime.fromtimestamp(ARQUIVO_BASE_DEMO.stat().st_mtime)
        st.caption(f"Base atualizada em {atualizado_em:%d/%m/%Y %H:%M} · Recorte de {inicio:%d/%m/%Y} a {fim:%d/%m/%Y}")
        st.caption("Base integralmente fictícia; nenhum indicador substitui validação profissional.")

with st.container(
    horizontal=True,
    wrap=True,
    vertical_alignment="distribute",
    gap="xsmall",
    key="metricas_painel_compacto",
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
visual_principal = st.container(
    border=exibicao == "Gráfico", height=320 if exibicao == "Gráfico" else 355, key="painel_visual",
)

if exibicao == "Gráfico":
    with visual_principal:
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
                axis=alt.Axis(format="%b/%y") if temporal else alt.Axis(labelAngle=-20),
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
                    x=eixo_x,
                    y=eixo_y,
                    color=cor,
                    tooltip=tooltip,
                )
            else:
                visual = alt.Chart(grafico).mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3).encode(
                    x=eixo_x,
                    y=eixo_y,
                    color=cor,
                    xOffset=alt.XOffset(f"{campo_serie}:N"),
                    tooltip=tooltip,
                )
            visual = visual.properties(title=str(especificacao["titulo"]))
            st.altair_chart(
                visual,
                width="stretch",
                height="stretch",
                alt=f"{etapa.titulo}: {especificacao['titulo']}",
            )
else:
    registros = resultado["registros"].copy()
    configuracao_colunas: dict[str, object] = {}
    formatos_moeda = {}
    for coluna in registros.columns:
        nome = rotulo_registro(coluna)
        if pd.api.types.is_datetime64_any_dtype(registros[coluna]):
            configuracao_colunas[coluna] = st.column_config.DateColumn(nome, format="DD/MM/YYYY")
        elif coluna.endswith("_pct") or coluna in {
            "prazo_consumido",
            "avanco_financeiro",
            "participacao_receita",
            "participacao_carteira",
            "variacao_pct",
        }:
            configuracao_colunas[coluna] = st.column_config.NumberColumn(nome, format="percent")
        elif pd.api.types.is_numeric_dtype(registros[coluna]) and any(
            chave in coluna for chave in ("receita", "margem", "custo", "saldo", "valor_referencia", "carteira")
        ):
            configuracao_colunas[coluna] = st.column_config.NumberColumn(nome)
            formatos_moeda[coluna] = moeda_br
        elif coluna in ROTULOS_REGISTROS:
            configuracao_colunas[coluna] = st.column_config.Column(nome)

    evento = visual_principal.dataframe(
        registros.style.format(formatos_moeda, na_rep="—") if formatos_moeda else registros,
        width="stretch",
        height="stretch",
        hide_index=True,
        column_config=configuracao_colunas,
        on_select="rerun",
        selection_mode="single-row",
        key=f"parte1_registros_{codigo}",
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
                            valor.strftime("%d/%m/%Y")
                            if isinstance(valor, (pd.Timestamp, datetime))
                            else "—" if pd.isna(valor)
                            else moeda_br(valor) if coluna in formatos_moeda else str(valor)
                            for coluna, valor in linha.items()
                        ],
                    }
                )
                st.dataframe(
                    detalhe,
                    width="stretch",
                    height=280,
                    hide_index=True,
                    alt="Detalhes do registro selecionado",
                )
