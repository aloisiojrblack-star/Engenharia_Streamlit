"""Leitura e validação da base fictícia de engenharia em Excel."""

from __future__ import annotations

from pathlib import Path
from typing import Callable, Mapping

import pandas as pd

from src.configuracao import ARQUIVO_BASE_DEMO, PERIODO_FIM, PERIODO_INICIO
from src.escala_trabalho import horas_liquidas_previstas
from src.parte4_obras import cobertura_diaria_obras, gerar_escala_obras
from src.pessoas_escala import validar_pessoas_escala
from src.parte6_comercial import ETAPAS_ABERTAS, MODALIDADES, apurar_comissoes, calcular_orcamento
from src.validacao_estoque import CHAVES_ESTOQUE, validar_estoque
from src.validacao_financas import CHAVES_FINANCAS, validar_financas
from src.validacao_locacao_ti import CHAVES_LOCACAO_TI, validar_locacao_ti


CHAVES_OBRAS = {
    "Obras": "obra_id",
    "Membros_Obras": "membro_id",
    "Ciclos_Obra": "ciclo_id",
    "Etapas_Obras": "etapa_id",
    "Acompanhamento_Obras": "acompanhamento_id",
    "Medicoes_Obras": "medicao_id",
    "Pintura_Obras": "pintura_id",
    "Diario_Obras": "diario_id",
    "Aditivos_Obras": "aditivo_id",
    "Documentos_Obras": "revisao_id",
}

CHAVES_CAMPO = {
    "Agenda_Campo": "agenda_id",
    "Capacidade_Campo": "capacidade_id",
    "Requisitos_Campo": "requisito_id",
    "Qualificacoes_Campo": "qualificacao_id",
    "Horas_Campo": "hora_campo_id",
    "Seguranca_Campo": "evento_campo_id",
    "Nao_Conformidades": "nc_id",
    "Retrabalho_Campo": "retrabalho_id",
    "Ambientes_Limpeza": "ambiente_id",
    "Visitas_Limpeza": "visita_id",
    "Reclamacoes_Limpeza": "reclamacao_id",
    "Aceites_Campo": "aceite_id",
}

CHAVES_COMERCIAIS = {
    "Clientes_Comerciais": "cliente_id",
    "Representadas": "representada_id",
    "Probabilidades_Funil": "etapa",
    "Oportunidades_Comerciais": "oportunidade_id",
    "Orcamentos_Comerciais": "orcamento_id",
    "Itens_Orcamentos": "item_orcamento_id",
    "Execucao_Propostas": "execucao_proposta_id",
    "Parcelas_Comissao": "parcela_comissao_id",
    "Negocios_Intermediados": "intermediacao_id",
    "Ciclos_Renovacao": "renovacao_id",
    "Coberturas_Comerciais": "cobertura_id",
    "Carteira_Comercial": "carteira_id",
}

ABAS_OBRIGATORIAS = {
    "Parametros",
    "Equipes",
    "Colaboradores",
    "Contratos",
    "Ativos",
    "Ordens_Servico",
    "Eventos_Manutencao",
    "Leituras_Ativos",
    "Instalacoes",
    "Prontidao_Instalacoes",
    "Janelas_Parada",
    "Avanco_Montagem",
    "Ativos_Eletricos",
    "Inspecoes_Eletricas",
    "Testes_Aceitacao",
    "Pendencias_Comissionamento",
    "Horas_Instalacao",
    "Entregas_Tecnicas",
    "Apontamentos",
    "Faturamento",
    "Fornecedores",
    "Compras",
    "Folha",
    "Escala_Equipes",
    "Catalogo_100",
    "Eventos_Status_OS",
    *CHAVES_OBRAS,
    *CHAVES_CAMPO,
    *CHAVES_COMERCIAIS,
    *CHAVES_ESTOQUE,
    *CHAVES_LOCACAO_TI,
    *CHAVES_FINANCAS,
}

COLUNAS_DATA = {
    "Colaboradores": ["data_admissao"],
    "Membros_Obras": ["data_admissao"],
    "Ferias_5x2": ["inicio_aquisitivo", "fim_aquisitivo", "disponivel_desde", "prazo_concessivo", "data_inicio", "data_fim"],
    "Ocorrencias_5x2": ["data_inicio", "data_fim"],
    "Eventos_Status_OS": ["data_status"],
    "Contratos": ["data_inicio", "data_fim"],
    "Ativos": ["data_instalacao", "proxima_preventiva_data", "proxima_janela_parada"],
    "Ordens_Servico": ["data_abertura", "data_prevista", "data_conclusao", "data_aceite"],
    "Eventos_Manutencao": ["data_prevista", "data_inicio", "data_fim"],
    "Leituras_Ativos": ["mes_referencia"],
    "Instalacoes": ["data_inicio_prevista", "data_inicio_real", "data_fim_prevista", "data_fim_real"],
    "Prontidao_Instalacoes": ["data_limite", "data_verificacao"],
    "Janelas_Parada": ["data_inicio_autorizada", "data_fim_autorizada"],
    "Avanco_Montagem": ["data_corte"],
    "Inspecoes_Eletricas": ["data_inspecao", "prazo_correcao"],
    "Testes_Aceitacao": ["data_prevista", "data_execucao"],
    "Pendencias_Comissionamento": ["data_registro", "prazo", "data_encerramento"],
    "Horas_Instalacao": ["data_referencia"],
    "Entregas_Tecnicas": ["data_entrega"],
    "Apontamentos": ["data_apontamento"],
    "Faturamento": ["data_emissao", "data_recebimento"],
    "Compras": ["data_compra", "data_pagamento"],
    "Folha": ["competencia"],
    "Escala_Equipes": ["semana_inicio"],
    "Obras": ["data_inicio", "data_fim", "data_corte"],
    "Etapas_Obras": [
        "data_inicio_base", "data_fim_base", "data_inicio_previsao",
        "data_fim_previsao", "data_inicio_real", "data_fim_real",
    ],
    "Acompanhamento_Obras": ["data_referencia"],
    "Medicoes_Obras": ["data_referencia"],
    "Pintura_Obras": ["data_execucao"],
    "Diario_Obras": ["data"],
    "Aditivos_Obras": ["data_solicitacao", "data_decisao", "data_execucao"],
    "Documentos_Obras": ["data_emissao", "data_aprovacao", "data_vinculo"],
    "Agenda_Campo": ["data_inicio", "data_fim"],
    "Capacidade_Campo": ["mes_referencia"],
    "Qualificacoes_Campo": ["data_emissao", "data_validade"],
    "Horas_Campo": ["data_apontamento"],
    "Seguranca_Campo": ["data_referencia", "data_limite", "data_conclusao"],
    "Nao_Conformidades": ["data_abertura", "prazo", "data_correcao", "data_verificacao"],
    "Retrabalho_Campo": ["data_correcao"],
    "Visitas_Limpeza": ["data_prevista", "data_execucao", "data_inspecao"],
    "Reclamacoes_Limpeza": ["data_reclamacao"],
    "Aceites_Campo": ["data_conclusao", "data_vistoria", "data_solicitacao_correcao", "data_correcao", "data_aceite"],
    "Oportunidades_Comerciais": ["data_abertura", "data_qualificacao", "data_envio_proposta", "data_negociacao",
                                "data_fechamento_previsto", "data_decisao"],
    "Orcamentos_Comerciais": ["data_orcamento"],
    "Execucao_Propostas": ["data_medicao"],
    "Parcelas_Comissao": ["data_prevista", "data_faturamento", "data_recebimento", "data_pagamento_comissao"],
    "Negocios_Intermediados": ["data_conclusao", "data_recebimento"],
    "Ciclos_Renovacao": ["data_vencimento_ciclo", "data_contato"],
    "Coberturas_Comerciais": ["data_inicio", "data_fim"],
    "Carteira_Comercial": ["data_programada", "data_faturamento"],
    "Movimentos_Estoque": ["data_movimento"],
    "Vendas_Varejo": ["data_venda", "data_devolucao"],
    "Reservas_Estoque": ["data_reserva", "data_liberacao", "data_necessidade"],
    "Pedidos_Estoque": ["data_pedido", "data_prometida", "data_recebimento", "data_devolucao"],
    "Requisicoes_OS": ["data_solicitacao", "data_separacao", "data_consumo", "data_devolucao"],
    "Custodia_Ferramentas": ["data_retirada", "data_retorno_previsto", "data_devolucao", "data_liberacao_tecnica"],
    "Cotacoes_Compra": ["data_cotacao"],
    "Contagens_Estoque": ["data_contagem", "data_decisao"],
    "Frota_Locacao": ["data_entrada_frota"],
    "Reservas_Locacao": ["data_solicitacao", "data_confirmacao", "data_preparo", "data_entrega",
                        "data_inicio_locacao", "data_fim_locacao", "data_liberacao"],
    "Paradas_Frota": ["data_registro", "data_inicio", "data_fim"],
    "Vistorias_Locacao": ["data_vistoria", "data_decisao"],
    "Excecoes_SLA_TI": ["data_excecao"],
    "Chamados_TI": ["data_abertura", "data_primeira_resposta", "data_resolucao_inicial", "data_reabertura",
                    "data_resolucao_final", "data_inicio_indisponibilidade", "data_restabelecimento"],
    "Pausas_Chamados_TI": ["data_inicio_pausa", "data_fim_pausa"],
    "Franquias_Suporte_TI": ["competencia"],
    "Atendimentos_TI": ["data_atendimento", "data_aprovacao_excedente"],
    "Itens_Resultado_Fin": ["data_competencia"],
    "Medicoes_Fin": ["data_execucao", "data_aprovacao"],
    "Titulos_Receber": ["data_emissao", "data_vencimento_original"],
    "Eventos_Receber": ["data_evento", "data_novo_vencimento"],
    "Saidas_Fin": ["data_compromisso", "data_vencimento", "data_pagamento"],
    "Mobilizacoes_Fin": ["data_mobilizacao"],
    "Orcamento_Fin_CC": ["competencia"],
}


def carregar_base_excel(caminho: str | Path = ARQUIVO_BASE_DEMO) -> dict[str, pd.DataFrame]:
    """Carrega somente as abas conhecidas e converte colunas de data."""

    arquivo = Path(caminho)
    if not arquivo.exists():
        raise FileNotFoundError(
            f"Base demonstrativa não encontrada em {arquivo}. Execute o construtor da planilha."
        )
    base = pd.read_excel(arquivo, sheet_name=None, engine="openpyxl")
    for aba, colunas in COLUNAS_DATA.items():
        if aba not in base:
            continue
        for coluna in colunas:
            if coluna in base[aba].columns:
                datas = pd.to_datetime(base[aba][coluna], errors="coerce")
                if aba in {"Chamados_TI", "Pausas_Chamados_TI", "Atendimentos_TI"}:
                    # O Excel armazena horários como frações do dia; o fato tem precisão de minutos.
                    datas = datas.dt.round("min")
                base[aba][coluna] = datas
    return base


def validar_base(base: Mapping[str, pd.DataFrame]) -> pd.DataFrame:
    """Executa verificações de período, chaves, integridade e dados fictícios."""

    verificacoes: list[dict[str, str]] = []

    def adicionar(nome: str, ok: bool, detalhe: str) -> None:
        verificacoes.append(
            {"verificacao": nome, "status": "OK" if ok else "ERRO", "detalhe": detalhe}
        )

    faltantes = sorted(ABAS_OBRIGATORIAS.difference(base.keys()))
    adicionar("Abas obrigatórias", not faltantes, "Nenhuma ausente" if not faltantes else ", ".join(faltantes))
    if faltantes:
        return pd.DataFrame(verificacoes)
    if "Ferias_5x2" in base or "Ocorrencias_5x2" in base:
        adicionar("Cadastro e ocorrências da Escala 5x2", validar_pessoas_escala(base),
                  "Cargos, admissões, vínculos, períodos aquisitivos e dias de gozo")

    chaves = {
        "Equipes": "equipe_id",
        "Colaboradores": "colaborador_id",
        "Contratos": "contrato_id",
        "Ativos": "ativo_id",
        "Ordens_Servico": "os_id",
        "Eventos_Manutencao": "evento_id",
        "Leituras_Ativos": "leitura_id",
        "Instalacoes": "instalacao_id",
        "Prontidao_Instalacoes": "prontidao_id",
        "Janelas_Parada": "janela_id",
        "Avanco_Montagem": "avanco_id",
        "Ativos_Eletricos": "ativo_eletrico_id",
        "Inspecoes_Eletricas": "inspecao_id",
        "Testes_Aceitacao": "teste_id",
        "Pendencias_Comissionamento": "pendencia_id",
        "Horas_Instalacao": "horas_instalacao_id",
        "Entregas_Tecnicas": "entrega_item_id",
        "Faturamento": "fatura_id",
        "Fornecedores": "fornecedor_id",
        "Compras": "compra_id",
        **CHAVES_OBRAS,
        **CHAVES_CAMPO,
        **CHAVES_COMERCIAIS,
        **CHAVES_ESTOQUE,
        **CHAVES_LOCACAO_TI,
        **CHAVES_FINANCAS,
        "Eventos_Status_OS": "evento_status_id",
    }
    for aba, chave in chaves.items():
        quadro = base[aba]
        ok = chave in quadro.columns and quadro[chave].notna().all() and quadro[chave].is_unique
        adicionar(f"Chave única em {aba}", ok, chave)

    os_df = base["Ordens_Servico"]
    inicio = os_df["data_abertura"].min()
    fim = os_df["data_abertura"].max()
    meses_esperados = pd.period_range(PERIODO_INICIO, PERIODO_FIM, freq="M")
    meses_observados = set(os_df["data_abertura"].dt.to_period("M").dropna())
    periodo_ok = (
        pd.notna(inicio)
        and pd.notna(fim)
        and inicio.date() >= PERIODO_INICIO
        and fim.date() <= PERIODO_FIM
        and inicio.date() == PERIODO_INICIO
        and meses_observados == set(meses_esperados)
    )
    adicionar(
        f"Período de {len(meses_esperados)} meses",
        periodo_ok,
        f"{inicio.date() if pd.notna(inicio) else 'n.a.'} a {fim.date() if pd.notna(fim) else 'n.a.'}",
    )

    equipes = set(base["Equipes"]["equipe_id"])
    contratos = set(base["Contratos"]["contrato_id"])
    adicionar(
        "Equipes das ordens cadastradas",
        set(os_df["equipe_id"]).issubset(equipes),
        "Ordens_Servico.equipe_id → Equipes.equipe_id",
    )
    adicionar(
        "Contratos das ordens cadastrados",
        set(os_df["contrato_id"]).issubset(contratos),
        "Ordens_Servico.contrato_id → Contratos.contrato_id",
    )
    ativos = set(base["Ativos"]["ativo_id"])
    ativos_os = set(os_df["ativo_id"].dropna())
    adicionar(
        "Ativos das ordens cadastrados",
        ativos_os.issubset(ativos),
        "Ordens_Servico.ativo_id → Ativos.ativo_id",
    )
    eventos = base["Eventos_Manutencao"]
    adicionar(
        "Ativos dos eventos cadastrados",
        set(eventos["ativo_id"]).issubset(ativos),
        "Eventos_Manutencao.ativo_id → Ativos.ativo_id",
    )
    adicionar(
        "Ordens dos eventos cadastradas",
        set(eventos["os_id"]).issubset(set(os_df["os_id"])),
        "Eventos_Manutencao.os_id → Ordens_Servico.os_id",
    )
    adicionar(
        "Ativos das leituras cadastrados",
        set(base["Leituras_Ativos"]["ativo_id"]).issubset(ativos),
        "Leituras_Ativos.ativo_id → Ativos.ativo_id",
    )
    instalacoes = set(base["Instalacoes"]["instalacao_id"])
    ativos_eletricos = set(base["Ativos_Eletricos"]["ativo_eletrico_id"])
    relacoes = [
        ("Contratos das instalações cadastrados", base["Instalacoes"], "contrato_id", contratos),
        ("Ativos das instalações cadastrados", base["Instalacoes"], "ativo_id", ativos),
        ("Instalações da prontidão cadastradas", base["Prontidao_Instalacoes"], "instalacao_id", instalacoes),
        ("Instalações das janelas cadastradas", base["Janelas_Parada"], "instalacao_id", instalacoes),
        ("Equipes das janelas cadastradas", base["Janelas_Parada"], "equipe_id", equipes),
        ("Instalações do avanço cadastradas", base["Avanco_Montagem"], "instalacao_id", instalacoes),
        ("Ativos elétricos com instalação", base["Ativos_Eletricos"], "instalacao_id", instalacoes),
        ("Inspeções com ativo elétrico", base["Inspecoes_Eletricas"], "ativo_eletrico_id", ativos_eletricos),
        ("Testes com instalação", base["Testes_Aceitacao"], "instalacao_id", instalacoes),
        ("Pendências com instalação", base["Pendencias_Comissionamento"], "instalacao_id", instalacoes),
        ("Horas com instalação", base["Horas_Instalacao"], "instalacao_id", instalacoes),
        ("Entregas com instalação", base["Entregas_Tecnicas"], "instalacao_id", instalacoes),
    ]
    for nome, quadro, coluna, dominio in relacoes:
        valores = set(quadro[coluna].dropna())
        adicionar(nome, valores.issubset(dominio), f"{coluna} com referência válida")
    adicionar(
        "Ordens dos apontamentos cadastradas",
        set(base["Apontamentos"]["os_id"]).issubset(set(os_df["os_id"])),
        "Apontamentos.os_id → Ordens_Servico.os_id",
    )
    adicionar(
        "Catálogo com 100 códigos",
        len(base["Catalogo_100"]) == 100 and base["Catalogo_100"]["codigo"].is_unique,
        f"{len(base['Catalogo_100'])} registros",
    )

    obras = base["Obras"]
    etapas = base["Etapas_Obras"]
    membros = base["Membros_Obras"]
    diario = base["Diario_Obras"]
    obra_ids = set(obras["obra_id"])
    etapa_ids = set(etapas["etapa_id"])
    adicionar("Obras com equipe e contrato válidos", (
        len(obras) == 2 and obras["equipe_id"].is_unique and obras["porte"].eq("Grande").all()
        and set(obras["equipe_id"]).issubset(equipes) and set(obras["contrato_id"]).issubset(contratos)
    ), "Duas obras grandes com equipes dedicadas")
    adicionar("Membros e etapas vinculados às obras", (
        set(membros["obra_id"]).issubset(obra_ids) and set(etapas["obra_id"]).issubset(obra_ids)
        and set(diario["obra_id"]).issubset(obra_ids)
        and set(etapas["predecessora_id"].dropna()).issubset(etapa_ids)
    ), "Obras e dependências de etapas cadastradas")
    abas_etapa = ["Acompanhamento_Obras", "Medicoes_Obras", "Pintura_Obras", "Diario_Obras", "Aditivos_Obras", "Documentos_Obras"]
    adicionar("Registros de obra com etapa existente", all(
        set(base[aba]["etapa_id"]).issubset(etapa_ids) for aba in abas_etapa
    ), ", ".join(abas_etapa))
    orcamento = etapas.groupby("obra_id")["valor_orcado"].sum().round(2)
    pesos = etapas.groupby("obra_id")["peso_pct"].sum().round(6)
    adicionar("Orçamento e pesos de obra reconciliados", (
        orcamento.eq(obras.set_index("obra_id")["valor_orcamento"]).all() and pesos.eq(1).all()
    ), "Etapas somam o orçamento e 100% dos pesos")
    custos = base["Acompanhamento_Obras"].dropna(subset=["custo_incorrido"])
    saldo = custos["valor_pedidos"] - custos["valor_pedidos_apropriado"]
    adicionar("Pedidos apropriados dentro dos valores de origem", (
        saldo.ge(0).all() and custos["valor_pedidos_apropriado"].le(custos["custo_incorrido"]).all()
        and (custos["estimativa_conclusao"] - saldo).round(2).ge(0).all()
    ), "Estimativa inclui o saldo em aberto")
    medidas = base["Medicoes_Obras"]
    quantidades = ["qtd_contratada", "qtd_executada", "qtd_medida", "qtd_aprovada", "qtd_faturada"]
    adicionar("Medições em sequência válida", all(
        medidas[a].ge(medidas[b]).all() for a, b in zip(quantidades, quantidades[1:])
    ) and medidas["qtd_faturada"].ge(0).all(), "Contratado ≥ executado ≥ medido ≥ aprovado ≥ faturado")
    ciclos = base["Ciclos_Obra"]
    ciclo_valido = set(zip(ciclos["turma"], ciclos["fase"])) == {("A", 1), ("A", 2), ("B", 1), ("B", 2)} and len(ciclos) == 4
    adicionar("Ciclo de duas turmas válido", ciclo_valido, "Fases 1 e 2 para cada turma")
    datas_validas = (
        obras["data_inicio"].dt.dayofweek.eq(0).all() and obras["data_fim"].dt.dayofweek.eq(6).all()
        and obras["data_inicio"].ge(pd.Timestamp(PERIODO_INICIO)).all()
        and obras["data_fim"].le(pd.Timestamp(PERIODO_FIM)).all()
        and obras["data_fim"].ge(obras["data_inicio"]).all()
    )
    adicionar("Calendário das obras no período de simulação", datas_validas, "Semanas completas, de segunda a domingo")
    if ciclo_valido and datas_validas and not obras.empty:
        escala = gerar_escala_obras(base, PERIODO_INICIO, PERIODO_FIM)
        diaria = cobertura_diaria_obras(escala)
        semana = escala["data"] - pd.to_timedelta(escala["data"].dt.dayofweek, unit="D")
        trabalho = escala["situacao"].eq("Trabalho")
        jornadas = escala.assign(semana=semana, trabalho=trabalho).groupby(["membro_id", "semana"])["trabalho"].agg(["sum", "size"])
        previstas = escala["data"].map(horas_liquidas_previstas).where(trabalho, 0.0)
        minimo = diaria["obra_id"].map(obras.set_index("obra_id")["efetivo_minimo"])
        adicionar("Cobertura das obras de segunda a domingo", (
            len(diaria) == ((obras["data_fim"] - obras["data_inicio"]).dt.days + 1).sum()
            and diaria["pessoas_trabalho"].ge(minimo).all()
        ), "Efetivo mínimo atendido em cada obra e dia")
        adicionar("Jornadas de obra 5x2 por vigência", (
            not jornadas.empty and jornadas["sum"].eq(5).all() and jornadas["size"].eq(7).all()
            and escala["horas_liquidas"].eq(previstas).all()
        ), "Cinco dias de trabalho e duas folgas por semana, com horas líquidas previstas para cada data")
        domingos = escala[escala["dia"].eq("Domingo")].sort_values("data")
        domingo_anterior = domingos.groupby("membro_id")["situacao"].shift()
        adicionar("Domingos alternados por pessoa", (
            not domingos.empty
            and domingos.loc[domingo_anterior.notna(), "situacao"].ne(domingo_anterior.dropna()).all()
        ), "Alternância entre trabalho e folga nos domingos consecutivos")
        conciliado = diario.merge(diaria[["obra_id", "data", "pessoas_trabalho"]], on=["obra_id", "data"], how="left")
        adicionar("Efetivo do diário conciliado com a escala", (
            not diario.duplicated(["obra_id", "data"]).any()
            and conciliado["efetivo_registrado"].between(0, conciliado["pessoas_trabalho"]).all()
        ), "Um registro por obra e dia e efetivo registrado dentro do previsto")

    _validar_campo(base, adicionar)
    _validar_comercial(base, adicionar)
    validar_estoque(base, adicionar)
    validar_locacao_ti(base, adicionar)
    validar_financas(base, adicionar)
    eventos_os = base["Eventos_Status_OS"]
    ordenados = eventos_os.sort_values(["data_status", "evento_status_id"])
    primeiro = ordenados.drop_duplicates("os_id").set_index("os_id")
    ultimo = ordenados.drop_duplicates("os_id", keep="last").set_index("os_id")
    ordens_por_id = base["Ordens_Servico"].set_index("os_id")
    reaberturas = ordenados.loc[ordenados["evento"].eq("Reabertura")]
    anteriores = ordenados.groupby("os_id")["status"].shift()
    adicionar("Histórico de status vinculado à OS", (
        set(primeiro.index) == set(ordens_por_id.index)
        and primeiro["data_status"].eq(ordens_por_id["data_abertura"].reindex(primeiro.index)).all()
        and ultimo["status"].eq(ordens_por_id["status"].reindex(ultimo.index)).all()
        and not reaberturas.empty and anteriores.reindex(reaberturas.index).eq("Concluída").all()
    ), "Abertura e última posição reconciliadas. Reabertura tem conclusão anterior")

    emails_reais: list[str] = []
    for quadro in base.values():
        for coluna in quadro.select_dtypes(include=["object", "string"]).columns:
            valores = quadro[coluna].dropna().astype(str)
            emails = valores[valores.str.contains("@", regex=False)]
            emails_reais.extend([email for email in emails if not email.lower().endswith("@example.com")])
    adicionar(
        "E-mails apenas no domínio reservado",
        not emails_reais,
        "example.com" if not emails_reais else f"Revisar {len(emails_reais)} ocorrência(s)",
    )
    return pd.DataFrame(verificacoes)


def _validar_campo(base: Mapping[str, pd.DataFrame], adicionar: Callable[[str, bool, str], None]) -> None:
    agenda = base["Agenda_Campo"]
    pessoas = base["Colaboradores"].set_index("colaborador_id")["equipe_id"]
    os_ids = set(base["Ordens_Servico"]["os_id"])
    equipes = set(base["Equipes"]["equipe_id"])
    contratos = set(base["Contratos"]["contrato_id"])
    agenda_ids = set(agenda["agenda_id"])
    requisitos = base["Requisitos_Campo"]
    qualificacoes = base["Qualificacoes_Campo"]
    atribuidas = agenda.dropna(subset=["colaborador_id"])
    adicionar("Agenda de campo com vínculos e horários válidos", (
        set(agenda["os_id"]).issubset(os_ids) and set(agenda["equipe_id"]).issubset(equipes)
        and set(agenda["servico"]).issubset(set(requisitos["servico"]))
        and atribuidas["colaborador_id"].map(pessoas).eq(atribuidas["equipe_id"]).all()
        and agenda["data_fim"].gt(agenda["data_inicio"]).all()
    ), "OS, serviço, equipe, técnico e intervalo")
    adicionar("Requisitos e qualificações com vigências", (
        not requisitos.duplicated(["servico", "competencia"]).any()
        and set(qualificacoes["colaborador_id"]).issubset(set(pessoas.index))
        and set(qualificacoes["competencia"]).issubset(set(requisitos["competencia"]))
        and qualificacoes["data_validade"].ge(qualificacoes["data_emissao"]).all()
    ), "Requisito por serviço e validade a partir da emissão")
    capacidade = base["Capacidade_Campo"]
    horas_descontadas = capacidade[["horas_ferias", "horas_afastamentos", "horas_comprometidas"]]
    adicionar("Capacidade líquida de campo consistente", (
        not capacidade.duplicated(["mes_referencia", "equipe_id", "especialidade"]).any()
        and set(capacidade["equipe_id"]).issubset(equipes)
        and horas_descontadas.ge(0).all().all()
        and capacidade["horas_brutas"].ge(horas_descontadas.sum(axis=1)).all()
        and capacidade["horas_demanda"].ge(0).all()
    ), "Descontos não se sobrepõem na base e cabem nas horas brutas")
    horas = base["Horas_Campo"]
    eventos = base["Seguranca_Campo"]
    desvios = base["Nao_Conformidades"]
    adicionar("Apontamentos, segurança e desvios com agenda", (
        all(set(quadro["agenda_id"]).issubset(agenda_ids) for quadro in (horas, eventos, desvios))
        and horas[["horas_execucao", "horas_deslocamento", "horas_espera", "horas_retrabalho"]].ge(0).all().all()
    ), "Horas não negativas e vínculo com atendimento")
    nc = desvios.assign(servico=desvios["agenda_id"].map(agenda.set_index("agenda_id")["servico"])).set_index("nc_id")
    reincidentes = nc.dropna(subset=["nc_origem_id"])
    adicionar("Reincidência remete a desvio anterior", (
        reincidentes["nc_origem_id"].map(nc["data_abertura"]).lt(reincidentes["data_abertura"]).all()
        and reincidentes["nc_origem_id"].map(nc["servico"]).eq(reincidentes["servico"]).all()
        and reincidentes["nc_origem_id"].map(nc["causa"]).eq(reincidentes["causa"]).all()
    ), "Mesmo serviço e causa")
    retrabalho = base["Retrabalho_Campo"]
    adicionar("Custos de retrabalho ligados à correção", (
        retrabalho["nc_id"].map(nc["data_correcao"]).eq(retrabalho["data_correcao"]).all()
        and retrabalho[["horas_correcao", "custo_hora", "custo_material", "custo_deslocamento"]].ge(0).all().all()
    ), "Referência à não conformidade e data de correção")
    ambientes = base["Ambientes_Limpeza"]
    visitas = base["Visitas_Limpeza"]
    reclamacoes = base["Reclamacoes_Limpeza"]
    inspecoes = visitas.dropna(subset=["data_inspecao"])
    adicionar("Visitas e inspeções de limpeza conciliadas", (
        set(ambientes["contrato_id"]).issubset(contratos) and set(ambientes["equipe_id"]).issubset(equipes)
        and set(visitas["ambiente_id"]).issubset(set(ambientes["ambiente_id"]))
        and not visitas.duplicated(["ambiente_id", "data_prevista"]).any()
        and visitas["tarefas_executadas"].between(0, visitas["tarefas_previstas"]).all()
        and inspecoes["tarefas_inspecionadas"].between(0, inspecoes["tarefas_executadas"]).all()
        and inspecoes["tarefas_aprovadas"].between(0, inspecoes["tarefas_inspecionadas"]).all()
        and visitas.loc[visitas["data_inspecao"].isna(), "tarefas_aprovadas"].isna().all()
        and set(reclamacoes["visita_id"]).issubset(set(visitas["visita_id"]))
    ), "Ambiente, frequência, tarefas, inspeção e reclamação")
    aceites = base["Aceites_Campo"]
    ordens = base["Ordens_Servico"].set_index("os_id")
    confirmados = aceites.dropna(subset=["data_aceite"])
    adicionar("Aceites de campo vinculados a OS concluídas", (
        aceites["os_id"].is_unique and aceites["os_id"].map(ordens["data_conclusao"]).eq(aceites["data_conclusao"]).all()
        and aceites["os_id"].map(ordens["equipe_id"]).eq(aceites["equipe_id"]).all()
        and aceites["os_id"].map(ordens["receita_os"]).eq(aceites["valor_faturavel"]).all()
        and confirmados["data_aceite"].ge(confirmados["data_conclusao"]).all()
    ), "Uma posição de aceite por OS e valor reconciliado")


def _validar_comercial(base: Mapping[str, pd.DataFrame], adicionar: Callable[[str, bool, str], None]) -> None:
    clientes = base["Clientes_Comerciais"]
    contratos = set(base["Contratos"]["contrato_id"])
    representadas = base["Representadas"]
    oportunidades = base["Oportunidades_Comerciais"]
    por_id = oportunidades.set_index("oportunidade_id")
    representacao = oportunidades["modalidade"].eq("Representação")
    ganho = por_id[por_id["resultado"].eq("Ganha")]
    adicionar("Clientes, modalidades e representação conciliados", (
        clientes["contrato_referencia_id"].is_unique
        and set(clientes["contrato_referencia_id"]).issubset(contratos)
        and set(oportunidades["cliente_id"]).issubset(set(clientes["cliente_id"]))
        and oportunidades["modalidade"].isin(MODALIDADES).all()
        and set(oportunidades.loc[representacao, "representada_id"]).issubset(set(representadas["representada_id"]))
        and oportunidades.loc[representacao, "taxa_comissao_pct"].between(0, 1, inclusive="right").all()
        and oportunidades.loc[~representacao, "representada_id"].isna().all()
        and representadas["evento_comissao"].isin(["Faturamento", "Recebimento"]).all()
    ), "Vínculos, modalidades e eventos pactuados")
    fases = ["data_abertura", "data_qualificacao", "data_envio_proposta", "data_negociacao", "data_decisao"]
    probabilidades = base["Probabilidades_Funil"]
    adicionar("Transições e probabilidades do funil", (
        all((oportunidades[b].isna() | oportunidades[b].ge(oportunidades[a])).all() for a, b in zip(fases, fases[1:]))
        and oportunidades["resultado"].notna().eq(oportunidades["data_decisao"].notna()).all()
        and oportunidades["motivo_perda"].notna().eq(oportunidades["resultado"].eq("Perdida")).all()
        and set(probabilidades["etapa"]) == set(ETAPAS_ABERTAS)
        and probabilidades["probabilidade_pct"].between(0, 1, inclusive="neither").all()
    ), "Sequência cronológica e taxas de etapas abertas")
    orcamentos = base["Orcamentos_Comerciais"]
    itens = base["Itens_Orcamentos"]
    execucoes = base["Execucao_Propostas"]
    orcamentos_ids = set(orcamentos["orcamento_id"])
    grupos = {k: g for k, g in itens.groupby("orcamento_id")}
    proposta_execucao = execucoes["orcamento_id"].map(orcamentos.set_index("orcamento_id")["oportunidade_id"])
    reconciliado = (
        orcamentos_ids == set(grupos)
        and orcamentos["oportunidade_id"].is_unique
        and orcamentos["oportunidade_id"].map(por_id["modalidade"]).eq("Serviços").all()
    )
    if reconciliado:
        try:
            reconciliado = all(
                float(calcular_orcamento(grupos[linha.orcamento_id], linha.valor_bruto, linha.desconto_pct, linha.parcelas).preco_liquido)
                == por_id.at[linha.oportunidade_id, "valor_receita_empresa"]
                for linha in orcamentos.itertuples(index=False)
            )
        except ValueError:
            reconciliado = False
    adicionar("Preço dos orçamentos e execução reconciliados", (
        reconciliado and proposta_execucao.isin(ganho.index).all()
        and execucoes["data_medicao"].ge(proposta_execucao.map(ganho["data_decisao"])).all()
    ), "Preço líquido do orçamento igual à receita da oportunidade de serviços")

    parcelas = base["Parcelas_Comissao"]
    ref_comissao = por_id.loc[representacao.to_numpy(), ["representada_id", "taxa_comissao_pct", "resultado"]].join(
        representadas.set_index("representada_id")["evento_comissao"], on="representada_id",
    )
    parcelas = parcelas.join(ref_comissao, on="oportunidade_id")
    datas_comissao = parcelas["data_faturamento"].where(
        parcelas["evento_comissao"].eq("Faturamento"), parcelas["data_recebimento"],
    )
    comissao_valida = (
        parcelas["resultado"].eq("Ganha").all()
        and parcelas["valor_base"].ge(0).all() and parcelas["valor_pago"].ge(0).all()
        and not parcelas.duplicated(["oportunidade_id", "parcela"]).any()
        and (parcelas["data_pagamento_comissao"].isna() | parcelas["data_pagamento_comissao"].ge(datas_comissao)).all()
    )
    if comissao_valida:
        apuradas = apurar_comissoes(parcelas, PERIODO_FIM)
        comissao_valida = (
            parcelas.groupby("oportunidade_id")["valor_base"].sum().round(2).eq(
                por_id["valor_negocio"].reindex(parcelas["oportunidade_id"].unique()),
            ).all()
            and apuradas.groupby("oportunidade_id")["valor_previsto"].sum().round(2).eq(
                por_id["valor_receita_empresa"].reindex(parcelas["oportunidade_id"].unique()),
            ).all()
            and apuradas["valor_a_receber"].ge(0).all()
        )
    adicionar("Parcelas e comissões reconciliadas", comissao_valida, "Base parcelada, evento de aquisição e receita total")

    intermediados = base["Negocios_Intermediados"]
    adicionar("Honorários da intermediação reconciliados", (
        intermediados["oportunidade_id"].map(por_id["modalidade"]).eq("Intermediação").all()
        and intermediados["oportunidade_id"].map(por_id["valor_receita_empresa"]).eq(intermediados["valor_honorario"]).all()
        and intermediados["valor_recebido"].between(0, intermediados["valor_honorario"]).all()
        and (intermediados["data_recebimento"].isna() | intermediados["data_recebimento"].ge(intermediados["data_conclusao"])).all()
    ), "Negócio intermediado, conclusão, honorários e recebimento")
    renovacoes = base["Ciclos_Renovacao"]
    coberturas = base["Coberturas_Comerciais"]
    adicionar("Ciclos e coberturas com vínculos válidos", (
        set(renovacoes["contrato_id"]).issubset(contratos) and renovacoes["dias_aviso"].gt(0).all()
        and set(coberturas["cliente_id"]).issubset(set(clientes["cliente_id"]))
        and set(coberturas["ativo_id"].dropna()).issubset(set(base["Ativos"]["ativo_id"]))
        and coberturas["data_fim"].ge(coberturas["data_inicio"]).all()
    ), "Contratos, clientes, ativos e vigências")
    carteira = base["Carteira_Comercial"]
    adicionar("Carteira somente de negócios assinados", (
        not carteira.duplicated(["oportunidade_id", "parcela"]).any()
        and set(carteira["oportunidade_id"]) == set(ganho.index)
        and carteira["data_programada"].ge(carteira["oportunidade_id"].map(ganho["data_decisao"])).all()
        and carteira.groupby("oportunidade_id")["valor_carteira"].sum().round(2).eq(ganho["valor_receita_empresa"]).all()
    ), "Parcelas compatíveis com a receita da empresa")


def base_valida(base: Mapping[str, pd.DataFrame]) -> bool:
    """Retorna verdadeiro somente quando todas as verificações passam."""

    auditoria = validar_base(base)
    return not auditoria.empty and auditoria["status"].eq("OK").all()

