"""Roadmap oficial dos 100 prompts de engenharia fornecidos pelo usuário."""

from __future__ import annotations

from dataclasses import asdict, dataclass

import pandas as pd


@dataclass(frozen=True)
class PromptEngenharia:
    numero: int
    codigo: str
    rota: str
    titulo: str
    parte: int
    categoria: str
    objetivo: str
    status: str


PARTES = (
    (1, 1, 10, "Visão executiva e gestão de contratos"),
    (2, 11, 20, "Ordens de serviço e manutenção industrial"),
    (3, 21, 30, "Instalação de máquinas, elétrica e comissionamento"),
    (4, 31, 40, "Administração de obras, pintura e engenharia"),
    (5, 41, 50, "Equipes de campo, qualidade, segurança e limpeza"),
    (6, 51, 60, "Comercial, representação e intermediação"),
    (7, 61, 70, "Compras, estoque, ferramentas e varejo"),
    (8, 71, 80, "Locação de equipamentos e suporte de TI"),
    (9, 81, 90, "Finanças, rentabilidade e tomada de decisão"),
    (10, 91, 100, "Dados, automações e desenvolvimento em Python/Streamlit"),
)


_ITENS: tuple[tuple[str, str], ...] = (
    ("/PAINEL_DIRETORIA", "Painel da diretoria"),
    ("/RESULTADO_POR_ATIVIDADE", "Resultado por atividade"),
    ("/CARTEIRA_A_EXECUTAR", "Carteira a executar"),
    ("/SAUDE_DOS_CONTRATOS", "Saúde dos contratos"),
    ("/CONCENTRACAO_CLIENTES", "Concentração de clientes"),
    ("/MAPA_DE_OPERACOES", "Mapa de operações"),
    ("/METAS_E_DESVIOS", "Metas e desvios"),
    ("/FILA_DE_DECISOES", "Fila de decisões"),
    ("/COMPARAR_PERIODOS", "Comparar períodos"),
    ("/REUNIAO_OPERACIONAL", "Reunião operacional"),
    ("/PAINEL_ORDENS_SERVICO", "Painel de ordens de serviço"),
    ("/BACKLOG_MANUTENCAO", "Backlog de manutenção"),
    ("/PLANO_PREVENTIVO", "Plano preventivo"),
    ("/FALHAS_RECORRENTES", "Falhas recorrentes"),
    ("/TEMPO_ENTRE_FALHAS", "Tempo entre falhas"),
    ("/TEMPO_MEDIO_REPARO", "Tempo médio de reparo"),
    ("/DISPONIBILIDADE_ATIVOS", "Disponibilidade de ativos"),
    ("/CUSTO_POR_EQUIPAMENTO", "Custo por equipamento"),
    ("/CRITICIDADE_DOS_ATIVOS", "Criticidade dos ativos"),
    ("/EFICACIA_DO_REPARO", "Eficácia do reparo"),
    ("/CARTEIRA_DE_INSTALACOES", "Carteira de instalações"),
    ("/PRONTIDAO_DO_LOCAL", "Prontidão do local"),
    ("/JANELAS_DE_PARADA", "Janelas de parada"),
    ("/AVANCO_MONTAGEM", "Avanço de montagem"),
    ("/ATIVOS_ELETRICOS", "Ativos elétricos"),
    ("/INSPECOES_ELETRICAS", "Inspeções elétricas"),
    ("/TESTES_DE_ACEITACAO", "Testes de aceitação"),
    ("/PENDENCIAS_COMISSIONAMENTO", "Pendências de comissionamento"),
    ("/HORAS_DE_INSTALACAO", "Horas de instalação"),
    ("/ENTREGA_TECNICA", "Entrega técnica"),
    ("/CRONOGRAMA_DE_OBRAS", "Cronograma de obras"),
    ("/CURVA_S", "Curva S"),
    ("/ORCADO_COMPROMETIDO_REALIZADO", "Orçado, comprometido e realizado"),
    ("/MEDICOES_DE_OBRA", "Medições de obra"),
    ("/PRODUTIVIDADE_PINTURA", "Produtividade de pintura"),
    ("/CONSUMO_DE_TINTA", "Consumo de tinta"),
    ("/DIARIO_DE_OBRA", "Diário de obra"),
    ("/ADITIVOS_E_ESCOPO", "Aditivos e escopo"),
    ("/DOCUMENTOS_DE_ENGENHARIA", "Documentos de engenharia"),
    ("/PREVISAO_CUSTO_FINAL", "Previsão do custo final"),
    ("/AGENDA_DE_CAMPO", "Agenda de campo"),
    ("/CAPACIDADE_POR_ESPECIALIDADE", "Capacidade por especialidade"),
    ("/MATRIZ_DE_COMPETENCIAS", "Matriz de competências"),
    ("/HORAS_DE_CAMPO", "Horas de campo"),
    ("/SEGURANCA_OPERACIONAL", "Segurança operacional"),
    ("/NAO_CONFORMIDADES", "Não conformidades"),
    ("/CUSTO_DO_RETRABALHO", "Custo do retrabalho"),
    ("/ESCALAS_DE_LIMPEZA", "Escalas de limpeza"),
    ("/QUALIDADE_DA_LIMPEZA", "Qualidade da limpeza"),
    ("/ACEITE_DO_CLIENTE", "Aceite do cliente"),
    ("/FUNIL_COMERCIAL", "Funil comercial"),
    ("/CONVERSAO_DE_PROPOSTAS", "Conversão de propostas"),
    ("/ORCAMENTO_DE_SERVICOS", "Orçamento de serviços"),
    ("/PRECISAO_DOS_ORCAMENTOS", "Precisão dos orçamentos"),
    ("/REPRESENTACAO_COMERCIAL", "Representação comercial"),
    ("/COMISSOES_A_RECEBER", "Comissões a receber"),
    ("/INTERMEDIACAO_DE_NEGOCIOS", "Intermediação de negócios"),
    ("/RENOVACAO_DE_CONTRATOS", "Renovação de contratos"),
    ("/VENDA_CRUZADA", "Venda cruzada"),
    ("/PREVISAO_COMERCIAL", "Previsão comercial"),
    ("/PAINEL_DE_VAREJO", "Painel de varejo"),
    ("/ESTOQUE_DISPONIVEL", "Estoque disponível"),
    ("/RUPTURA_E_REPOSICAO", "Ruptura e reposição"),
    ("/CURVA_ABC", "Curva ABC"),
    ("/GIRO_E_ESTOQUE_PARADO", "Giro e estoque parado"),
    ("/FERRAMENTAS_EM_CUSTODIA", "Ferramentas em custódia"),
    ("/REQUISICOES_POR_OS", "Requisições por OS"),
    ("/COMPARAR_COTACOES_COMPRA", "Comparar cotações de compra"),
    ("/DESEMPENHO_FORNECEDORES", "Desempenho de fornecedores"),
    ("/CONTAGEM_E_DIVERGENCIAS", "Contagem e divergências"),
    ("/FROTA_PARA_LOCACAO", "Frota para locação"),
    ("/OCUPACAO_DA_LOCACAO", "Ocupação da locação"),
    ("/CALENDARIO_DE_RESERVAS", "Calendário de reservas"),
    ("/VISTORIA_DE_DEVOLUCAO", "Vistoria de devolução"),
    ("/RENTABILIDADE_DA_LOCACAO", "Rentabilidade da locação"),
    ("/CENTRAL_DE_CHAMADOS_TI", "Central de chamados de TI"),
    ("/SLA_DE_ATENDIMENTO", "SLA de atendimento"),
    ("/RESOLUCAO_PRIMEIRO_CONTATO", "Resolução no primeiro contato"),
    ("/INCIDENTES_RECORRENTES_TI", "Incidentes recorrentes de TI"),
    ("/FRANQUIA_DE_SUPORTE", "Franquia de suporte"),
    ("/MARGEM_POR_CONTRATO", "Margem por contrato"),
    ("/RESULTADO_POR_CLIENTE", "Resultado por cliente"),
    ("/EXECUTADO_A_FATURAR", "Executado a faturar"),
    ("/CONTAS_A_RECEBER", "Contas a receber"),
    ("/FLUXO_DE_CAIXA", "Fluxo de caixa"),
    ("/MARGEM_POR_HORA_TECNICA", "Margem por hora técnica"),
    ("/CUSTO_DE_MOBILIZACAO", "Custo de mobilização"),
    ("/PONTO_DE_EQUILIBRIO", "Ponto de equilíbrio"),
    ("/SIMULADOR_DE_CENARIOS", "Simulador de cenários"),
    ("/PREVISTO_VERSUS_REALIZADO", "Previsto versus realizado"),
    ("/MODELO_DE_DADOS", "Modelo de dados"),
    ("/DICIONARIO_DE_INDICADORES", "Dicionário de indicadores"),
    ("/BASE_DEMONSTRATIVA", "Base demonstrativa"),
    ("/IMPORTAR_E_VALIDAR", "Importar e validar"),
    ("/ATUALIZACAO_INCREMENTAL", "Atualização incremental"),
    ("/APP_MULTIPAGINAS", "Aplicativo multipáginas"),
    ("/FILTROS_E_DETALHAMENTO", "Filtros e detalhamento"),
    ("/DESEMPENHO_E_ACESSO", "Desempenho e acesso"),
    ("/ALERTAS_AUTOMATICOS", "Alertas automáticos"),
    ("/TESTAR_E_RECONCILIAR", "Testar e reconciliar"),
)


_OBJETIVOS_PARTE_1 = (
    "Consolidar receita, margem, carteira, atrasos e horas disponíveis.",
    "Comparar as atividades com definições financeiras consistentes.",
    "Calcular e distribuir o saldo contratado ainda não executado.",
    "Explicar prazo, avanço, custo, margem e atenção contratual.",
    "Medir a concentração de receita e carteira nos maiores clientes.",
    "Localizar operações e mostrar responsável, próxima visita e pendências.",
    "Comparar realizado e referência, preservando unidade e direção da métrica.",
    "Priorizar exceções com responsável e próxima ação.",
    "Comparar janelas equivalentes e informar os dias úteis considerados.",
    "Preparar uma pauta semanal reconciliável com os dados de origem.",
)

_OBJETIVOS_PARTE_2 = (
    "Acompanhar a OS da abertura ao aceite, incluindo ativo, técnico, prazo e bloqueio.",
    "Converter horas restantes do backlog em semanas de capacidade por especialidade.",
    "Comparar preventivas previstas e realizadas por data, horímetro ou ciclos.",
    "Agrupar falhas por ativo, componente e modo, destacando parada e reincidência.",
    "Calcular MTBF com horas efetivas de operação e explicitar falhas e leituras ausentes.",
    "Calcular MTTR somente com reparo ativo e separar esperas e deslocamento.",
    "Medir disponibilidade consolidando paradas sobrepostas do mesmo ativo.",
    "Somar mão de obra, peças e terceiros por ativo e calcular custo por hora operada.",
    "Classificar criticidade por impacto, redundância e reposição, cruzando preventiva vencida.",
    "Relacionar retornos pelo mesmo defeito à OS original dentro de janela configurável.",
)

_OBJETIVOS_PARTE_3 = (
    "Acompanhar instalações da preparação ao aceite e explicitar o requisito bloqueador.",
    "Avaliar base, acesso, alimentação, documentos, materiais e liberação antes da mobilização.",
    "Cruzar janelas autorizadas com duração, equipe e materiais e sinalizar inviabilidades.",
    "Comparar quantidades previstas, instaladas e aceitas com pesos transparentes.",
    "Organizar ativos elétricos por unidade e localização com histórico e responsável técnico.",
    "Priorizar anomalias elétricas por gravidade, prazo, situação e evidência.",
    "Acompanhar testes previstos, executados, aprovados e reprovados, incluindo correções.",
    "Priorizar pendências de comissionamento por disciplina, responsável e impacto na entrega.",
    "Comparar horas orçadas e apontadas nas etapas mecânica, elétrica, ajustes e testes.",
    "Verificar documentação, testes, treinamento e aceite exigidos para a entrega técnica.",
)

_OBJETIVOS_PARTE_4 = (
    "Comparar linha de base, previsão e execução em Gantt com marcos e dependências.",
    "Comparar avanço físico acumulado ponderado e consumo do orçamento ao longo do tempo.",
    "Separar custo incorrido de pedidos em aberto e comparar a exposição com o orçamento.",
    "Conciliar quantidades contratadas, executadas, medidas, aprovadas e faturadas.",
    "Comparar m² aceitos por hora de equipe em condições de pintura equivalentes.",
    "Explicar o consumo de tinta considerando rendimento por demão ou pelo sistema completo.",
    "Conferir diário, impedimentos, evidências e revezamento das duas obras com cobertura diária.",
    "Priorizar mudanças de escopo, impactos e valores executados sem aprovação.",
    "Conferir aprovações e localizar frentes vinculadas à revisão substituída de um documento.",
    "Projetar custo final por etapa e explicar a variação das estimativas.",
)

_OBJETIVOS_PARTE_5 = (
    "Conferir agenda por técnico, cliente e local, incluindo conflitos, deslocamento e lacunas de alocação.",
    "Comparar demanda mensal com capacidade líquida por especialidade, descontando indisponibilidades.",
    "Cruzar requisitos e qualificações existentes e válidas na data de cada serviço.",
    "Quantificar execução, deslocamento, espera e retrabalho por cliente e região.",
    "Acompanhar inspeções, ocorrências e ações vencidas com horas de exposição.",
    "Priorizar desvios por causa, gravidade, reincidência, prazo e verificação de eficácia.",
    "Medir custos de correção associados à OS original e seu peso na margem de referência do contrato.",
    "Acompanhar visitas por ambiente e turno, incluindo áreas atendidas, faltas e coberturas.",
    "Comparar execução, inspeção, aprovação e reclamações repetidas com a frequência contratada.",
    "Acompanhar vistoria, assinatura e correção e medir faturamento condicionado ao aceite.",
)

_OBJETIVOS_PARTE_6 = (
    "Priorizar oportunidades por modalidade, etapa e próxima ação.",
    "Medir conversão entre propostas decididas e explicar perdas por segmento.",
    "Simular custo, preço após desconto e margem para uma proposta de serviços.",
    "Reconciliar horas, materiais e viagens orçados com propostas ganhas executadas.",
    "Separar valor negociado de máquinas e outros bens da receita de comissão.",
    "Conferir comissão prevista, adquirida e paga por parcela e evento contratual.",
    "Acompanhar contratante, prestador, conclusão e cobrança de honorários.",
    "Priorizar contatos de renovação por prazo de aviso, receita, margem e histórico.",
    "Encontrar instalações sem manutenção contratada e locatários com suporte recorrente.",
    "Projetar fechamentos ponderados por etapa e distingui-los da carteira assinada.",
)

_OBJETIVOS_PARTE_7 = (
    "Medir vendas, descontos, devoluções e margem por loja e família.",
    "Conciliar saldo físico, reservado e disponível por depósito e finalidade.",
    "Priorizar reposições pelo consumo, estoque de segurança e entregas previstas.",
    "Classificar o valor anual de saídas e destacar itens críticos de baixo valor.",
    "Medir giro, estoque parado e capital imobilizado por família.",
    "Conferir custódia e a disponibilidade das ferramentas para o serviço seguinte.",
    "Apurar consumo líquido e custo de materiais por OS e contrato.",
    "Comparar cotações em unidades equivalentes e pelo custo posto no depósito.",
    "Medir entregas no prazo e completas e identificar devoluções por qualidade.",
    "Conciliar contagem física e estoque do sistema, com histórico de ajustes aprovados.",
)

_OBJETIVOS_PARTE_8 = (
    "Conferir condição atual e primeira data livre dos equipamentos sem operador.",
    "Medir ocupação sobre dias aptos e manutenção sobre dias totais.",
    "Detectar conflitos de reserva, preparo, transporte e manutenção antes de confirmar.",
    "Conferir condição, acessórios, horímetro, evidência e aprovação de avarias.",
    "Conciliar receita, manutenção, logística e depreciação com a ocupação mensal.",
    "Separar incidentes com interrupção e solicitações pelo cliente, ativo, impacto e situação.",
    "Apurar primeira resposta e resolução no calendário pactuado, com pausas autorizadas.",
    "Medir resolução no primeiro contato com janela de observação de reabertura.",
    "Priorizar incidentes recorrentes por ativo, sistema, unidade e impacto.",
    "Conciliar franquia mensal, horas consumidas, projeção e excedentes a aprovar.",
)

_OBJETIVOS_PARTE_9 = (
    "Conciliar receita líquida, custos variáveis e margem de contribuição por contrato.",
    "Comparar resultado por cliente e localizar receita crescente com contribuição em queda.",
    "Conferir execução, aprovação e notas por item antes de liberar faturamento.",
    "Apurar títulos em aberto, pagamentos parciais, créditos e vencimentos renegociados.",
    "Projetar caixa semanal e localizar a primeira semana abaixo do piso.",
    "Comparar contribuição por hora técnica nos serviços que disputam a mesma equipe.",
    "Apurar mobilização e estimar a redução viável de viagens por região.",
    "Calcular a receita de equilíbrio pela margem ponderada e pelo mix de atividades.",
    "Simular preço, custos, horas extras, utilização e volume com impactos no resultado e no caixa.",
    "Comparar orçamento e gasto por centro e explicar desvios de preço, quantidade e escopo.",
)

_OBJETIVOS_PARTE_10 = (
    "Consultar o grão das tabelas e reconciliar fatos de uma OS antes da junção.",
    "Consultar a fórmula, a origem, a data e as regras dos indicadores de referência.",
    "Reproduzir e conferir cinco casos operacionais em seis meses da base fictícia.",
    "Validar arquivos CSV e Excel e identificar os motivos de rejeição por linha.",
    "Aplicar revisões por chave e data de alteração com trilha de processamento.",
    "Navegar pelos painéis já publicados na estrutura multipáginas.",
    "Conferir volumes e registros de OS sob os mesmos filtros e campo de data.",
    "Consultar e exportar somente linhas e colunas do escopo demonstrativo.",
    "Detectar e registrar alertas de prazo, contrato e estoque em rotina independente.",
    "Comparar valores conhecidos com o cálculo e auditar as referências da base.",
)


def _parte(numero: int) -> tuple[int, str]:
    for parte, inicio, fim, categoria in PARTES:
        if inicio <= numero <= fim:
            return parte, categoria
    raise ValueError(f"Número fora do roadmap: {numero}")


PROMPTS_ENGENHARIA: tuple[PromptEngenharia, ...] = tuple(
    PromptEngenharia(
        numero=numero,
        codigo=f"P{numero:03d}",
        rota=rota,
        titulo=titulo,
        parte=_parte(numero)[0],
        categoria=_parte(numero)[1],
        objetivo=(
            _OBJETIVOS_PARTE_1[numero - 1]
            if numero <= 10
            else _OBJETIVOS_PARTE_2[numero - 11]
            if numero <= 20
            else _OBJETIVOS_PARTE_3[numero - 21]
            if numero <= 30
            else _OBJETIVOS_PARTE_4[numero - 31]
            if numero <= 40
            else _OBJETIVOS_PARTE_5[numero - 41]
            if numero <= 50
            else _OBJETIVOS_PARTE_6[numero - 51]
            if numero <= 60
            else _OBJETIVOS_PARTE_7[numero - 61]
            if numero <= 70
            else _OBJETIVOS_PARTE_8[numero - 71]
            if numero <= 80
            else _OBJETIVOS_PARTE_9[numero - 81]
            if numero <= 90
            else _OBJETIVOS_PARTE_10[numero - 91]
        ),
        status="Implementado",
    )
    for numero, (rota, titulo) in enumerate(_ITENS, start=1)
)


def roadmap_como_dataframe() -> pd.DataFrame:
    """Retorna o roadmap completo em formato tabular."""

    return pd.DataFrame(asdict(prompt) for prompt in PROMPTS_ENGENHARIA)
