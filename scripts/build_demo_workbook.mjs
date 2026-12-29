import fs from "node:fs/promises";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { FileBlob, SpreadsheetFile, Workbook } from "@oai/artifact-tool";
import { gerarDadosObras } from "./dados_obras.mjs";
import { gerarDadosCampo } from "./dados_campo.mjs";
import { gerarDadosComerciais } from "./dados_comerciais.mjs";
import { gerarDadosEstoque } from "./dados_estoque.mjs";
import { gerarDadosLocacaoTI } from "./dados_locacao_ti.mjs";
import { gerarDadosFinancas } from "./dados_financas.mjs";
import { gerarDadosPessoas } from "./dados_pessoas.mjs";

const projectRoot = process.cwd();
const outputDir = process.env.ENGENHARIA_BASE_SAIDA ?? path.join(projectRoot, "outputs", "projeto_engenharia_v1");
const previewDir = process.env.ENGENHARIA_BASE_PREVIAS ?? path.join(projectRoot, "tmp", "workbook_previews");
const outputPath = path.join(outputDir, "base_dados_engenharia_24_meses.xlsx");
const pythonPath = path.join(projectRoot, ".venv", "Scripts", "python.exe");

await fs.mkdir(outputDir, { recursive: true });
await fs.mkdir(previewDir, { recursive: true });

class Random {
  constructor(seed) {
    this.state = seed >>> 0;
  }
  next() {
    this.state = (1664525 * this.state + 1013904223) >>> 0;
    return this.state / 4294967296;
  }
  int(min, max) {
    return Math.floor(this.next() * (max - min + 1)) + min;
  }
  pick(items) {
    return items[this.int(0, items.length - 1)];
  }
  chance(probability) {
    return this.next() < probability;
  }
}

const rng = new Random(20270101);
const round2 = (value) => Math.round((value + Number.EPSILON) * 100) / 100;
const addDays = (date, days) => {
  const result = new Date(date.getTime());
  result.setDate(result.getDate() + days);
  return result;
};
const addHours = (date, hours) => new Date(date.getTime() + hours * 60 * 60 * 1000);
const monthStart = (offset) => new Date(2027, offset, 1);
const monthEnd = (offset) => new Date(2027, offset + 1, 0);
const randomDateInMonth = (offset) => {
  const last = monthEnd(offset).getDate();
  return new Date(2027, offset, rng.int(1, last));
};
const maxDate = (a, b) => (a > b ? a : b);
const minDate = (a, b) => (a < b ? a : b);
const mesesBase = 24;
const periodEnd = monthEnd(mesesBase - 1);
const isoDate = (date) => date.toISOString().slice(0, 10);

const catalogJson = execFileSync(
  pythonPath,
  [
    "-c",
    "import json; from src.catalogo_dashboards import catalogo_como_dataframe; print(catalogo_como_dataframe().to_json(orient='records', force_ascii=False))",
  ],
  {
    cwd: projectRoot,
    encoding: "utf8",
    env: { ...process.env, PYTHONUTF8: "1", PYTHONIOENCODING: "utf-8" },
  },
);
const catalog = JSON.parse(catalogJson.trim());

// Identidades inventadas e estáveis. Alterar os rótulos não consome a semente
// usada para gerar valores, datas ou relacionamentos da base.
const nomesColaboradores = [
  "Marina Figueira", "Rafael Dorneles", "Joana Siqueira", "Bruno Vilar", "Camila Saldanha",
  "Diego Lacerda", "Fernanda Meireles", "Henrique Tavares", "Júlia Valença", "Lucas Brandão",
  "Natália Seabra", "Otávio Furtado", "Paula Mendonça", "Renato Fontoura", "Sofia Gouveia",
  "Tiago Junqueira", "Aline Vasques", "Caio Beltrão", "Elisa Nogueira", "Fábio Amaral",
  "Gabriela Neves", "Igor Paes", "Lívia Coutinho", "Mateus Portela", "Nina Villar",
  "Pedro Arantes", "Raquel Serpa", "Samuel Barreto", "Tainá Madeira", "Vinícius Faria",
  "Bárbara Cordeiro", "Daniel Esteves", "Helena Pimenta", "Leandro Queiroz", "Luana Rezende",
  "Marcelo Gusmão", "Priscila Leal", "Ricardo Matoso", "Talita Benício", "Vitor Nóbrega",
];
const nomesClientes = [
  "Alimentos Brisaflor", "Metalúrgica Ferrovila", "Logística Rotaclara",
  "Química Alvacor", "Construtora Vale Âmbar", "Varejo Ponto Cedro",
  "Tecnologia Vetor Íris", "Saneamento Águas de Mirante", "Papéis Folha Violeta",
  "Alimentos Grão Nascente", "Fundição Serra Brasa", "Logística Pátio Safira",
  "Química Nuvem Mineral", "Construtora Arco de Arenito", "Varejo Casa Nimbo",
  "Tecnologia Circuito Âmbar", "Saneamento Riacho Azulino", "Celulose Bosque Claro",
];
const nomesUnidades = [
  "Unidade Vale do Cedro", "Parque Industrial Serra Clara", "Planta Lago Norte",
  "Complexo Portal Oeste", "Centro Operacional Rio Sereno", "Unidade Colina Azul",
];

const teamSpecs = [
  ["EQ001", "Mecânica Alfa", "Manutenção mecânica industrial"],
  ["EQ002", "Elétrica Beta", "Instalações e manutenção elétrica"],
  ["EQ003", "Automação Gama", "Automação e instrumentação"],
  ["EQ004", "Obras Delta", "Administração e execução de obras"],
  ["EQ005", "Pintura Épsilon", "Pintura predial e industrial"],
  ["EQ006", "Facilities Zeta", "Limpeza técnica e facilities"],
  ["EQ007", "Tecnologia Eta", "Suporte técnico e TI"],
  ["EQ008", "Engenharia Teta", "Projetos e serviços de engenharia"],
];
const equipes = teamSpecs.map(([equipeId, equipe, especialidade], index) => ({
  equipe_id: equipeId,
  equipe,
  especialidade,
  gestor_ficticio: nomesColaboradores[index + 32],
  centro_custo: `CC-${String(index + 101).padStart(3, "0")}`,
  ativa: true,
}));

const funcoes = ["Técnico(a)", "Eletricista", "Mecânico(a)", "Analista", "Engenheiro(a)"];
const turnos = ["07:30–16:54", "08:00–17:24", "09:00–18:24"];
const colaboradores = [];
for (let index = 0; index < 40; index += 1) {
  const team = equipes[index % equipes.length];
  colaboradores.push({
    colaborador_id: `COL${String(index + 1).padStart(3, "0")}`,
    nome_ficticio: nomesColaboradores[index],
    equipe_id: team.equipe_id,
    cargo: null,
    funcao: funcoes[index % funcoes.length],
    data_admissao: null,
    salario_mensal: 3200 + (index % 8) * 540 + Math.floor(index / 8) * 175,
    grupo_escala: index % 7,
    turno: turnos[index % turnos.length],
    email_ficticio: `pessoa${String(index + 1).padStart(3, "0")}@example.com`,
    ativo: true,
  });
}

const segmentos = [
  "Alimentos", "Metalurgia", "Logística", "Química", "Construção", "Varejo",
  "Tecnologia", "Saneamento", "Papel e celulose",
];
const contratos = [];
for (let index = 0; index < 18; index += 1) {
  const inicio = addDays(new Date(2026, 6, 1), index * 21);
  contratos.push({
    contrato_id: `CTR${String(index + 1).padStart(3, "0")}`,
    cliente_ficticio: nomesClientes[index],
    segmento: segmentos[index % segmentos.length],
    objeto: `Prestação fictícia de serviços de engenharia — lote ${index + 1}`,
    data_inicio: inicio,
    data_fim: addDays(inicio, 900),
    gestor_contrato: nomesColaboradores[32 + (index % 6)],
    tipo_contrato: index % 3 === 0 ? "Preço global" : index % 3 === 1 ? "Hora técnica" : "Mensal recorrente",
    valor_referencia: 420000 + index * 87500,
    margem_meta_pct: 0.22 + (index % 5) * 0.015,
    status: "Ativo",
  });
}

const municipios = ["Município Alfa", "Município Beta", "Município Gama", "Município Delta"];
const familiasAtivos = [
  "Compressor", "Bomba centrífuga", "Motor elétrico", "Painel elétrico",
  "Redutor", "Esteira transportadora",
];
const identificacaoAtivos = [
  ["Compressor de parafuso", "CP"], ["Bomba centrífuga horizontal", "BC"],
  ["Motor de indução trifásico", "MT"], ["Painel elétrico CCM", "QF"],
  ["Redutor helicoidal", "RD"], ["Esteira transportadora de correia", "ET"],
];
const ativos = [];
for (let index = 0; index < 36; index += 1) {
  const [equipamento, prefixo] = identificacaoAtivos[index % identificacaoAtivos.length];
  const impacto = 2 + (index % 4);
  const redundancia = ["Nenhuma", "Parcial", "Total"][index % 3];
  const reposicao = 7 + (index * 13) % 84;
  const pontuacao = impacto * 2
    + (redundancia === "Nenhuma" ? 3 : redundancia === "Parcial" ? 1 : 0)
    + (reposicao >= 60 ? 3 : reposicao >= 30 ? 2 : 1);
  const criticidade = pontuacao >= 14 ? "Crítica" : pontuacao >= 11 ? "Alta" : pontuacao >= 8 ? "Média" : "Baixa";
  ativos.push({
    ativo_id: `ATV${String(index + 1).padStart(3, "0")}`,
    equipamento_ficticio: `${equipamento} ${prefixo}-${101 + Math.floor(index / identificacaoAtivos.length)}`,
    familia: familiasAtivos[index % familiasAtivos.length],
    fabricante_ficticio: `Fabricante Demonstração ${String((index % 8) + 1).padStart(2, "0")}`,
    modelo_ficticio: `MOD-DEMO-${String((index % 12) + 1).padStart(2, "0")}`,
    contrato_id: contratos[(index * 5) % contratos.length].contrato_id,
    unidade_ficticia: nomesUnidades[(index + Math.floor(index / 6)) % nomesUnidades.length],
    municipio_ficticio: municipios[index % municipios.length],
    data_instalacao: new Date(2014 + (index % 10), index % 12, 1 + (index % 20)),
    impacto_falha: impacto,
    redundancia,
    tempo_reposicao_dias: reposicao,
    pontuacao_criticidade: pontuacao,
    criticidade,
    horas_programadas_dia: [8, 12, 16, 24][index % 4],
    intervalo_preventivo_horas: [500, 750, 1000, 1500][index % 4],
    horimetro_atual: 4200 + index * 317,
    proxima_preventiva_data: addDays(periodEnd, -35 + (index * 11) % 125),
    proxima_janela_parada: addDays(periodEnd, 15 + (index * 17) % 105),
    responsavel_tecnico: nomesColaboradores[index % nomesColaboradores.length],
    status: "Em operação",
  });
}

const atividades = [
  "Manutenção de máquina industrial", "Instalação de equipamento", "Manutenção elétrica",
  "Pintura de edificação", "Administração de obra", "Suporte técnico de TI",
  "Projeto de engenharia", "Limpeza técnica", "Inspeção de equipamento", "Comissionamento",
];
const priorities = ["Baixa", "Média", "Alta", "Crítica"];
const ordens = [];
for (let month = 0; month < mesesBase; month += 1) {
  for (let sequence = 0; sequence < 40; sequence += 1) {
    const orderNumber = month * 40 + sequence + 1;
    let opened = randomDateInMonth(month);
    if (orderNumber === 1) opened = new Date(2027, 0, 1);
    if ((month === 17 || month === mesesBase - 1) && sequence === 39) opened = monthEnd(month);
    const due = addDays(opened, rng.int(5, 32));
    const recent = (month >= 15 && month <= 17) || month >= mesesBase - 3;
    const status = recent
      ? rng.pick(["Concluída", "Em execução", "Aberta", "Planejada", "Aguardando material"])
      : rng.pick(["Concluída", "Concluída", "Concluída", "Concluída", "Em execução"]);
    const completed = status === "Concluída";
    const completion = completed ? minDate(addDays(opened, rng.int(3, 38)), periodEnd) : null;
    const plannedHours = rng.int(24, 150);
    const realizedHours = round2(
      plannedHours * (completed ? 0.82 + rng.next() * 0.48 : 0.12 + rng.next() * 0.68),
    );
    const labor = round2(realizedHours * (68 + rng.int(0, 34)));
    const materials = round2(rng.int(300, 12500));
    const thirdParties = round2(rng.chance(0.3) ? rng.int(800, 9000) : 0);
    const costTotal = labor + materials + thirdParties;
    const targetMargin = 0.18 + rng.next() * 0.22;
    const revenue = round2(costTotal / (1 - targetMargin));
    const atividade = atividades[(orderNumber + month) % atividades.length];
    const relacionadaAtivo = [
      "Manutenção de máquina industrial", "Instalação de equipamento", "Manutenção elétrica",
      "Inspeção de equipamento", "Comissionamento",
    ].includes(atividade);
    const ativo = relacionadaAtivo ? ativos[(orderNumber * 7 + month) % ativos.length] : null;
    const tecnico = colaboradores[(orderNumber * 11) % colaboradores.length];
    const motivoBloqueio = status === "Aguardando material"
      ? "Aguardando peça crítica fictícia"
      : status === "Planejada" ? "Aguardando janela de parada do cliente" : null;
    const aceiteStatus = completed
      ? (rng.chance(0.84) ? "Aceito" : rng.chance(0.7) ? "Aguardando aceite" : "Correção solicitada")
      : "Não aplicável";
    const dataAceite = aceiteStatus === "Aceito" ? minDate(addDays(completion, rng.int(1, 8)), periodEnd) : null;
    ordens.push({
      os_id: `OS${String(orderNumber).padStart(5, "0")}`,
      contrato_id: contratos[(orderNumber * 7) % contratos.length].contrato_id,
      equipe_id: equipes[(orderNumber * 5) % equipes.length].equipe_id,
      atividade,
      status,
      prioridade: priorities[Math.min(3, Math.floor(rng.next() * 4))],
      data_abertura: opened,
      data_prevista: due,
      data_conclusao: completion,
      horas_planejadas: plannedHours,
      horas_realizadas: realizedHours,
      custo_mao_obra: labor,
      custo_materiais: materials,
      custo_terceiros: thirdParties,
      receita_os: revenue,
      retrabalho: rng.chance(0.075),
      municipio_ficticio: rng.pick(municipios),
      origem: rng.pick(["Contrato", "Chamado", "Preventiva", "Projeto"]),
      ativo_id: ativo?.ativo_id ?? null,
      tecnico_ficticio: tecnico.nome_ficticio,
      motivo_bloqueio: motivoBloqueio,
      aceite_status: aceiteStatus,
      data_aceite: dataAceite,
    });
  }
}

const componentes = ["Rolamento", "Selo", "Acoplamento", "Bobina", "Sensor", "Inversor"];
const modosFalha = ["Vibração excessiva", "Vazamento", "Sobreaquecimento", "Falha elétrica", "Ruído anormal", "Perda de desempenho"];
const eventosManutencao = [];
const ultimaFalha = new Map();
const ordensComAtivo = ordens.filter((ordem) => ordem.ativo_id);
for (let index = 0; index < ordensComAtivo.length; index += 1) {
  const ordem = ordensComAtivo[index];
  let ativo = ativos.find((item) => item.ativo_id === ordem.ativo_id);
  let componente = componentes[(index + ativos.indexOf(ativo)) % componentes.length];
  let modoFalha = modosFalha[(index * 3 + ativos.indexOf(ativo)) % modosFalha.length];
  let inicioEvento = addHours(ordem.data_abertura, rng.int(6, 42));

  // Casos sintéticos de reincidência e sobreposição para testar as regras da Parte 2.
  if (index > 0 && index % 17 === 0) {
    const anterior = eventosManutencao[index - 1];
    ativo = ativos.find((item) => item.ativo_id === anterior.ativo_id);
    ordem.ativo_id = ativo.ativo_id;
    componente = anterior.componente;
    modoFalha = anterior.modo_falha ?? modoFalha;
    inicioEvento = addHours(anterior.data_inicio, Math.max(30, anterior.horas_parada + rng.int(24, 180)));
  }
  if (index > 0 && index % 29 === 0) {
    const anterior = eventosManutencao[index - 1];
    ativo = ativos.find((item) => item.ativo_id === anterior.ativo_id);
    ordem.ativo_id = ativo.ativo_id;
    componente = anterior.componente;
    modoFalha = anterior.modo_falha ?? modoFalha;
    inicioEvento = addHours(anterior.data_inicio, Math.max(1, anterior.horas_parada / 2));
  }

  const preventiva = index % 4 === 0;
  const concluida = ordem.status === "Concluída";
  const reparoAtivo = preventiva ? rng.int(2, 8) : rng.int(4, 22);
  const esperaPeca = preventiva ? 0 : (rng.chance(0.38) ? rng.int(2, 30) : 0);
  const esperaCliente = rng.chance(0.24) ? rng.int(1, 12) : 0;
  const deslocamento = rng.int(1, 6);
  const horasParada = reparoAtivo + esperaPeca + esperaCliente;
  const fimEvento = concluida ? addHours(inicioEvento, horasParada) : null;
  const dataPrevista = addDays(ordem.data_prevista, preventiva ? -rng.int(0, 8) : 0);
  let osOrigemReincidencia = null;
  if (!preventiva) {
    const chave = `${ativo.ativo_id}|${componente}|${modoFalha}`;
    const anterior = ultimaFalha.get(chave);
    if (anterior && (inicioEvento - anterior.dataInicio) / 86400000 <= 30) {
      osOrigemReincidencia = anterior.osId;
    }
    ultimaFalha.set(chave, { osId: ordem.os_id, dataInicio: inicioEvento });
  }
  eventosManutencao.push({
    evento_id: `MAN${String(index + 1).padStart(5, "0")}`,
    ativo_id: ativo.ativo_id,
    os_id: ordem.os_id,
    tipo_intervencao: preventiva ? "Preventiva" : "Corretiva",
    componente,
    modo_falha: preventiva ? null : modoFalha,
    gatilho_preventivo: preventiva ? ["Data", "Horímetro", "Ciclos"][index % 3] : null,
    data_prevista: dataPrevista,
    data_inicio: inicioEvento,
    data_fim: fimEvento,
    horimetro_previsto: preventiva ? ativo.horimetro_atual - rng.int(0, 900) : null,
    horimetro_evento: preventiva ? ativo.horimetro_atual - rng.int(0, 850) : null,
    ciclos_previstos: preventiva ? 900 + (index % 8) * 120 : null,
    ciclos_evento: preventiva ? 860 + (index % 9) * 125 : null,
    horas_parada: horasParada,
    horas_reparo_ativo: reparoAtivo,
    horas_espera_peca: esperaPeca,
    horas_liberacao_cliente: esperaCliente,
    horas_deslocamento: deslocamento,
    custo_mao_obra: ordem.custo_mao_obra,
    custo_pecas: ordem.custo_materiais,
    custo_externo: ordem.custo_terceiros,
    status: concluida ? "Concluída" : ordem.status,
    os_origem_reincidencia: osOrigemReincidencia,
    observacao: "Evento fictício para análise de manutenção",
  });
}

const leiturasAtivos = [];
for (let month = 0; month < mesesBase; month += 1) {
  for (let index = 0; index < ativos.length; index += 1) {
    const ativo = ativos[index];
    const horasProgramadas = ativo.horas_programadas_dia * monthEnd(month).getDate();
    const eventosMes = eventosManutencao.filter((evento) => (
      evento.ativo_id === ativo.ativo_id
      && evento.data_inicio >= monthStart(month)
      && evento.data_inicio <= monthEnd(month)
    ));
    const paradaInformada = eventosMes.reduce((total, evento) => total + evento.horas_parada, 0);
    const leituraValida = (month * ativos.length + index) % 19 !== 0;
    leiturasAtivos.push({
      leitura_id: `LEI${String(leiturasAtivos.length + 1).padStart(5, "0")}`,
      ativo_id: ativo.ativo_id,
      mes_referencia: monthStart(month),
      horas_programadas: horasProgramadas,
      horas_operadas: leituraValida ? round2(Math.max(0, horasProgramadas - paradaInformada) * (0.94 + rng.next() * 0.05)) : null,
      ciclos_realizados: leituraValida ? rng.int(420, 980) : null,
      leitura_valida: leituraValida,
      origem_leitura: leituraValida ? (index % 3 === 0 ? "Horímetro" : index % 3 === 1 ? "Telemetria" : "Registro manual") : "Ausente",
      observacao: leituraValida ? "Leitura fictícia validada" : "Período sem leitura de operação",
    });
  }
}

const etapasInstalacao = ["Preparação", "Montagem", "Testes", "Comissionamento", "Aceite"];
const nomesProjetos = [
  "Ampliação da Central de Ar", "Reforço do Bombeamento de Água", "Motorização da Linha de Envase",
  "Modernização do CCM da Produção", "Renovação do Acionamento do Misturador", "Automação da Esteira de Expedição",
  "Expansão da Rede de Ar Comprimido", "Recirculação de Água de Processo", "Acionamento da Linha de Corte",
  "Adequação do Painel de Utilidades", "Troca do Redutor da Rosca Dosadora", "Nova Esteira de Triagem",
  "Redundância da Casa de Compressores", "Recalque do Sistema de Resfriamento", "Motorização do Exaustor Principal",
  "Ampliação do CCM da Embalagem", "Recuperação do Acionamento do Elevador", "Integração da Esteira de Paletização",
  "Instalação da Central de Ar Reserva", "Ampliação da Estação de Bombeamento", "Eficiência dos Motores de Ventilação",
  "Novo Painel da Linha de Montagem", "Modernização do Redutor do Agitador", "Expansão do Transporte de Caixas",
];
const engenheiros = colaboradores.filter(({ funcao }) => funcao === "Engenheiro(a)");
const instalacoes = [];
for (let index = 0; index < 24; index += 1) {
  const inicioPrevisto = addDays(new Date(2027, 0, 8), index * 18);
  const fimPrevisto = addDays(inicioPrevisto, 38 + (index % 5) * 7);
  const concluida = index < 14;
  const planejada = index >= 21;
  const etapaAtual = concluida ? "Aceite" : planejada ? "Preparação" : etapasInstalacao[1 + (index % 3)];
  const bloqueadores = [
    "Liberação elétrica pendente", "Material crítico não disponível",
    "Documentação do cliente pendente", "Base civil não liberada", null,
  ];
  instalacoes.push({
    instalacao_id: `INS${String(index + 1).padStart(3, "0")}`,
    contrato_id: contratos[(index * 7) % contratos.length].contrato_id,
    ativo_id: ativos[index].ativo_id,
    projeto_ficticio: nomesProjetos[index],
    unidade_ficticia: ativos[index].unidade_ficticia,
    municipio_ficticio: municipios[index % municipios.length],
    etapa_atual: etapaAtual,
    data_inicio_prevista: inicioPrevisto,
    data_inicio_real: concluida || !planejada ? addDays(inicioPrevisto, (index % 5) - 2) : null,
    data_fim_prevista: fimPrevisto,
    data_fim_real: concluida ? addDays(fimPrevisto, (index % 9) - 4) : null,
    responsavel_ficticio: engenheiros[index % engenheiros.length].nome_ficticio,
    requisito_bloqueador: concluida ? null : bloqueadores[index % bloqueadores.length],
    status: concluida ? "Concluída" : planejada ? "Planejada" : "Em andamento",
  });
}

const requisitosProntidao = [
  "Base civil", "Acesso ao local", "Alimentação elétrica",
  "Documentação", "Materiais", "Liberação do cliente",
];
const prontidaoInstalacoes = [];
for (const instalacao of instalacoes) {
  const indiceInstalacao = instalacoes.indexOf(instalacao);
  for (let item = 0; item < requisitosProntidao.length; item += 1) {
    const pronta = instalacao.status === "Concluída" || (indiceInstalacao + item) % 4 !== 0;
    prontidaoInstalacoes.push({
      prontidao_id: `PRT${String(prontidaoInstalacoes.length + 1).padStart(4, "0")}`,
      instalacao_id: instalacao.instalacao_id,
      requisito: requisitosProntidao[item],
      status_item: pronta ? "Pronto" : "Pendente",
      data_limite: addDays(instalacao.data_inicio_prevista, -12 + item),
      data_verificacao: pronta ? addDays(instalacao.data_inicio_prevista, -18 + item) : null,
      responsavel_ficticio: item < 3 ? instalacao.responsavel_ficticio : nomesColaboradores[32 + (indiceInstalacao % 8)],
      observacao: pronta ? "Requisito fictício verificado" : "Resolver antes da mobilização",
    });
  }
}

const janelasParada = [];
for (const instalacao of instalacoes) {
  const indiceInstalacao = instalacoes.indexOf(instalacao);
  for (let janela = 0; janela < 2; janela += 1) {
    const inicioJanela = addHours(addDays(instalacao.data_inicio_prevista, 8 + janela * 17), 7);
    const horasAutorizadas = [8, 12, 16, 24, 36][(indiceInstalacao + janela) % 5];
    const duracaoPrevista = Math.max(6, horasAutorizadas + ((indiceInstalacao + janela) % 5 - 2) * 3);
    const materiaisDisponiveis = (indiceInstalacao + janela) % 6 !== 0;
    const autorizadaCliente = (indiceInstalacao + janela) % 9 !== 0;
    const ultrapassa = duracaoPrevista > horasAutorizadas;
    janelasParada.push({
      janela_id: `JNP${String(janelasParada.length + 1).padStart(4, "0")}`,
      instalacao_id: instalacao.instalacao_id,
      data_inicio_autorizada: inicioJanela,
      data_fim_autorizada: addHours(inicioJanela, horasAutorizadas),
      horas_autorizadas: horasAutorizadas,
      duracao_prevista_horas: duracaoPrevista,
      equipe_id: equipes[(indiceInstalacao + janela) % 4].equipe_id,
      materiais_disponiveis: materiaisDisponiveis,
      autorizada_cliente: autorizadaCliente,
      ultrapassa_janela: ultrapassa,
      situacao: !autorizadaCliente ? "Sem autorização" : !materiaisDisponiveis ? "Sem materiais" : ultrapassa ? "Duração excede janela" : "Apta",
    });
  }
}

const etapasMontagem = ["Montagem mecânica", "Montagem elétrica", "Ajustes", "Testes"];
const pesosMontagem = [0.35, 0.30, 0.15, 0.20];
const avancoMontagem = [];
for (const instalacao of instalacoes) {
  const indiceInstalacao = instalacoes.indexOf(instalacao);
  const progressoBase = instalacao.status === "Concluída" ? 1 : instalacao.status === "Planejada" ? 0.08 : 0.42 + (indiceInstalacao % 6) * 0.09;
  for (let etapa = 0; etapa < etapasMontagem.length; etapa += 1) {
    const prevista = 8 + ((indiceInstalacao + etapa) % 6) * 3;
    const fatorEtapa = Math.max(0, Math.min(1, progressoBase + (1 - etapa) * 0.12));
    const instalada = instalacao.status === "Concluída" ? prevista : Math.floor(prevista * fatorEtapa);
    const aceita = instalacao.status === "Concluída" ? prevista : Math.floor(instalada * (0.78 + (etapa % 3) * 0.08));
    avancoMontagem.push({
      avanco_id: `AVM${String(avancoMontagem.length + 1).padStart(4, "0")}`,
      instalacao_id: instalacao.instalacao_id,
      ativo_id: instalacao.ativo_id,
      etapa: etapasMontagem[etapa],
      unidade_medida: "conjunto",
      quantidade_prevista: prevista,
      quantidade_instalada: instalada,
      quantidade_aceita: Math.min(instalada, aceita),
      peso_planejamento: pesosMontagem[etapa],
      data_corte: minDate(periodEnd, addDays(instalacao.data_inicio_prevista, 28 + etapa * 8)),
    });
  }
}

const tiposEletricos = ["Painel", "Circuito", "Motor", "Inversor", "Sensor", "Disjuntor"];
const ativosEletricos = [];
for (const instalacao of instalacoes) {
  const indiceInstalacao = instalacoes.indexOf(instalacao);
  for (let item = 0; item < 3; item += 1) {
    ativosEletricos.push({
      ativo_eletrico_id: `ELT${String(ativosEletricos.length + 1).padStart(4, "0")}`,
      instalacao_id: instalacao.instalacao_id,
      ativo_id: instalacao.ativo_id,
      tag_ficticia: `TAG-DEMO-${String(indiceInstalacao + 1).padStart(2, "0")}-${item + 1}`,
      tipo_ativo: tiposEletricos[(indiceInstalacao * 3 + item) % tiposEletricos.length],
      unidade_ficticia: instalacao.unidade_ficticia,
      localizacao_ficticia: `Área ${String((indiceInstalacao % 5) + 1).padStart(2, "0")} / Posição ${item + 1}`,
      tensao_nominal_v: [220, 380, 440, 690][(indiceInstalacao + item) % 4],
      responsavel_tecnico: instalacao.responsavel_ficticio,
      status: instalacao.status === "Concluída" ? "Energizado" : instalacao.status === "Planejada" ? "Planejado" : "Em montagem",
    });
  }
}

const inspecoesEletricas = [];
const anomaliasEletricas = ["Aquecimento", "Isolação", "Aterramento", "Identificação", "Aperto", "Proteção"];
for (let index = 0; index < ativosEletricos.length; index += 1) {
  const ativoEletrico = ativosEletricos[index];
  const instalacao = instalacoes.find((item) => item.instalacao_id === ativoEletrico.instalacao_id);
  const quantidade = index % 2 === 0 ? 2 : 1;
  for (let sequencia = 0; sequencia < quantidade; sequencia += 1) {
    const dataInspecao = addDays(instalacao.data_inicio_prevista, 18 + sequencia * 16 + (index % 7));
    const temAnomalia = (index + sequencia) % 4 !== 0;
    const gravidade = temAnomalia ? ["Baixa", "Média", "Alta", "Crítica"][(index + sequencia) % 4] : "Sem anomalia";
    const encerrada = !temAnomalia || dataInspecao < addDays(periodEnd, -75) || (index + sequencia) % 3 === 0;
    inspecoesEletricas.push({
      inspecao_id: `IEL${String(inspecoesEletricas.length + 1).padStart(4, "0")}`,
      ativo_eletrico_id: ativoEletrico.ativo_eletrico_id,
      instalacao_id: instalacao.instalacao_id,
      data_inspecao: dataInspecao,
      profissional_habilitado_ficticio: ativoEletrico.responsavel_tecnico,
      registro_profissional_ficticio: `REG-DEMO-${String((index % 20) + 1).padStart(3, "0")}`,
      anomalia: temAnomalia ? anomaliasEletricas[(index + sequencia) % anomaliasEletricas.length] : "Nenhuma",
      gravidade_atribuida: gravidade,
      prazo_correcao: temAnomalia ? addDays(dataInspecao, gravidade === "Crítica" ? 2 : gravidade === "Alta" ? 7 : 20) : null,
      status: encerrada ? "Encerrada" : (index % 2 === 0 ? "Em correção" : "Aberta"),
      evidencia_ficticia: `EVID-INSPECAO-${String(inspecoesEletricas.length + 1).padStart(4, "0")}`,
      registro_encerramento: encerrada ? `ENC-DEMO-${String(inspecoesEletricas.length + 1).padStart(4, "0")}` : null,
    });
  }
}

const tiposTeste = ["Continuidade", "Isolação", "Funcional", "Carga"];
const testesAceitacao = [];
for (const instalacao of instalacoes) {
  const indiceInstalacao = instalacoes.indexOf(instalacao);
  for (let teste = 0; teste < tiposTeste.length; teste += 1) {
    const dataPrevista = addDays(instalacao.data_fim_prevista, -10 + teste * 3);
    const executado = instalacao.status === "Concluída" || (instalacao.status === "Em andamento" && teste <= indiceInstalacao % 4);
    const reprovado = executado && (indiceInstalacao + teste) % 7 === 0;
    const tentativa = executado && !reprovado && (indiceInstalacao + teste) % 6 === 0 ? 2 : 1;
    const resultado = !executado ? "Pendente" : reprovado ? "Reprovado" : "Aprovado";
    testesAceitacao.push({
      teste_id: `TAC${String(testesAceitacao.length + 1).padStart(4, "0")}`,
      instalacao_id: instalacao.instalacao_id,
      ativo_id: instalacao.ativo_id,
      tipo_teste: tiposTeste[teste],
      criterio_aceitacao: `Critério fictício ${tiposTeste[teste]} conforme projeto demonstrativo`,
      data_prevista: dataPrevista,
      data_execucao: executado ? addDays(dataPrevista, ((indiceInstalacao + teste) % 5) - 2) : null,
      resultado,
      tentativa,
      primeira_aprovacao: resultado === "Aprovado" && tentativa === 1,
      aprovacao_apos_correcao: resultado === "Aprovado" && tentativa > 1,
      responsavel_ficticio: instalacao.responsavel_ficticio,
    });
  }
}

const disciplinasComissionamento = ["Mecânica", "Elétrica", "Automação"];
const pendenciasComissionamento = [];
for (const instalacao of instalacoes) {
  const indiceInstalacao = instalacoes.indexOf(instalacao);
  for (let item = 0; item < disciplinasComissionamento.length; item += 1) {
    const encerrada = instalacao.status === "Concluída" || (indiceInstalacao + item) % 4 === 0;
    const impacto = ["Baixo", "Médio", "Alto", "Bloqueia aceite"][(indiceInstalacao + item) % 4];
    const dataRegistro = addDays(instalacao.data_fim_prevista, -14 + item * 4);
    pendenciasComissionamento.push({
      pendencia_id: `PCM${String(pendenciasComissionamento.length + 1).padStart(4, "0")}`,
      instalacao_id: instalacao.instalacao_id,
      ativo_id: instalacao.ativo_id,
      disciplina: disciplinasComissionamento[item],
      descricao: `Pendência fictícia de ${disciplinasComissionamento[item].toLowerCase()}`,
      responsavel_ficticio: item === 0 ? instalacao.responsavel_ficticio : nomesColaboradores[(indiceInstalacao + item) % nomesColaboradores.length],
      impacto_entrega: impacto,
      data_registro: dataRegistro,
      prazo: addDays(dataRegistro, impacto === "Bloqueia aceite" ? 3 : 12),
      status: encerrada ? "Encerrada" : (impacto === "Bloqueia aceite" ? "Aberta" : "Em tratamento"),
      data_encerramento: encerrada ? addDays(dataRegistro, 2 + item * 2) : null,
    });
  }
}

const horasInstalacao = [];
for (const instalacao of instalacoes) {
  const indiceInstalacao = instalacoes.indexOf(instalacao);
  for (let etapa = 0; etapa < etapasMontagem.length; etapa += 1) {
    const orcadas = 80 + ((indiceInstalacao + etapa * 3) % 8) * 18;
    const fator = instalacao.status === "Planejada" ? 0 : 0.78 + ((indiceInstalacao + etapa) % 7) * 0.07;
    horasInstalacao.push({
      horas_instalacao_id: `HIN${String(horasInstalacao.length + 1).padStart(4, "0")}`,
      instalacao_id: instalacao.instalacao_id,
      etapa: etapasMontagem[etapa],
      equipe_id: equipes[(indiceInstalacao + etapa) % 4].equipe_id,
      horas_orcadas: orcadas,
      horas_apontadas: round2(orcadas * fator),
      data_referencia: addDays(instalacao.data_inicio_prevista, etapa * 10 + 7),
      observacao: "Horas fictícias para comparação de orçamento e execução",
    });
  }
}

const itensEntrega = ["Documentação técnica", "Registros de testes", "Treinamento", "Aceite do cliente"];
const entregasTecnicas = [];
for (const instalacao of instalacoes) {
  const indiceInstalacao = instalacoes.indexOf(instalacao);
  for (let item = 0; item < itensEntrega.length; item += 1) {
    const entregue = instalacao.status === "Concluída" || (instalacao.status === "Em andamento" && (indiceInstalacao + item) % 3 === 0);
    entregasTecnicas.push({
      entrega_item_id: `ENT${String(entregasTecnicas.length + 1).padStart(4, "0")}`,
      instalacao_id: instalacao.instalacao_id,
      ativo_id: instalacao.ativo_id,
      item_entrega: itensEntrega[item],
      previsto_contrato: true,
      status_item: entregue ? "Entregue" : "Pendente",
      data_entrega: entregue ? addDays(instalacao.data_fim_prevista, item - 4) : null,
      responsavel_ficticio: instalacao.responsavel_ficticio,
      evidencia_ficticia: entregue ? `EVID-ENTREGA-${String(entregasTecnicas.length + 1).padStart(4, "0")}` : null,
    });
  }
}

const apontamentos = ordens.map((order, index) => ({
  apontamento_id: `APT${String(index + 1).padStart(5, "0")}`,
  os_id: order.os_id,
  colaborador_id: colaboradores[(index * 11) % colaboradores.length].colaborador_id,
  equipe_id: order.equipe_id,
  data_apontamento: minDate(addDays(order.data_abertura, rng.int(0, 8)), periodEnd),
  horas_trabalhadas: order.horas_realizadas,
  horas_faturaveis: round2(order.horas_realizadas * (0.72 + rng.next() * 0.25)),
  tipo_hora: rng.chance(0.08) ? "Extra" : "Normal",
  observacao: "Registro fictício para demonstração",
}));

const faturamento = [];
for (const order of ordens.filter((item) => item.status === "Concluída")) {
  const emitted = maxDate(order.data_conclusao, order.data_abertura);
  const beforeCutover = emitted < new Date(2027, 2, 1);
  const base = order.receita_os;
  const pis = beforeCutover ? round2(base * 0.0065) : 0;
  const cofins = beforeCutover ? round2(base * 0.03) : 0;
  const cbs = beforeCutover ? 0 : round2(base * 0.104);
  const ibs = beforeCutover ? 0 : round2(base * 0.001);
  const iss = round2(base * 0.05);
  const total = round2(base + cbs + ibs);
  const paid = rng.chance(0.86);
  faturamento.push({
    fatura_id: `FAT${String(faturamento.length + 1).padStart(5, "0")}`,
    os_id: order.os_id,
    contrato_id: order.contrato_id,
    data_emissao: emitted,
    data_recebimento: paid ? minDate(addDays(emitted, rng.int(15, 48)), periodEnd) : null,
    numero_documento_ficticio: `NFS-e-DEMO-${String(faturamento.length + 1).padStart(6, "0")}`,
    valor_base: base,
    pis,
    cofins,
    cbs,
    ibs,
    iss,
    valor_documento: total,
    status_recebimento: paid ? "Recebido" : "A receber",
    ambiente: "DEMONSTRAÇÃO — SEM VALIDADE FISCAL",
  });
}

const fornecedores = [];
for (let index = 0; index < 24; index += 1) {
  fornecedores.push({
    fornecedor_id: `FOR${String(index + 1).padStart(3, "0")}`,
    razao_social_ficticia: `Fornecedor Fictício ${String(index + 1).padStart(2, "0")} Ltda.`,
    categoria: rng.pick(["Ferramentas", "Elétrica", "Mecânica", "EPI", "TI", "Terceirização"]),
    documento_ficticio: `00.000.000/000${index % 10}-${String(10 + index).padStart(2, "0")}`,
    email_ficticio: `fornecedor${String(index + 1).padStart(2, "0")}@example.com`,
    prazo_medio_dias: rng.int(7, 45),
    nota_qualidade: round2(3.2 + rng.next() * 1.8),
    ativo: true,
  });
}

const compras = [];
for (let month = 0; month < mesesBase; month += 1) {
  for (let sequence = 0; sequence < 15; sequence += 1) {
    const purchaseDate = randomDateInMonth(month);
    const base = rng.int(450, 28000);
    const postCutover = purchaseDate >= new Date(2027, 2, 1);
    const eligible = postCutover && rng.chance(0.82);
    compras.push({
      compra_id: `CMP${String(compras.length + 1).padStart(5, "0")}`,
      fornecedor_id: fornecedores[(month * 3 + sequence) % fornecedores.length].fornecedor_id,
      contrato_id: contratos[(month + sequence * 5) % contratos.length].contrato_id,
      data_compra: purchaseDate,
      data_pagamento: addDays(purchaseDate, rng.int(7, 42)),
      descricao: `Insumo fictício ${String(sequence + 1).padStart(2, "0")}`,
      valor_base: base,
      documento_idoneo: eligible,
      tributo_extinto_pago: eligible && rng.chance(0.92),
      uso_empresarial: true,
      credito_cbs_potencial: eligible ? round2(base * 0.104) : 0,
      credito_ibs_potencial: eligible ? round2(base * 0.001) : 0,
      status: "Pago",
    });
  }
}

const folha = [];
for (let month = 0; month < mesesBase; month += 1) {
  const competence = monthStart(month);
  const reference = monthEnd(month);
  const divisor = reference >= new Date(2027, 11, 16) ? 200 : 210;
  const rule = divisor === 200 ? "5x2 — 40 horas" : "5x2 — transição 42 horas";
  for (const person of colaboradores) {
    const extraHours = rng.chance(0.35) ? rng.int(1, 12) : 0;
    const hourly = round2(person.salario_mensal / divisor);
    const extraValue = round2(extraHours * hourly * 1.5);
    const benefits = 680;
    const deductions = round2(person.salario_mensal * 0.11);
    folha.push({
      folha_id: `FOL${String(folha.length + 1).padStart(5, "0")}`,
      competencia: competence,
      colaborador_id: person.colaborador_id,
      equipe_id: person.equipe_id,
      salario_mensal: person.salario_mensal,
      divisor_salario_hora: divisor,
      salario_hora: hourly,
      horas_extras: extraHours,
      valor_horas_extras: extraValue,
      beneficios: benefits,
      descontos_demonstrativos: deductions,
      liquido_demonstrativo: round2(person.salario_mensal + extraValue + benefits - deductions),
      regra_jornada: rule,
      observacao: "Simulação sem valor trabalhista ou contábil",
    });
  }
}

const escalaEquipes = [];
let week = new Date(2026, 11, 28);
while (week <= periodEnd) {
  const reference = addDays(week, 6);
  const weeklyHours = reference >= new Date(2027, 11, 16) ? 40 : 42;
  const rule = weeklyHours === 40 ? "5x2 — 40 horas" : "5x2 — transição 42 horas";
  for (const team of equipes) {
    const peopleCount = colaboradores.filter((person) => person.equipe_id === team.equipe_id).length;
    escalaEquipes.push({
      escala_id: `ESC${String(escalaEquipes.length + 1).padStart(5, "0")}`,
      semana_inicio: week,
      equipe_id: team.equipe_id,
      colaboradores_ativos: peopleCount,
      horas_teoricas: peopleCount * weeklyHours,
      horas_disponiveis: round2(peopleCount * weeklyHours * (0.86 + rng.next() * 0.1)),
      dias_trabalho: 5,
      dias_folga: 2,
      regra_jornada: rule,
    });
  }
  week = addDays(week, 7);
}

const dadosObras = gerarDadosObras({ contratos, addDays, monthEnd, round2, periodEnd, mesesBase });
const dadosPessoas = gerarDadosPessoas(colaboradores, dadosObras.abas.Membros_Obras, new Random(308), addDays);
equipes.push(...dadosObras.equipes);
const dadosCampo = gerarDadosCampo({ ordens, colaboradores, contratos, addDays, monthStart, round2, periodEnd, mesesBase });
const dadosComerciais = gerarDadosComerciais({ contratos, instalacoes, addDays, monthStart, round2, periodEnd, mesesBase });
const dadosEstoque = gerarDadosEstoque({ ordens, fornecedores, colaboradores, obras: dadosObras.abas.Obras,
  addDays, monthStart, round2, periodEnd, mesesBase });
const dadosLocacaoTI = gerarDadosLocacaoTI({ contratos, addDays, monthStart, monthEnd, round2, periodEnd, mesesBase });
const eventosStatusOS = [];
const reaberta = ordens.find((os) => os.data_abertura >= monthStart(12) &&
  os.data_conclusao && os.data_conclusao >= addDays(os.data_abertura, 8));
const registrarStatus = (os, data_status, status, evento) => eventosStatusOS.push({
  evento_status_id: `EO${String(eventosStatusOS.length + 1).padStart(5, "0")}`,
  os_id: os.os_id, data_status, status, evento,
});
for (const os of ordens) {
  registrarStatus(os, os.data_abertura, "Aberta", "Abertura");
  if (os.os_id === reaberta?.os_id) {
    registrarStatus(os, addDays(os.data_conclusao, -4), "Concluída", "Primeira conclusão");
    registrarStatus(os, addDays(os.data_conclusao, -3), "Em execução", "Reabertura");
  }
  if (os.data_conclusao) {
    registrarStatus(os, os.data_conclusao, os.status, "Conclusão observada");
  } else if (os.status !== "Aberta") {
    registrarStatus(os, periodEnd, os.status, "Posição final da base");
  }
}
const dadosFinancas = gerarDadosFinancas({
  ordens, contratos, compras, folha, dadosComerciais, dadosEstoque, dadosLocacaoTI,
  addDays, monthStart, monthEnd, periodEnd, mesesBase, round2,
});

const parametros = [
  ["projeto", "Projeto Engenharia 2027", "Identificação do portfólio", "interno"],
  ["periodo_inicio", "2027-01-01", "Início da base fictícia", "projeto"],
  ["periodo_fim", isoDate(periodEnd), `Fim dos ${mesesBase} meses`, "projeto"],
  ["dados_ficticios", "SIM", "Não contém dados pessoais ou empresariais reais", "segurança"],
  ["corte_cbs_ibs", "2027-03-01", "Data aplicada após acordo homologado em 21/12/2026", "fonte oficial"],
  ["aliquota_cbs_padrao_2027", 0.104, "Parâmetro padrão geral; validar exceções", "Ministério da Fazenda"],
  ["aliquota_ibs_transicao_2027", 0.001, "Parâmetro de transição", "Receita Federal"],
  ["aliquota_iss_demonstrativa", 0.05, "Premissa editável, sujeita ao município/serviço", "premissa"],
  ["inicio_5x2_42h", "2026-12-16", "Cinco dias de trabalho e dois de repouso", "MTE/EC 141"],
  ["inicio_5x2_40h", "2027-12-16", "Redução definitiva para 40 horas", "MTE/EC 141"],
  ["fonte_reforma_cronograma", "https://www.gov.br/receitafederal/pt-br/acesso-a-informacao/acoes-e-programas/reforma-tributaria-do-consumo/entenda/entenda-a-reforma-tributaria-do-consumo/", "Cronograma geral", "Receita Federal"],
  ["fonte_adiamento_2027", "https://www.gov.br/agu/pt-br/comunicacao/noticias/ministro-toffoli-homologa-acordo-e-adia-inicio-da-reforma-tributaria", "Início CBS/IBS/IS em 01/03/2027", "AGU"],
  ["fonte_escala", "https://www.gov.br/trabalho-e-emprego/pt-br/assuntos/fim-da-escala-6-x-1", "Regras gerais da escala", "MTE"],
  ["aviso", "SIMULAÇÃO — NÃO É ORIENTAÇÃO JURÍDICA, TRIBUTÁRIA OU CONTÁBIL", "Revisar parâmetros antes de qualquer uso real", "governança"],
];

const workbook = Workbook.create({ defaultFont: "Aptos" });
workbook.calculationSettings = { ...workbook.calculationSettings, mode: "autoNoTable" };
const navy = "#17324D";
const teal = "#0F766E";
const pale = "#E8F1F5";
const amber = "#F59E0B";

const toRows = (objects, headers) => objects.map((item) => headers.map((header) => item[header] ?? null));
const columnLetter = (index) => {
  let value = index + 1;
  let letters = "";
  while (value > 0) {
    const remainder = (value - 1) % 26;
    letters = String.fromCharCode(65 + remainder) + letters;
    value = Math.floor((value - 1) / 26);
  }
  return letters;
};
const moneyPattern = /valor|custo|receita|salario|liquido|beneficios|descontos|credito|estimativa_conclusao|despesa_variavel|pis$|cofins$|cbs$|ibs$|iss$/i;
const percentPattern = /_pct$|margem_meta_pct|nota_qualidade/i;
const datePattern = /(^data(?:_|$)|competencia|semana_inicio|mes_referencia|prazo|_aquisitivo$|^disponivel_desde$)/i;

function addDataSheet(name, tableName, headers, rows, tabColor = teal) {
  const sheet = workbook.worksheets.add(name);
  sheet.showGridLines = false;
  sheet.tabColor = tabColor;
  sheet.freezePanes.freezeRows(1);
  sheet.getRangeByIndexes(0, 0, rows.length + 1, headers.length).values = [headers, ...rows];
  const lastColumn = columnLetter(headers.length - 1);
  const lastRow = rows.length + 1;
  const table = sheet.tables.add(`A1:${lastColumn}${lastRow}`, true, tableName);
  table.showFilterButton = true;
  table.showBandedRows = true;
  table.style = "TableStyleMedium2";
  sheet.getRange(`A1:${lastColumn}1`).format = {
    fill: navy,
    font: { name: "Aptos", bold: true, color: "#FFFFFF" },
    wrapText: true,
    verticalAlignment: "center",
  };
  sheet.getRange(`A1:${lastColumn}${Math.min(lastRow, 2000)}`).format.font = { name: "Aptos", size: 10 };
  sheet.getRange(`A1:${lastColumn}1`).format.rowHeight = 34;
  for (let columnIndex = 0; columnIndex < headers.length; columnIndex += 1) {
    const header = headers[columnIndex];
    const letter = columnLetter(columnIndex);
    const range = sheet.getRange(`${letter}2:${letter}${lastRow}`);
    if (datePattern.test(header) && !(Object.hasOwn(dadosEstoque, name) && header.endsWith("_dias"))) {
      const horaAgendada = (name === "Agenda_Campo" && ["data_inicio", "data_fim"].includes(header))
        || (["Chamados_TI", "Pausas_Chamados_TI", "Atendimentos_TI"].includes(name) && header.startsWith("data_"));
      range.format.numberFormat = horaAgendada ? "dd/mm/yyyy hh:mm" : "dd/mm/yyyy";
    }
    if (moneyPattern.test(header)) range.format.numberFormat = 'R$ #,##0.00;[Red]-R$ #,##0.00';
    if (percentPattern.test(header)) range.format.numberFormat = "0.0%";
    const sampleValues = [header, ...rows.slice(0, 80).map((row) => row[columnIndex])];
    const tabelaRH = ["Colaboradores", "Membros_Obras", "Ferias_5x2", "Ocorrencias_5x2"].includes(name);
    const maxLength = Math.max(...sampleValues.map((value) => tabelaRH && value instanceof Date ? 16 : String(value ?? "").length));
    sheet.getRange(`${letter}:${letter}`).format.columnWidth = Math.max(11, Math.min(42, maxLength + 2));
  }
  sheet.printLayout = {
    ...sheet.printLayout,
    orientation: "landscape",
    fitToPage: true,
    fitToWidth: 1,
    fitToHeight: 0,
  };
  return sheet;
}

const readme = workbook.worksheets.add("LEIA-ME");
readme.showGridLines = false;
readme.tabColor = navy;
readme.mergeCells("A1:H2");
readme.getRange("A1").values = [[`BASE FICTÍCIA — SERVIÇOS DE ENGENHARIA | ${mesesBase} MESES`]];
readme.getRange("A1:H2").format = {
  fill: navy,
  font: { name: "Aptos Display", bold: true, color: "#FFFFFF", size: 18 },
  verticalAlignment: "center",
};
readme.getRange("A4:B13").values = [
  ["Finalidade", "Simulação, testes, ensino e portfólio em Python/Streamlit"],
  ["Período", `01/01/2027 a ${periodEnd.toLocaleDateString("pt-BR")}`],
  ["Natureza", "100% fictícia; pessoas, clientes, fornecedores e documentos são demonstrações"],
  ["Abas", "Engenharia, operação, comercial, estoque, locação, suporte de TI e finanças"],
  ["CBS/IBS", "A base usa 01/03/2027 como corte excepcional e parâmetros gerais explícitos"],
  ["Jornada", "5x2 com 42h até 15/12/2027 e 40h desde 16/12/2027"],
  ["Segurança", "Não colar CPF, CNPJ, e-mail, salário ou documentos reais nesta cópia pública"],
  ["Validação", "Consulte a aba Auditoria e execute a suíte pytest do projeto"],
  ["Limite", "Não substitui orientação jurídica, tributária, contábil ou trabalhista"],
  ["Versão", "1.10.0 — Dados, automações e desenvolvimento"],
];
readme.getRange("A4:A13").format = { fill: pale, font: { bold: true, color: navy } };
readme.getRange("A4:B13").format.wrapText = true;
readme.getRange("A:A").format.columnWidth = 22;
readme.getRange("B:B").format.columnWidth = 76;
readme.getRange("A15:H17").merge();
readme.getRange("A15").values = [["ATENÇÃO: todos os valores são fictícios. Antes de qualquer uso real, confirme enquadramento, exceções, classificação do serviço, município, regime e documentação com profissionais habilitados."]];
readme.getRange("A15:H17").format = {
  fill: "#FFF3CD",
  font: { bold: true, color: "#7A4B00" },
  wrapText: true,
  verticalAlignment: "center",
};

addDataSheet("Parametros", "TbParametros", ["parametro", "valor", "descricao", "fonte"], parametros, amber);
addDataSheet("Equipes", "TbEquipes", Object.keys(equipes[0]), toRows(equipes, Object.keys(equipes[0])));
addDataSheet("Colaboradores", "TbColaboradores", Object.keys(colaboradores[0]), toRows(colaboradores, Object.keys(colaboradores[0])));
addDataSheet("Contratos", "TbContratos", Object.keys(contratos[0]), toRows(contratos, Object.keys(contratos[0])));
addDataSheet("Ativos", "TbAtivos", Object.keys(ativos[0]), toRows(ativos, Object.keys(ativos[0])), navy);
addDataSheet("Ordens_Servico", "TbOrdensServico", Object.keys(ordens[0]), toRows(ordens, Object.keys(ordens[0])));
addDataSheet("Eventos_Manutencao", "TbEventosManutencao", Object.keys(eventosManutencao[0]), toRows(eventosManutencao, Object.keys(eventosManutencao[0])), navy);
addDataSheet("Leituras_Ativos", "TbLeiturasAtivos", Object.keys(leiturasAtivos[0]), toRows(leiturasAtivos, Object.keys(leiturasAtivos[0])), navy);
addDataSheet("Instalacoes", "TbInstalacoes", Object.keys(instalacoes[0]), toRows(instalacoes, Object.keys(instalacoes[0])), navy);
addDataSheet("Prontidao_Instalacoes", "TbProntidaoInstalacoes", Object.keys(prontidaoInstalacoes[0]), toRows(prontidaoInstalacoes, Object.keys(prontidaoInstalacoes[0])), navy);
addDataSheet("Janelas_Parada", "TbJanelasParada", Object.keys(janelasParada[0]), toRows(janelasParada, Object.keys(janelasParada[0])), navy);
addDataSheet("Avanco_Montagem", "TbAvancoMontagem", Object.keys(avancoMontagem[0]), toRows(avancoMontagem, Object.keys(avancoMontagem[0])), navy);
addDataSheet("Ativos_Eletricos", "TbAtivosEletricos", Object.keys(ativosEletricos[0]), toRows(ativosEletricos, Object.keys(ativosEletricos[0])), navy);
addDataSheet("Inspecoes_Eletricas", "TbInspecoesEletricas", Object.keys(inspecoesEletricas[0]), toRows(inspecoesEletricas, Object.keys(inspecoesEletricas[0])), navy);
addDataSheet("Testes_Aceitacao", "TbTestesAceitacao", Object.keys(testesAceitacao[0]), toRows(testesAceitacao, Object.keys(testesAceitacao[0])), navy);
addDataSheet("Pendencias_Comissionamento", "TbPendenciasComissionamento", Object.keys(pendenciasComissionamento[0]), toRows(pendenciasComissionamento, Object.keys(pendenciasComissionamento[0])), navy);
addDataSheet("Horas_Instalacao", "TbHorasInstalacao", Object.keys(horasInstalacao[0]), toRows(horasInstalacao, Object.keys(horasInstalacao[0])), navy);
addDataSheet("Entregas_Tecnicas", "TbEntregasTecnicas", Object.keys(entregasTecnicas[0]), toRows(entregasTecnicas, Object.keys(entregasTecnicas[0])), navy);
addDataSheet("Apontamentos", "TbApontamentos", Object.keys(apontamentos[0]), toRows(apontamentos, Object.keys(apontamentos[0])));
addDataSheet("Faturamento", "TbFaturamento", Object.keys(faturamento[0]), toRows(faturamento, Object.keys(faturamento[0])), amber);
addDataSheet("Fornecedores", "TbFornecedores", Object.keys(fornecedores[0]), toRows(fornecedores, Object.keys(fornecedores[0])));
addDataSheet("Compras", "TbCompras", Object.keys(compras[0]), toRows(compras, Object.keys(compras[0])), amber);
addDataSheet("Folha", "TbFolha", Object.keys(folha[0]), toRows(folha, Object.keys(folha[0])), amber);
addDataSheet("Escala_Equipes", "TbEscalaEquipes", Object.keys(escalaEquipes[0]), toRows(escalaEquipes, Object.keys(escalaEquipes[0])), amber);
addDataSheet("Catalogo_100", "TbCatalogo100", Object.keys(catalog[0]), toRows(catalog, Object.keys(catalog[0])), navy);
const abasIncrementos = {
  ...dadosObras.abas, ...dadosCampo, ...dadosComerciais, ...dadosEstoque, ...dadosLocacaoTI, ...dadosFinancas,
  Eventos_Status_OS: eventosStatusOS, ...dadosPessoas,
};
for (const [aba, registros] of Object.entries(abasIncrementos)) {
  const cabecalhos = Object.keys(registros[0]);
  addDataSheet(aba, `Tb${aba.replaceAll("_", "")}`, cabecalhos, toRows(registros, cabecalhos), navy);
}
workbook.worksheets.getItem("Parametros_Fin").getRange("B4:B5").format.numberFormat = "0%";

const audit = workbook.worksheets.add("Auditoria");
audit.showGridLines = false;
audit.tabColor = amber;
audit.getRange("A1:C1").values = [["Verificação", "Resultado", "Critério"]];
audit.getRange("A2:A21").values = [
  ["Ordens de serviço"], ["Catálogo de dashboards"], ["Período inicial"], ["Período final"],
  ["Colaboradores"], ["Contratos"], ["Ativos industriais"], ["Eventos de manutenção"],
  ["Leituras mensais de ativos"], ["Instalações"], ["Prontidão das instalações"],
  ["Janelas de parada"], ["Avanço de montagem"], ["Ativos elétricos"],
  ["Inspeções elétricas"], ["Testes de aceitação"], ["Pendências de comissionamento"],
  ["Horas de instalação"], ["Entregas técnicas"], ["Marcador de dados fictícios"],
];
audit.getRange("C2:C21").values = [
  [`${ordens.length} registros`], ["100 códigos únicos"], ["01/01/2027"], [periodEnd.toLocaleDateString("pt-BR")],
  ["40 pessoas fictícias"], ["18 contratos fictícios"], ["36 ativos fictícios"],
  [`${eventosManutencao.length} eventos fictícios`], [`${leiturasAtivos.length} leituras mensais`],
  ["24 instalações fictícias"], ["144 requisitos"], ["48 janelas"], ["96 registros"],
  ["72 ativos elétricos"], ["108 inspeções"], ["96 testes"], ["72 pendências"],
  ["96 registros de horas"], ["96 itens de entrega"], ["SIM"],
];
audit.getRange("B2:B21").formulas = [
  [`=IF(COUNTA('Ordens_Servico'!A2:A${ordens.length + 1})=${ordens.length},"OK","REVISAR")`],
  [`=IF(COUNTA('Catalogo_100'!A2:A101)=100,"OK","REVISAR")`],
  [`=IF(MIN('Ordens_Servico'!G2:G${ordens.length + 1})=DATE(2027,1,1),"OK","REVISAR")`],
  [`=IF(MAX('Ordens_Servico'!G2:G${ordens.length + 1})=DATE(2028,12,31),"OK","REVISAR")`],
  [`=IF(COUNTA('Colaboradores'!A2:A41)=40,"OK","REVISAR")`],
  [`=IF(COUNTA('Contratos'!A2:A19)=18,"OK","REVISAR")`],
  [`=IF(COUNTA('Ativos'!A2:A37)=36,"OK","REVISAR")`],
  [`=IF(COUNTA('Eventos_Manutencao'!A2:A${eventosManutencao.length + 1})=${eventosManutencao.length},"OK","REVISAR")`],
  [`=IF(COUNTA('Leituras_Ativos'!A2:A${leiturasAtivos.length + 1})=${leiturasAtivos.length},"OK","REVISAR")`],
  [`=IF(COUNTA('Instalacoes'!A2:A25)=24,"OK","REVISAR")`],
  [`=IF(COUNTA('Prontidao_Instalacoes'!A2:A145)=144,"OK","REVISAR")`],
  [`=IF(COUNTA('Janelas_Parada'!A2:A49)=48,"OK","REVISAR")`],
  [`=IF(COUNTA('Avanco_Montagem'!A2:A97)=96,"OK","REVISAR")`],
  [`=IF(COUNTA('Ativos_Eletricos'!A2:A73)=72,"OK","REVISAR")`],
  [`=IF(COUNTA('Inspecoes_Eletricas'!A2:A109)=108,"OK","REVISAR")`],
  [`=IF(COUNTA('Testes_Aceitacao'!A2:A97)=96,"OK","REVISAR")`],
  [`=IF(COUNTA('Pendencias_Comissionamento'!A2:A73)=72,"OK","REVISAR")`],
  [`=IF(COUNTA('Horas_Instalacao'!A2:A97)=96,"OK","REVISAR")`],
  [`=IF(COUNTA('Entregas_Tecnicas'!A2:A97)=96,"OK","REVISAR")`],
  [`=IF('Parametros'!B5="SIM","OK","REVISAR")`],
];
const volumesIncrementos = Object.entries(abasIncrementos).map(([aba, registros]) => [aba, registros.length]);
const linhasExtras = [
  ...volumesIncrementos.map(([aba, total]) => [aba.replaceAll("_", " "), `${total} registros`,
    `=IF(COUNTA('${aba}'!A2:A${total + 1})=${total},"OK","REVISAR")`]),
  ["Equipes dedicadas às obras", "2 equipes", '=IF(COUNTA(Equipes!A10:A11)=2,"OK","REVISAR")'],
  ["Etapas implementadas", "100 de 100", '=IF(COUNTIF(Catalogo_100!G2:G101,"Implementado")=100,"OK","REVISAR")'],
  ["Medições × serviços executados", "Diferença menor que R$ 0,01",
    `=IF(ABS(SUM(Medicoes_Fin!F2:F${dadosFinancas.Medicoes_Fin.length + 1})-SUMIF(Itens_Resultado_Fin!B2:B${dadosFinancas.Itens_Resultado_Fin.length + 1},"Serviços",Itens_Resultado_Fin!J2:J${dadosFinancas.Itens_Resultado_Fin.length + 1}))<0.01,"OK","REVISAR")`],
  ["Itens de nota × títulos de serviço", "Diferença menor que R$ 0,01",
    `=IF(ABS(SUM(Itens_Notas_Fin!D2:D${dadosFinancas.Itens_Notas_Fin.length + 1})-SUMIF(Titulos_Receber!B2:B${dadosFinancas.Titulos_Receber.length + 1},"Serviços",Titulos_Receber!H2:H${dadosFinancas.Titulos_Receber.length + 1}))<0.01,"OK","REVISAR")`],
];
const ultimaLinhaAuditoria = 21 + linhasExtras.length;
audit.getRange(`A22:A${ultimaLinhaAuditoria}`).values = linhasExtras.map(([rotulo]) => [rotulo]);
audit.getRange(`B22:B${ultimaLinhaAuditoria}`).formulas = linhasExtras.map(([, , formula]) => [formula]);
audit.getRange(`C22:C${ultimaLinhaAuditoria}`).values = linhasExtras.map(([, criterio]) => [criterio]);
audit.getRange("A1:C1").format = { fill: navy, font: { bold: true, color: "#FFFFFF" } };
audit.getRange(`A1:C${ultimaLinhaAuditoria}`).format.borders = { preset: "all", style: "thin", color: "#D5DEE5" };
audit.getRange("A:A").format.columnWidth = 34;
audit.getRange("B:B").format.columnWidth = 16;
audit.getRange("C:C").format.columnWidth = 30;
audit.freezePanes.freezeRows(1);
audit.getRange(`B2:B${ultimaLinhaAuditoria}`).conditionalFormats.add("containsText", { text: "OK", format: { fill: "#DCFCE7", font: { color: "#166534", bold: true } } });
audit.getRange(`B2:B${ultimaLinhaAuditoria}`).conditionalFormats.add("containsText", { text: "REVISAR", format: { fill: "#FEE2E2", font: { color: "#991B1B", bold: true } } });

workbook.recalculate();
const xlsx = await SpreadsheetFile.exportXlsx(workbook);
await xlsx.save(outputPath);

const reloaded = await SpreadsheetFile.importXlsx(await FileBlob.load(outputPath));
const inspection = await reloaded.inspect({
  kind: "workbook,sheet,table,formula",
  maxChars: 10000,
  tableMaxRows: 3,
  tableMaxCols: 5,
  options: { maxResults: 80 },
});
const maintenanceInspection = await reloaded.inspect({
  kind: "table",
  sheetId: "Ativos",
  range: "A1:U8",
  include: "values,formulas",
  tableMaxRows: 8,
  tableMaxCols: 21,
  maxChars: 8000,
});
const installationInspection = await reloaded.inspect({
  kind: "table",
  sheetId: "Instalacoes",
  range: "A1:N8",
  include: "values,formulas",
  tableMaxRows: 8,
  tableMaxCols: 14,
  maxChars: 8000,
});
const formulaErrors = await reloaded.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!",
  options: { useRegex: true, maxResults: 300 },
  summary: "final formula error scan",
});
await fs.writeFile(
  path.join(previewDir, "inspection.txt"),
  [inspection, maintenanceInspection, installationInspection, formulaErrors]
    .map((item) => String(item.ndjson ?? item))
    .join("\n"),
  "utf8",
);

const previews = [];
for (const sheet of reloaded.worksheets.items) {
  const preview = await reloaded.render({
    sheetName: sheet.name,
    range: sheet.name === "LEIA-ME" ? "A1:H18" : sheet.name === "Auditoria" ? `A1:C${ultimaLinhaAuditoria}` : "A1:H20",
    format: "png",
    scale: 0.8,
  });
  const bytes = new Uint8Array(await preview.arrayBuffer());
  previews.push({ sheet: sheet.name, bytes: bytes.byteLength });
  if (["LEIA-ME", "Ativos", "Eventos_Manutencao", "Instalacoes", "Prontidao_Instalacoes", "Inspecoes_Eletricas", "Ordens_Servico",
    "Obras", "Ciclos_Obra", "Diario_Obras", "Agenda_Campo", "Capacidade_Campo", "Visitas_Limpeza",
    "Oportunidades_Comerciais", "Itens_Orcamentos", "Parcelas_Comissao", "Vendas_Varejo",
    "Movimentos_Estoque", "Contagens_Estoque", "Cotacoes_Compra", "Frota_Locacao",
    "Reservas_Locacao", "Chamados_TI", "Franquias_Suporte_TI", "Itens_Resultado_Fin", "Titulos_Receber",
    "Orcamento_Fin_CC", "Eventos_Status_OS", "Colaboradores", "Membros_Obras", "Ferias_5x2", "Ocorrencias_5x2", "Auditoria"].includes(sheet.name)) {
    await fs.writeFile(path.join(previewDir, `${sheet.name}.png`), bytes);
  }
}

const auditValues = reloaded.worksheets.getItem("Auditoria").getRange(`A1:C${ultimaLinhaAuditoria}`).values;
console.log(JSON.stringify({
  outputPath,
  sheets: reloaded.worksheets.items.length,
  previews,
  auditValues,
  formulaErrorScan: String(formulaErrors.ndjson ?? formulaErrors).slice(0, 1000),
}, null, 2));
