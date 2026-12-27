"""Controles e confirmação das trocas demonstrativas de escala."""

from __future__ import annotations

from calendar import monthrange
from datetime import date, timedelta
from sqlite3 import Error as ErroSQLite

import pandas as pd
import streamlit as st

from src import armazenamento_escala
from src.ajustes_escala import (
    Ajustes, TRABALHO, aplicar_ajustes, grade_de_trabalho, propor_periodo, propor_troca, saldo_mensal, semanas_do_periodo,
)
from src.calendario_escala import ROTULOS_DATAS, classificar_dia
from src.configuracao import ARQUIVO_BASE_DEMO, PERIODO_FIM, PERIODO_INICIO, RAIZ_PROJETO
from src.dados_streamlit import versao_fonte
from src.escala_automatica import gerar_folgas
from src.escala_trabalho import DIAS_SEMANA, MODELOS_ESCALA, gerar_escala_semanal, obter_regra_jornada
from src.parte4_obras import gerar_escala_obras
from src.ui import csv_para_download
from src.ui_calendario_escala import destacar_linhas, estilo_dia, exibir_grade, grade_para_consulta, informar_feriados


ARQUIVO_AJUSTES = RAIZ_PROJETO / "dados_locais" / "escala_5x2.sqlite3"
ESTADO_AJUSTES = "escala_5x2_revisoes"
PRIMEIRA_SEMANA = PERIODO_INICIO + timedelta(days=(-PERIODO_INICIO.weekday()) % 7)
ULTIMO_DOMINGO = PERIODO_FIM - timedelta(days=(PERIODO_FIM.weekday() + 1) % 7)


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
                            turnos: dict[str, str] | None = None) -> pd.DataFrame:
    """Atualiza a grade de consulta e seu CSV com a revisão confirmada."""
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
            if obras:
                resultado.at[linha.Index, "horas_liquidas"] = 8.0 if trabalha else 0.0
            else:
                regra = obter_regra_jornada(linha.data)
                resultado.at[linha.Index, "horas_planejadas"] = float(regra.horas_diarias_referencia) if trabalha else 0.0
                resultado.at[linha.Index, "turno"] = turnos[chave[0]] if trabalha else "—"
    return resultado


def _calendario(base: dict, tipo: str, unidade: str, modelo: str, nomes: pd.DataFrame) -> tuple[pd.DataFrame, dict[date, float]]:
    if tipo == "obra":
        escala = gerar_escala_obras(base, PERIODO_INICIO, PERIODO_FIM, unidade)
        grade = grade_de_trabalho(escala, "membro_id")
        return grade, dict.fromkeys(grade.index, 8.0)
    inicio = PERIODO_INICIO - timedelta(days=PERIODO_INICIO.weekday())
    segundas = pd.date_range(inicio, PERIODO_FIM, freq="W-MON")
    escala = pd.concat([gerar_escala_semanal(nomes, segunda, modelo=modelo) for segunda in segundas], ignore_index=True)
    grade = grade_de_trabalho(escala, "colaborador_id")
    return grade, {dia: float(obter_regra_jornada(dia).horas_diarias_referencia) for dia in grade.index}


def _quadro_mensal(grade: pd.DataFrame, nomes: dict, mes: date, cota: int, horas: dict[date, float], locais: dict) -> None:
    resumo = saldo_mensal(grade, mes)
    domingos = resumo["Domingos de trabalho"]
    dias = grade.loc[[dia.year == mes.year and dia.month == mes.month for dia in grade.index]]
    resumo["Horas líquidas"] = dias.mul(pd.Series(horas).reindex(dias.index), axis=0).sum().round(2)
    resumo["Cota mensal"] = cota
    resumo["Situação da cota"] = domingos.map(lambda n: "Acima da cota" if n > cota else "Cota atingida" if n == cota else "Disponível")
    resumo.insert(0, "Pessoa", resumo.index.map(nomes))
    with st.expander(f"Calendário e cotas de {mes:%m/%Y}"):
        st.dataframe(resumo, hide_index=True, height=245, alt="Jornada e saldo de domingos no mês")
        informar_feriados(dias.index, locais)
        calendario, destacado = grade_para_consulta(dias, nomes, locais)
        exibir_grade(destacado, altura=245, descricao="Trabalho e folgas por pessoa no mês")
        st.download_button("Baixar calendário mensal", csv_para_download(calendario), "escala_mensal.csv", "text/csv")


@st.dialog("Confirmar alteração da escala", width="medium", dismissible=False)
def _confirmar(escopo: str, revisao: int, grade: pd.DataFrame, nomes: dict, alteracoes: Ajustes, cota: int, locais: dict) -> None:
    descricao = {True: "Trabalho", False: "Folga"}
    tabela = pd.DataFrame([
        {"Data": dia.strftime("%d/%m/%Y"), "Tipo de dia": classificar_dia(dia, locais)[1], "Pessoa": nomes[pessoa],
         "Como era": descricao[bool(grade.at[dia, pessoa])], "Como fica": descricao[trabalha]}
        for (pessoa, dia), trabalha in sorted(alteracoes.items(), key=lambda item: (item[0][1], nomes[item[0][0]]))
    ])
    datas = [dia for _, dia in sorted(alteracoes, key=lambda chave: (chave[1], nomes[chave[0]]))]
    st.dataframe(destacar_linhas(tabela, datas, locais), hide_index=True,
                 height=min(290, 36 * (len(tabela) + 1)), alt="Escala anterior e proposta por dia")
    if any(trabalha and (dia.weekday() == 6 or classificar_dia(dia, locais)[0] in {"feriado", "a confirmar"})
           for (_, dia), trabalha in alteracoes.items()):
        st.info("A proposta inclui trabalho em domingo ou em data de feriado sinalizada. Confira a autorização, o rodízio e o tratamento do dia nas orientações da guia.")
    pessoas = sorted({pessoa for pessoa, _ in alteracoes})
    depois = aplicar_ajustes(grade[pessoas], alteracoes)
    meses = sorted({dia.replace(day=1) for _, dia in alteracoes})
    saldos = []
    for mes in meses:
        antes = saldo_mensal(grade[pessoas], mes)["Domingos de trabalho"]
        previsto = saldo_mensal(depois, mes)["Domingos de trabalho"]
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
                    consecutivos: int, efetivo: int, funcoes: dict | None, locais: dict, *, semanal: bool) -> None:
    st.caption("Escolha duas folgas diferentes por pessoa em cada semana. Nos demais dias a pessoa trabalha. "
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
            folgas = padrao if origem == "Usar escala atual" else []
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
    destaque = quadro.style.apply(lambda col: marcas[col.name], subset=anotacoes)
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
                        minimo=criterios, cota=cota, max_domingos_seguidos=consecutivos, funcoes=funcoes,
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
    with controles_lote, st.expander("Preencher folgas em lote"):
        with st.container(horizontal=True, wrap=True, vertical_alignment="bottom"):
            selecionadas = st.multiselect("Pessoas que terão essas folgas", nomes, default=list(nomes),
                                         format_func=nomes.get, width=390, key=f"escala_lote_pessoas_{escopo}")
            primeira = st.selectbox("Primeira folga do lote", DIAS_SEMANA, index=None, width=180, key="escala_lote_folga1")
            segunda = st.selectbox("Segunda folga do lote", DIAS_SEMANA, index=None, width=180, key="escala_lote_folga2")
            incompleto = not selecionadas or primeira is None or segunda is None or primeira == segunda
            if st.button("Aplicar à grade", disabled=incompleto, key="escala_lote_aplicar"):
                editado.loc[[pessoa in selecionadas for pessoa, _ in linhas], ["Folga 1", "Folga 2"]] = [primeira, segunda]
                rascunhos[chave] = (versao + 1, editado)
                st.rerun()
    revisar = st.button("Revisar escala semanal" if semanal else "Revisar escala mensal", type="primary", key="escala_revisar_mes")
    if revisar:
        numeros = {nome: numero for numero, nome in enumerate(DIAS_SEMANA)}
        folgas = {chave_linha: tuple(numeros.get(dia, -1) for dia in par)
                  for chave_linha, par in zip(linhas, editado[["Folga 1", "Folga 2"]].itertuples(index=False, name=None), strict=True)}
        alteracoes, erros = propor_periodo(grade, inicio, fim, folgas, nomes, cota=cota,
                                           max_domingos_seguidos=consecutivos, minimo=criterios, funcoes=funcoes)
        if erros:
            st.warning(f"Revise {len(erros)} pendência(s) antes de salvar.")
            st.dataframe(pd.DataFrame({"Pendência": erros}), hide_index=True, height=min(240, 36 * (len(erros) + 1)))
        elif not alteracoes:
            st.info("A grade montada é igual à escala atual.")
        else:
            _confirmar(escopo, revisao, grade, nomes, alteracoes, cota, locais)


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
        elif acao in {"Semana", "Montar semana"}:
            dia = st.date_input("Semana de referência", PRIMEIRA_SEMANA, min_value=PERIODO_INICIO if consulta else PRIMEIRA_SEMANA,
                                max_value=PERIODO_FIM if consulta else ULTIMO_DOMINGO, format="DD/MM/YYYY", width=185,
                                key=f"escala_semana_{acao}")
        else:
            meses = pd.date_range(PERIODO_INICIO, PERIODO_FIM, freq="MS").date.tolist()
            dia = st.selectbox("Mês de referência", meses, format_func=lambda mes: mes.strftime("%m/%Y"),
                               width=170, key="escala_montagem_mes")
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
    escopo = _escopo(tipo, unidade, modelo)
    try:
        revisao, ajustes = _carregar(escopo)
    except (OSError, ErroSQLite, ValueError):
        st.error("Não foi possível carregar a revisão salva. Confira o arquivo local antes de editar.")
        return
    grade_base, horas = _calendario(base, tipo, unidade, modelo, equipe)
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
        tabela, destaque = grade_para_consulta(dias, nomes, locais)
        exibir_grade(destaque, altura=320, descricao="Escala definida por pessoa no período")
        st.download_button("Baixar escala do período", csv_para_download(tabela), f"escala_{inicio:%Y-%m-%d}.csv",
                           "text/csv", icon=":material/download:", on_click="ignore")
        return
    _quadro_mensal(grade, nomes, dia, cota, horas, locais)
    st.caption("Salvamento em arquivo local." if _salvamento_local() else "As revisões desta demonstração ficam na sessão do navegador.")
    if acao in {"Montar mês", "Montar semana"}:
        efetivo = int(obras.at[unidade, "efetivo_minimo"]) if tipo == "obra" else 1
        _montar_periodo(grade, inicio, fim, nomes, escopo, revisao, cota, consecutivos, efetivo,
                        funcoes if tipo == "obra" else None, locais, semanal=acao == "Montar semana")
        return
    if dia not in grade.index:
        st.info("A equipe não tem escala nesta data.")
        return
    classificacao = classificar_dia(dia, locais)[1]
    if classificacao:
        st.info(f"{dia:%d/%m/%Y} · {classificacao}")
    trabalham = [p for p in nomes if grade.at[dia, p]]
    folgam = [p for p in nomes if not grade.at[dia, p]]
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
                                              max_domingos_seguidos=consecutivos)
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
        _confirmar(escopo, revisao, grade, nomes, alteracoes, cota, locais)
