"""Painel compacto de operações de campo, qualidade e limpeza."""

from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st

from src.configuracao import PERIODO_FIM, PERIODO_INICIO
from src.dados import CHAVES_CAMPO
from src.formatadores import moeda_br
from src.parte5_campo import ETAPAS_PARTE_5, construir_etapa_parte5, equipes_campo
from src.ui import LARGURA_FILTRO_PRINCIPAL, carregar_base_ou_parar, csv_para_download, rotulo_registro


st.title("Campo, Qualidade e Limpeza", icon=":material/groups:")
st.caption("P041–P050 · dados fictícios · equipes de campo, segurança, qualidade, limpeza e aceite")
base = carregar_base_ou_parar()
if not CHAVES_CAMPO.keys() <= base.keys():
    st.error("Atualize o Excel demonstrativo indicado no README para carregar os dados de campo.")
    st.stop()

detalhamentos = {"P045": "Eventos", "P047": "Por contrato", "P049": "Reclamações"}
with st.container(horizontal=True, wrap=True, vertical_alignment="bottom", gap="xsmall"):
    codigo = st.selectbox(
        "Etapa", list(ETAPAS_PARTE_5), format_func=lambda c: f"{c} · {ETAPAS_PARTE_5[c].titulo}",
        key="parte5_etapa", width=LARGURA_FILTRO_PRINCIPAL,
    )
    equipes = equipes_campo(base, codigo)
    equipe = st.selectbox("Equipe", ["Todas", *equipes], format_func=lambda c: equipes.get(c, "Todas as equipes"),
                          key="parte5_equipe", width=205)
    intervalo = st.date_input(
        "Período", value=(PERIODO_INICIO, PERIODO_FIM), min_value=PERIODO_INICIO,
        max_value=PERIODO_FIM, format="DD/MM/YYYY", key="parte5_periodo", width=LARGURA_FILTRO_PRINCIPAL,
    )
    visoes = ["Gráfico", "Registros"]
    if codigo in detalhamentos:
        visoes.append(detalhamentos[codigo])
    exibicao = st.segmented_control(
        "Exibição", visoes, default="Gráfico", required=True,
        key=f"parte5_exibicao_{codigo}" if codigo in detalhamentos else "parte5_exibicao",
    )

if len(intervalo) != 2:
    st.info("Selecione a data inicial e a data final.")
    st.stop()
inicio, fim = intervalo
equipe_id = None if equipe == "Todas" else equipe

filtros: dict[str, str] = {}
with st.container(horizontal=True, wrap=True, vertical_alignment="bottom", gap="xsmall"):
    if codigo == "P041":
        with st.popover("Filtros da agenda", icon=":material/tune:"):
            candidatos = base["Agenda_Campo"]
            if equipe_id is not None:
                candidatos = candidatos[candidatos["equipe_id"].eq(equipe_id)]
            ids = set(candidatos["colaborador_id"].dropna())
            nomes = base["Colaboradores"].loc[base["Colaboradores"]["colaborador_id"].isin(ids)].set_index(
                "colaborador_id",
            )["nome_ficticio"].to_dict()
            pessoas = sorted(nomes, key=nomes.get)
            tecnico = st.selectbox("Técnico", ["Todos", *pessoas], format_func=lambda c: nomes.get(c, c))
            contratos = base["Ordens_Servico"].loc[
                base["Ordens_Servico"]["os_id"].isin(candidatos["os_id"]), "contrato_id",
            ]
            clientes = base["Contratos"].loc[base["Contratos"]["contrato_id"].isin(contratos), "cliente_ficticio"]
            cliente = st.selectbox("Cliente", ["Todos", *sorted(clientes.unique())])
            local = st.selectbox("Local", ["Todos", *sorted(candidatos["local"].unique())])
            filtros = {chave: valor for chave, valor in [("tecnico", tecnico), ("cliente", cliente), ("local", local)]
                       if valor != "Todos"}
        if filtros:
            st.caption(f"Filtros adicionais ativos: {len(filtros)}")
    if codigo == "P044":
        agrupamento = st.segmented_control("Agrupar por", ["Região", "Cliente"], default="Região", required=True)
        filtros["agrupar_por"] = "cliente_ficticio" if agrupamento == "Cliente" else "regiao"
    if codigo == "P046":
        grupos = {"Causa": "causa", "Serviço": "servico", "Reincidência": "reincidencia"}
        agrupamento = st.segmented_control("Agrupar por", list(grupos), default="Causa", required=True)
        filtros["agrupar_por"] = grupos[agrupamento]
    painel = construir_etapa_parte5(base, codigo, inicio, fim, equipe_id, **filtros)
    with st.popover("Como ler", icon=":material/info:"):
        st.markdown(f"**{ETAPAS_PARTE_5[codigo].titulo}**")
        st.write(painel.nota)

if painel.registros.empty:
    st.info("Nenhum registro corresponde aos filtros desta etapa.")
    st.stop()

with st.container(horizontal=True, wrap=True, gap="xsmall"):
    for rotulo, valor in painel.indicadores:
        st.metric(rotulo, valor, border=True, width=220)

if exibicao == "Gráfico":
    formato = ",.2f" if painel.unidade == "R$" else ",.1f" if painel.unidade == "horas" else ",.0f"
    campos = [
        alt.Tooltip("categoria:N", title="Grupo"), alt.Tooltip("serie:N", title="Indicador"),
        alt.Tooltip("valor:Q", title=painel.unidade, format=formato),
    ]
    if "horas_exposicao" in painel.grafico:
        campos.append(alt.Tooltip("horas_exposicao:Q", title="Horas de exposição", format=",.1f"))
    eixos = {
        "x": alt.X("valor:Q", title=painel.unidade, axis=alt.Axis(format=formato)),
        "y": alt.Y("categoria:N", title=None, axis=alt.Axis(labelLimit=195)),
        "color": alt.Color("serie:N", title=None),
        "tooltip": campos,
    }
    if codigo not in {"P043", "P044", "P046", "P048"}:
        eixos["yOffset"] = alt.YOffset("serie:N")
    if painel.grafico.empty or painel.grafico["valor"].isna().all():
        st.info("Não há valores apuráveis para montar este gráfico.")
    else:
        visual = alt.Chart(painel.grafico).mark_bar(cornerRadius=2).encode(**eixos).properties(
            title=painel.titulo, height=310,
        )
        st.altair_chart(visual, alt=painel.titulo)
else:
    tabela = painel.registros if exibicao == "Registros" else painel.detalhe
    if tabela is None or tabela.empty:
        st.info("Nenhum registro nesta visualização para o período escolhido.")
    else:
        rotulos = {
            "agenda_id": "Agenda", "visita_id": "Visita", "nc_id": "Desvio", "nc_origem_id": "Desvio anterior",
            "regiao": "Região", "servico": "Serviço", "situacao": "Situação", "eficacia": "Eficácia",
            "horas_ferias": "Férias (h)", "horas_liquidas": "Capacidade líquida (h)", "horas_demanda": "Demanda (h)",
            "horas_exposicao": "Exposição (h)", "ocorrencias_por_mil_h": "Ocorrências por 1.000 h",
            "area_atendida_m2": "Área atendida (m²)", "valor_dependente": "Faturamento condicionado",
            "margem_consumida_pct": "Margem de referência consumida", "alerta_qualidade": "Reincidência com frequência cumprida",
            "frequencia_cumprida_pct": "Frequência cumprida", "aprovacao_pct": "Aprovação na inspeção",
            "intervalo_min": "Tempo disponível (min)", "deslocamento_min": "Deslocamento estimado (min)",
        }
        configuracao = {}
        moeda = {}
        for coluna in tabela:
            nome = rotulos.get(coluna, rotulo_registro(coluna))
            if pd.api.types.is_datetime64_any_dtype(tabela[coluna]):
                formato_data = "MM/YYYY" if coluna == "mes_referencia" else "DD/MM/YYYY"
                if coluna in {"data_inicio", "data_fim"}:
                    configuracao[coluna] = st.column_config.DatetimeColumn(nome, format="DD/MM/YYYY HH:mm")
                else:
                    configuracao[coluna] = st.column_config.DateColumn(nome, format=formato_data)
            elif coluna.endswith("_pct"):
                configuracao[coluna] = st.column_config.NumberColumn(nome, format="percent")
            elif coluna.startswith(("custo_", "valor_", "margem_referencia")):
                configuracao[coluna] = st.column_config.NumberColumn(nome)
                moeda[coluna] = moeda_br
            else:
                configuracao[coluna] = nome
        st.dataframe(
            tabela.style.format(moeda, na_rep="—") if moeda else tabela,
            height=350, hide_index=True, column_config=configuracao,
            alt=f"{exibicao} de {ETAPAS_PARTE_5[codigo].titulo}",
        )
        st.download_button("Baixar CSV", csv_para_download(tabela), f"{codigo.lower()}_{'registros' if exibicao == 'Registros' else 'detalhe'}.csv",
                           "text/csv", icon=":material/download:")

st.caption(f"Período selecionado: {inicio:%d/%m/%Y} a {fim:%d/%m/%Y} · base demonstrativa de campo")
