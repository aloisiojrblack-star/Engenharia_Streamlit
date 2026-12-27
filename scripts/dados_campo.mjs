// Dados sintéticos exclusivos da Parte 5. A semente das partes anteriores não é alterada.
export function gerarDadosCampo({ ordens, colaboradores, contratos, addDays, monthStart, round2, periodEnd, mesesBase }) {
  const areas = [
    ["EQ001", "Mecânica", "Inspeção mecânica", "Inspeção de ativos"],
    ["EQ002", "Elétrica", "Verificação elétrica", "Verificação funcional"],
    ["EQ005", "Pintura", "Inspeção de acabamento", "Controle de acabamento"],
    ["EQ007", "TI", "Suporte em campo", "Diagnóstico de TI"],
    ["EQ008", "Engenharia", "Levantamento técnico", "Levantamento de campo"],
  ];
  const codigo = (prefixo, n) => `${prefixo}${String(n).padStart(5, "0")}`;
  const emHora = (data, hora, minuto) => {
    const retorno = new Date(data);
    retorno.setHours(hora, minuto, 0, 0);
    return retorno;
  };
  const dataSeObservada = (data) => data <= periodEnd ? data : null;
  const localizacoes = [
    ["Distrito Norte · Unidade Cedro", "Norte"], ["Distrito Norte · Unidade Mirante", "Norte"],
    ["Parque Sul · Unidade Âmbar", "Sul"], ["Centro Técnico · Unidade Safira", "Centro"],
  ];
  const requisitos = areas.flatMap(([, , servico, competencia], i) =>
    [competencia, "Integração do cliente"].map((nome, j) => ({
      requisito_id: codigo("RC", i * 2 + j + 1), servico, competencia: nome,
    })),
  );
  const qualificacoes = [];
  const agenda = [];
  const capacidade = [];
  const horas = [];
  const seguranca = [];
  const desvios = [];
  const retrabalho = [];
  const ultimoDesvio = new Map();
  const causas = ["Pré-requisito incompleto", "Divergência de procedimento", "Registro incompleto"];

  for (const [e, [equipeId, especialidade, servico, competencia]] of areas.entries()) {
    const pessoas = colaboradores.filter((linha) => linha.equipe_id === equipeId);
    for (const [i, pessoa] of pessoas.entries()) {
      for (const [j, nome] of [competencia, "Integração do cliente"].entries()) {
        if (j === 1 && i === 3) continue;
        const antigo = i === 1 && j === 0;
        qualificacoes.push({
          qualificacao_id: codigo("QC", qualificacoes.length + 1),
          colaborador_id: pessoa.colaborador_id, competencia: nome,
          data_emissao: new Date(2026, 9, 1), data_validade: antigo ? new Date(2027, 5, 30) : new Date(2028, 11, 31),
          evidencia: `VERIF-DEMO-${pessoa.colaborador_id}-${j + 1}`,
        });
        if (antigo) {
          qualificacoes.push({
            qualificacao_id: codigo("QC", qualificacoes.length + 1),
            colaborador_id: pessoa.colaborador_id, competencia: nome,
            data_emissao: new Date(2027, 10, 1), data_validade: new Date(2028, 11, 31),
            evidencia: `VERIF-DEMO-${pessoa.colaborador_id}-REN`,
          });
        }
      }
    }
    for (let m = 0; m < mesesBase; m++) {
      const mes = monthStart(m);
      const nomesAgendados = [
        pessoas[m % pessoas.length], pessoas[m % pessoas.length], pessoas[m % pessoas.length],
        pessoas[(m + 2) % pessoas.length], pessoas[(m + 3) % pessoas.length],
      ];
      capacidade.push({
        capacidade_id: codigo("CAPC", capacidade.length + 1), equipe_id: equipeId, especialidade,
        mes_referencia: mes, horas_brutas: 160 * pessoas.length,
        horas_ferias: (m + e) % 4 === 0 ? 80 : (m + e) % 4 === 1 ? 40 : 0,
        horas_afastamentos: (m * 3 + e) % 5 * 8,
        horas_comprometidas: 104 + (m + e * 2) % 7 * 34,
        horas_demanda: 385 + (m * 29 + e * 43) % 315,
      });
      const dia = addDays(mes, 9 + e * 2 + m % 3);
      const ordensMes = ordens.slice(m * 40, m * 40 + 40).filter((os) => os.data_abertura <= dia);
      const conflito = (m + e) % 4 !== 1;
      const horarios = [[8, 0, 10, 0], conflito ? [9, 30, 11, 0] : [10, 45, 12, 15],
        conflito ? [11, 20, 13, 0] : [14, 0, 15, 40], [13, 0, 15, 30], [15, 0, 17, 0]];
      for (const [i, [ih, im, fh, fm]] of horarios.entries()) {
        const os = ordensMes[(m + e * 3 + i) % ordensMes.length];
        const atendente = i === 4 && (m + e) % 3 === 0 ? null : nomesAgendados[i];
        const [local, regiao] = localizacoes[(m + e + (i === 2 ? 2 : i % 2)) % localizacoes.length];
        const visita = {
          agenda_id: codigo("AG", agenda.length + 1), os_id: os.os_id, equipe_id: equipeId,
          colaborador_id: atendente?.colaborador_id ?? null, servico, especialidade, local, regiao,
          data_inicio: emHora(dia, ih, im), data_fim: emHora(dia, fh, fm),
        };
        agenda.push(visita);
        if (atendente && !(conflito && i === 1) && (m + 2 * e + i) % 11 !== 0) {
          const execucao = [1.4, 1.2, 1.35, 1.75, 1.55][i];
          const correcao = (i + e + m) % 7 === 0 ? 0.5 : 0;
          horas.push({
            hora_campo_id: codigo("HC", horas.length + 1), agenda_id: visita.agenda_id, data_apontamento: dia,
            horas_execucao: execucao, horas_deslocamento: [0.25, 0.45, 0.7, 0.35][(m + e + i) % 4],
            horas_espera: [0, 0.2, 0.45, 0.8, 0.35][(m * 2 + e + i) % 5], horas_retrabalho: correcao,
          });
        }
        if (i === 0) {
          const lancamento = addDays(dia, 1);
          seguranca.push({
            evento_campo_id: codigo("SC", seguranca.length + 1), agenda_id: visita.agenda_id,
            tipo: "Inspeção", data_referencia: dia, data_limite: dia,
            data_conclusao: (m + e) % 5 === 0 ? null : dia,
            responsavel: pessoas[0].nome_ficticio, descricao: "Verificação de registros de campo",
          });
          if ((m + e) % 3 === 0) {
            seguranca.push({
              evento_campo_id: codigo("SC", seguranca.length + 1), agenda_id: visita.agenda_id,
              tipo: "Ocorrência", data_referencia: lancamento, data_limite: null, data_conclusao: null,
              responsavel: pessoas[0].nome_ficticio, descricao: "Registro incompleto na inspeção demonstrativa",
            }, {
              evento_campo_id: codigo("SC", seguranca.length + 2), agenda_id: visita.agenda_id,
              tipo: "Ação corretiva", data_referencia: lancamento, data_limite: addDays(dia, 5),
              data_conclusao: (m + e) % 4 === 0 ? null : dataSeObservada(addDays(dia, 4)),
              responsavel: pessoas[0].nome_ficticio, descricao: "Revisar e registrar evidência da inspeção",
            });
          }
        }
        if (i === 3 && (m + e) % 3 !== 1) {
          const causa = causas[(m + e * 2) % causas.length];
          const chave = `${servico}|${causa}`;
          const dataAbertura = addDays(dia, 1);
          const dataCorrecao = (m + e) % 5 === 0 ? null : dataSeObservada(addDays(dia, 3 + m % 5));
          const dataVerificacao = dataCorrecao && (m + e) % 4 !== 0 ? dataSeObservada(addDays(dataCorrecao, 2)) : null;
          const ncId = codigo("NC", desvios.length + 1);
          desvios.push({
            nc_id: ncId, agenda_id: visita.agenda_id, nc_origem_id: ultimoDesvio.get(chave) ?? null,
            data_abertura: dataAbertura, causa, gravidade: ["Baixa", "Média", "Alta"][Math.floor((m + e) / 2) % 3],
            prazo: addDays(dataAbertura, 6), responsavel: pessoas[0].nome_ficticio,
            data_correcao: dataCorrecao, data_verificacao: dataVerificacao,
            eficacia: dataVerificacao ? ((m + e) % 7 === 0 ? "Ineficaz" : "Eficaz") : null,
          });
          ultimoDesvio.set(chave, ncId);
          if (dataCorrecao) {
            retrabalho.push({
              retrabalho_id: codigo("RCOR", retrabalho.length + 1), nc_id: ncId, data_correcao: dataCorrecao,
              horas_correcao: 1.5 + (m + e) % 6 * 0.75, custo_hora: 82 + e * 11,
              custo_material: 35 + (m + e * 13) % 6 * 42, custo_deslocamento: 39 + (m + e) % 4 * 25,
            });
          }
        }
      }
    }
  }

  const ambientes = [
    ["Recepção Vale Âmbar", "Semanal", "Manhã", 180, 4, [1]],
    ["Vestiário Vale Âmbar", "Três vezes por semana", "Tarde", 240, 4, [1, 3, 5]],
    ["Oficinas Ferrovila", "Semanal", "Manhã", 570, 1, [4]],
    ["Circulação Ferrovila", "Duas vezes por semana", "Noite", 360, 1, [2, 5]],
    ["Expedição Pátio Safira", "Semanal", "Tarde", 490, 11, [6]],
    ["Portaria Pátio Safira", "Duas vezes por semana", "Manhã", 115, 11, [1, 4]],
  ].map(([ambiente, frequencia, turno, area_m2, contrato, dias], i) => ({
    ambiente_id: codigo("AMB", i + 1), contrato_id: contratos[contrato].contrato_id,
    equipe_id: "EQ006", ambiente, frequencia, turno, area_m2, dias,
  }));
  const visitas = [];
  const reclamacoes = [];
  const ultimoMes = new Map();
  for (let dia = new Date(2027, 0, 1); dia <= periodEnd; dia = addDays(dia, 1)) {
    for (const [i, ambiente] of ambientes.entries()) {
      if (!ambiente.dias.includes(dia.getDay())) continue;
      const n = visitas.length;
      const perdida = i !== 0 && (n + i) % 9 === 0;
      const emergencia = !perdida && i !== 0 && (n + i * 2) % 11 === 0;
      const inspecionada = !perdida && (n + i) % 4 !== 1;
      const previstas = 5 + i;
      const executadas = perdida ? 0 : previstas - Number(i !== 0 && n % 8 === 0);
      const idVisita = codigo("LV", n + 1);
      const dataInspecao = inspecionada ? dataSeObservada(addDays(dia, n % 2)) : null;
      visitas.push({
        visita_id: idVisita, ambiente_id: ambiente.ambiente_id, data_prevista: dia,
        data_execucao: perdida ? null : dia, data_inspecao: dataInspecao,
        tarefas_previstas: previstas, tarefas_executadas: executadas,
        tarefas_inspecionadas: dataInspecao ? executadas : null,
        tarefas_aprovadas: dataInspecao ? executadas - Number(n % 5 === 0) : null,
        cobertura_emergencial: emergencia,
        turno_executado: perdida ? null : emergencia ? "Reserva no mesmo dia" : ambiente.turno,
      });
      const mesReclamacao = dia.getFullYear() * 12 + dia.getMonth();
      if (i === 0 && dia.getDate() <= 15 || (i !== 0 && n % 13 === 0 && ultimoMes.get(i) !== mesReclamacao)) {
        const dataReclamacao = dataSeObservada(addDays(dia, 1));
        if (dataReclamacao) {
          reclamacoes.push({
            reclamacao_id: codigo("RL", reclamacoes.length + 1), visita_id: idVisita, data_reclamacao: dataReclamacao,
            motivo: i === 0 ? "Marcas no piso" : ["Material em falta", "Área úmida", "Resíduo visível"][i % 3],
          });
          ultimoMes.set(i, mesReclamacao);
        }
      }
    }
  }

  const aceites = ordens.filter((os, i) => os.status === "Concluída" && i % 3 === 0).map((os, i) => {
    const concluida = os.data_conclusao;
    const aceita = os.data_aceite;
    const solicitada = os.aceite_status === "Correção solicitada";
    const vistoria = aceita ? new Date(Math.max(concluida, addDays(aceita, -1)))
      : solicitada || i % 2 === 0 ? dataSeObservada(addDays(concluida, 2)) : null;
    return {
      aceite_id: codigo("AC", i + 1), os_id: os.os_id, equipe_id: os.equipe_id,
      data_conclusao: concluida, data_vistoria: vistoria,
      data_solicitacao_correcao: solicitada && vistoria ? vistoria : null,
      data_correcao: solicitada && vistoria && i % 3 === 0 ? dataSeObservada(addDays(vistoria, 4)) : null,
      data_aceite: aceita, valor_faturavel: round2(os.receita_os),
    };
  });

  return {
    Agenda_Campo: agenda, Capacidade_Campo: capacidade, Requisitos_Campo: requisitos, Qualificacoes_Campo: qualificacoes,
    Horas_Campo: horas, Seguranca_Campo: seguranca, Nao_Conformidades: desvios, Retrabalho_Campo: retrabalho,
    Ambientes_Limpeza: ambientes.map(({ dias, ...ambiente }) => ambiente),
    Visitas_Limpeza: visitas, Reclamacoes_Limpeza: reclamacoes, Aceites_Campo: aceites,
  };
}
