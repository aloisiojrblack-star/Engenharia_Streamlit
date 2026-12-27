"""Tela compacta dos prompts P051–P060."""

from __future__ import annotations

from datetime import date

import altair as alt
import pandas as pd
import streamlit as st

from src.configuracao import PERIODO_FIM, PERIODO_INICIO
from src.dados import CHAVES_COMERCIAIS
from src.formatadores import moeda_br, percentual_br
from src.parte6_comercial import ETAPAS_ABERTAS, ETAPAS_PARTE_6, MODALIDADES, calcular_orcamento, construir_etapa_parte6
from src.ui import LARGURA_FILTRO_PRINCIPAL, carregar_base_ou_parar, csv_para_download, rotulo_registro


st.title("Comercial e Intermediação", icon=":material/handshake:")
st.caption("P051–P060 · dados fictícios · propostas, representação, comissões e previsão")
base = carregar_base_ou_parar()
if not CHAVES_COMERCIAIS.keys() <= base.keys():
    st.error("Atualize o Excel demonstrativo indicado no README para carregar os dados comerciais.")
    st.stop()

extras = {"P052": "Motivos de perda", "P053": "Simular", "P060": "Carteira assinada"}
with st.container(horizontal=True, wrap=True, vertical_alignment="bottom", gap="xsmall"):
    codigo = st.selectbox(
        "Etapa", list(ETAPAS_PARTE_6), format_func=lambda id_: f"{id_} · {ETAPAS_PARTE_6[id_].titulo}",
        key="parte6_etapa", width=LARGURA_FILTRO_PRINCIPAL,
    )
    previsao = codigo == "P060"
    maximo = max(
        PERIODO_FIM, base["Oportunidades_Comerciais"]["data_fechamento_previsto"].max().date(),
        base["Carteira_Comercial"]["data_programada"].max().date(),
    ) if previsao else PERIODO_FIM
    intervalo = st.date_input(
        "Horizonte" if previsao else "Período",
        value=(date(2028, 4, 1), date(2028, 6, 30)) if previsao else (PERIODO_INICIO, PERIODO_FIM),
        min_value=PERIODO_INICIO, max_value=maximo, format="DD/MM/YYYY",
        key="parte6_horizonte" if previsao else "parte6_periodo", width=LARGURA_FILTRO_PRINCIPAL,
    )
    opcoes = ["Gráfico", "Registros"]
    if codigo in extras:
        opcoes.append(extras[codigo])
    exibicao = st.segmented_control(
        "Exibição", opcoes, default="Gráfico", required=True,
        key=f"parte6_exibicao_{codigo}" if codigo in extras else "parte6_exibicao",
    )

if len(intervalo) != 2:
    st.info("Selecione o início e o fim do período.")
    st.stop()
inicio, fim = intervalo
filtros = {}
with st.container(horizontal=True, wrap=True, vertical_alignment="bottom", gap="xsmall"):
    if codigo not in {"P058", "P059"}:
        with st.popover("Filtros comerciais", icon=":material/filter_list:"):
            if codigo in {"P051", "P052", "P060"}:
                tipo = st.selectbox("Modalidade", ["Todas", *MODALIDADES], key="parte6_modalidade")
                if tipo != "Todas":
                    filtros["modalidade"] = tipo
            segmentos = sorted(base["Clientes_Comerciais"]["segmento"].unique())
            segmento = st.selectbox("Segmento", ["Todos", *segmentos], key="parte6_segmento")
            if segmento != "Todos":
                filtros["segmento"] = segmento
    if codigo in {"P058", "P060"}:
        filtros["data_corte"] = st.date_input(
            "Posição em", value=date(2028, 3, 31), min_value=PERIODO_INICIO,
            max_value=PERIODO_FIM, format="DD/MM/YYYY", key="parte6_corte", width=155,
        )
    if codigo == "P057":
        filtros["somente_pendentes"] = st.toggle("Somente honorários pendentes", key="parte6_pendentes")
    if filtros.get("modalidade") or filtros.get("segmento"):
        st.caption("Filtros comerciais ativos")
    painel = construir_etapa_parte6(base, codigo, inicio, fim, **filtros)
    with st.popover("Como ler", icon=":material/info:"):
        st.markdown(f"**{ETAPAS_PARTE_6[codigo].titulo}**")
        st.write(painel.nota)

if exibicao == "Simular":
    if painel.registros.empty:
        st.info("Nenhum orçamento corresponde aos filtros da simulação.")
        st.stop()
    modelos = painel.registros.set_index("orcamento_id")
    escolha = st.selectbox(
        "Orçamento de referência", modelos.index,
        format_func=lambda id_: f"{id_} · {modelos.at[id_, 'cliente_ficticio']} · {modelos.at[id_, 'atividade']}",
        key="parte6_modelo_orcamento", width=415,
    )
    modelo = modelos.loc[escolha]
    itens = base["Itens_Orcamentos"].loc[base["Itens_Orcamentos"]["orcamento_id"].eq(escolha), [
        "categoria", "item", "unidade", "quantidade", "custo_unitario",
    ]].reset_index(drop=True)
    with st.form(f"simulacao_{escolha}", border=False):
        with st.container(horizontal=True, wrap=True, gap="xsmall"):
            bruto = st.number_input("Preço bruto (R$)", min_value=0.0, value=float(modelo["valor_bruto"]),
                                    step=100.0, width=165, key=f"{escolha}_bruto")
            desconto = st.number_input("Desconto (%)", min_value=0.0, max_value=100.0,
                                       value=float(modelo["desconto_pct"]) * 100, step=0.5, width=135)
            parcelas = st.number_input("Parcelas", min_value=1, max_value=24, value=int(modelo["parcelas"]), width=115)
            prazo = st.number_input("Prazo da 1ª parcela (dias)", min_value=0, max_value=365,
                                    value=int(modelo["dias_primeira_parcela"]), width=190)
        editados = st.data_editor(
            itens, hide_index=True, height=245, disabled=["categoria", "item", "unidade"],
            column_config={
                "categoria": "Categoria", "item": "Item", "unidade": "Unidade",
                "quantidade": st.column_config.NumberColumn("Quantidade", min_value=0.0, required=True),
                "custo_unitario": st.column_config.NumberColumn("Custo unitário (R$)", min_value=0.0, format="%.2f", required=True),
            },
            key=f"parte6_itens_{escolha}", alt="Itens e custos por especialidade editáveis para simular a proposta",
        )
        st.form_submit_button("Recalcular orçamento", icon=":material/calculate:")

    try:
        calculo = calcular_orcamento(editados, bruto, desconto / 100, parcelas)
    except ValueError as erro:
        st.error(str(erro))
        st.stop()
    with st.container(horizontal=True, wrap=True, gap="xsmall"):
        st.metric("Custo estimado", moeda_br(calculo.custo), border=True, width=195)
        st.metric("Preço após desconto", moeda_br(calculo.preco_liquido), border=True, width=195)
        st.metric("Margem prevista", moeda_br(calculo.margem_valor), border=True, width=195)
        st.metric("Margem sobre o preço", percentual_br(float(calculo.margem_pct)) if calculo.margem_pct is not None else "—",
                  border=True, width=195)
    ultima = f" · última de {moeda_br(calculo.parcelas[-1])}" if calculo.parcelas[-1] != calculo.parcelas[0] else ""
    st.caption(f"{parcelas} parcela(s) · primeira de {moeda_br(calculo.parcelas[0])} em {prazo} dias{ultima}")
    exportar = calculo.itens.assign(
        orcamento_id=escolha, valor_bruto=bruto, desconto_pct=desconto / 100,
        valor_liquido=float(calculo.preco_liquido), valor_margem=float(calculo.margem_valor),
        parcelas=parcelas, dias_primeira_parcela=prazo,
    )
    st.download_button("Baixar simulação", csv_para_download(exportar), f"p053_{escolha.lower()}.csv",
                       "text/csv", icon=":material/download:")
    st.stop()

tem_detalhe = painel.detalhe is not None and not painel.detalhe.empty
if painel.registros.empty and not tem_detalhe:
    st.info("Nenhum registro corresponde aos filtros desta etapa.")
    st.stop()

with st.container(horizontal=True, wrap=True, gap="xsmall"):
    for rotulo, valor in painel.indicadores:
        st.metric(rotulo, valor, border=True, width=230)

if exibicao == "Gráfico":
    formato = ",.0f"
    visual = alt.Chart(painel.grafico)
    serie = alt.Color("serie:N", title=None)
    valor = alt.Tooltip("valor:Q", title=painel.unidade, format=",.2f" if painel.unidade == "R$" else formato)
    if painel.grafico.empty:
        st.info("Nenhum valor apurável para este gráfico.")
    elif codigo in {"P058", "P060"}:
        grafico = visual.mark_bar(cornerRadiusTopLeft=2, cornerRadiusTopRight=2).encode(
            x=alt.X("yearmonth(categoria):O", title=None, axis=alt.Axis(format="%m/%Y")),
            xOffset="serie:N", y=alt.Y("valor:Q", title=painel.unidade, axis=alt.Axis(format=formato)),
            color=serie, tooltip=[alt.Tooltip("categoria:T", title="Mês", format="%m/%Y"), "serie:N", valor],
        )
        st.altair_chart(grafico.properties(title=painel.titulo, height=310), alt=painel.titulo)
    else:
        sort = list(ETAPAS_ABERTAS) if codigo == "P051" else None
        grafico = visual.mark_bar(cornerRadius=2).encode(
            x=alt.X("valor:Q", title=painel.unidade, axis=alt.Axis(format=formato)),
            y=alt.Y("categoria:N", title=None, sort=sort, axis=alt.Axis(labelLimit=190)),
            yOffset="serie:N", color=serie,
            tooltip=[alt.Tooltip("categoria:N", title="Grupo"), "serie:N", valor],
        )
        st.altair_chart(grafico.properties(title=painel.titulo, height=310), alt=painel.titulo)
else:
    dados = painel.registros if exibicao == "Registros" else painel.detalhe
    if dados is None or dados.empty:
        st.info("Nenhum registro nesta visualização para o período escolhido.")
    else:
        rotulos = {
            "oportunidade_id": "Oportunidade", "orcamento_id": "Orçamento", "proxima_acao": "Próxima ação",
            "situacao": "Situação", "valor_receita_empresa": "Receita potencial da empresa",
            "valor_negocio": "Valor do negócio", "valor_pago_corte": "Comissão paga",
            "valor_previsto": "Comissão prevista", "valor_adquirido": "Comissão adquirida",
            "valor_a_receber": "Comissão adquirida a receber", "valor_carteira": "Receita contratada",
            "valor_ponderado": "Receita ponderada", "data_limite_contato": "Limite para contato",
            "os_90_dias": "OS nos últimos 90 dias", "os_fora_prazo": "OS fora do prazo",
            "dias_primeira_parcela": "Dias até a 1ª parcela", "tipo_oportunidade": "Sinal comercial",
        }
        colunas = {}
        formatos = {}
        for coluna in dados:
            rotulo = rotulos.get(coluna, rotulo_registro(coluna))
            if pd.api.types.is_datetime64_any_dtype(dados[coluna]):
                colunas[coluna] = st.column_config.DateColumn(rotulo, format="DD/MM/YYYY")
            elif coluna.endswith("_pct"):
                colunas[coluna] = st.column_config.NumberColumn(rotulo, format="percent")
            elif coluna.startswith(("valor_", "custo_", "desvio_custo")):
                colunas[coluna] = st.column_config.NumberColumn(rotulo)
                formatos[coluna] = moeda_br
            else:
                colunas[coluna] = rotulo
        st.dataframe(dados.style.format(formatos, na_rep="—") if formatos else dados,
                     hide_index=True, height=350, column_config=colunas,
                     alt=f"{exibicao} de {ETAPAS_PARTE_6[codigo].titulo}")
        st.download_button("Baixar CSV", csv_para_download(dados), f"{codigo.lower()}_comercial.csv", "text/csv",
                           icon=":material/download:")

st.caption(f"{'Horizonte' if previsao else 'Período'}: {inicio:%d/%m/%Y} a {fim:%d/%m/%Y} · base comercial demonstrativa")
