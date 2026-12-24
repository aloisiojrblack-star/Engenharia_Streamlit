"""Reconciliação, remessas, permissões e alertas da Parte 10."""

from contextlib import closing
from datetime import date, timedelta
import io
import sqlite3

from openpyxl import Workbook
import pandas as pd
import pytest

import src.dados_streamlit as dados_streamlit
from src.alertas_operacionais import detectar_alertas, historico_alertas, registrar_alertas
from src.atualizacao_os import aplicar_remessa, posicao_importada
from src.configuracao import ARQUIVO_BASE_DEMO, PERIODO_FIM, PERIODO_INICIO
from src.consulta_os import ESCOPO_CONTRATO_DEMO, ESCOPO_PUBLICO, EscopoOS, filtrar_ordens, ler_ordens_projetadas
from src.importacao_os import exemplo_remessa, validar_remessa_os
from src.parte10_dados import carregar_dicionario_indicadores, caso_controle, casos_semestre, consolidar_custos_os
from src.ui import csv_para_download


def test_semestre_reutiliza_quatro_fatos_e_localiza_reabertura(base_demo):
    casos = casos_semestre(base_demo)
    assert len(casos) == 5 and casos["referencia"].notna().all()
    reaberta = casos.loc[casos["caso"].eq("OS reaberta"), "referencia"].item()
    transicoes = base_demo["Eventos_Status_OS"].query("os_id == @reaberta").sort_values("data_status")
    assert transicoes["evento"].tolist() == ["Abertura", "Primeira conclusão", "Reabertura", "Conclusão observada"]
    assert carregar_dicionario_indicadores()["codigo"].nunique() == 100


def test_reconciliacao_agrega_fatos_antes_de_filtrar_os():
    controle = caso_controle().iloc[0]
    assert controle["valor_apos_filtro"] == controle["valor_esperado"] == controle["custo_total"] == 350
    assert controle["diferenca"] == 0
    ordens = pd.DataFrame({"os_id": ["A", "B"]})
    mao = pd.DataFrame({"os_id": ["A", "A"], "valor": [100, 100]})
    materiais = pd.DataFrame({"os_id": ["A", "A", "A", "C"], "valor": [50, 50, 50, 5]})
    assert consolidar_custos_os(ordens, mao, materiais)["custo_total"].tolist() == [350, 0]
    with pytest.raises(ValueError):
        consolidar_custos_os(pd.concat([ordens, ordens]), mao, materiais)


def test_csv_reporta_linha_do_vinculo_invalido_e_do_tipo_errado(base_demo):
    amostra = exemplo_remessa(base_demo)
    amostra["horas_realizadas"] = amostra["horas_realizadas"].astype(object)
    amostra.loc[1, "horas_realizadas"] = "abc"
    resultado = validar_remessa_os(csv_para_download(amostra), "amostra.csv", base_demo)
    assert len(resultado.aceitas) == 2
    erros = resultado.rejeitadas.set_index("linha")["motivo"]
    assert erros.index.tolist() == [3, 5]
    assert "horas_realizadas" in erros[3]
    assert "contrato_id" in erros[5]
    with pytest.raises(ValueError, match="Colunas ausentes"):
        validar_remessa_os(b"os_id\nOS00001", "faltam.csv", base_demo)


def test_excel_preserva_datas_nativas_e_rejeita_formula(base_demo):
    amostra = exemplo_remessa(base_demo).iloc[[0]]
    livro = Workbook()
    aba = livro.active
    aba.append(amostra.columns.tolist())
    registro = amostra.iloc[0].to_dict()
    registro["data_abertura"] = date.fromisoformat(registro["data_abertura"])
    aba.append([registro[c] for c in amostra.columns])
    registro["horas_realizadas"] = "=1+2"
    aba.append([registro[c] for c in amostra.columns])
    with io.BytesIO() as memoria:
        livro.save(memoria)
        remessa = validar_remessa_os(memoria.getvalue(), "amostra.xlsx", base_demo)
    assert len(remessa.aceitas) == 1
    assert remessa.aceitas.iloc[0]["data_abertura"] == registro["data_abertura"].isoformat()
    assert remessa.rejeitadas.iloc[0]["linha"] == 3
    assert "fórmulas" in remessa.rejeitadas.iloc[0]["motivo"]


def test_incremental_aceita_correcao_retroativa_e_preserva_totais_no_replay(base_demo, tmp_path):
    arquivo = tmp_path / "operacao.sqlite3"
    original = exemplo_remessa(base_demo)
    revisao = original.iloc[[0]].assign(data_alteracao="2028-07-01T12:00:00")
    revisao["horas_realizadas"] += 10
    segunda_origem = original.iloc[[0]].assign(origem="CAMPO_DEMO")
    with closing(sqlite3.connect(arquivo)) as conexao:
        def aplicar(quadro, marcador):
            conteudo = csv_para_download(quadro)
            return aplicar_remessa(conexao, validar_remessa_os(conteudo, "os.csv", base_demo), marcador)

        inicial = aplicar(original, b"inicial")
        assert inicial["resultado"].value_counts().to_dict() == {"Incluída": 3, "Rejeitada": 1}
        assert aplicar(revisao, b"corrigida")["resultado"].item() == "Corrigida"
        assert aplicar(original.iloc[[0]], b"antiga")["resultado"].item() == "Versão anterior"
        assert aplicar(segunda_origem, b"campo")["resultado"].item() == "Incluída"
        antes = posicao_importada(conexao)
        assert aplicar(revisao, b"corrigida")["resultado"].item() == "Lote repetido"
        assert aplicar(revisao, b"igual")["resultado"].item() == "Sem alteração"
        conflito = revisao.assign(horas_realizadas=0)
        assert aplicar(conflito, b"conflito")["resultado"].item() == "Conflito"
        pd.testing.assert_frame_equal(antes, posicao_importada(conexao))
    with closing(sqlite3.connect(arquivo)) as conexao:
        assert len(posicao_importada(conexao)) == 4


def test_consulta_com_escopo_reduz_linhas_colunas_e_exportacao():
    restritas = ler_ordens_projetadas(ARQUIVO_BASE_DEMO, ESCOPO_CONTRATO_DEMO)
    assert not restritas.empty and restritas["contrato_id"].eq("CTR001").all()
    assert tuple(restritas.columns) == ESCOPO_CONTRATO_DEMO.colunas
    csv = csv_para_download(restritas).decode("utf-8-sig")
    assert "custo_mao_obra" not in csv and "CTR002" not in csv
    with pytest.raises(PermissionError):
        EscopoOS(None, ("os_id", "tecnico_ficticio"))


def test_cache_separa_escopos_e_invalida_por_versao(monkeypatch, tmp_path):
    caminho = tmp_path / "fonte.xlsx"
    caminho.write_bytes(b"1")
    chamadas = []

    def fonte(_caminho, escopo):
        chamadas.append(escopo)
        return pd.DataFrame({"linha": [len(chamadas)]})

    monkeypatch.setattr(dados_streamlit, "ler_ordens_projetadas", fonte)
    consultar = dados_streamlit.consultar_ordens_aplicacao
    assert consultar(ESCOPO_PUBLICO, caminho)["linha"].item() == 1
    assert consultar(ESCOPO_PUBLICO, caminho)["linha"].item() == 1
    assert consultar(ESCOPO_CONTRATO_DEMO, caminho)["linha"].item() == 2
    caminho.write_bytes(b"versao2")
    assert consultar(ESCOPO_PUBLICO, caminho)["linha"].item() == 3


def test_filtro_preserva_cliente_contrato_local_e_atividade():
    dados = ler_ordens_projetadas(ARQUIVO_BASE_DEMO, ESCOPO_PUBLICO)
    alvo = dados.iloc[0]
    recorte = filtrar_ordens(
        dados, "data_abertura", PERIODO_INICIO, PERIODO_FIM, cliente=alvo["cliente_ficticio"],
        contrato=alvo["contrato_id"], local=alvo["municipio_ficticio"], atividade=alvo["atividade"],
    )
    assert alvo["os_id"] in recorte["os_id"].tolist() and recorte["os_id"].is_unique
    assert recorte["atividade"].eq(alvo["atividade"]).all()
    assert recorte["municipio_ficticio"].eq(alvo["municipio_ficticio"]).all()


def test_alertas_abrem_resolvem_reincidem_e_persistem(base_demo, tmp_path):
    detectados = detectar_alertas(base_demo, PERIODO_FIM, antecedencia=180)
    assert set(detectados["regra"]) == {"OS vencida", "Contrato a expirar", "Estoque crítico"}
    a = detectados.iloc[[0]]
    d0, d1, d2 = PERIODO_FIM - timedelta(days=2), PERIODO_FIM - timedelta(days=1), PERIODO_FIM
    arquivo = tmp_path / "alertas.sqlite3"
    with closing(sqlite3.connect(arquivo)) as conexao:
        assert registrar_alertas(conexao, a, d0)["novos"] == 1
        assert registrar_alertas(conexao, a, d0) == {"novos": 0, "ativos_mantidos": 1, "resolvidos": 0}
        assert registrar_alertas(conexao, a.iloc[:0], d1)["resolvidos"] == 1
    with closing(sqlite3.connect(arquivo)) as conexao:
        assert registrar_alertas(conexao, a, d2)["novos"] == 1
        historico = historico_alertas(conexao)
        assert len(historico) == 2 and historico["resolvido_em"].isna().sum() == 1
        with pytest.raises(ValueError, match="posterior"):
            registrar_alertas(conexao, a, d1)
