"""Importação de uma remessa de OS fictícias para conferência linha a linha."""

import csv
import io
import re
from dataclasses import dataclass
from datetime import date, datetime
from math import isfinite
from pathlib import Path
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile, ZipFile

import pandas as pd
from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

from src.painel_etapas import Base

COLUNAS_IMPORTACAO = (
    "origem", "os_id", "contrato_id", "equipe_id", "municipio_ficticio", "atividade", "status",
    "data_abertura", "data_prevista", "data_conclusao", "horas_realizadas", "data_alteracao",
)
MAX_BYTES = 2_000_000
MAX_LINHAS = 5_000
ORIGENS = {"DEMO", "CAMPO_DEMO"}
STATUS = {"Aberta", "Planejada", "Em execução", "Aguardando material", "Concluída", "Cancelada"}
COLUNAS_REJEICAO = ["linha", "motivo"]


@dataclass(frozen=True)
class RemessaOS:
    aceitas: pd.DataFrame
    rejeitadas: pd.DataFrame


def _ler_csv(conteudo: bytes) -> tuple[list, list]:
    texto = conteudo.decode("utf-8-sig")
    primeira = texto.splitlines()[0] if texto else ""
    leitor = csv.reader(io.StringIO(texto, newline=""), delimiter=";" if ";" in primeira else ",", strict=True)
    cabecalho = next(leitor, [])
    linhas = []
    for campos in leitor:
        if campos and any(v.strip() for v in campos):
            linhas.append((leitor.line_num, campos, False))
    return cabecalho, linhas


def _ler_xlsx(conteudo: bytes) -> tuple[list, list]:
    with ZipFile(io.BytesIO(conteudo)) as pacote:
        membros = pacote.infolist()
        if len(membros) > 200 or sum(m.file_size for m in membros) > 20_000_000:
            raise ValueError("Arquivo Excel excede o limite descompactado.")
    livro = load_workbook(io.BytesIO(conteudo), read_only=True, data_only=False, keep_links=False)
    try:
        aba = livro.worksheets[0]
        if (aba.max_row or 0) > MAX_LINHAS + 1 or (aba.max_column or 0) > len(COLUNAS_IMPORTACAO):
            raise ValueError("A primeira aba excede os limites de linhas ou colunas do modelo.")
        cursor = aba.iter_rows(max_row=MAX_LINHAS + 2, max_col=len(COLUNAS_IMPORTACAO))
        cabecalho = [c.value for c in next(cursor, ())]
        linhas = []
        for linha, celulas in enumerate(cursor, start=2):
            valores = [c.value for c in celulas]
            tem_formula = any(c.data_type in {"f", "e"} for c in celulas)
            if any(v is not None for v in valores):
                linhas.append((linha, valores, tem_formula))
        return cabecalho, linhas
    finally:
        livro.close()


def _texto(valor: object) -> str:
    return "" if valor is None else str(valor).strip()


def _data(valor: object, *, instante: bool = False, opcional: bool = False) -> str | None:
    if valor is None or valor == "":
        if opcional:
            return None
        raise ValueError()
    if isinstance(valor, datetime):
        convertido = valor
    elif isinstance(valor, date):
        convertido = datetime.combine(valor, datetime.min.time())
    elif isinstance(valor, str):
        texto = valor.strip()
        try:
            convertido = datetime.fromisoformat(texto)
        except ValueError:
            convertido = datetime.strptime(texto, "%d/%m/%Y")
    else:
        raise ValueError()
    if convertido.tzinfo is not None or not 2000 <= convertido.year <= 2100:
        raise ValueError()
    if not instante and convertido.time() != datetime.min.time():
        raise ValueError()
    return convertido.isoformat(timespec="microseconds") if instante else convertido.date().isoformat()


def validar_remessa_os(conteudo: bytes, nome: str, base: Base) -> RemessaOS:
    """Aceita dados de demonstração nos campos permitidos e devolve os motivos de rejeição."""
    if not 0 < len(conteudo) <= MAX_BYTES:
        raise ValueError("Use um arquivo de exemplo com até 2 MB.")
    formato = Path(nome).suffix.lower()
    try:
        if formato == ".csv":
            cabecalho, linhas = _ler_csv(conteudo)
        elif formato == ".xlsx":
            cabecalho, linhas = _ler_xlsx(conteudo)
        else:
            raise ValueError("Formato esperado: CSV UTF-8 ou Excel XLSX.")
    except (BadZipFile, InvalidFileException, UnicodeError, csv.Error, OSError, RuntimeError, KeyError, ParseError) as erro:
        raise ValueError("Não foi possível interpretar o arquivo como CSV ou Excel válido.") from erro
    cabecalho = [_texto(c) for c in cabecalho]
    if len(cabecalho) != len(COLUNAS_IMPORTACAO) or set(cabecalho) != set(COLUNAS_IMPORTACAO):
        faltam = [c for c in COLUNAS_IMPORTACAO if c not in cabecalho]
        raise ValueError("Use o cabeçalho do modelo." + (f" Colunas ausentes: {', '.join(faltam)}." if faltam else ""))
    if not linhas or len(linhas) > MAX_LINHAS:
        raise ValueError("A remessa deve ter entre 1 e 5.000 linhas de dados.")
    ordens = base["Ordens_Servico"]
    dominios = {
        "origem": ORIGENS, "contrato_id": set(base["Contratos"]["contrato_id"]),
        "equipe_id": set(base["Equipes"]["equipe_id"]), "municipio_ficticio": set(ordens["municipio_ficticio"]),
        "atividade": set(ordens["atividade"]), "status": STATUS,
    }
    aceitas, rejeitadas = [], []
    for linha, valores, tem_formula in linhas:
        if tem_formula or len(valores) != len(cabecalho):
            motivo = "Use valores de célula sem fórmulas ou erros." if tem_formula else "Número de colunas divergente."
            rejeitadas.append((linha, motivo))
            continue
        brutos = dict(zip(cabecalho, valores, strict=True))
        registro = {c: _texto(brutos[c]) for c in (*dominios, "os_id")}
        erros = [f"{c} fora do cadastro demonstrativo" for c in dominios if registro[c] not in dominios[c]]
        if not re.fullmatch(r"OS[0-9]{5,9}", registro["os_id"]):
            erros.append("os_id inválido")
        for c in ("data_abertura", "data_prevista", "data_conclusao", "data_alteracao"):
            try:
                registro[c] = _data(brutos[c], instante=c == "data_alteracao", opcional=c == "data_conclusao")
            except (ValueError, OverflowError):
                erros.append(f"{c} inválida")
        try:
            horas = float(_texto(brutos["horas_realizadas"]).replace(",", "."))
            if not isfinite(horas) or horas < 0:
                raise ValueError()
            registro["horas_realizadas"] = horas
        except (ValueError, OverflowError):
            erros.append("horas_realizadas deve ser um número finito não negativo")
        if not erros:
            abertura, prazo, concluida, alteracao = (registro[c] for c in (
                "data_abertura", "data_prevista", "data_conclusao", "data_alteracao",
            ))
            if prazo < abertura or alteracao[:10] < abertura:
                erros.append("prazo e alteração devem ser posteriores ou iguais à abertura")
            if (registro["status"] == "Concluída") != bool(concluida):
                erros.append("data de conclusão incompatível com o status")
            if concluida and not abertura <= concluida <= alteracao[:10]:
                erros.append("conclusão fora da sequência de datas")
        if erros:
            rejeitadas.append((linha, ". ".join(erros)))
        else:
            aceitas.append({"linha": linha, **registro})
    return RemessaOS(pd.DataFrame(aceitas, columns=["linha", *COLUNAS_IMPORTACAO]),
                     pd.DataFrame(rejeitadas, columns=COLUNAS_REJEICAO))


def exemplo_remessa(base: Base) -> pd.DataFrame:
    """Três OS existentes e uma linha com vínculo inválido para demonstrar a rejeição."""
    colunas = [c for c in COLUNAS_IMPORTACAO if c not in {"origem", "data_alteracao"}]
    exemplo = base["Ordens_Servico"].loc[:, colunas].head(3).copy()
    exemplo["origem"] = "DEMO"
    exemplo["data_alteracao"] = "2028-06-30T12:00:00"
    for c in ("data_abertura", "data_prevista", "data_conclusao"):
        exemplo[c] = exemplo[c].dt.strftime("%Y-%m-%d").fillna("")
    erro = exemplo.iloc[[0]].assign(os_id="OS90001", contrato_id="CTR999")
    return pd.concat([exemplo, erro], ignore_index=True).loc[:, list(COLUNAS_IMPORTACAO)]
