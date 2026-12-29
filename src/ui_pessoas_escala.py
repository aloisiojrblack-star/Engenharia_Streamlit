"""Consulta de cadastro e ocorrências da base demonstrativa 5x2."""

from calendar import monthrange

import pandas as pd
import streamlit as st

from src.pessoas_escala import FERIAS, cadastro_escala, ocorrencias_escala
from src.ui_periodo_escala import selecionar_periodo


def exibir_pessoas_escala(base: dict) -> None:
    pessoas = cadastro_escala(base)
    with st.container(horizontal=True, wrap=True, vertical_alignment="bottom"):
        ver = st.segmented_control("Visualização", ["Cadastro", "Ocorrências"], default="Ocorrências", required=True)
        lotacao = st.selectbox("Lotação", ["Todas", *sorted(pessoas["lotacao"].dropna().unique())], width=212)
        if ver == "Ocorrências":
            eventos = ocorrencias_escala(base)
            tipo = st.selectbox("Ocorrência", ["Todas", *sorted(eventos["tipo"].unique())], width=245)
            recorte = st.segmented_control("Período", ["Base completa", "Mês"], default="Base completa", required=True)
            if recorte == "Mês":
                mes = selecionar_periodo("pessoas_escala", semanal=False)
                fim = mes.replace(day=monthrange(mes.year, mes.month)[1])
                eventos = eventos[eventos["data_fim"].ge(pd.Timestamp(mes)) & eventos["data_inicio"].le(pd.Timestamp(fim))]
    if lotacao != "Todas":
        pessoas = pessoas[pessoas["lotacao"].eq(lotacao)]
    rotulos = {"pessoa_id": "ID", "nome_ficticio": "Pessoa fictícia", "cargo": "Cargo", "lotacao": "Lotação",
               "data_admissao": "Admissão", "tipo": "Ocorrência", "data_inicio": "Início", "data_fim": "Fim",
               "disponivel_desde": "Direito adquirido em", "prazo_concessivo": "Prazo concessivo",
               "dias_gozo": "Gozo (dias)", "dias_abono": "Abono (dias)", "parcela": "Parcela"}
    datas = {coluna: st.column_config.DateColumn(format="DD/MM/YYYY") for coluna in
             ["Admissão", "Início", "Fim", "Direito adquirido em", "Prazo concessivo"]}
    if ver == "Cadastro":
        colunas = ["pessoa_id", "nome_ficticio", "cargo", "lotacao", "data_admissao"]
        st.dataframe(pessoas[colunas].sort_values("nome_ficticio").rename(columns=rotulos), hide_index=True,
                     height=350, column_config=datas, alt="Cargos e datas de admissão fictícias")
        return
    if tipo != "Todas":
        eventos = eventos[eventos["tipo"].eq(tipo)]
    tabela = eventos.merge(pessoas, on="pessoa_id", validate="many_to_one").sort_values(["data_inicio", "nome_ficticio"])
    colunas = ["nome_ficticio", "cargo", "lotacao", "tipo", "data_inicio", "data_fim"]
    if tipo == FERIAS and "Ferias_5x2" in base:
        vinculo = ["pessoa_id", "data_inicio", "data_fim"]
        detalhes = ["parcela", "dias_gozo", "dias_abono", "disponivel_desde", "prazo_concessivo"]
        tabela = tabela.merge(base["Ferias_5x2"][vinculo + detalhes], on=vinculo, validate="one_to_one")
        colunas += detalhes
    if tabela.empty:
        st.info("Nenhuma ocorrência para os filtros selecionados.")
        return
    st.dataframe(tabela[colunas].rename(columns=rotulos), hide_index=True, height=min(350, 36 + 32 * len(tabela)), column_config=datas,
                 alt="Férias, licenças, afastamentos e treinamento fictícios")
    with st.popover("Regras do cenário", icon=":material/info:"):
        st.write("Férias adquiridas a cada 12 meses, com concessão nos 12 meses seguintes. Os exemplos pressupõem direito a 30 dias "
                 "e incluem 30 dias corridos, 20 de gozo mais 10 de abono a pedido e duas parcelas de 15 dias com concordância.")
        st.write("A licença-maternidade do exemplo dura 120 dias. Os afastamentos têm datas fictícias. O treinamento admissional "
                 "ocupa o turno previsto nos dias de trabalho e fica fora da cobertura produtiva.")
        st.link_button("Consultar a CLT", "https://www.planalto.gov.br/ccivil_03/decreto-lei/del5452compilado.htm")
