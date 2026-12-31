"""Smoke tests das páginas Streamlit sem abrir navegador ou servidor."""

import re
from datetime import date
from decimal import Decimal
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pytest
from streamlit.testing.v1 import AppTest

from src import ui_acessos
from src.acessos import Identidade
from src.navegacao_engenharia import PAGINAS_PRINCIPAIS


RAIZ = Path(__file__).resolve().parents[1]
ARQUIVOS = [RAIZ / "streamlit_app.py", *sorted((RAIZ / "app_pages").glob("*.py"))]
TITULOS_PRINCIPAIS = {RAIZ / arquivo: titulo for arquivo, titulo, _ in PAGINAS_PRINCIPAIS}
PAGINAS_RESTRITAS = {"acessos.py", "integridade_base.py", "parte_10_dados.py"}


def test_diretoria_abre_apresentacao_e_preserva_filtros_ao_voltar():
    app = AppTest.from_file(RAIZ / "app_pages" / "parte_1_diretoria.py").run(timeout=35)
    app.selectbox(key="parte1_etapa").select("P002").run(timeout=35)
    app.selectbox(key="parte1_ano").select(2027)
    app.selectbox(key="parte1_mes").select(10).run(timeout=35)
    app.segmented_control(key="parte1_exibicao").select("Registros").run(timeout=35)
    app.button(key="parte1_apresentacao").click().run(timeout=35)
    assert not app.exception
    assert len(app.dataframe[0].value) == 10
    app.selectbox(key="apresentacao_mes").select(pd.Period("2027-01", "M")).run(timeout=35)
    assert app.dataframe[0].value["Leitura"].eq("Sem comparação").all()
    app.segmented_control(key="apresentacao_formato").select("PowerPoint").run(timeout=35)
    assert app.get("download_button")[0].proto.label == "Baixar apresentação (PPTX)"
    app.segmented_control(key="apresentacao_visao").select("Tendências").run(timeout=35)
    assert not app.exception and app.get("vega_lite_chart")
    app.button(key="parte1_apresentacao").click().run(timeout=35)
    assert not app.exception
    assert app.selectbox(key="parte1_etapa").value == "P002"
    assert app.selectbox(key="parte1_ano").value == 2027
    assert app.selectbox(key="parte1_mes").value == 10
    assert app.segmented_control(key="parte1_exibicao").value == "Registros"


def test_parte_10_expoe_etapas_rejeicoes_e_mantem_recorte(monkeypatch):
    monkeypatch.setattr(ui_acessos, "perfil_atual", lambda: ("admin", object(), Identidade("https://teste.invalid", "admin")))
    app = AppTest.from_file(RAIZ / "app_pages" / "parte_10_dados.py").run(timeout=40)
    for codigo in [f"P{i:03d}" for i in range(91, 101)]:
        app.selectbox(key="parte10_etapa").select(codigo).run(timeout=30)
        assert not app.exception, [excecao.value for excecao in app.exception]
        assert app.metric

    app.selectbox(key="parte10_etapa").select("P094").run(timeout=30)
    app.segmented_control(key="parte10_modo_P094").select("Rejeitadas").run(timeout=30)
    assert len(app.dataframe[0].value) == 1
    assert "contrato_id" in app.dataframe[0].value.iloc[0]["motivo"]
    app.selectbox(key="parte10_etapa").select("P097").run(timeout=30)
    app.selectbox(key="parte10_contrato").select("CTR001").run(timeout=30)
    quantidade = app.metric[0].value
    app.segmented_control(key="parte10_modo_P097").select("Registros").run(timeout=30)
    assert app.metric[0].value == quantidade
    assert app.dataframe[0].value["contrato_id"].eq("CTR001").all()
    app.selectbox(key="parte10_etapa").select("P098").run(timeout=30)
    app.selectbox(key="parte10_escopo").select("Contrato CTR001 · leitura operacional").run(timeout=30)
    assert "custo_mao_obra" not in app.dataframe[0].value
    assert app.dataframe[0].value["contrato_id"].eq("CTR001").all()


def test_parte_9_percorre_etapas_e_recalcula_cenario():
    app = AppTest.from_file(RAIZ / "app_pages" / "parte_9_financas.py").run(timeout=30)
    for codigo in [f"P{i:03d}" for i in range(81, 91)]:
        app.selectbox(key="parte9_etapa").select(codigo).run(timeout=30)
        assert not app.exception, [excecao.value for excecao in app.exception]
        assert len(app.metric) >= 3

    app.selectbox(key="parte9_etapa").select("P089").run(timeout=30)
    app.segmented_control(key="parte9_modo_P089").select("Simular").run(timeout=30)
    app.number_input(key="parte9_cenario_preco").set_value(10.0)
    next(b for b in app.button if "Recalcular cenário" in b.label).click().run(timeout=30)
    assert not app.exception and app.dataframe
    medidas = {m.label: m.value for m in app.metric}
    assert medidas["Variação na contribuição"] != "R$ 0,00"
    app.segmented_control(key="parte9_modo_P089").select("Registros").run(timeout=30)
    assert {m.label: m.value for m in app.metric} == medidas
    app.segmented_control(key="parte9_modo_P089").select("Simular").run(timeout=30)
    app.button(key="parte9_limpar_cenario").click().run(timeout=30)
    assert not app.exception
    assert {m.label: m.value for m in app.metric}["Variação na contribuição"] == "R$ 0,00"


def test_parte_9_comparacao_anual_exibe_graficos_e_tabela_dos_12_meses():
    app = AppTest.from_file(RAIZ / "app_pages" / "parte_9_financas.py").run(timeout=30)
    app.segmented_control(key="parte9_modo_P081").select("2027 × 2028").run(timeout=30)
    assert not app.exception and app.get("vega_lite_chart")
    app.selectbox(key="parte9_indicador_anual").select("margem_pct").run(timeout=30)
    app.segmented_control(key="parte9_vista_anual").select("Variações").run(timeout=30)
    assert not app.exception and app.get("vega_lite_chart")
    app.segmented_control(key="parte9_vista_anual").select("Registros").run(timeout=30)
    assert not app.exception and app.download_button
    assert app.download_button[0].label == "Baixar comparação mensal (XLSX)"
    tabela = app.dataframe[0].value
    assert len(tabela) == 12 and tabela.iloc[-1]["Mês"] == "Dez"
    assert "Variação (p.p.)" in tabela


def test_parte_8_percorre_etapas_e_simula_conflito_de_reserva():
    app = AppTest.from_file(RAIZ / "app_pages" / "parte_8_locacao_ti.py").run(timeout=30)
    for codigo in [f"P{i:03d}" for i in range(71, 81)]:
        app.selectbox(key="parte8_etapa").select(codigo).run(timeout=30)
        assert not app.exception, [excecao.value for excecao in app.exception]
        assert len(app.metric) >= 3

    app.segmented_control(key="parte8_modo_P080").select("Excedentes").run(timeout=30)
    assert app.dataframe and not app.exception
    app.selectbox(key="parte8_etapa").select("P073").run(timeout=30)
    app.segmented_control(key="parte8_modo_P073").select("Simular").run(timeout=30)
    next(botao for botao in app.button if "Conferir disponibilidade" in botao.label).click().run(timeout=30)
    assert not app.exception
    assert app.warning and "sobreposto" in app.warning[0].value
    assert app.dataframe


def test_parte_7_percorre_etapas_e_simula_ajuste():
    app = AppTest.from_file(RAIZ / "app_pages" / "parte_7_estoque.py").run(timeout=30)
    for codigo in [f"P{i:03d}" for i in range(61, 71)]:
        app.selectbox(key="parte7_etapa").select(codigo).run(timeout=30)
        assert not app.exception, [excecao.value for excecao in app.exception]
        assert len(app.metric) >= 3

    app.segmented_control(key="parte7_modo_P070").select("Ajustes").run(timeout=30)
    assert app.dataframe and not app.exception
    app.segmented_control(key="parte7_modo_P070").select("Simular").run(timeout=30)
    app.number_input[0].set_value(0)
    next(botao for botao in app.button if "Calcular ajuste" in botao.label).click().run(timeout=30)
    assert not app.exception
    medidas = {m.label: m.value for m in app.metric}
    assert medidas["Ajuste em unidades"] == f"{-int(medidas['Saldo do sistema']):+d}"


@pytest.mark.parametrize("arquivo", ARQUIVOS, ids=lambda arquivo: arquivo.stem)
def test_pagina_streamlit_executa_sem_excecao(arquivo):
    app = AppTest.from_file(str(arquivo))
    app.run(timeout=25)
    assert not app.exception, [excecao.value for excecao in app.exception]
    assert all(not re.search(r"\bprompts?\b|\bP\d{3}\s*[–—-]\s*P\d{3}\b", item.value, re.IGNORECASE)
               for item in app.caption)
    if arquivo.name in PAGINAS_RESTRITAS:
        assert not app.title and not app.dataframe
        assert "Acesso restrito" in app.error[0].value
    elif arquivo in TITULOS_PRINCIPAIS:
        assert app.title[0].value == TITULOS_PRINCIPAIS[arquivo]
        assert not app.title[0].value.startswith("Parte ")


def test_entrada_exibe_parte_1_com_dez_etapas():
    app = AppTest.from_file(RAIZ / "streamlit_app.py").run(timeout=25)
    textos = " ".join(item.value for item in app.caption)
    assert "Receita, margem, carteira e prazos com dados fictícios." in textos
    assert app.title[0].value == "Diretoria e Contratos"
    assert len(app.selectbox(key="parte1_etapa").options) == 10


def test_todas_as_etapas_da_parte_1_renderizam_sem_excecao():
    app = AppTest.from_file(RAIZ / "streamlit_app.py").run(timeout=30)
    for codigo in [f"P{numero:03d}" for numero in range(1, 11)]:
        app.selectbox(key="parte1_etapa").select(codigo).run(timeout=30)
        assert not app.exception, [excecao.value for excecao in app.exception]
        assert len(app.metric) >= 4

    app.segmented_control(key="parte1_exibicao").select("Registros").run(timeout=30)
    assert not app.exception
    assert app.dataframe
    assert app.download_button


def test_todas_as_etapas_da_parte_2_renderizam_sem_excecao():
    app = AppTest.from_file(RAIZ / "streamlit_app.py").run(timeout=30)
    app.switch_page("app_pages/parte_2_manutencao.py").run(timeout=30)
    assert app.title[0].value == "OS e Manutenção Industrial"
    assert len(app.selectbox(key="parte2_etapa").options) == 10

    for codigo in [f"P{numero:03d}" for numero in range(11, 21)]:
        app.selectbox(key="parte2_etapa").select(codigo).run(timeout=30)
        assert not app.exception, [excecao.value for excecao in app.exception]
        assert len(app.metric) >= 5

    app.number_input(key="parte2_janela_reincidencia").set_value(45).run(timeout=30)
    app.segmented_control(key="parte2_exibicao").select("Registros").run(timeout=30)
    assert not app.exception
    assert app.dataframe
    assert app.download_button


def test_todas_as_etapas_da_parte_3_renderizam_sem_excecao():
    app = AppTest.from_file(RAIZ / "streamlit_app.py").run(timeout=30)
    app.switch_page("app_pages/parte_3_instalacoes.py").run(timeout=30)
    assert len(app.selectbox(key="parte3_etapa").options) == 10

    for codigo in [f"P{numero:03d}" for numero in range(21, 31)]:
        app.selectbox(key="parte3_etapa").select(codigo).run(timeout=30)
        assert not app.exception, [excecao.value for excecao in app.exception]
        assert len(app.metric) >= 5

    app.segmented_control(key="parte3_exibicao").select("Registros").run(timeout=30)
    assert not app.exception
    assert app.dataframe
    assert app.download_button


def test_registros_da_diretoria_exibem_reais_com_milhar_e_guardam_valores_numericos():
    app = AppTest.from_file(RAIZ / "streamlit_app.py").run(timeout=30)
    app.segmented_control(key="parte1_exibicao").select("Registros").run(timeout=30)
    tabela = app.dataframe[0]
    exibicao = pa.ipc.open_stream(tabela.proto.arrow_data.styler.display_values).read_pandas()
    for coluna in ("receita_os", "custo_total", "margem_valor"):
        bruto = tabela.value[coluna]
        textos = exibicao[coluna]
        assert bruto.dtype.kind == "f"
        assert textos.str.fullmatch(r"R\$ -?(?:\d{1,3})(?:\.\d{3})*,\d{2}").all()
        assert textos.str.contains(".", regex=False).any()
        valores = textos.str.removeprefix("R$ ").str.replace(".", "", regex=False).str.replace(",", ".", regex=False)
        assert [Decimal(valor) for valor in valores] == [Decimal(f"{valor:.2f}") for valor in bruto]


def test_comparativo_tributario_atualiza_ao_alterar_base_da_operacao():
    app = AppTest.from_file(RAIZ / "app_pages" / "reforma_tributaria.py").run(timeout=25)
    campo_base = next(campo for campo in app.number_input if campo.label == "Valor base da operação (R$)")
    campo_base.set_value(20_000).run(timeout=25)
    assert not app.exception
    quadro = app.tabs[1].dataframe[0].value.set_index("Componente")
    assert quadro.loc["Total do documento", "Desde 01/03/2027"] == 22_100
    assert quadro.loc["Total do documento", "Variação %"] == pytest.approx(0.105)


def test_simulacao_tributaria_anual_mostra_transicao_mes_a_mes():
    app = AppTest.from_file(RAIZ / "app_pages" / "reforma_tributaria.py").run(timeout=25)
    app.selectbox(key="reforma_emissao_mes").select(0).run(timeout=25)
    assert not app.exception
    quadro = app.tabs[0].dataframe[0].value.set_index("Mês")
    assert len(quadro) == 12
    assert quadro.loc["Fevereiro", "PIS"] == 65
    assert quadro.loc["Fevereiro", "CBS"] == 0
    assert quadro.loc["Março", "PIS"] == 0
    assert quadro.loc["Março", "CBS"] == 1040


def test_ordens_filtra_fevereiro_bissexto_e_ano_completo():
    app = AppTest.from_file(RAIZ / "app_pages" / "ordens_servico.py").run(timeout=25)
    assert "Todos os meses" in app.selectbox(key="os_mes").options
    assert app.get("vega_lite_chart") and not app.dataframe
    app.segmented_control(key="os_exibicao").select("Registros").run(timeout=25)
    assert app.download_button[0].label == "Baixar Excel (XLSX)"
    anual = app.dataframe[0].value
    app.selectbox(key="os_mes").select(2).run(timeout=25)
    assert not app.exception
    assert not app.date_input
    recorte = app.dataframe[0].value
    esperado = anual[anual["data_abertura"].between("2028-02-01", "2028-02-29")]
    assert set(recorte["os_id"]) == set(esperado["os_id"])
    assert 0 < len(recorte) < len(anual)


def test_pagina_5x2_exibe_folgas_e_trabalho_no_sabado_e_alterna_modelo(monkeypatch):
    monkeypatch.setattr("src.configuracao.EXIBIR_VISOES_COMPLEMENTARES_ESCALA", True)
    app = AppTest.from_file(RAIZ / "app_pages" / "escala_5x2.py").run(timeout=25)
    app.button(key="escala_modo_cobertura").click().run(timeout=25)
    cobertura = app.dataframe[0].value.set_index("Dia")
    assert cobertura.loc["Sábado", "Turma A"] == "Folga"
    assert cobertura.loc["Sábado", "Turma B"] == "Trabalho"
    assert cobertura.loc["Domingo", "Trabalham"] == 0
    app.selectbox(key="modelo_escala").select("seg_sex").run(timeout=25)
    assert not app.exception
    assert app.dataframe[0].value.set_index("Dia").loc["Sábado", "Trabalham"] == 0
    app.button(key="escala_modo_individual").click().run(timeout=25)
    assert not app.exception
    assert app.download_button
    app.segmented_control(key="escala_individual_formato").select("Excel (XLSX)").run(timeout=25)
    detalhe = app.dataframe[0].value
    assert detalhe.loc[detalhe["situacao"].eq("Trabalho"), "hora_inicio"].eq("08:00").all()
    assert detalhe.loc[detalhe["situacao"].eq("Trabalho"), "hora_fim"].eq("17:24").all()
    app.button(key="escala_modo_consultar").click().run(timeout=25)
    app.segmented_control(key="escala_consulta_detalhes").select("Horários por dia").run(timeout=25)
    assert not app.exception
    horarios = app.dataframe[0].value
    em_obra = horarios["Escala"].eq("Trabalho")
    assert horarios.loc[em_obra, "Hora de início"].eq("07:00").all()
    assert horarios.loc[em_obra, "Hora de fim"].eq("16:24").all()
    assert horarios.loc[em_obra, "Horas líquidas"].eq(8.4).all()


def test_consulta_folgas_por_equipe_com_semana_que_cruza_o_mes():
    app = AppTest.from_file(RAIZ / "app_pages" / "escala_5x2.py").run(timeout=25)
    app.button(key="escala_modo_consultar").click().run(timeout=25)
    app.selectbox(key="escala_ajuste_tipo").select("geral").run(timeout=25)
    app.selectbox(key="escala_ajuste_equipe_geral").select("EQ001").run(timeout=25)
    app.segmented_control(key="escala_recorte").select("Mês").run(timeout=25)
    app.selectbox(key="escala_consulta_mes_2027").select(date(2027, 12, 1)).run(timeout=25)
    app.segmented_control(key="escala_consulta_detalhes").select("Folgas por semana").run(timeout=25)
    assert not app.exception
    quadros = [html.proto.body for html in app.get("html") if 'aria-label="Domingo' in html.proto.body]
    assert len(quadros) == 5
    assert all("Marina Figueira" in quadro and "Rafael Dorneles" not in quadro for quadro in quadros)
    assert "Semana de 27/12 a 02/01" in quadros[-1]
    assert any(botao.label == "Baixar folgas do período (PDF)" for botao in app.download_button)
    app.segmented_control(key="escala_consulta_exportar_formato").select("Excel (XLSX)").run(timeout=25)
    assert any(botao.label == "Baixar folgas do período (XLSX)" for botao in app.download_button)


def test_consulta_calendario_individual_por_equipe_com_totais_e_download():
    app = AppTest.from_file(RAIZ / "app_pages" / "escala_5x2.py").run(timeout=25)
    app.button(key="escala_modo_consultar").click().run(timeout=25)
    app.selectbox(key="escala_ajuste_tipo").select("geral").run(timeout=25)
    app.selectbox(key="escala_ajuste_equipe_geral").select("EQ001").run(timeout=25)
    app.segmented_control(key="escala_recorte").select("Mês").run(timeout=25)
    app.selectbox(key="escala_consulta_mes_2027").select(date(2027, 12, 1)).run(timeout=25)
    app.segmented_control(key="escala_consulta_detalhes").select("Calendário individual").run(timeout=25)
    assert not app.exception
    quadro = next(html.proto.body for html in app.get("html") if 'aria-label="Calendário da equipe"' in html.proto.body)
    assert "Marina Figueira" in quadro and "Rafael Dorneles" not in quadro
    assert quadro.count('colspan="7"') == 5 and "Semana de 27/12 a 02/01" in quadro
    assert "Total de folgas/dia" in quadro and "Confraternização Universal" in quadro
    assert any(botao.label == "Baixar calendário do período (PDF)" for botao in app.download_button)
    app.segmented_control(key="escala_consulta_exportar_formato").select("Excel (XLSX)").run(timeout=25)
    assert any(botao.label == "Baixar calendário do período (XLSX)" for botao in app.download_button)


def test_parte_4_todas_as_etapas_e_escala_de_domingo():
    app = AppTest.from_file(RAIZ / "streamlit_app.py").run(timeout=30)
    app.switch_page("app_pages/parte_4_obras.py").run(timeout=30)
    assert len(app.selectbox(key="parte4_etapa").options) == 10
    for numero in range(31, 41):
        app.selectbox(key="parte4_etapa").select(f"P{numero:03d}").run(timeout=30)
        assert not app.exception, [e.value for e in app.exception]
        assert app.metric
        assert app.get("vega_lite_chart")
    app.segmented_control(key="parte4_exibicao").select("Registros").run(timeout=30)
    assert app.dataframe and app.download_button
    app.selectbox(key="parte4_etapa").select("P037").run(timeout=30)
    app.segmented_control(key="parte4_exibicao_diario").select("Registros").run(timeout=30)
    assert app.dataframe and app.download_button
    assert any(element.proto.popover.label.startswith("Evidência") for element in app.get("popover"))
    app.segmented_control(key="parte4_exibicao_diario").select("Escala 7 dias").run(timeout=30)
    assert not app.exception, [e.value for e in app.exception]
    semana = next(campo for campo in app.date_input if campo.label == "Semana da escala")
    semana.set_value(date(2028, 1, 3)).run(timeout=30)
    grade = app.dataframe[0].value
    assert grade.groupby("equipe")["Domingo"].agg(set).map(lambda opcoes: opcoes == {"Trabalho", "Folga"}).all()
    app.segmented_control(key="parte4_escala_nivel").select("Por pessoa").run(timeout=30)
    assert len(app.dataframe[0].value) == 16


def test_guia_de_escala_tambem_mostra_as_duas_obras(monkeypatch):
    monkeypatch.setattr("src.configuracao.EXIBIR_VISOES_COMPLEMENTARES_ESCALA", True)
    app = AppTest.from_file(RAIZ / "app_pages" / "escala_5x2.py").run(timeout=25)
    app.button(key="escala_modo_obras").click().run(timeout=25)
    assert not app.exception
    app.selectbox(key="escala_obra").select("OB001").run(timeout=25)
    grade = next(grade.proto.body for grade in app.get("html") if "Trabalho e folgas nas obras" in grade.proto.body)
    assert grade.count(">Vale do Cedro</td>") == 2
    assert "Sáb 09/01" in grade and "Dom 10/01" in grade
    assert ">16:24</td>" in grade
    assert app.selectbox(key="escala_obras_semana_202701").options[0] == "04/01/2027 a 10/01/2027"
    app.selectbox(key="escala_obras_mes_2027").select(date(2027, 12, 1)).run(timeout=25)
    app.selectbox(key="escala_obras_semana_202712").select(date(2027, 12, 13)).run(timeout=25)
    assert not app.exception
    grade = next(grade.proto.body for grade in app.get("html") if "Trabalho e folgas nas obras" in grade.proto.body)
    assert "Qua 15/12 · 07:00–16:24" in grade and "Qui 16/12 · 07:00–16:00" in grade
    app.selectbox(key="escala_obras_ano").select(2028).run(timeout=25)
    assert app.selectbox(key="escala_obras_semana_202801").options[0] == "27/12/2027 a 02/01/2028"
    app.selectbox(key="escala_obras_semana_202801").select(date(2028, 1, 3)).run(timeout=25)
    grade = next(grade.proto.body for grade in app.get("html") if "Trabalho e folgas nas obras" in grade.proto.body)
    assert ">16:00</td>" in grade and "Dom 09/01" in grade


def test_parte5_renderiza_todas_as_etapas_e_os_detalhamentos():
    app = AppTest.from_file(RAIZ / "streamlit_app.py").run(timeout=30)
    app.switch_page("app_pages/parte_5_campo.py").run(timeout=30)
    assert len(app.selectbox(key="parte5_etapa").options) == 10
    for numero in range(41, 51):
        codigo = f"P{numero:03d}"
        app.selectbox(key="parte5_etapa").select(codigo).run(timeout=30)
        assert not app.exception, [e.value for e in app.exception]
        assert app.metric and app.get("vega_lite_chart"), codigo

    app.segmented_control(key="parte5_exibicao").select("Registros").run(timeout=30)
    assert app.dataframe and app.download_button
    for codigo, opcao, campo in [
        ("P045", "Eventos", "evento_campo_id"), ("P047", "Por contrato", "margem_consumida_pct"),
        ("P049", "Reclamações", "reclamacao_id"),
    ]:
        app.selectbox(key="parte5_etapa").select(codigo).run(timeout=30)
        app.segmented_control(key=f"parte5_exibicao_{codigo}").select(opcao).run(timeout=30)
        assert not app.exception and app.download_button
        assert campo in app.dataframe[0].value


def test_parte6_comercial_renderiza_etapas_e_simula_proposta():
    app = AppTest.from_file(RAIZ / "streamlit_app.py").run(timeout=30)
    app.switch_page("app_pages/parte_6_comercial.py").run(timeout=30)
    assert len(app.selectbox(key="parte6_etapa").options) == 10
    for numero in range(51, 61):
        codigo = f"P{numero:03d}"
        app.selectbox(key="parte6_etapa").select(codigo).run(timeout=30)
        assert not app.exception, [e.value for e in app.exception]
        assert app.metric and app.get("vega_lite_chart"), codigo
    app.segmented_control(key="parte6_exibicao_P060").select("Carteira assinada").run(timeout=30)
    assert app.download_button and "valor_carteira" in app.dataframe[0].value

    app.selectbox(key="parte6_etapa").select("P053").run(timeout=30)
    app.segmented_control(key="parte6_exibicao_P053").select("Simular").run(timeout=30)
    assert not app.exception and app.download_button
    next(campo for campo in app.number_input if campo.label == "Preço bruto (R$)").set_value(10_000.0)
    next(campo for campo in app.number_input if campo.label == "Desconto (%)").set_value(10.0)
    next(botao for botao in app.button if "Recalcular orçamento" in botao.label).click().run(timeout=30)
    assert not app.exception
    assert next(metrica.value for metrica in app.metric if metrica.label == "Preço após desconto") == "R$ 9.000,00"
