"""Painel compacto de locação sem operador e suporte de TI."""

from datetime import date, timedelta

import altair as alt
import pandas as pd
import streamlit as st

from src.configuracao import PERIODO_FIM, PERIODO_INICIO
from src.formatadores import moeda_br
from src.parte8_comum import ETAPAS_PARTE_8
from src.parte8_locacao import construir_etapa_locacao, simular_reserva
from src.parte8_suporte import construir_etapa_suporte
from src.ui import LARGURA_FILTRO_PRINCIPAL, carregar_base_ou_parar, csv_para_download, rotulo_registro


st.title("Locação e Suporte de TI", icon=":material/construction:")
st.caption("P071–P080 · frota sem operador e atendimento com dados fictícios")
base = carregar_base_ou_parar()

detalhes = {
    "P072": "Por mês", "P073": "Conflitos", "P074": "Avarias", "P075": "Por equipamento",
    "P077": "Alertas", "P078": "Por cliente", "P079": "Chamados", "P080": "Excedentes",
}
horizonte = PERIODO_FIM + timedelta(days=62)
with st.container(horizontal=True, wrap=True, vertical_alignment="bottom", gap="xsmall"):
    codigo = st.selectbox(
        "Etapa", list(ETAPAS_PARTE_8), format_func=lambda c: f"{c} · {ETAPAS_PARTE_8[c].titulo}",
        key="parte8_etapa", width=LARGURA_FILTRO_PRINCIPAL,
    )
    locacao = ETAPAS_PARTE_8[codigo].numero <= 75
    if codigo == "P071":
        inicio = PERIODO_INICIO
        fim = st.date_input("Posição em", PERIODO_FIM, min_value=PERIODO_INICIO, max_value=PERIODO_FIM,
                            format="DD/MM/YYYY", key="parte8_posicao", width=165)
    elif codigo == "P080":
        meses = sorted(base["Franquias_Suporte_TI"]["competencia"].dt.date.unique(), reverse=True)
        inicio = st.selectbox("Competência", meses, format_func=lambda m: m.strftime("%m/%Y"), key="parte8_mes", width=130)
        ultimo = min((pd.Timestamp(inicio) + pd.offsets.MonthEnd()).date(), PERIODO_FIM)
        fim = st.date_input("Posição em", ultimo, min_value=inicio, max_value=ultimo,
                            format="DD/MM/YYYY", key=f"parte8_corte_{inicio:%Y%m}", width=165)
    else:
        agenda = codigo == "P073"
        mes_seguinte = (pd.Timestamp(PERIODO_FIM) + pd.offsets.MonthEnd()).date()
        valor = (PERIODO_FIM.replace(day=1), mes_seguinte) if agenda else (PERIODO_INICIO, PERIODO_FIM)
        intervalo = st.date_input(
            "Janela da agenda" if agenda else "Período", valor, min_value=PERIODO_INICIO,
            max_value=horizonte if agenda else PERIODO_FIM, format="DD/MM/YYYY",
            key="parte8_agenda" if agenda else "parte8_periodo", width=LARGURA_FILTRO_PRINCIPAL,
        )
        if len(intervalo) != 2:
            st.info("Selecione o início e o fim do período.")
            st.stop()
        inicio, fim = intervalo
    modos = ["Gráfico", "Registros"]
    if codigo in detalhes:
        modos.append(detalhes[codigo])
    if codigo == "P073":
        modos.append("Simular")
    modo = st.segmented_control("Exibição", modos, default="Gráfico", required=True, key=f"parte8_modo_{codigo}")

filtros = {}
with st.container(horizontal=True, wrap=True, vertical_alignment="bottom", gap="xsmall"):
    with st.popover("Filtros", icon=":material/filter_list:"):
        if locacao:
            frota = base["Frota_Locacao"]
            familias = sorted(frota["familia"].unique())
            filtros["familia"] = st.selectbox("Família", [None, *familias], format_func=lambda f: f or "Todas",
                                            key="parte8_familia")
            frota_filtrada = frota.loc[frota["familia"].eq(filtros["familia"])] if filtros["familia"] else frota
            nomes = frota_filtrada.set_index("frota_id")["equipamento"].to_dict()
            filtros["frota_id"] = st.selectbox("Equipamento", [None, *nomes], format_func=lambda i: nomes.get(i, "Todos"),
                                             key="parte8_frota")
        else:
            regras = base["Contratos_SLA_TI"]
            contratos = base["Contratos"].loc[lambda c: c["contrato_id"].isin(regras["contrato_id"])]
            clientes = contratos.set_index("contrato_id")["cliente_ficticio"].to_dict()
            filtros["contrato_id"] = st.selectbox("Cliente", [None, *clientes], format_func=lambda i: clientes.get(i, "Todos"),
                                                 key="parte8_cliente")
            if codigo != "P080":
                ativos = base["Ativos_Suporte_TI"].merge(regras[["sla_ti_id", "contrato_id"]], on="sla_ti_id")
                if filtros["contrato_id"]:
                    ativos = ativos.loc[ativos["contrato_id"].eq(filtros["contrato_id"])]
                nomes = (ativos.set_index("ativo_ti_id")["ativo"] + " · " + ativos.set_index("ativo_ti_id")["unidade"]).to_dict()
                filtros["ativo_ti_id"] = st.selectbox("Ativo", [None, *nomes],
                                                     format_func=lambda i: f"{i} · {nomes[i]}" if i else "Todos",
                                                     key="parte8_ativo")
            if codigo == "P076":
                for campo, rotulo in [("natureza", "Natureza"), ("categoria", "Categoria"), ("impacto", "Impacto")]:
                    opcoes = sorted(base["Chamados_TI"][campo].unique())
                    filtros[campo] = st.selectbox(rotulo, [None, *opcoes], format_func=lambda i: i or "Todos",
                                                 key=f"parte8_{campo}")
                filtros["situacao"] = st.selectbox("Situação", [None, "Aberto", "Em atendimento", "Reaberto", "Resolvido"],
                                                  format_func=lambda i: i or "Todas", key="parte8_situacao")
    if any(filtros.values()):
        st.caption("Filtros ativos")
    construir = construir_etapa_locacao if locacao else construir_etapa_suporte
    painel = construir(base, codigo, inicio, fim, **filtros)
    with st.popover("Como ler", icon=":material/info:"):
        st.markdown(f"**{ETAPAS_PARTE_8[codigo].titulo}**")
        st.write(painel.nota)

if modo == "Simular":
    frota_teste = frota_filtrada if not filtros["frota_id"] else frota_filtrada.loc[
        frota_filtrada["frota_id"].eq(filtros["frota_id"])
    ]
    escolhas = frota_teste.set_index("frota_id")["equipamento"].to_dict()
    with st.form("parte8_simulacao", border=False):
        with st.container(horizontal=True, wrap=True, vertical_alignment="bottom", gap="xsmall"):
            equipamento = st.selectbox("Equipamento da simulação", list(escolhas), format_func=escolhas.get,
                                       key="parte8_simular_frota", width=315)
            locacao_futura = st.date_input(
                "Primeiro e último dia locado", (date(2028, 7, 2), date(2028, 7, 8)),
                min_value=PERIODO_INICIO, max_value=horizonte, format="DD/MM/YYYY", key="parte8_simular_periodo", width=255,
            )
            preparo = st.number_input("Preparo e ida (dias)", 0, 21, 2, key="parte8_simular_preparo", width=175)
            retorno = st.number_input("Retirada e retorno (dias)", 0, 21, 1, key="parte8_simular_retorno", width=190)
        calcular = st.form_submit_button("Conferir disponibilidade", icon=":material/event_available:")
    if calcular:
        if len(locacao_futura) != 2:
            st.info("Selecione o primeiro e o último dia locado.")
            st.stop()
        corte = min(fim, PERIODO_FIM)
        try:
            de, livre, conflitos = simular_reserva(base, equipamento, *locacao_futura, preparo, retorno, corte)
        except ValueError as erro:
            st.warning(str(erro))
            st.stop()
        st.caption(f"Bloqueio de {de:%d/%m/%Y} a {livre - timedelta(days=1):%d/%m/%Y} · agenda conhecida em {corte:%d/%m/%Y}")
        if conflitos.empty:
            st.success("Janela livre no calendário da demonstração.")
        else:
            st.warning(f"{len(conflitos)} compromisso(s) sobreposto(s).")
            tabela = conflitos[["referencia", "situacao", "inicio", "fim"]]
            st.dataframe(
                tabela, hide_index=True, height=205,
                column_config={c: st.column_config.DateColumn(r, format="DD/MM/YYYY") for c, r in [
                    ("inicio", "Início"), ("fim", "Liberação"),
                ]},
                alt="Compromissos em conflito com a reserva simulada",
            )
            st.download_button("Baixar conflitos", csv_para_download(tabela), "p073_conflitos_simulados.csv", "text/csv",
                               icon=":material/download:")
    st.stop()

if painel.registros.empty:
    st.info("Nenhum registro corresponde aos filtros desta etapa.")
    st.stop()

with st.container(horizontal=True, wrap=True, gap="xsmall"):
    for rotulo, valor in painel.indicadores:
        st.metric(rotulo, valor, border=True, width=218)

if modo == "Gráfico":
    quadro = alt.Chart(painel.grafico)
    if painel.grafico.empty:
        st.info("Sem valores apuráveis para o gráfico.")
        st.stop()
    if codigo == "P073":
        grafico = quadro.mark_bar(cornerRadius=2).encode(
            x=alt.X("inicio:T", title=None, axis=alt.Axis(format="%d/%m")),
            x2="fim:T", y=alt.Y("rotulo:N", title=None, sort=None, axis=alt.Axis(labelLimit=175)),
            color=alt.Color("situacao:N", title=None, legend=alt.Legend(orient="bottom")),
            stroke=alt.condition("datum.conflito", alt.value("#9F1239"), alt.value("transparent")),
            strokeWidth=alt.value(2),
            tooltip=[alt.Tooltip("rotulo:N", title="Equipamento / referência"), alt.Tooltip("situacao:N", title="Situação"),
                     alt.Tooltip("conflito:N", title="Sobreposição"), alt.Tooltip("inicio:T", title="Início", format="%d/%m"),
                     alt.Tooltip("fim:T", title="Liberação", format="%d/%m")],
        )
    else:
        unidade = painel.unidade
        formato = ".0%" if unidade == "%" else ",.2f" if unidade == "R$" else ",.1f" if unidade == "horas" else ",.0f"
        legenda = alt.Color("serie:N", title=None, legend=(
            alt.Legend(orient="bottom") if painel.grafico["serie"].nunique() > 1 else None
        ))
        valor = alt.Tooltip("valor:Q", title=unidade, format=formato)
        eixo = alt.Axis(format=formato, tickCount=7,
                        tickMinStep=1 if unidade not in {"%", "R$", "horas"} else alt.Undefined)
        if codigo in {"P072", "P075"}:
            grafico = quadro.mark_line(point=True).encode(
                x=alt.X("categoria:T", title=None, axis=alt.Axis(format="%m/%y", labelOverlap="greedy")),
                y=alt.Y("valor:Q", title=unidade, axis=eixo), color=legenda,
                tooltip=[alt.Tooltip("categoria:T", title="Mês", format="%m/%Y"), "serie:N", valor],
            )
        else:
            grafico = quadro.mark_bar(cornerRadius=2).encode(
                x=alt.X("valor:Q", title=unidade, axis=eixo),
                y=alt.Y("categoria:N", title=None, sort=None, axis=alt.Axis(labelLimit=165)),
                color=legenda, yOffset="serie:N",
                tooltip=[alt.Tooltip("categoria:N", title="Grupo"), "serie:N", valor],
            )
    st.altair_chart(grafico.properties(title=painel.titulo, height=315), alt=painel.titulo)
else:
    exibido = painel.registros if modo == "Registros" else painel.detalhe
    if exibido is None or exibido.empty:
        st.info("Nenhum registro nesta visualização para o recorte escolhido.")
        st.stop()
    nomes_colunas = {"referencia": "Referência", "inicio": "Início do preparo ou parada", "fim": "Liberação",
                     "frota_id": "Equipamento ID", "dias_janela_reabertura": "Janela de reabertura (dias)",
                     "elegivel_maduro": "Elegível com janela completa", "fcr_pct": "Resolvido no primeiro contato (%)"}
    configuracao, formatos = {}, {}
    for coluna in exibido:
        rotulo = nomes_colunas.get(coluna, rotulo_registro(coluna))
        if pd.api.types.is_datetime64_any_dtype(exibido[coluna]):
            if coluna in {"mes", "competencia"}:
                configuracao[coluna] = st.column_config.DateColumn(rotulo, format="MM/YYYY")
            elif locacao:
                configuracao[coluna] = st.column_config.DateColumn(rotulo, format="DD/MM/YYYY")
            else:
                configuracao[coluna] = st.column_config.DatetimeColumn(rotulo, format="DD/MM/YYYY HH:mm")
        elif coluna.endswith("_pct"):
            configuracao[coluna] = st.column_config.NumberColumn(rotulo, format="percent")
        elif coluna.startswith("valor_"):
            configuracao[coluna] = st.column_config.NumberColumn(rotulo)
            formatos[coluna] = moeda_br
        else:
            configuracao[coluna] = rotulo
    st.dataframe(exibido.style.format(formatos, na_rep="—") if formatos else exibido, hide_index=True,
                 height=350, column_config=configuracao, alt=f"{modo} de {ETAPAS_PARTE_8[codigo].titulo}")
    st.download_button("Baixar CSV", csv_para_download(exibido), f"{codigo.lower()}_locacao_ti.csv", "text/csv",
                       icon=":material/download:")

st.caption(f"Posição em {fim:%d/%m/%Y}" if codigo == "P071" else f"Recorte de {inicio:%d/%m/%Y} a {fim:%d/%m/%Y}")
