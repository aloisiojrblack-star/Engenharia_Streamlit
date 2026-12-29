"""Destaques acessíveis e informações de calendário na interface de escala."""

from datetime import date
from html import escape

import pandas as pd
import streamlit as st

from src import orientacao_escala as regra
from src.calendario_escala import CORES_DIAS, ROTULOS_DATAS, classificar_dia, feriado_oficial, rotulo_data
from src.configuracao import PERIODO_FIM, PERIODO_INICIO
from src.pessoas_escala import Restricoes, situacao_operacional


def estilo_dia(tipo: str) -> str:
    return f"background-color: {CORES_DIAS[tipo]}; color: #103C32" if tipo in CORES_DIAS else ""


def legenda_dias() -> None:
    rotulos = {"sábado": "Sábado", "domingo": "Domingo", "feriado": "Feriado", "facultativo": "Ponto facultativo",
               "a confirmar": "Data municipal a confirmar"}
    etiquetas = "".join(
        f'<span style="{estilo_dia(tipo)}; padding: 2px 8px; border-radius: 4px; font-size: 0.85rem;">{rotulo}</span>'
        for tipo, rotulo in rotulos.items()
    )
    st.html(f'<div style="display: flex; flex-wrap: wrap; gap: 4px 8px;" aria-label="Legenda de dias">{etiquetas}</div>')


def calendario_local() -> dict[date, str]:
    locais = st.session_state.setdefault("escala_feriados_locais", {})
    with st.popover("Feriados Municipais", icon=":material/event:",
                    help="Cadastre ou remova feriados confirmados do município da unidade."):
        st.caption("O calendário inclui os feriados nacionais, o feriado estadual de 9 de julho e o aniversário da "
                   "cidade de São Paulo em 25 de janeiro, referência para unidades na capital. Cadastre aqui outras "
                   "datas do município da unidade, como 8 de dezembro em Guarulhos. O cadastro fica nesta sessão.")
        dia = st.date_input("Data do feriado municipal", value=None, min_value=PERIODO_INICIO, max_value=PERIODO_FIM,
                            format="DD/MM/YYYY", key="escala_data_feriado")
        nome = st.text_input("Nome do feriado municipal", max_chars=80, key="escala_nome_feriado",
                             placeholder="Aniversário de Guarulhos")
        oficial = feriado_oficial(dia) if dia else None
        if oficial:
            st.info(f"Esta data já consta no calendário automático. {oficial}.")
        if st.button("Incluir feriado municipal", disabled=dia is None or bool(oficial) or not nome.strip(),
                     key="escala_incluir_feriado"):
            locais[dia] = nome.strip()
            st.rerun()
        if locais:
            excluir = st.selectbox("Feriado cadastrado", sorted(locais),
                                   format_func=lambda d: f"{d:%d/%m/%Y} · {locais[d]}", key="escala_excluir_feriado_data")
            if st.button("Remover feriado municipal", key="escala_remover_feriado"):
                locais.pop(excluir, None)
                st.rerun()
    return locais


def destacar_linhas(tabela: pd.DataFrame, datas, locais: dict[date, str]):
    marcas = [estilo_dia(classificar_dia(pd.Timestamp(dia).date(), locais)[0]) for dia in datas]
    return tabela.style.apply(lambda _: marcas)


def destacar_colunas(tabela: pd.DataFrame, datas_por_coluna: dict[str, date], locais: dict[date, str]):
    marcas = {coluna: estilo_dia(classificar_dia(dia, locais)[0]) for coluna, dia in datas_por_coluna.items()}
    return tabela.style.apply(lambda linha: [marcas.get(coluna, "") for coluna in linha.index], axis=1).apply_index(
        lambda colunas: [marcas.get(coluna, "") for coluna in colunas], axis=1,
    )


def exibir_grade(destaque, *, altura: int, descricao: str) -> None:
    """Mantém as datas coloridas no cabeçalho da grade de consulta."""
    tabela = destaque.hide(axis="index").format(escape="html", na_rep="").format_index(escape="html", axis=1)
    tabela.set_table_styles([
        {"selector": "", "props": "border-spacing: 0; min-width: 100%; font-size: 0.85rem; color: #17324D"},
        {"selector": "th, td", "props": "white-space: nowrap; text-align: left; padding: 6px 10px; "
                                        "border-right: 1px solid #C7D5DE; border-bottom: 1px solid #C7D5DE"},
        {"selector": ":where(thead th)", "props": "position: sticky; top: 0; z-index: 2; background-color: #E6F0EE"},
        {"selector": "tbody td:first-child", "props": "position: sticky; left: 0; z-index: 1; background: #F7FAFC"},
        {"selector": "thead th:first-child", "props": "left: 0; z-index: 3"},
    ])
    st.html(f'<div role="region" aria-label="{escape(descricao)}" tabindex="0" style="overflow: auto; '
            f'max-height: {altura}px; border: 1px solid #C7D5DE; border-radius: 6px;">{tabela.to_html()}</div>')


def grade_para_consulta(dias: pd.DataFrame, nomes: dict, locais: dict[date, str], restricoes: Restricoes, cargos: dict):
    rotulos = {dia: rotulo_data(dia, locais) for dia in dias.index}
    tabela = pd.DataFrame({rotulos[dia]: ["—" if pd.isna(trabalha) else situacao_operacional(trabalha, restricoes.get((pessoa, dia)))
                                        for pessoa, trabalha in linha.items()] for dia, linha in dias.iterrows()})
    tabela.insert(0, "Cargo", [cargos[pessoa] for pessoa in dias.columns])
    tabela.insert(0, "Pessoa", [nomes[pessoa] for pessoa in dias.columns])
    return tabela, destacar_colunas(tabela, {texto: dia for dia, texto in rotulos.items()}, locais)


def informar_feriados(datas, locais: dict[date, str]) -> None:
    itens = []
    for dia in datas:
        tipo, descricao = classificar_dia(dia, locais)
        if tipo in ROTULOS_DATAS:
            itens.append(f"{dia:%d/%m} · {descricao}")
    if itens:
        st.caption(" | ".join(itens))


def exibir_orientacao() -> None:
    with st.expander("Regras de sábados, domingos e feriados", icon=":material/gavel:"):
        st.markdown("**O que mudou no 5x2**")
        st.write(regra.TRANSICAO)
        for titulo, descricao in regra.TIPOS_DE_DIA:
            st.markdown(f"**{titulo}** · {descricao}")
        st.markdown("**Dois fins de semana seguidos e folgas durante a semana**")
        st.write(regra.REVEZAMENTO)
        st.markdown("**Hora extra, feriado e repouso trabalhado**")
        st.write(regra.REMUNERACAO)
        st.markdown("**Exemplo de sexta-feira feriado, sábado e domingo**")
        st.write(regra.EXEMPLO)
        for titulo, descricao in regra.DIREITOS_DEVERES:
            st.markdown(f"**{titulo}** · {descricao}")
        st.markdown(f"[Guia do MTE]({regra.MTE}) · [Emenda 141/2026]({regra.EMENDA}) · [Portaria MTE 2.041/2026]({regra.PORTARIA}) · "
                    f"[CLT]({regra.CLT}) · [Lei do comércio]({regra.COMERCIO}) · [Lei do repouso]({regra.REPOUSO}) · [TST]({regra.TST})")
