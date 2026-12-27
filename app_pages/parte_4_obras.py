"""P031–P040 em um painel compacto de obras, pintura e engenharia."""

from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st

from src.configuracao import PERIODO_FIM, PERIODO_INICIO, RAIZ_PROJETO
from src.formatadores import moeda_br
from src.parte4_obras import ETAPAS_PARTE_4, condicoes_pintura, construir_etapa_parte4
from src.ui import LARGURA_FILTRO_PRINCIPAL, carregar_base_ou_parar, csv_para_download, rotulo_registro
from src.ui_obras import exibir_escala_obras


st.title("Obras, Pintura e Engenharia", icon=":material/construction:")
st.caption("P031–P040 · dados fictícios · cronograma, custos, pintura, diário e engenharia")
base = carregar_base_ou_parar()
if "Obras" not in base:
    st.error("Atualize o Excel demonstrativo indicado no README para carregar os dados de obras.")
    st.stop()
obras = base["Obras"]
nomes = obras.set_index("obra_id")["obra"].to_dict()

with st.container(horizontal=True, wrap=True, vertical_alignment="bottom", gap="xsmall"):
    codigo = st.selectbox(
        "Etapa", list(ETAPAS_PARTE_4), format_func=lambda c: f"{c} · {ETAPAS_PARTE_4[c].titulo}",
        key="parte4_etapa", width=LARGURA_FILTRO_PRINCIPAL,
    )
    obra = st.selectbox("Obra", ["Todas", *nomes], format_func=lambda c: nomes.get(c, "Todas as obras"),
                       key="parte4_obra", width=285)
    intervalo = st.date_input(
        "Período", value=(PERIODO_INICIO, PERIODO_FIM), min_value=PERIODO_INICIO,
        max_value=PERIODO_FIM, format="DD/MM/YYYY", key="parte4_periodo", width=LARGURA_FILTRO_PRINCIPAL,
    )
    opcoes = ["Gráfico", "Registros", "Escala 7 dias"] if codigo == "P037" else ["Gráfico", "Registros"]
    exibicao = st.segmented_control("Exibição", opcoes, default="Gráfico", required=True,
                                   key="parte4_exibicao_diario" if codigo == "P037" else "parte4_exibicao")

if len(intervalo) != 2:
    st.info("Selecione o início e o fim do período.")
    st.stop()
inicio, fim = intervalo
obra_id = None if obra == "Todas" else obra

if exibicao == "Escala 7 dias":
    # A semana inicial da apresentação coincide com a última observação do diário.
    ultima_observacao = obras["data_corte"].max().date()
    semana = st.date_input(
        "Semana da escala", value=max(inicio, min(ultima_observacao, fim)),
        min_value=inicio, max_value=fim, format="DD/MM/YYYY", width=225,
        key=f"parte4_semana_{inicio}_{fim}",
    )
    exibir_escala_obras(base, semana, inicio, fim, obra_id, chave="parte4_escala")
    st.stop()

condicao = None
somente_paradas = False
if codigo == "P035":
    condicoes = sorted(condicoes_pintura(base["Pintura_Obras"]).unique())
    condicao = st.selectbox("Condição comparável", condicoes, key="parte4_condicao", width=370)
if codigo == "P037":
    somente_paradas = st.toggle("Somente frentes com parada", key="parte4_paradas")
painel = construir_etapa_parte4(base, codigo, inicio, fim, obra_id, condicao=condicao, somente_paradas=somente_paradas)

with st.container(horizontal=True, wrap=True, vertical_alignment="center", gap="xsmall"):
    st.markdown(f"**{ETAPAS_PARTE_4[codigo].titulo}**")
    with st.popover("Como ler", icon=":material/info:"):
        st.write(painel.nota)

if painel.registros.empty:
    st.info("Nenhum registro corresponde ao período, à obra e aos filtros selecionados.")
    st.stop()

with st.container(horizontal=True, wrap=True, gap="xsmall"):
    for rotulo, valor in painel.indicadores:
        st.metric(rotulo, valor, border=True, width=205)

if exibicao == "Gráfico":
    grafico = painel.dados_grafico
    if grafico.empty:
        st.info("Nenhuma etapa visível no intervalo selecionado.")
    elif painel.tipo == "gantt":
        ordem = grafico.sort_values(["unidade", "ordem"])["categoria"].unique().tolist()
        etapas = alt.Chart(grafico).encode(
            y=alt.Y("categoria:N", title=None, sort=ordem, axis=alt.Axis(labelLimit=200)),
            yOffset=alt.YOffset("serie:N", sort=["Linha de base", "Previsão atual", "Real"]),
        )
        barras = etapas.mark_bar(cornerRadius=2, strokeWidth=1.4).encode(
            x=alt.X("comeco:T", title=None, axis=alt.Axis(format="%m/%Y")),
            x2="termino:T",
            color=alt.Color("serie:N", title=None),
            stroke=alt.condition(
                "datum.afeta_sucessora && datum.serie === 'Previsão atual'",
                alt.value("#B91C1C"), alt.value("transparent"),
            ),
            tooltip=["obra:N", "etapa:N", "serie:N",
                     alt.Tooltip("data_fim_previsao:T", title="Fim previsto", format="%d/%m/%Y"),
                     alt.Tooltip("desvio_dias:Q", title="Desvio em dias"), "predecessora_id:N"],
        )
        marcos = etapas.transform_filter(
            (alt.datum.serie == "Previsão atual") & alt.datum.marco_contratual
            & (alt.datum.data_fim_previsao < alt.datum.termino)
        ).mark_point(shape="diamond", filled=True, size=82, color="#172A46").encode(
            x="data_fim_previsao:T",
            tooltip=["etapa:N", alt.Tooltip("data_fim_previsao:T", title="Marco previsto", format="%d/%m/%Y")],
        )
        st.altair_chart((barras + marcos).properties(title=painel.titulo_grafico, height=335),
                        alt="Gantt de obras com linha de base, previsão, execução, marcos e atrasos")
    else:
        formato = {"moeda": ",.0f", "percentual": ".0%"}.get(painel.unidade, ",.1f")
        titulo_valor = {"moeda": "R$", "percentual": "% acumulado"}.get(painel.unidade, painel.unidade)
        serie = alt.Color("serie:N", title=None)
        if painel.tipo == "linha":
            visual = alt.Chart(grafico).mark_line(point=True).encode(
                x=alt.X("categoria:T", title=None, axis=alt.Axis(format="%m/%Y")),
                y=alt.Y("valor:Q", title=titulo_valor, axis=alt.Axis(format=formato)),
                color=serie, strokeDash=alt.StrokeDash("serie:N", legend=None),
                tooltip=[alt.Tooltip("categoria:T", title="Data", format="%d/%m/%Y"), "serie:N",
                         alt.Tooltip("valor:Q", title=titulo_valor, format=formato)],
            )
        else:
            visual = alt.Chart(grafico).mark_bar(cornerRadius=2).encode(
                x=alt.X("valor:Q", title=titulo_valor, axis=alt.Axis(format=formato)),
                y=alt.Y("categoria:N", title=None, axis=alt.Axis(labelLimit=190)),
                yOffset=alt.YOffset("serie:N", sort=sorted(grafico["serie"].unique())),
                color=serie,
                tooltip=["categoria:N", "serie:N", alt.Tooltip("valor:Q", title=titulo_valor, format=formato)],
            )
        st.altair_chart(visual.properties(title=painel.titulo_grafico, height=295), alt=painel.titulo_grafico)
else:
    registros = painel.registros
    colunas = {}
    formatos = {}
    for coluna in registros:
        rotulo = rotulo_registro(coluna)
        if pd.api.types.is_datetime64_any_dtype(registros[coluna]):
            colunas[coluna] = st.column_config.DateColumn(rotulo, format="DD/MM/YYYY")
        elif coluna.endswith("_pct"):
            colunas[coluna] = st.column_config.NumberColumn(rotulo, format="percent")
        elif coluna.startswith(("valor_", "custo_", "saldo_", "estimativa_")) or coluna in {"exposicao", "desvio_orcamento", "mudanca_projecao"}:
            colunas[coluna] = st.column_config.NumberColumn(rotulo)
            formatos[coluna] = moeda_br
        else:
            colunas[coluna] = rotulo
    st.dataframe(
        registros.style.format(formatos, na_rep="—") if formatos else registros,
        height=350, hide_index=True, column_config=colunas,
        alt=f"Registros de {ETAPAS_PARTE_4[codigo].titulo}",
    )
    with st.container(horizontal=True, wrap=True):
        st.download_button("Baixar registros", csv_para_download(registros), f"{codigo.lower()}_registros.csv",
                           "text/csv", icon=":material/download:")
        evidencia = RAIZ_PROJETO / "assets" / "diario_obras" / "obra-logistica.webp"
        if codigo == "P037" and registros["evidencia_id"].eq("FOTO-OB001").any() and evidencia.is_file():
            data_foto = registros.loc[registros["evidencia_id"].eq("FOTO-OB001"), "data"].iloc[0]
            foto = st.popover(f"Evidência de {data_foto:%d/%m/%Y}", icon=":material/photo_camera:", on_change="rerun")
            if foto.open:
                with foto:
                    st.image(str(evidencia), width=430, caption="Imagem ilustrativa gerada para o cenário fictício",
                             alt="Interior de um galpão industrial fictício durante a obra")

st.caption(f"Período selecionado: {inicio:%d/%m/%Y} a {fim:%d/%m/%Y} · base demonstrativa de obras")
