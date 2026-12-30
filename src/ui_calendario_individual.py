"""Exibe o calendário da equipe com o nome fixo durante a rolagem."""

from datetime import date
from functools import partial
from html import escape

import streamlit as st

from src.calendario_individual_escala import ESTADOS, CalendarioIndividual
from src.exportacao_escala import calendario_individual_pdf, calendario_individual_xlsx
from src.ui_exportacao_escala import baixar_formatos_escala


_ESTILO = """
<style>
.escala-calendario { overflow: auto; overscroll-behavior-x: contain; max-height: 500px;
  border: 1px solid #C7D5DE; border-radius: 8px; }
.escala-calendario table { border-collapse: separate; border-spacing: 0; min-width: 100%;
  color: #17324D; font-size: 0.78rem; }
.escala-calendario th, .escala-calendario td { padding: 5px 3px; text-align: center;
  border-right: 1px solid #D5E1E9; border-bottom: 1px solid #D5E1E9; }
.escala-calendario thead th { background-color: #EAF1F5; white-space: nowrap; }
.escala-calendario .escala-colaborador { position: sticky; left: 0; z-index: 1;
  background-color: #F7FAFC; min-width: 140px; max-width: 190px; padding-left: 9px; text-align: left; }
.escala-calendario .escala-dia { min-width: 25px; font-variant-numeric: tabular-nums; }
.escala-calendario .escala-abrev { display: block; font-size: 0.6rem; }
.escala-calendario .escala-semana { font-size: 0.68rem; }
.escala-calendario .escala-inicio-semana { border-left: 2px solid #92ADBF; }
.escala-calendario td span { display: inline-block; min-width: 18px; border-radius: 4px; font-weight: 600; }
.escala-calendario tfoot th, .escala-calendario .escala-total { background-color: #E0ECF3; font-weight: 700; }
.escala-calendario .escala-total { min-width: 43px; }
@media (max-width: 640px) {
  .escala-calendario .escala-colaborador { min-width: 104px; max-width: 128px; overflow-wrap: anywhere; }
}
</style>
"""


def exibir_calendario_individual(
    calendario: CalendarioIndividual, equipe: str, inicio: date, revisao: int,
) -> None:
    titulo = "Calendário individual"
    periodo = f"{calendario.dias[0].data:%d/%m/%Y} a {calendario.dias[-1].data:%d/%m/%Y}"
    referencia = f"Revisão {revisao}" if revisao else "Escala de referência"
    subtitulo = f"{equipe} | {periodo} | {referencia}"
    domingos = len(calendario.semanas)
    st.caption(f"{subtitulo} | {domingos} {'domingo' if domingos == 1 else 'domingos'}")
    st.caption(calendario.legenda)
    if calendario.folgas_ciclo_por_dia:
        st.caption("As folgas do ciclo incluem os descansos planejados que coincidem com férias, feriados ou outras ocorrências. A coluna Total soma os X visíveis de cada pessoa.")
    baixar_formatos_escala(
        "Baixar calendário do período", f"calendario_individual_{inicio:%Y-%m-%d}", chave="escala_consulta_exportar",
        pdf=partial(calendario_individual_pdf, calendario, titulo, subtitulo),
        xlsx=partial(calendario_individual_xlsx, calendario, titulo, subtitulo),
    )
    st.html(_ESTILO + _tabela_calendario(calendario))


def _tabela_calendario(calendario: CalendarioIndividual) -> str:
    semanas = "".join(
        f'<th scope="colgroup" colspan="7" class="escala-inicio-semana escala-semana">Semana de {semana}</th>'
        for semana in calendario.semanas
    )
    dias = []
    for i, dia in enumerate(calendario.dias):
        separador = " escala-inicio-semana" if i % 7 == 0 else ""
        descricao = escape(f"{dia.data:%d/%m/%Y} · {dia.descricao}".removesuffix(" · "))
        dias.append(f'<th scope="col" class="escala-dia{separador}" title="{descricao}" '
                    f'aria-label="{descricao}" style="background-color:{dia.cor}">{dia.numero}'
                    f'<span class="escala-abrev">{dia.abreviacao}</span></th>')
    linhas = []
    for pessoa, codigos, total in zip(calendario.nomes, calendario.codigos, calendario.folgas_por_pessoa, strict=True):
        celulas = []
        for i, codigo in enumerate(codigos):
            estado, fundo, cor = ESTADOS[codigo]
            classe = ' class="escala-inicio-semana"' if i % 7 == 0 else ""
            celulas.append(f'<td{classe}><span title="{estado}" aria-label="{estado}" '
                           f'style="background-color:{fundo};color:{cor}">{codigo}</span></td>')
        linhas.append(f'<tr><th scope="row" class="escala-colaborador">{escape(pessoa)}</th>{"".join(celulas)}'
                      f'<td class="escala-total">{total}</td></tr>')
    rodape = []
    for rotulo, valores in calendario.totais_diarios:
        contagem = "".join(f'<th class="escala-inicio-semana">{total}</th>' if i % 7 == 0 else f'<th>{total}</th>'
                           for i, total in enumerate(valores))
        rodape.append(f'<tr><th scope="row" class="escala-colaborador">{escape(rotulo)}</th>{contagem}'
                      f'<th>{sum(valores)}</th></tr>')
    return ('<div class="escala-calendario" role="region" aria-label="Calendário da equipe" tabindex="0">'
            '<table aria-label="Calendário individual de trabalho e folgas"><thead>'
            f'<tr><th rowspan="2" scope="col" class="escala-colaborador">Colaborador</th>{semanas}'
            '<th rowspan="2" scope="col" class="escala-total" title="Total de folgas da pessoa">Total</th></tr>'
            f'<tr>{"".join(dias)}</tr></thead><tbody>{"".join(linhas)}</tbody><tfoot>'
            f'{"".join(rodape)}</tfoot></table></div>')
