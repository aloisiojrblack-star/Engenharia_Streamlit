"""Indicadores, tendências e ações do fechamento mensal da Diretoria."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date

import pandas as pd

from src.configuracao import PERIODO_FIM, PERIODO_INICIO
from src.formatadores import moeda_br, numero_br, percentual_br
from src.parte1_diretoria import STATUS_ABERTOS, ordens_enriquecidas


REFERENCIAS = (
    ("South Australia DIT · Relatório mensal de obras · 31/10/2026",
     "https://dit.sa.gov.au/__data/assets/pdf_file/0011/1423298/PC-PM1-to-5-PROJECT-MANAGEMENT.pdf#page=7"),
    ("Project Management Institute · Project Success Report · dezembro de 2026",
     "https://www.pmi.org/about/press-media/2026/project-success-report-2026"),
)
REVISAO_REFERENCIAS = date(2026, 12, 29)


@dataclass(frozen=True)
class Indicador:
    nome: str
    unidade: str
    definicao: str
    direcao: int = 0
    limite: float = 0.0
    area: str = ""
    acao: str = ""

    @property
    def limite_formatado(self) -> str:
        return f"{self.limite * 100:g} p.p." if self.unidade == "%" else percentual_br(self.limite, 0)


INDICADORES = {
    "receita": Indicador("Receita das OS", "R$", "Soma da receita das OS abertas no mês.", 1, .10,
                        "Comercial", "Verificar os contratos e atividades que explicam a perda de receita."),
    "margem": Indicador("Margem de contribuição", "R$", "Receita menos mão de obra, materiais e terceiros.", 1, .10,
                        "Controladoria", "Localizar os contratos que mais contribuíram para a queda de margem."),
    "margem_pct": Indicador("Margem sobre receita", "%", "Margem de contribuição dividida pela receita das OS.", 1, .03,
                            "Contratos", "Comparar preços e custos unitários das OS com a margem contratada."),
    "carteira": Indicador("Carteira a executar", "R$", "Saldo dos contratos iniciados até o corte, após a receita acumulada."),
    "concentracao": Indicador("Receita dos 3 maiores clientes", "%", "Participação dos três maiores clientes na receita do mês.", -1, .05,
                              "Comercial", "Revisar a dependência dos três maiores clientes na carteira."),
    "entregas": Indicador("OS concluídas", "un", "OS com data de conclusão no mês.", 1, .15,
                          "Operações", "Revisar os gargalos da execução e a sequência das próximas entregas."),
    "prazo": Indicador("Conclusões no prazo", "%", "OS concluídas até a data prevista entre as entregas com prazo.", 1, .05,
                       "Planejamento", "Analisar as entregas fora do prazo e destravar as pendências recorrentes."),
    "atrasos": Indicador("OS em atraso no fechamento", "un", "OS com prazo vencido e pendentes no fim do mês.", -1, .20,
                         "Operações", "Priorizar as OS vencidas e pactuar uma nova data com cada responsável."),
    "horas_livres": Indicador("Horas livres", "h", "Capacidade cadastrada menos horas apontadas, com piso zero."),
    "utilizacao": Indicador("Utilização da capacidade", "%", "Horas apontadas divididas pela capacidade das semanas iniciadas no mês."),
}


def rotulo_mes(mes: pd.Period) -> str:
    nomes = ("Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro")
    return f"{nomes[mes.month - 1]} de {mes.year}"


def formatar_valor(chave: str, valor: float | None) -> str:
    if valor is None:
        return "—"
    unidade = INDICADORES[chave].unidade
    if unidade == "R$":
        return moeda_br(valor)
    if unidade == "%":
        return percentual_br(valor)
    return numero_br(valor) + (" h" if unidade == "h" else "")


@dataclass(frozen=True)
class Comparacao:
    chave: str
    atual: float | None
    anterior: float | None

    @property
    def variacao(self) -> float | None:
        if self.atual is None or self.anterior is None:
            return None
        diferenca = self.atual - self.anterior
        if INDICADORES[self.chave].unidade == "%":
            return diferenca
        if self.anterior == 0:
            return 0.0 if self.atual == 0 else None
        return diferenca / abs(self.anterior)

    @property
    def leitura(self) -> str:
        if self.atual is None or self.anterior is None:
            return "Sem comparação"
        indicador = INDICADORES[self.chave]
        efeito = round(indicador.direcao * (self.atual - self.anterior), 9)
        if not indicador.direcao:
            return "Acompanhar"
        if efeito == 0:
            return "Estável"
        if efeito > 0:
            return "Melhora"
        variacao = self.variacao
        if variacao is None or round(abs(variacao), 9) >= indicador.limite:
            return "Piora preocupante"
        return "Atenção"

    @property
    def variacao_formatada(self) -> str:
        variacao = self.variacao
        if variacao is None:
            return "Base zero" if self.atual is not None and self.anterior == 0 else "—"
        sufixo = " p.p." if INDICADORES[self.chave].unidade == "%" else "%"
        return f"{'+' if variacao > 0 else ''}{numero_br(variacao * 100, 1)}{sufixo}"


@dataclass(frozen=True)
class FechamentoMensal:
    mes: pd.Period
    historico: Mapping[pd.Period, Mapping[str, float | None]]
    comparacoes: tuple[Comparacao, ...]

    @property
    def prioridades(self) -> tuple[Comparacao, ...]:
        alertas = [item for item in self.comparacoes if item.leitura in {"Piora preocupante", "Atenção"}]
        # Mede a intensidade em relação à tolerância da própria métrica.
        return tuple(sorted(alertas, key=lambda item: (
            item.variacao is None, abs(item.variacao or 0) / INDICADORES[item.chave].limite,
        ), reverse=True))

    @property
    def resumo(self) -> str:
        if self.mes - 1 not in self.historico:
            return "Primeiro mês da base. Os valores deste fechamento serão a referência para a próxima comparação."
        melhoras = sum(item.leitura == "Melhora" for item in self.comparacoes)
        pioras = sum(item.leitura == "Piora preocupante" for item in self.comparacoes)
        atencoes = sum(item.leitura == "Atenção" for item in self.comparacoes)
        evolucao = f"{melhoras} {'melhora' if melhoras == 1 else 'melhoras'}"
        problemas = f"{pioras} {'piora preocupante' if pioras == 1 else 'pioras preocupantes'}"
        pontos = f"{atencoes} {'ponto' if atencoes == 1 else 'pontos'} de atenção"
        return f"Em relação ao mês anterior, houve {evolucao}, {problemas} e {pontos}."


def _taxa(numerador: float, denominador: float) -> float | None:
    return float(numerador / denominador) if denominador else None


def fechar_mes(base: Mapping[str, pd.DataFrame], mes: pd.Period) -> FechamentoMensal:
    """Apura o mês escolhido e até dois meses anteriores da base fictícia."""
    primeiro, ultimo = (pd.Period(dia, freq="M") for dia in (PERIODO_INICIO, PERIODO_FIM))
    if not primeiro <= mes <= ultimo:
        raise ValueError("Selecione um mês disponível na base demonstrativa.")
    ordens = ordens_enriquecidas(base)
    # O corte diário inclui toda a data final, inclusive registros com hora.
    abertura = ordens["data_abertura"].dt.to_period("M")
    fim_os = ordens["data_conclusao"]
    conclusao = fim_os.dt.to_period("M")
    contratos = base["Contratos"].set_index("contrato_id")
    inicio_contrato = pd.to_datetime(contratos["data_inicio"]).dt.to_period("M")
    escalas, apontamentos = base["Escala_Equipes"], base["Apontamentos"]
    meses_escala = pd.to_datetime(escalas["semana_inicio"]).dt.to_period("M")
    meses_apontados = pd.to_datetime(apontamentos["data_apontamento"]).dt.to_period("M")
    historico = {}
    for periodo in pd.period_range(max(primeiro, mes - 2), mes, freq="M"):
        mov = ordens.loc[abertura == periodo]
        receita, margem = float(mov["receita_os"].sum()), float(mov["margem_valor"].sum())
        maiores = mov.groupby("cliente_ficticio")["receita_os"].sum().nlargest(3).sum()
        executado = ordens.loc[abertura <= periodo].groupby("contrato_id")["receita_os"].sum()
        contratos_iniciados = contratos.loc[inicio_contrato <= periodo, "valor_referencia"]
        saldo = contratos_iniciados - executado.reindex(contratos_iniciados.index, fill_value=0)
        entregas = ordens.loc[(conclusao == periodo) & (ordens["status"] == "Concluída")]
        com_prazo = entregas.dropna(subset=["data_prevista"])
        corte = (periodo + 1).start_time
        pendentes = (fim_os >= corte) | (fim_os.isna() & ordens["status"].isin(STATUS_ABERTOS))
        ultimo_dia = periodo.end_time.normalize()
        atrasos = (abertura <= periodo) & pendentes & (ordens["data_prevista"] < ultimo_dia)
        capacidade = float(escalas.loc[meses_escala == periodo, "horas_disponiveis"].sum())
        horas = float(apontamentos.loc[meses_apontados == periodo, "horas_trabalhadas"].sum())
        historico[periodo] = {
            "receita": receita, "margem": margem, "margem_pct": _taxa(margem, receita),
            "carteira": float(saldo.clip(lower=0).sum()), "concentracao": _taxa(maiores, receita),
            "entregas": float(len(entregas)),
            "prazo": _taxa((com_prazo["data_conclusao"].dt.normalize() <= com_prazo["data_prevista"].dt.normalize()).sum(), len(com_prazo)),
            "atrasos": float(atrasos.sum()), "horas_livres": max(capacidade - horas, 0.0),
            "utilizacao": _taxa(horas, capacidade),
        }
    comparacoes = tuple(Comparacao(chave, historico[mes][chave], historico.get(mes - 1, {}).get(chave)) for chave in INDICADORES)
    return FechamentoMensal(mes, historico, comparacoes)
