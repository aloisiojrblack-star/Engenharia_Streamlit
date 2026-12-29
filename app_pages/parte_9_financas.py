"""Painel compacto de finanças, rentabilidade e tomada de decisão."""

from dataclasses import asdict
from datetime import date

import altair as alt
import pandas as pd
import streamlit as st

from src.configuracao import PERIODO_FIM, PERIODO_INICIO
from src.formatadores import moeda_br
from src.parte9_caixa import parametro_fin
from src.parte9_financas import ATIVIDADES_MIX, ETAPAS_PARTE_9, PremissasCenario, construir_etapa_financas
from src.ui import LARGURA_FILTRO_PRINCIPAL, carregar_base_ou_parar, csv_para_download, rotulo_registro
from src.ui_comparacao_financeira import exibir_comparacao_financeira


st.title("Finanças e Rentabilidade", icon=":material/monitoring:")
st.caption("Competência, faturamento e caixa com dados fictícios.")
base = carregar_base_ou_parar()

detalhes = {
    "P081": "Lançamentos", "P082": "Origens", "P083": "Notas", "P084": "Baixas",
    "P085": "Compromissos", "P086": "Ordens", "P087": "Rotas", "P089": "Por origem", "P090": "Desvios",
}
COMPARACAO_ANUAL = "2027 × 2028"
RECORTES_DEMO = {
    "P082": (date(2028, 7, 1), date(2028, 9, 30)),
    "P088": (date(2028, 4, 1), date(2028, 6, 30)),
    "P089": (date(2028, 4, 1), date(2028, 6, 30)),
}
with st.container(horizontal=True, wrap=True, vertical_alignment="bottom", gap="xsmall"):
    codigo = st.selectbox(
        "Etapa", list(ETAPAS_PARTE_9), format_func=lambda c: f"{c} · {ETAPAS_PARTE_9[c].titulo}",
        key="parte9_etapa", width=LARGURA_FILTRO_PRINCIPAL,
    )
    por_posicao = codigo in {"P084", "P085"}
    periodo = st.empty()
    modos = ["Gráfico", "Registros"]
    if codigo in detalhes:
        modos.append(detalhes[codigo])
    if codigo == "P081":
        modos.extend(["Receita × margem", COMPARACAO_ANUAL])
    if codigo in {"P088", "P089"}:
        modos.append("Simular")
    modo = st.segmented_control("Exibição", modos, default="Gráfico", required=True, key=f"parte9_modo_{codigo}")
    if por_posicao:
        inicio = PERIODO_INICIO
        fim = periodo.date_input("Posição em", PERIODO_FIM, min_value=PERIODO_INICIO, max_value=PERIODO_FIM,
                                 format="DD/MM/YYYY", key="parte9_corte", width=165)
    elif modo != COMPARACAO_ANUAL:
        padrao = RECORTES_DEMO.get(codigo, (PERIODO_INICIO, PERIODO_FIM))
        intervalo = periodo.date_input(
            "Período", padrao, min_value=PERIODO_INICIO, max_value=PERIODO_FIM, format="DD/MM/YYYY",
            key=f"parte9_janela_{codigo}" if codigo in RECORTES_DEMO else "parte9_janela", width=LARGURA_FILTRO_PRINCIPAL,
        )
        if len(intervalo) != 2:
            st.info("Selecione o início e o fim do período.")
            st.stop()
        inicio, fim = intervalo

filtros = {}
with st.container(horizontal=True, wrap=True, vertical_alignment="bottom", gap="xsmall"):
    if codigo not in {"P085", "P088", "P089"}:
        with st.popover("Filtros", icon=":material/filter_list:"):
            if codigo == "P081":
                segmentos = sorted(base["Contratos"]["segmento"].dropna().unique())
                filtros["segmentos"] = st.multiselect("Segmentos", segmentos, placeholder="Todos os segmentos",
                                                      key="parte9_segmentos")
            if codigo in {"P081", "P082", "P083", "P084", "P087"}:
                clientes = base["Contratos"].set_index("contrato_id")["cliente_ficticio"].to_dict()
                filtros["contrato_id"] = st.selectbox(
                    "Contrato ou cliente de referência", [None, *clientes],
                    format_func=lambda c: f"{c} · {clientes[c]}" if c else "Todos", key="parte9_cliente",
                )
            if codigo == "P086":
                equipes = base["Equipes"].set_index("equipe_id")["equipe"].to_dict()
                filtros["equipe"] = st.selectbox(
                    "Equipe técnica", [None, *equipes], format_func=lambda c: equipes.get(c, "Todas"), key="parte9_equipe",
                )
            if codigo == "P090":
                centros = sorted(base["Orcamento_Fin_CC"]["centro_custo"].unique())
                filtros["centro"] = st.selectbox("Centro de custo", [None, *centros], format_func=lambda c: c or "Todos",
                                                key="parte9_centro")
    if any(filtros.values()):
        st.caption("Filtros ativos")
    if codigo == "P085":
        filtros["semanas"] = st.selectbox("Horizonte (semanas)", [4, 8, 12, 16], index=1, key="parte9_semanas", width=172)
    if codigo == "P087":
        filtros["agrupamento"] = st.slider("Parcela do ganho com agrupamento", 0, 100, 100, format="%d%%",
                                          key="parte9_agrupamento", width=240) / 100
    ajuda = st.popover("Como ler", icon=":material/info:")

if modo == COMPARACAO_ANUAL:
    with ajuda:
        st.write("Compara doze pares de meses de 2027 e 2028, incluindo serviços, vendas, locação e comissões. "
                 "A margem percentual usa a contribuição dividida pela receita líquida de cada mês. "
                 "A diferença entre margens percentuais é mostrada em pontos percentuais. "
                 "A variação relativa em reais requer valor positivo em 2027.")
    exibir_comparacao_financeira(base, **filtros)
    st.stop()

if codigo == "P088":
    filtros["pesos"] = st.session_state.get("parte9_mix_atual")
    if modo == "Simular":
        base_mix = construir_etapa_financas(base, codigo, inicio, fim).registros.set_index("atividade_mix")["mix_pct"]
        pesos = filtros["pesos"] or {c: round(100 * base_mix[c], 1) for c in ATIVIDADES_MIX}
        with st.form("parte9_simular_mix", border=False):
            st.caption("Informe pesos relativos. Cada participação é calculada sobre a soma dos pesos.")
            with st.container(horizontal=True, wrap=True, gap="xsmall"):
                preenchidos = {c: st.number_input(c, 0.0, 100.0, float(pesos[c]), step=1.0, width=165,
                                                 key=f"parte9_peso_{i}") for i, c in enumerate(ATIVIDADES_MIX)}
            aplicar = st.form_submit_button("Recalcular equilíbrio", icon=":material/calculate:")
        if aplicar:
            if not any(preenchidos.values()):
                st.warning("Informe ao menos um peso positivo.")
            else:
                st.session_state["parte9_mix_atual"] = preenchidos
                filtros["pesos"] = preenchidos
        if st.button("Usar mix histórico", key="parte9_limpar_mix"):
            st.session_state.pop("parte9_mix_atual", None)
            for i in range(len(ATIVIDADES_MIX)):
                st.session_state.pop(f"parte9_peso_{i}", None)
            st.rerun()

if codigo == "P089":
    referencia = PremissasCenario(recebimento=parametro_fin(base, "recebimento_cenario_pct"),
                                 pagamento=parametro_fin(base, "pagamento_cenario_pct"))
    filtros["cenario"] = st.session_state.get("parte9_cenario_atual", referencia)
    if modo == "Simular":
        premissas = filtros["cenario"]
        campos = [("preco", "Preço (%)"), ("materiais", "Materiais (%)"), ("horas_extras", "Horas extras (%)"),
                  ("utilizacao_frota", "Uso da frota (%)"), ("volume_vendas", "Volume de vendas (%)"),
                  ("recebimento", "Variação recebida (%)"), ("pagamento", "Variação paga (%)")]
        with st.form("parte9_simular_cenario", border=False):
            st.caption("Preço, custos, uso e volume são variações relativas à base. Recebimento e pagamento medem a parcela da variação que afeta o caixa.")
            with st.container(horizontal=True, wrap=True, gap="xsmall"):
                entradas = {}
                for campo, rotulo in campos:
                    minimo = 0.0 if campo in {"recebimento", "pagamento"} else -100.0
                    entradas[campo] = st.number_input(rotulo, minimo, 100.0, round(100.0 * getattr(premissas, campo), 2),
                                                      step=1.0, width=149, key=f"parte9_cenario_{campo}") / 100
            aplicar = st.form_submit_button("Recalcular cenário", icon=":material/calculate:")
        if aplicar:
            filtros["cenario"] = PremissasCenario(**entradas)
            st.session_state["parte9_cenario_atual"] = filtros["cenario"]
        if st.button("Usar cenário base", key="parte9_limpar_cenario"):
            st.session_state.pop("parte9_cenario_atual", None)
            for campo, _ in campos:
                st.session_state.pop(f"parte9_cenario_{campo}", None)
            st.rerun()

painel = construir_etapa_financas(base, codigo, inicio, fim, **filtros)
with ajuda:
    st.markdown(f"**{ETAPAS_PARTE_9[codigo].titulo}**")
    st.write(painel.nota)

if painel.registros.empty:
    st.info("Nenhum registro corresponde ao recorte escolhido.")
    st.stop()

if modo != "Simular" and (filtros.get("pesos") or "parte9_cenario_atual" in st.session_state and codigo == "P089"):
    st.caption("Premissas simuladas ativas")

with st.container(horizontal=True, wrap=True, gap="xsmall"):
    for rotulo, valor in painel.indicadores:
        st.metric(rotulo, valor, border=True, width=225)

if modo == "Receita × margem":
    dados = painel.registros.dropna(subset=["margem_pct"])
    if dados.empty:
        st.info("Nenhum contrato do recorte tem receita suficiente para calcular a margem percentual.")
    else:
        grafico = alt.Chart(dados).mark_circle(size=95, opacity=0.85).encode(
            x=alt.X("valor_receita_liquida:Q", title="Receita líquida (R$)", axis=alt.Axis(format="~s")),
            y=alt.Y("margem_pct:Q", title="Margem de contribuição (%)", axis=alt.Axis(format=".0%")),
            color=alt.Color("segmento:N", title="Segmento", legend=alt.Legend(orient="bottom")),
            tooltip=[alt.Tooltip("contrato_id:N", title="Contrato"), alt.Tooltip("cliente_ficticio:N", title="Cliente"),
                     alt.Tooltip("valor_receita_liquida:Q", title="Receita líquida (R$)", format=",.2f"),
                     alt.Tooltip("margem_pct:Q", title="Margem", format=".1%")],
        ).properties(title="Receita e margem de contribuição por contrato", height=310)
        st.altair_chart(grafico, alt="Relação entre receita líquida e margem de contribuição por contrato")
elif modo == "Gráfico":
    if painel.grafico.empty:
        st.info("Sem valores apuráveis para o gráfico.")
        st.stop()
    quadro = alt.Chart(painel.grafico)
    unidade = painel.unidade
    formato = ".0%" if unidade == "%" else ",.2f"
    legenda = alt.Color("serie:N", title=None, legend=(
        alt.Legend(orient="bottom") if painel.grafico["serie"].nunique() > 1 else None
    ))
    valor = alt.Tooltip("valor:Q", title=unidade, format=formato)
    eixo_valores = alt.Axis(format=".0%" if unidade == "%" else ",.0f", tickCount=7)
    if codigo in {"P085", "P090"}:
        data_formato = "%d/%m" if codigo == "P085" else "%m/%y"
        grafico = quadro.mark_line(point=True).encode(
            x=alt.X("categoria:T", title=None, axis=alt.Axis(format=data_formato, labelOverlap="greedy")),
            y=alt.Y("valor:Q", title=unidade, axis=eixo_valores),
            color=legenda, strokeDash=alt.StrokeDash("serie:N", legend=None),
            tooltip=[alt.Tooltip("categoria:T", title="Data", format="%d/%m/%Y"), "serie:N", valor],
        )
    else:
        grafico = quadro.mark_bar(cornerRadius=2).encode(
            x=alt.X("valor:Q", title=unidade, axis=eixo_valores),
            y=alt.Y("categoria:N", title=None, sort=None, axis=alt.Axis(labelLimit=175)),
            color=legenda, yOffset="serie:N",
            tooltip=[alt.Tooltip("categoria:N", title="Grupo"), "serie:N", valor],
        )
    st.altair_chart(grafico.properties(title=painel.titulo, height=310), alt=painel.titulo)
else:
    exibido = painel.registros if modo in {"Registros", "Simular"} else painel.detalhe
    if exibido is None or exibido.empty:
        st.info("Nenhum registro nesta visualização para o recorte escolhido.")
        st.stop()
    rotulos = {
        "origem_id": "Referência da origem", "valor_contribuicao": "Margem de contribuição", "horas_tecnicas": "Horas técnicas",
        "valor_margem_por_hora": "Margem por hora técnica", "valor_aberto": "Saldo em aberto",
        "alerta": "Receita cresceu e contribuição caiu", "competencia": "Competência",
    }
    configuracao, formatos = {}, {}
    for coluna in exibido:
        rotulo = rotulos.get(coluna, rotulo_registro(coluna))
        if pd.api.types.is_datetime64_any_dtype(exibido[coluna]):
            formato = "MM/YYYY" if coluna == "competencia" else "DD/MM/YYYY"
            configuracao[coluna] = st.column_config.DateColumn(rotulo, format=formato)
        elif coluna.endswith("_pct"):
            configuracao[coluna] = st.column_config.NumberColumn(rotulo, format="percent")
        elif coluna.startswith(("valor_", "custo_", "despesa_")):
            configuracao[coluna] = st.column_config.NumberColumn(rotulo)
            formatos[coluna] = moeda_br
        else:
            configuracao[coluna] = rotulo
    st.dataframe(exibido.style.format(formatos, na_rep="—") if formatos else exibido, hide_index=True,
                 height=150 if modo == "Simular" else 350, column_config=configuracao, alt=f"{modo} de {ETAPAS_PARTE_9[codigo].titulo}")
    exportar = exibido
    if codigo == "P089":
        exportar = exibido.assign(**{f"premissa_{c}_pct": v for c, v in asdict(filtros["cenario"]).items()})
    st.download_button("Baixar CSV", csv_para_download(exportar), f"{codigo.lower()}_financas.csv", "text/csv",
                       icon=":material/download:", on_click="ignore")

st.caption(f"Posição em {fim:%d/%m/%Y}" if por_posicao else f"Recorte de {inicio:%d/%m/%Y} a {fim:%d/%m/%Y}")
