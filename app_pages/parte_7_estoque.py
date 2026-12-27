"""Tela compacta dos prompts P061–P070."""

from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st

from src.configuracao import PERIODO_FIM, PERIODO_INICIO
from src.formatadores import moeda_br
from src.parte7_estoque import ETAPAS_PARTE_7, construir_etapa_parte7
from src.ui import LARGURA_FILTRO_PRINCIPAL, carregar_base_ou_parar, csv_para_download, rotulo_registro


st.title("Compras, Estoque e Varejo", icon=":material/inventory_2:")
st.caption("P061–P070 · vendas, reposição, ferramentas e inventário com dados fictícios")
base = carregar_base_ou_parar()

por_posicao = {"P062", "P063", "P064", "P066"}
detalhes = {
    "P061": "Por loja e família", "P065": "Por família", "P066": "Próximas OS",
    "P067": "Por contrato", "P069": "Ocorrências", "P070": "Ajustes",
}
with st.container(horizontal=True, wrap=True, vertical_alignment="bottom", gap="xsmall"):
    codigo = st.selectbox(
        "Etapa", list(ETAPAS_PARTE_7), format_func=lambda p: f"{p} · {ETAPAS_PARTE_7[p].titulo}",
        key="parte7_etapa", width=LARGURA_FILTRO_PRINCIPAL,
    )
    if codigo in por_posicao:
        fim = st.date_input("Posição em", value=PERIODO_FIM, min_value=PERIODO_INICIO,
                            max_value=PERIODO_FIM, format="DD/MM/YYYY", key="parte7_corte", width=165)
        inicio = PERIODO_INICIO
    else:
        intervalo = st.date_input("Período", value=(PERIODO_INICIO, PERIODO_FIM), min_value=PERIODO_INICIO,
                                  max_value=PERIODO_FIM, format="DD/MM/YYYY", key="parte7_periodo",
                                  width=LARGURA_FILTRO_PRINCIPAL)
        if len(intervalo) != 2:
            st.info("Selecione o início e o fim do período.")
            st.stop()
        inicio, fim = intervalo
    modos = ["Gráfico", "Registros"]
    if codigo in detalhes:
        modos.append(detalhes[codigo])
    if codigo == "P070":
        modos.append("Simular")
    modo = st.segmented_control("Exibição", modos, default="Gráfico", required=True, key=f"parte7_modo_{codigo}")

with st.container(horizontal=True, wrap=True, vertical_alignment="bottom", gap="xsmall"):
    deposito, familia, finalidade, solicitacao = None, None, None, None
    with st.popover("Filtros", icon=":material/filter_list:"):
        locais = base["Depositos"].set_index("deposito_id")["deposito"].to_dict()
        deposito = st.selectbox("Depósito ou loja", [None, *locais], format_func=lambda d: locais.get(d, "Todos"),
                                key="parte7_deposito")
        familias = sorted(base["Itens_Estoque"]["familia"].unique())
        familia = st.selectbox("Família", [None, *familias], format_func=lambda f: f or "Todas", key="parte7_familia")
        if codigo in {"P062", "P063", "P064", "P065", "P070"}:
            tipos = sorted(base["Itens_Estoque"]["finalidade"].unique())
            finalidade = st.selectbox("Finalidade", [None, *tipos], format_func=lambda f: f or "Todas", key="parte7_finalidade")
    if codigo == "P068":
        dados_cotacao = base["Cotacoes_Compra"]
        no_periodo = dados_cotacao["data_cotacao"].between(pd.Timestamp(inicio), pd.Timestamp(fim))
        solicitacoes = sorted(dados_cotacao.loc[no_periodo, "solicitacao"].unique(), reverse=True)
        solicitacao = st.selectbox("Solicitação de compra", [None, *solicitacoes],
                                   format_func=lambda s: s or "Todas", key="parte7_solicitacao", width=205)
    if deposito or familia or finalidade:
        st.caption("Filtros ativos")

    painel = construir_etapa_parte7(base, codigo, inicio, fim, deposito=deposito, familia=familia,
                                    finalidade=finalidade, solicitacao=solicitacao)
    with st.popover("Como ler", icon=":material/info:"):
        st.markdown(f"**{ETAPAS_PARTE_7[codigo].titulo}**")
        st.write(painel.nota)

if painel.registros.empty:
    st.info("Nenhum registro corresponde aos filtros desta etapa.")
    st.stop()

if modo == "Simular":
    contagens = painel.registros.set_index("contagem_id")
    escolha = st.selectbox(
        "Contagem de referência", contagens.index,
        format_func=lambda c: f"{c} · {contagens.at[c, 'item']} · {contagens.at[c, 'deposito']}",
        key="parte7_contagem", width=420,
    )
    referencia = contagens.loc[escolha]
    with st.form(f"parte7_simular_{escolha}", border=False):
        contada = st.number_input("Quantidade física simulada", min_value=0, value=int(referencia["quantidade_contada"]),
                                  step=1, width=220, key=f"parte7_fisico_{escolha}")
        st.form_submit_button("Calcular ajuste", icon=":material/calculate:")
    saldo = int(referencia["saldo_sistema"])
    delta = contada - saldo
    valor = round(delta * referencia["custo_unitario"], 2)
    with st.container(horizontal=True, wrap=True, gap="xsmall"):
        st.metric("Saldo do sistema", str(saldo), border=True, width=185)
        st.metric("Ajuste em unidades", f"{delta:+d}", border=True, width=185)
        st.metric("Ajuste estimado", moeda_br(valor), border=True, width=185)
    st.caption("Simulação de conferência. As decisões aprovadas da base estão na exibição Ajustes.")
    memoria = pd.DataFrame([{
        "contagem_id": escolha, "deposito": referencia["deposito"], "item": referencia["item"],
        "data_contagem": referencia["data_contagem"], "saldo_sistema": saldo, "quantidade_contada_simulada": contada,
        "ajuste_unidades_simulado": delta, "valor_ajuste_simulado": valor, "situacao": "Simulação",
    }])
    st.download_button("Baixar simulação", csv_para_download(memoria), "p070_ajuste_simulado.csv", "text/csv",
                       icon=":material/download:")
    st.stop()

with st.container(horizontal=True, wrap=True, gap="xsmall"):
    for rotulo, valor in painel.indicadores:
        st.metric(rotulo, valor, border=True, width=210)

if modo == "Gráfico":
    if painel.grafico.empty:
        st.info("Sem valores apuráveis para o gráfico.")
    else:
        formato = ".0%" if painel.unidade == "%" else ",.2f" if painel.unidade == "R$" else ",.0f"
        escala = alt.Scale(domain=[0, 1]) if painel.unidade == "%" else alt.Undefined
        grafico = alt.Chart(painel.grafico).mark_bar(cornerRadius=2).encode(
            x=alt.X("valor:Q", title=painel.unidade, axis=alt.Axis(format=".0%" if painel.unidade == "%" else ",.0f"),
                    scale=escala),
            y=alt.Y("categoria:N", title=None, sort=None, axis=alt.Axis(labelLimit=190)),
            yOffset="serie:N", color=alt.Color("serie:N", title=None, legend=alt.Legend(orient="bottom")),
            tooltip=[alt.Tooltip("categoria:N", title="Grupo"), alt.Tooltip("serie:N", title="Indicador"),
                     alt.Tooltip("valor:Q", title=painel.unidade, format=formato)],
        ).properties(title=painel.titulo, height=310)
        st.altair_chart(grafico, alt=painel.titulo)
else:
    tabela = painel.registros if modo == "Registros" else painel.detalhe
    if tabela is None or tabela.empty:
        st.info("Nenhum registro para esta visualização no período escolhido.")
    else:
        rotulos = {"pedido_estoque_id": "Pedido", "venda_estoque_id": "Venda", "posicao_id": "Posição",
                   "giro_vezes": "Giro (vezes)", "otif": "No prazo e completo", "otif_pct": "OTIF",
                   "data_necessidade": "Data do próximo serviço", "referencia": "Próxima OS",
                   "saldo_liquido": "Físico menos compromissos", "ajuste_unidades": "Ajuste aprovado (un)"}
        configuracao, formatos = {}, {}
        for coluna in tabela:
            rotulo = rotulos.get(coluna, rotulo_registro(coluna))
            if pd.api.types.is_datetime64_any_dtype(tabela[coluna]):
                configuracao[coluna] = st.column_config.DateColumn(rotulo, format="DD/MM/YYYY")
            elif coluna.endswith("_pct"):
                configuracao[coluna] = st.column_config.NumberColumn(rotulo, format="percent")
            elif coluna.startswith(("valor_", "custo_")):
                configuracao[coluna] = st.column_config.NumberColumn(rotulo)
                formatos[coluna] = moeda_br
            else:
                configuracao[coluna] = rotulo
        st.dataframe(tabela.style.format(formatos, na_rep="—") if formatos else tabela, hide_index=True,
                     height=350, column_config=configuracao, alt=f"{modo} de {ETAPAS_PARTE_7[codigo].titulo}")
        st.download_button("Baixar CSV", csv_para_download(tabela), f"{codigo.lower()}_estoque.csv", "text/csv",
                           icon=":material/download:")

st.caption(f"Posição em {fim:%d/%m/%Y}" if codigo in por_posicao else f"Período de {inicio:%d/%m/%Y} a {fim:%d/%m/%Y}")
