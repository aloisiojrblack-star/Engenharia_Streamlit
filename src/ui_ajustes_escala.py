"""Controles e confirmação das trocas demonstrativas de escala."""

from __future__ import annotations

from calendar import monthrange
from collections import Counter
from datetime import date, time, timedelta
from sqlite3 import Error as ErroSQLite

import pandas as pd
import streamlit as st

from src import armazenamento_escala
from src.ajustes_escala import (
    Ajustes, TRABALHO, TREINAMENTO, aplicar_ajustes, grade_de_trabalho, propor_periodo, propor_troca, retirar_ausencias,
    saldo_mensal, semanas_do_periodo,
)
from src.calendario_escala import ROTULOS_DATAS, classificar_dia, rotulo_data
from src.configuracao import ARQUIVO_BASE_DEMO, PERIODO_FIM, PERIODO_INICIO, RAIZ_PROJETO
from src.dados_streamlit import versao_fonte
from src.escala_automatica import gerar_folgas
from src.escala_trabalho import (
    DIAS_SEMANA, INICIO_ESCRITORIO, INICIO_OBRA, MODELOS_ESCALA, calcular_horarios, gerar_escala_semanal,
    horas_liquidas_previstas, inicio_colaborador,
)
from src.parte4_obras import gerar_escala_obras
from src.pessoas_escala import Restricoes, restricoes_escala, situacao_operacional
from src.ui_calendario_escala import destacar_linhas, estilo_dia, exibir_grade, grade_para_consulta, informar_feriados
from src.ui_exportacao_escala import baixar_escala
from src.ui_periodo_escala import PRIMEIRA_SEMANA, ULTIMO_DOMINGO, selecionar_periodo


ARQUIVO_AJUSTES = RAIZ_PROJETO / "dados_locais" / "escala_5x2.sqlite3"
ESTADO_AJUSTES = "escala_5x2_revisoes"


def _salvamento_local() -> bool:
    return st.get_option("server.address") == "127.0.0.1"


def _identidade_base() -> str:
    _, modificacao, tamanho = versao_fonte(ARQUIVO_BASE_DEMO)
    return f"{modificacao}/{tamanho}/"


def _escopo(tipo: str, equipe: str, modelo: str = "") -> str:
    return f"{_identidade_base()}{tipo}/{equipe}/{modelo}"


def _carregar(escopo: str) -> tuple[int, Ajustes]:
    if _salvamento_local():
        return armazenamento_escala.carregar_ajustes(ARQUIVO_AJUSTES, escopo)
    return st.session_state.get(ESTADO_AJUSTES, {}).get(escopo, (0, {}))


def _salvar(escopo: str, revisao: int, alteracoes: Ajustes) -> None:
    if not escopo.startswith(_identidade_base()):
        raise armazenamento_escala.RevisaoDesatualizada("A base mudou após a prévia. Volte e confira a nova escala.")
    if _salvamento_local():
        armazenamento_escala.salvar_ajustes(ARQUIVO_AJUSTES, escopo, revisao, alteracoes)
        return
    atual, ajustes = _carregar(escopo)
    if atual != revisao:
        raise armazenamento_escala.RevisaoDesatualizada("A escala mudou. Gere outra prévia.")
    st.session_state.setdefault(ESTADO_AJUSTES, {})[escopo] = (atual + 1, ajustes | alteracoes)


def aplicar_na_visualizacao(escala: pd.DataFrame, *, obras: bool, modelo: str = "",
                            inicios: dict[str, time] | None = None) -> pd.DataFrame:
    """Atualiza a grade de consulta e a exportação com a revisão confirmada."""
    if escala.empty:
        return escala
    grupo, pessoa = ("obra_id", "membro_id") if obras else ("equipe_id", "colaborador_id")
    resultado = escala.copy()
    for unidade, registros in resultado.groupby(grupo):
        try:
            _, ajustes = _carregar(_escopo("obra" if obras else "geral", unidade, modelo))
        except (OSError, ErroSQLite, ValueError):
            st.warning("A revisão salva está indisponível. Exibindo a escala de referência.")
            return escala
        if not ajustes:
            continue
        for linha in registros.itertuples():
            chave = (getattr(linha, pessoa), linha.data.date())
            if chave not in ajustes:
                continue
            trabalha = ajustes[chave]
            resultado.at[linha.Index, "situacao"] = TRABALHO if trabalha else ("Folga" if obras else "Folga remunerada")
            horas = horas_liquidas_previstas(linha.data) if trabalha else 0.0
            inicio = INICIO_OBRA if obras else (inicios or {}).get(chave[0], INICIO_ESCRITORIO)
            hora_inicio, hora_fim = calcular_horarios(inicio, horas)
            resultado.at[linha.Index, "hora_inicio"] = hora_inicio
            resultado.at[linha.Index, "hora_fim"] = hora_fim
            resultado.at[linha.Index, "horas_liquidas" if obras else "horas_planejadas"] = horas
            if not obras:
                resultado.at[linha.Index, "turno"] = f"{hora_inicio}–{hora_fim}" if trabalha else "—"
    return resultado


def _calendario(base: dict, tipo: str, unidade: str, modelo: str, nomes: pd.DataFrame) -> tuple[pd.DataFrame, dict[date, float]]:
    if tipo == "obra":
        escala = gerar_escala_obras(base, PERIODO_INICIO, PERIODO_FIM, unidade)
        grade = grade_de_trabalho(escala, "membro_id")
    else:
        inicio = PERIODO_INICIO - timedelta(days=PERIODO_INICIO.weekday())
        segundas = pd.date_range(inicio, PERIODO_FIM, freq="W-MON")
        escala = pd.concat([gerar_escala_semanal(nomes, segunda, modelo=modelo) for segunda in segundas], ignore_index=True)
        grade = grade_de_trabalho(escala, "colaborador_id")
    return grade, {dia: horas_liquidas_previstas(dia) for dia in grade.index}


def _quadro_mensal(grade: pd.DataFrame, nomes: dict, mes: date, cota: int, horas: dict[date, float], locais: dict,
                   restricoes: Restricoes, cargos: dict) -> None:
    dias = grade.loc[[dia.year == mes.year and dia.month == mes.month for dia in grade.index]]
    empenho = dias.copy()
    indisponiveis = dict.fromkeys(dias.columns, 0)
    for (pessoa, dia), tipo in restricoes.items():
        if dia in dias.index and (tipo != TREINAMENTO or bool(dias.at[dia, pessoa])):
            empenho.at[dia, pessoa] = False
            indisponiveis[pessoa] += 1
    resumo = saldo_mensal(empenho, mes)
    resumo["Indisponibilidades"] = pd.Series(indisponiveis, dtype=int)
    resumo["Folgas"] -= resumo["Indisponibilidades"]
    domingos = saldo_mensal(retirar_ausencias(dias, restricoes), mes)["Domingos de trabalho"]
    resumo["Domingos de trabalho"] = domingos
    resumo["Horas produtivas"] = empenho.mul(pd.Series(horas).reindex(dias.index), axis=0).sum().round(2)
    resumo["Cota mensal"] = cota
    resumo["Situação da cota"] = domingos.map(lambda n: "Acima da cota" if n > cota else "Cota atingida" if n == cota else "Disponível")
    resumo.insert(0, "Pessoa", resumo.index.map(nomes))
    with st.expander(f"Calendário e cotas de {mes:%m/%Y}"):
        st.dataframe(resumo, hide_index=True, height=245, alt="Jornada e saldo de domingos no mês")
        informar_feriados(dias.index, locais)
        calendario, destacado = grade_para_consulta(dias, nomes, locais, restricoes, cargos)
        exibir_grade(destacado, altura=245, descricao="Trabalho e folgas por pessoa no mês")
        if not dias.empty:
            datas = {rotulo_data(dia, locais): dia for dia in dias.index}
            baixar_escala("Baixar calendário mensal", calendario, f"escala_mensal_{mes:%Y-%m}",
                          dias.index[0], dias.index[-1], locais, chave="escala_cotas", titulo="Calendário mensal 5x2",
                          datas_colunas=datas)


def _horarios_por_dia(dias: pd.DataFrame, nomes: dict, inicios: dict[str, time], horas: dict[date, float], locais: dict,
                      restricoes: Restricoes, cargos: dict) -> pd.DataFrame:
    registros = []
    for dia, equipe in dias.iterrows():
        tipo_dia = classificar_dia(dia, locais)[1]
        for pessoa, trabalha in equipe.items():
            situacao = situacao_operacional(trabalha, restricoes.get((pessoa, dia)))
            liquidas = horas[dia] if situacao in {TRABALHO, TREINAMENTO} else 0.0
            inicio, fim = calcular_horarios(inicios[pessoa], liquidas)
            registros.append({
                "Data": dia, "Dia": DIAS_SEMANA[dia.weekday()], "Pessoa": nomes[pessoa], "Cargo": cargos[pessoa],
                "Escala": situacao, "Hora de início": inicio, "Hora de fim": fim,
                "Horas líquidas": liquidas, "Tipo de dia": tipo_dia,
            })
    return pd.DataFrame(registros)


@st.dialog("Confirmar alteração da escala", width="medium", dismissible=False)
def _confirmar(escopo: str, revisao: int, grade: pd.DataFrame, nomes: dict, alteracoes: Ajustes, cota: int,
               locais: dict, inicios: dict[str, time], horas: dict[date, float], restricoes: Restricoes) -> None:
    descricao = {True: "Trabalho", False: "Folga"}
    linhas, datas = [], []
    for (pessoa, dia), trabalha in sorted(alteracoes.items(), key=lambda item: (item[0][1], nomes[item[0][0]])):
        hora_inicio, hora_fim = calcular_horarios(inicios[pessoa], horas[dia] if trabalha else 0.0)
        linhas.append({
            "Data": dia.strftime("%d/%m/%Y"), "Tipo de dia": classificar_dia(dia, locais)[1], "Pessoa": nomes[pessoa],
            "Como era": descricao[bool(grade.at[dia, pessoa])], "Como fica": descricao[trabalha],
            "Hora de início": hora_inicio, "Hora de fim": hora_fim,
        })
        datas.append(dia)
    tabela = pd.DataFrame(linhas)
    st.dataframe(destacar_linhas(tabela, datas, locais), hide_index=True,
                 height=min(290, 36 * (len(tabela) + 1)), placeholder="—", alt="Escala anterior e proposta por dia")
    if any(trabalha and (dia.weekday() == 6 or classificar_dia(dia, locais)[0] in {"feriado", "a confirmar"})
           for (_, dia), trabalha in alteracoes.items()):
        st.info("A proposta inclui trabalho em domingo ou em data de feriado sinalizada. Confira a autorização, o rodízio e o tratamento do dia nas orientações da guia.")
    pessoas = sorted({pessoa for pessoa, _ in alteracoes})
    depois = aplicar_ajustes(grade[pessoas], alteracoes)
    meses = sorted({dia.replace(day=1) for _, dia in alteracoes})
    saldos = []
    for mes in meses:
        antes = saldo_mensal(retirar_ausencias(grade[pessoas], restricoes), mes)["Domingos de trabalho"]
        previsto = saldo_mensal(retirar_ausencias(depois, restricoes), mes)["Domingos de trabalho"]
        saldos.extend({"Mês": mes.strftime("%m/%Y"), "Pessoa": nomes[pessoa],
                       "Domingos antes": int(antes[pessoa]), "Domingos depois": int(previsto[pessoa]), "Cota": cota}
                      for pessoa in pessoas)
    st.dataframe(pd.DataFrame(saldos), hide_index=True, height=min(200, 36 * (len(saldos) + 1)), alt="Cotas de domingo antes e depois")
    with st.container(horizontal=True, wrap=True):
        if st.button("Voltar sem salvar", key="escala_cancelar_ajuste"):
            st.rerun()
        if st.button("Confirmar e salvar", type="primary", key="escala_salvar_ajuste"):
            try:
                _salvar(escopo, revisao, alteracoes)
            except armazenamento_escala.RevisaoDesatualizada as erro:
                st.warning(str(erro))
            except (OSError, ErroSQLite, ValueError):
                st.error("Falha ao salvar a escala. A revisão exibida continua pendente.")
            else:
                st.session_state["escala_ajuste_salvo"] = True
                st.rerun()


def _montar_periodo(grade: pd.DataFrame, inicio: date, fim: date, nomes: dict, escopo: str, revisao: int, cota: int,
                    consecutivos: int, efetivo: int, funcoes: dict | None, locais: dict,
                    inicios: dict[str, time], horas: dict[date, float], restricoes: Restricoes, *, semanal: bool) -> None:
    st.caption("Escolha duas folgas no ciclo de cada semana. Ocorrências preservam o ciclo e retiram a pessoa da cobertura. "
               "Preencha em lote e revise as exceções na tabela. Os dias do mês vizinho já escalados entram na conferência.")
    with st.container(horizontal=True, wrap=True, vertical_alignment="bottom"):
        origem = st.radio("Preenchimento inicial", ["Em branco", "Usar escala atual"], horizontal=True, key="escala_montagem_origem")
        dias_abertos = st.multiselect("Dias com cobertura mínima", DIAS_SEMANA, default=DIAS_SEMANA if funcoes else DIAS_SEMANA[:5],
                                     disabled=bool(funcoes), width=375, key=f"escala_dias_abertos_{bool(funcoes)}",
                                     help="Escolha em quais dias a equipe precisa ter gente escalada.")
        minimo = st.number_input("Mínimo de pessoas por dia", min_value=1, max_value=len(nomes), value=efetivo,
                                 disabled=bool(funcoes), width=185, key=f"escala_efetivo_{escopo}")
    chave = (escopo, inicio, fim, revisao, origem)
    rascunhos = st.session_state.setdefault("escala_rascunhos_mensais", {})
    rascunho = rascunhos.get(chave)
    semanas = semanas_do_periodo(grade, inicio, fim)
    linhas = [(pessoa, segunda) for segunda in semanas for pessoa in nomes]
    if not linhas:
        st.info("A equipe não possui escala no período selecionado.")
        return
    if rascunho is None:
        registros = []
        for pessoa, segunda in linhas:
            semana = grade.loc[segunda:segunda + timedelta(days=6), pessoa]
            vizinhos = [f"{dia:%d/%m} {'trabalho' if trabalha else 'folga'}" for dia, trabalha in semana.items()
                        if not inicio <= dia <= fim]
            padrao = [DIAS_SEMANA[dia.weekday()] for dia, trabalha in semana.items() if not trabalha]
            folgas = padrao if origem == "Usar escala atual" or any((pessoa, dia) in restricoes for dia in semana.index) else []
            registros.append({"Semana de": segunda.strftime("%d/%m/%Y"), "Pessoa": nomes[pessoa],
                              "Folga 1": folgas[0] if folgas else None,
                              "Folga 2": folgas[1] if len(folgas) > 1 else None,
                              "Fora do período": ", ".join(vizinhos)})
        rascunho = (0, pd.DataFrame(registros))
    versao, quadro = rascunho
    controles_lote = st.container()
    quadro = quadro.copy()
    marcas = {}
    for coluna, deslocamento in (("Sábado", 5), ("Domingo", 6)):
        datas = [segunda + timedelta(days=deslocamento) for _, segunda in linhas]
        quadro[coluna] = [f"{dia:%d/%m}" for dia in datas]
        marcas[coluna] = [estilo_dia(classificar_dia(dia, locais)[0]) for dia in datas]
    especiais = {}
    for segunda in semanas:
        datas = [segunda + timedelta(days=i) for i in range(7)]
        calendario = [(dia, *classificar_dia(dia, locais)) for dia in datas]
        itens = [f"{dia:%d/%m} · {descricao}" for dia, tipo, descricao in calendario if tipo in ROTULOS_DATAS]
        tipos = {tipo for _, tipo, _ in calendario}
        destaque_semana = next((tipo for tipo in ROTULOS_DATAS if tipo in tipos), "")
        especiais[segunda] = (" | ".join(itens), estilo_dia(destaque_semana))
    coluna = "Feriados e datas a conferir"
    quadro[coluna] = [especiais[segunda][0] for _, segunda in linhas]
    marcas[coluna] = [especiais[segunda][1] for _, segunda in linhas]
    anotacoes = list(marcas)
    indisponibilidade = "Ocorrências na semana"
    ocorrencias_semana = []
    for pessoa, segunda in linhas:
        ocorrencias = Counter(restricoes.get((pessoa, segunda + timedelta(days=i))) for i in range(7))
        ocorrencias_semana.append(" | ".join(f"{tipo} ({dias})" for tipo, dias in ocorrencias.items() if tipo))
    quadro[indisponibilidade] = ocorrencias_semana
    anotacoes.append(indisponibilidade)
    destaque = quadro.style.apply(lambda col: marcas[col.name], subset=list(marcas))
    configuracao = st.column_config.SelectboxColumn(options=DIAS_SEMANA, help="Selecione o dia de folga nesta semana.")
    editado = st.data_editor(destaque, hide_index=True, height=315, disabled=["Pessoa", "Semana de", "Fora do período", *anotacoes],
                             column_config={"Folga 1": configuracao, "Folga 2": configuracao},
                             column_order=["Semana de", "Pessoa", "Folga 1", "Folga 2", *anotacoes, "Fora do período"],
                             key=f"escala_grade_mensal_{chave}_{versao}").drop(columns=anotacoes)
    criterios = {DIAS_SEMANA.index(dia): minimo for dia in dias_abertos}
    with controles_lote, st.popover("Geração automática", icon=":material/auto_awesome:"):
        disponiveis = st.multiselect("Dias permitidos para trabalho na proposta", DIAS_SEMANA,
                                     default=DIAS_SEMANA if funcoes else DIAS_SEMANA[:6],
                                     disabled=bool(funcoes), key=f"escala_dias_automaticos_{bool(funcoes)}")
        st.caption("O gerador respeita a cobertura, as folgas e as cotas definidas. A proposta fica no rascunho e pode ser editada. Em feriados, confira o expediente e o tratamento aplicável.")
        if st.button("Gerar escala automática", disabled=not disponiveis, key="escala_gerar_automaticamente"):
            try:
                with st.spinner("Montando a proposta de escala…"):
                    proposta, erro = gerar_folgas(
                        grade, inicio, fim, nomes, expediente={DIAS_SEMANA.index(dia) for dia in disponiveis},
                        minimo=criterios, cota=cota, max_domingos_seguidos=consecutivos, funcoes=funcoes, restricoes=restricoes,
                    )
            except ImportError:
                st.error("Instale as dependências do projeto para usar a geração automática.")
            else:
                if erro:
                    st.warning(erro)
                else:
                    editado[["Folga 1", "Folga 2"]] = [[DIAS_SEMANA[d] for d in proposta[linha]] for linha in linhas]
                    rascunhos[chave] = (versao + 1, editado)
                    st.session_state["escala_gerada"] = chave
                    st.rerun()
    if st.session_state.pop("escala_gerada", None) == chave:
        controles_lote.success("Proposta automática aplicada ao rascunho. Confira a grade e revise antes de salvar.")
    preservadas = st.session_state.pop("escala_lote_preservadas", 0)
    if preservadas:
        controles_lote.info(f"{preservadas} linha(s) foram preservadas porque o lote mudaria dias com ocorrência.")
    with controles_lote, st.expander("Preencher folgas em lote"):
        with st.container(horizontal=True, wrap=True, vertical_alignment="bottom"):
            selecionadas = st.multiselect("Pessoas que terão essas folgas", nomes, default=list(nomes),
                                         format_func=nomes.get, width=390, key=f"escala_lote_pessoas_{escopo}")
            primeira = st.selectbox("Primeira folga do lote", DIAS_SEMANA, index=None, width=180, key="escala_lote_folga1")
            segunda = st.selectbox("Segunda folga do lote", DIAS_SEMANA, index=None, width=180, key="escala_lote_folga2")
            incompleto = not selecionadas or primeira is None or segunda is None or primeira == segunda
            if st.button("Aplicar à grade", disabled=incompleto, key="escala_lote_aplicar"):
                aplicar = []
                preservadas = 0
                for pessoa, semana in linhas:
                    dias_pessoa = grade.loc[semana:semana + timedelta(days=6), pessoa]
                    protegido = any((pessoa, dia) in restricoes and trabalha != (DIAS_SEMANA[dia.weekday()] not in {primeira, segunda})
                                     for dia, trabalha in dias_pessoa.items())
                    aplicar.append(pessoa in selecionadas and not protegido)
                    preservadas += int(pessoa in selecionadas and protegido)
                editado.loc[aplicar, ["Folga 1", "Folga 2"]] = [primeira, segunda]
                rascunhos[chave] = (versao + 1, editado)
                st.session_state["escala_lote_preservadas"] = preservadas
                st.rerun()
    revisar = st.button("Revisar escala semanal" if semanal else "Revisar escala mensal", type="primary", key="escala_revisar_mes")
    if revisar:
        numeros = {nome: numero for numero, nome in enumerate(DIAS_SEMANA)}
        folgas = {chave_linha: tuple(numeros.get(dia, -1) for dia in par)
                  for chave_linha, par in zip(linhas, editado[["Folga 1", "Folga 2"]].itertuples(index=False, name=None), strict=True)}
        alteracoes, erros = propor_periodo(grade, inicio, fim, folgas, nomes, cota=cota,
                                           max_domingos_seguidos=consecutivos, minimo=criterios, funcoes=funcoes, restricoes=restricoes)
        if erros:
            st.warning(f"Revise {len(erros)} pendência(s) antes de salvar.")
            st.dataframe(pd.DataFrame({"Pendência": erros}), hide_index=True, height=min(240, 36 * (len(erros) + 1)))
        elif not alteracoes:
            st.info("A grade montada é igual à escala atual.")
        else:
            _confirmar(escopo, revisao, grade, nomes, alteracoes, cota, locais, inicios, horas, restricoes)


def exibir_ajustes_escala(base: dict, locais: dict, *, consulta: bool = False) -> None:
    if st.session_state.pop("escala_ajuste_salvo", False):
        st.success("Alteração salva na escala.")
    equipe_nomes = base["Equipes"].set_index("equipe_id")["equipe"].to_dict()
    colaboradores = base["Colaboradores"]
    with st.container(horizontal=True, wrap=True, vertical_alignment="bottom"):
        if consulta:
            acao = st.segmented_control("Consultar por", ["Semana", "Mês"], default="Semana", required=True, key="escala_recorte")
        else:
            acao = st.segmented_control("Ação", ["Trocar dias", "Montar semana", "Montar mês"], default="Trocar dias", required=True,
                                        key="escala_acao_ajuste")
        tipos = {"geral": "Equipes gerais"}
        if "Obras" in base:
            tipos = {"obra": "Obras 7 dias", **tipos}
        tipo = st.selectbox("Calendário", tipos, format_func=tipos.get, width=185, key="escala_ajuste_tipo")
        if tipo == "obra":
            obras = base["Obras"].set_index("obra_id")
            unidades = obras["equipe_id"].map(equipe_nomes) + " · " + obras["unidade"]
            modelo = ""
        else:
            unidades = colaboradores["equipe_id"].drop_duplicates().map(equipe_nomes)
            unidades.index = colaboradores["equipe_id"].drop_duplicates().to_list()
            modelo = st.selectbox("Modelo 5x2", MODELOS_ESCALA, format_func=lambda m: MODELOS_ESCALA[m].nome,
                                  width=245, key="escala_ajuste_modelo")
        unidade = st.selectbox("Equipe", unidades.index, format_func=unidades.get, width=255, key=f"escala_ajuste_equipe_{tipo}")
        if acao == "Trocar dias":
            dia = st.date_input("Data da troca", value=date(2027, 1, 10 if tipo == "obra" else 9),
                                min_value=PRIMEIRA_SEMANA, max_value=ULTIMO_DOMINGO, format="DD/MM/YYYY",
                                width=170, key=f"escala_ajuste_data_{tipo}",
                                help="Escolha qualquer dia com trabalho e folga na equipe.")
        else:
            dia = selecionar_periodo("escala_consulta" if consulta else "escala_montagem",
                                      semanal=acao in {"Semana", "Montar semana"})
        if not consulta:
            with st.popover("Limites do cenário"):
                cota = st.number_input("Máximo de domingos no mês", min_value=1, max_value=3, value=2, key="escala_cota")
                consecutivos = (st.radio("Máximo de domingos seguidos", [2, 1], horizontal=True, key="escala_domingos_seguidos")
                                if tipo == "obra" else 1)
                st.caption("Cota de planejamento. Aplicamos repouso dominical quinzenal às equipes gerais e aos perfis de obra cadastrados com essa proteção.")
    if dia is None:
        st.info("Selecione uma data para consultar a escala.")
        return

    id_pessoa, grupo = ("membro_id", "obra_id") if tipo == "obra" else ("colaborador_id", "equipe_id")
    equipe = base["Membros_Obras"] if tipo == "obra" else colaboradores
    equipe = equipe[equipe[grupo].eq(unidade)]
    nomes = equipe.set_index(id_pessoa)["nome_ficticio"].to_dict()
    funcoes = equipe.set_index(id_pessoa)["funcao"].to_dict()
    cargos = dict(zip(equipe[id_pessoa], equipe.get("cargo", equipe["funcao"]), strict=True))
    inicios = dict.fromkeys(nomes, INICIO_OBRA) if tipo == "obra" else {
        registro[id_pessoa]: inicio_colaborador(registro, modelo) for registro in equipe.to_dict("records")
    }
    escopo = _escopo(tipo, unidade, modelo)
    try:
        revisao, ajustes = _carregar(escopo)
    except (OSError, ErroSQLite, ValueError):
        st.error("Não foi possível carregar a revisão salva. Confira o arquivo local antes de editar.")
        return
    grade_base, horas = _calendario(base, tipo, unidade, modelo, equipe)
    restricoes = restricoes_escala(base, nomes, grade_base.index[0], grade_base.index[-1])
    grade = aplicar_ajustes(grade_base, ajustes)
    if acao in {"Semana", "Montar semana"}:
        inicio = dia - timedelta(days=dia.weekday())
        fim = inicio + timedelta(days=6)
    else:
        inicio = dia.replace(day=1)
        fim = dia.replace(day=monthrange(dia.year, dia.month)[1])
    if consulta:
        dias = grade.loc[max(inicio, PERIODO_INICIO):min(fim, PERIODO_FIM)]
        if dias.empty:
            st.info("A equipe não possui escala neste período.")
            return
        tem_revisao = any(data in dias.index for _, data in ajustes)
        st.caption(f"{dias.index[0]:%d/%m/%Y} a {dias.index[-1]:%d/%m/%Y} · "
                   + ("Inclui alterações confirmadas neste período." if tem_revisao else "Escala do modelo de referência."))
        informar_feriados(dias.index, locais)
        visao = st.segmented_control("Detalhes da escala", ["Grade", "Horários por dia"], default="Grade", required=True,
                                     key="escala_consulta_detalhes")
        datas_colunas = None
        if visao == "Horários por dia":
            tabela = _horarios_por_dia(dias, nomes, inicios, horas, locais, restricoes, cargos)
            st.dataframe(destacar_linhas(tabela, tabela["Data"], locais), hide_index=True, height=320, placeholder="—",
                         column_config={"Data": st.column_config.DateColumn(format="DD/MM/YYYY")},
                         alt="Início e fim por pessoa e dia")
            nome_botao = "Baixar horários do período"
            nome_arquivo = f"horarios_escala_{inicio:%Y-%m-%d}"
        else:
            tabela, destaque = grade_para_consulta(dias, nomes, locais, restricoes, cargos)
            exibir_grade(destaque, altura=320, descricao="Escala definida por pessoa no período")
            nome_botao = "Baixar escala do período"
            nome_arquivo = f"escala_{inicio:%Y-%m-%d}"
            datas_colunas = {rotulo_data(data, locais): data for data in dias.index}
        baixar_escala(nome_botao, tabela, nome_arquivo, dias.index[0], dias.index[-1], locais,
                      chave="escala_consulta_exportar", titulo=f"{visao} da escala 5x2 · {unidades.at[unidade]}",
                      datas_colunas=datas_colunas)
        return
    _quadro_mensal(grade, nomes, dia, cota, horas, locais, restricoes, cargos)
    st.caption("Salvamento em arquivo local." if _salvamento_local() else "As revisões desta demonstração ficam na sessão do navegador.")
    if acao in {"Montar mês", "Montar semana"}:
        efetivo = int(obras.at[unidade, "efetivo_minimo"]) if tipo == "obra" else 1
        _montar_periodo(grade, inicio, fim, nomes, escopo, revisao, cota, consecutivos, efetivo,
                        funcoes if tipo == "obra" else None, locais, inicios, horas, restricoes, semanal=acao == "Montar semana")
        return
    if dia not in grade.index:
        st.info("A equipe não tem escala nesta data.")
        return
    classificacao = classificar_dia(dia, locais)[1]
    if classificacao:
        st.info(f"{dia:%d/%m/%Y} · {classificacao}")
    trabalham = [p for p in nomes if (p, dia) not in restricoes and grade.at[dia, p]]
    folgam = [p for p in nomes if (p, dia) not in restricoes and not grade.at[dia, p]]
    if not trabalham or not folgam:
        st.info("Escolha um dia com pessoas trabalhando e outras de folga na mesma equipe.")
        return

    if dia.weekday() == 6:
        proximo = dia + timedelta(days=7)
        st.caption(f"A devolução será no domingo {proximo:%d/%m/%Y}. As duas folgas compensatórias entram na mesma revisão.")
    if st.session_state.get("escala_sai") not in trabalham:
        st.session_state.pop("escala_sai", None)
    with st.container(horizontal=True, wrap=True, vertical_alignment="bottom"):
        modo = st.segmented_control("Editar", ["Individual", "Por equipe"], default="Individual", required=True, key="escala_modo_ajuste")
        titulares = [st.selectbox("Pessoa a substituir", trabalham, format_func=nomes.get, width=245,
                                  key="escala_sai")] if modo == "Individual" else trabalham
    propostas = {}
    analise = []
    for titular in titulares:
        for substituto in folgam:
            if tipo == "obra" and funcoes[titular] != funcoes[substituto]:
                continue
            proposta, situacao = propor_troca(grade, dia, titular, substituto, horas, cota=cota,
                                              max_domingos_seguidos=consecutivos, restricoes=restricoes)
            analise.append({"Pessoa a substituir": nomes[titular], "Substituto": nomes[substituto], "Validação": situacao})
            if proposta:
                propostas[(titular, substituto)] = proposta
    if analise:
        with st.expander("Disponibilidade dos substitutos"):
            st.dataframe(pd.DataFrame(analise), hide_index=True, height=210)
    if not propostas:
        st.info("Nenhuma substituição disponível nas regras atuais. Consulte a disponibilidade ou selecione outra data.")
        return

    def rotulo(par: tuple[str, str]) -> str:
        return nomes[par[1]] if modo == "Individual" else f"{nomes[par[0]]} por {nomes[par[1]]}"

    with st.container(horizontal=True, wrap=True, vertical_alignment="bottom"):
        if modo == "Individual":
            selecao = [st.selectbox("Substituto disponível", propostas, format_func=rotulo, width=260, key="escala_entra")]
        else:
            selecao = st.multiselect("Trocas na equipe", propostas, format_func=rotulo, width=420, key="escala_trocas_equipe")
        selecao = [par for par in selecao if par in propostas]
        pessoas = [pessoa for par in selecao for pessoa in par]
        repetida = len(pessoas) != len(set(pessoas))
        abrir = st.button("Revisar alteração", type="primary", disabled=not selecao or repetida, key="escala_revisar_ajuste")
    if repetida:
        st.warning("Selecione somente uma troca por pessoa nesta revisão.")
    if abrir:
        alteracoes = {chave: trabalha for par in selecao for chave, trabalha in propostas[par].items()}
        _confirmar(escopo, revisao, grade, nomes, alteracoes, cota, locais, inicios, horas, restricoes)
