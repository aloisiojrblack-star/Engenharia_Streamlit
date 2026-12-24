"""Entrada de linha de comando para importar remessas e registrar alertas."""

import argparse
from contextlib import closing
from datetime import date
import json
from pathlib import Path
import sqlite3

import pandas as pd

from src.alertas_operacionais import detectar_alertas, registrar_alertas
from src.atualizacao_os import aplicar_remessa
from src.configuracao import PERIODO_FIM, PERIODO_INICIO, RAIZ_PROJETO
from src.dados import carregar_base_excel, validar_base
from src.importacao_os import COLUNAS_IMPORTACAO, MAX_BYTES, RemessaOS, validar_remessa_os


def main() -> None:
    parser = argparse.ArgumentParser(description="Automações locais com dados demonstrativos de Engenharia.")
    comandos = parser.add_subparsers(dest="comando", required=True)
    importar = comandos.add_parser("importar", help="Valida e aplica um CSV ou Excel em SQLite.")
    importar.add_argument("arquivo", type=Path)
    importar.add_argument("--estado", type=Path, default=RAIZ_PROJETO / "tmp" / "importacao_os.sqlite3")
    alertas = comandos.add_parser("alertas", help="Detecta e registra novos episódios e resoluções.")
    alertas.add_argument("--data", type=date.fromisoformat, default=PERIODO_FIM)
    alertas.add_argument("--antecedencia", type=int, default=30)
    alertas.add_argument("--estado", type=Path, default=RAIZ_PROJETO / "tmp" / "alertas.sqlite3")
    args = parser.parse_args()
    try:
        base = carregar_base_excel()
        if not validar_base(base)["status"].eq("OK").all():
            raise ValueError("A base demonstrativa falhou na auditoria.")
        if args.comando == "alertas" and not PERIODO_INICIO <= args.data <= PERIODO_FIM:
            raise ValueError("Use uma data de referência dentro da base histórica demonstrativa.")
        args.estado.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(args.estado)) as conexao:
            if args.comando == "alertas":
                detectados = detectar_alertas(base, args.data, args.antecedencia)
                resultado = {"posicao": args.data.isoformat(), **registrar_alertas(conexao, detectados, args.data)}
            else:
                with args.arquivo.open("rb") as arquivo:
                    conteudo = arquivo.read(MAX_BYTES + 1)
                invalida = False
                try:
                    remessa = validar_remessa_os(conteudo, args.arquivo.name, base)
                except ValueError as erro:
                    invalida = True
                    remessa = RemessaOS(pd.DataFrame(columns=["linha", *COLUNAS_IMPORTACAO]),
                                        pd.DataFrame([{"linha": 1, "motivo": str(erro)}]))
                auditoria = aplicar_remessa(conexao, remessa, args.arquivo.suffix.lower().encode() + conteudo)
                resultado = auditoria["resultado"].value_counts().to_dict()
                print(auditoria.to_string(index=False))
                if invalida:
                    raise SystemExit(1)
        print(json.dumps(resultado, ensure_ascii=False))
    except (OSError, ValueError, sqlite3.Error) as erro:
        parser.exit(1, f"Falha na automação: {erro}\n")


if __name__ == "__main__":
    main()
