"""Páginas principais da navegação, também consultadas em P096."""

PAGINAS_PRINCIPAIS = (
    ("app_pages/parte_1_diretoria.py", "Diretoria e Contratos", ":material/dashboard:"),
    ("app_pages/parte_2_manutencao.py", "OS e Manutenção Industrial", ":material/precision_manufacturing:"),
    ("app_pages/parte_3_instalacoes.py", "Instalações e Comissionamento", ":material/electric_bolt:"),
    ("app_pages/parte_4_obras.py", "Obras, Pintura e Engenharia", ":material/construction:"),
    ("app_pages/parte_5_campo.py", "Campo, Qualidade e Limpeza", ":material/groups:"),
    ("app_pages/parte_6_comercial.py", "Comercial e Intermediação", ":material/handshake:"),
    ("app_pages/parte_7_estoque.py", "Compras, Estoque e Varejo", ":material/inventory_2:"),
    ("app_pages/parte_8_locacao_ti.py", "Locação e Suporte de TI", ":material/construction:"),
    ("app_pages/parte_9_financas.py", "Finanças e Rentabilidade", ":material/monitoring:"),
    ("app_pages/parte_10_dados.py", "Dados e Automações", ":material/database:"),
)


def organizar_menu(perfil: str) -> dict[str, list[tuple[str, str, str]]]:
    operacao = list(PAGINAS_PRINCIPAIS[:-1])
    operacao.insert(1, ("app_pages/ordens_servico.py", "Ordens de Serviço Gerais", ":material/assignment:"))
    operacao.insert(6, ("app_pages/capacidade_equipes.py", "Capacidade das Equipes", ":material/groups:"))
    menu = {
        "": operacao,
        "Simulações 2027": [
            ("app_pages/reforma_tributaria.py", "Reforma tributária", ":material/receipt_long:"),
            ("app_pages/escala_5x2.py", "Escala 5x2", ":material/calendar_month:"),
        ],
    }
    if perfil in {"admin", "desenvolvedor"}:
        menu["Administração"] = [
            ("app_pages/integridade_base.py", "Integridade da Base", ":material/fact_check:"),
        ]
    if perfil == "admin":
        menu["Administração"].insert(0, PAGINAS_PRINCIPAIS[-1])
        menu["Administração"].append(("app_pages/acessos.py", "Acessos", ":material/manage_accounts:"))
    return menu
