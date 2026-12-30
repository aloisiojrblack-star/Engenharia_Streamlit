"""Tela educativa de transição tributária do consumo em 2027."""

from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st

from src.configuracao import DATA_INICIO_CBS_IBS_2027, FONTES_OFICIAIS
from src.formatadores import moeda_br, percentual_br
from src.tributacao import calcular_creditos_fornecedor, calcular_nota_servico, comparar_antes_depois
from src.ui import MESES, cabecalho_pagina, selecionar_ano_mes


cabecalho_pagina(
    "Reforma tributária 2027",
    "Simulador transparente para serviços, documentos e créditos de fornecedores",
    "SIMULAÇÃO 2027",
)
st.warning(
    "Simulação educacional com parâmetros gerais. Classificação do serviço, regime, município, "
    "benefícios e regras operacionais precisam de validação jurídica, fiscal e contábil.",
    icon="⚖️",
)

st.markdown(
    "**Linha do tempo aplicada no projeto:** o regime existente em 31/12/2026 é mantido até "
    "28/02/2027; a simulação inicia CBS/IBS em 01/03/2027. O ISS permanece parametrizado "
    "separadamente nesta fase."
)

regimes = {"Regular": "regular", "Simples tradicional": "simples_tradicional", "Simples híbrido": "simples_hibrido"}
with st.container(horizontal=True, wrap=True, vertical_alignment="bottom"):
    with st.container(width=220):
        valor_base = st.number_input("Valor base da operação (R$)", min_value=0.0, value=10000.0, step=500.0, format="%.2f")
    with st.container(width=220):
        regime_rotulo = st.selectbox("Regime da simulação", list(regimes))
    with st.container(width=180):
        aliquota_iss = st.number_input("ISS demonstrativo (%)", min_value=0.0, max_value=5.0, value=5.0, step=0.25) / 100
    with st.popover("DAS e créditos", icon=":material/tune:"):
        aliquota_outros = st.number_input("DAS/outros sobre a base (%)", min_value=0.0, max_value=30.0, value=0.0, step=0.1) / 100
        credito_cbs = st.number_input("Crédito CBS (R$)", min_value=0.0, value=0.0, step=100.0)
        credito_ibs = st.number_input("Crédito IBS (R$)", min_value=0.0, value=0.0, step=10.0)
        st.caption("O simulador limita cada crédito ao débito calculado neste documento.")

parametros = {
    "aliquota_iss": aliquota_iss,
    "regime": regimes[regime_rotulo],
    "aliquota_das_ou_outros": aliquota_outros,
    "credito_cbs": credito_cbs,
    "credito_ibs": credito_ibs,
}
simulador, comparativo, processos = st.tabs(["Simular documento", "Como era × como fica", "Processos e controles"])


def exibir_documento(referencia: date) -> None:
    resultado = calcular_nota_servico(valor_base, referencia, **parametros)
    st.success(str(resultado["regra"]))
    with st.container(horizontal=True, wrap=True, gap="small"):
        st.metric("CBS", moeda_br(resultado["cbs"]), width=185)
        st.metric("IBS", moeda_br(resultado["ibs"]), width=185)
        st.metric("ISS parametrizado", moeda_br(resultado["iss"]), width=185)
        st.metric("Carga simulada", moeda_br(resultado["carga_total_simulada"]), width=185)
        st.metric("Total do documento", moeda_br(resultado["total_documento"]), width=185)
    st.caption(str(resultado["descricao_regra"]))

    memoria = pd.DataFrame(
        [
            ("Valor base", resultado["valor_base"]), ("PIS", resultado["pis"]),
            ("Cofins", resultado["cofins"]), ("CBS", resultado["cbs"]),
            ("IBS", resultado["ibs"]), ("ISS parametrizado", resultado["iss"]),
            ("DAS/outros", resultado["das_ou_outros"]), ("Crédito CBS", -resultado["credito_cbs"]),
            ("Crédito IBS", -resultado["credito_ibs"]), ("Carga total simulada", resultado["carga_total_simulada"]),
            ("Total do documento", resultado["total_documento"]),
        ],
        columns=["Componente", "Valor"],
    )
    memoria["Valor"] = memoria["Valor"].map(float)
    st.dataframe(
        memoria.style.format({"Valor": moeda_br}),
        width="stretch",
        hide_index=True,
        height=275,
        alt="Memória de cálculo da simulação tributária",
    )


with simulador:
    with st.container(horizontal=True, wrap=True, gap="xsmall"):
        inicio, fim = selecionar_ano_mes(
            "reforma_emissao", ano_padrao=DATA_INICIO_CBS_IBS_2027.year, mes_padrao=DATA_INICIO_CBS_IBS_2027.month,
        )
    if inicio.month == fim.month:
        exibir_documento(inicio)
    else:
        st.caption("Simulação de uma operação com os mesmos parâmetros em cada mês do ano.")
        colunas = {
            "pis": "PIS", "cofins": "Cofins", "cbs": "CBS", "ibs": "IBS", "iss": "ISS",
            "das_ou_outros": "DAS/outros", "credito_cbs": "Crédito CBS", "credito_ibs": "Crédito IBS",
            "carga_total_simulada": "Carga simulada", "total_documento": "Total do documento",
        }
        linhas = []
        for mes, nome in enumerate(MESES, 1):
            resultado = calcular_nota_servico(valor_base, date(inicio.year, mes, 1), **parametros)
            valores = {rotulo: float(resultado[campo]) for campo, rotulo in colunas.items()}
            linhas.append({"Mês": nome, **valores, "Regra simulada": resultado["regra"]})
        st.dataframe(
            pd.DataFrame(linhas).style.format(dict.fromkeys(colunas.values(), moeda_br)),
            width="stretch", hide_index=True, height=385,
            alt="Simulações tributárias de janeiro a dezembro com a mesma base por operação",
        )

with comparativo:
    quadro = comparar_antes_depois(valor_base, **parametros)
    colunas_moeda = ["Até 28/02/2027", "Desde 01/03/2027", "Diferença"]
    quadro[colunas_moeda + ["Variação %"]] = quadro[colunas_moeda + ["Variação %"]].astype(float)
    formatos = {coluna: moeda_br for coluna in colunas_moeda}
    formatos["Variação %"] = lambda taxa: percentual_br(taxa, 2)
    st.dataframe(
        quadro.style.format(formatos, na_rep="—"),
        width="stretch",
        hide_index=True,
        height=355,
        alt="Valores por componente antes e depois da transição tributária",
        column_config={
            "Até 28/02/2027": st.column_config.NumberColumn("Como era · até 28/02/2027"),
            "Desde 01/03/2027": st.column_config.NumberColumn("Como fica · desde 01/03/2027"),
            "Diferença": st.column_config.NumberColumn("Diferença em R$"),
        },
    )
    st.caption(
        "Variação = diferença dividida pelo valor anterior. O traço indica base anterior zero. "
        "O total do documento inclui CBS e IBS destacados. A carga simulada desconta os créditos aplicáveis."
    )

with processos:
    st.subheader("Crédito de fornecedor")
    compra = st.number_input("Valor base da compra", min_value=0.0, value=5000.0, step=250.0)
    with st.container(horizontal=True, wrap=True, gap="small"):
        documento = st.checkbox("Documento fiscal idôneo", value=True)
        extinto = st.checkbox("Tributo extinto/pago", value=True)
        empresarial = st.checkbox("Uso na atividade empresarial", value=True)
    calculo_credito = calcular_creditos_fornecedor(
        compra,
        DATA_INICIO_CBS_IBS_2027,
        documento_idoneo=documento,
        tributo_extinto=extinto,
        uso_empresarial=empresarial,
    )
    with st.container(horizontal=True, wrap=True, gap="small"):
        st.metric("Crédito CBS potencial", moeda_br(calculo_credito["credito_cbs"]), width=185)
        st.metric("Crédito IBS potencial", moeda_br(calculo_credito["credito_ibs"]), width=185)

    st.subheader("Checklist de processo")
    st.markdown(
        "- Atualizar emissor de NF-e/NFS-e e testar novos campos em ambiente homologado.\n"
        "- Guardar documento, classificação, evidência de pagamento/extinção e vínculo empresarial.\n"
        "- Conciliar split payment, débitos e créditos por documento.\n"
        "- Versionar alíquotas, exceções e data de vigência; não embutir regras na interface.\n"
        "- Manter recibos apenas para finalidades permitidas; serviço sujeito a nota deve seguir o documento fiscal aplicável.\n"
        "- Folha salarial não é base de CBS; seus cálculos de jornada ficam na tela Escala 5x2."
    )

st.divider()
with st.container(horizontal=True, wrap=True, gap="small"):
    st.link_button("Cronograma da Receita", FONTES_OFICIAIS["reforma_cronograma"])
    st.link_button("Adiamento para março/2027", FONTES_OFICIAIS["reforma_adiamento"])
    st.link_button("Parâmetros CBS 2027", FONTES_OFICIAIS["cbs_2027"])

