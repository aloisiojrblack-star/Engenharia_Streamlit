// Cenários determinísticos de frota sem operador e suporte de TI.
export function gerarDadosLocacaoTI({ contratos, addDays, monthStart, monthEnd, round2, periodEnd, mesesBase }) {
  const codigo = (prefixo, linhas) => `${prefixo}${String(linhas.length + 1).padStart(5, "0")}`;
  const fimObservado = addDays(periodEnd, 1);
  const observado = (data) => data && data < fimObservado ? data : null;
  const minutos = (data, quantidade) => new Date(data.getTime() + quantidade * 60_000);
  const comHorario = (data, hora, minuto = 0) => new Date(
    data.getFullYear(), data.getMonth(), data.getDate(), hora, minuto,
  );
  // A planilha grava o horário de parede. O exportador serializa Date por UTC.
  const horariosExcel = (linhas) => linhas.map((linha) => Object.fromEntries(
    Object.entries(linha).map(([campo, valor]) => [campo, campo.startsWith("data_") && valor
      ? new Date(Date.UTC(valor.getFullYear(), valor.getMonth(), valor.getDate(), valor.getHours(), valor.getMinutes()))
      : valor]),
  ));
  const frota = [
    ["Plataforma tesoura de 10 m", "Elevação", 420, 2300],
    ["Gerador trifásico de 80 kVA", "Energia", 525, 2980],
    ["Compressor de 175 pcm", "Ar comprimido", 315, 1860],
    ["Empilhadeira elétrica de 2,5 t", "Movimentação", 635, 3520],
    ["Plataforma articulada de 16 m", "Elevação", 740, 4430],
    ["Gerador silenciado de 150 kVA", "Energia", 690, 3900],
    ["Torre de iluminação LED", "Energia", 260, 1250],
    ["Compactador reversível", "Compactação", 235, 1190],
    ["Talha elétrica de 3 t", "Movimentação", 175, 890],
    ["Bomba submersível de 4 pol.", "Bombeamento", 285, 1460],
    ["Compressor elétrico de 90 pcm", "Ar comprimido", 215, 1020],
    ["Transpaleteira elétrica", "Movimentação", 245, 1275],
  ].map(([equipamento, familia, valor_diaria, valor_depreciacao_mensal], i) => ({
    frota_id: `FL${String(i + 1).padStart(3, "0")}`, equipamento, familia,
    base_operacional: i % 2 === 0 ? "Pátio Horizonte" : "Pátio Serra Clara",
    data_entrada_frota: monthStart(i >= 10 ? 2 : 0), valor_diaria, valor_depreciacao_mensal,
  }));
  const reservas = [];
  const paradas = [];
  const vistorias = [];

  function reservar(equipamento, contrato, registrada, confirmada, preparo, entrega, inicio, fim, liberacao, variacao) {
    const linha = {
      locacao_id: codigo("LO", reservas), frota_id: equipamento.frota_id, contrato_id: contrato.contrato_id,
      data_solicitacao: registrada, data_confirmacao: confirmada, data_preparo: preparo, data_entrega: entrega,
      data_inicio_locacao: inicio, data_fim_locacao: fim, data_liberacao: liberacao,
      valor_diaria_contratada: round2(equipamento.valor_diaria * (0.90 + variacao % 4 * 0.04)),
      valor_logistica_ida: 180 + variacao % 6 * 25, valor_logistica_volta: 155 + variacao % 5 * 28,
    };
    reservas.push(linha);
    return linha;
  }

  for (const [i, equipamento] of frota.entries()) {
    for (let m = i >= 10 ? 2 : 0; m < mesesBase; m++) {
      const mes = monthStart(m);
      const prolongada = (m + i * 3) % 23 === 11;
      if (prolongada || (m + i) % 3 === 0) {
        const inicio = addDays(mes, 1);
        paradas.push({
          parada_frota_id: codigo("PF", paradas), frota_id: equipamento.frota_id,
          data_registro: addDays(inicio, -1), data_inicio: inicio,
          data_fim: addDays(mes, prolongada ? 25 : 5),
          motivo: prolongada ? "Revisão corretiva prolongada" : "Preventiva programada",
          valor_manutencao: prolongada ? 4300 + i * 115 : 490 + i * 44,
        });
      }
      if (prolongada || (m + i) % 7 === 0) continue;
      const v = m * 3 + i;
      const inicio = addDays(mes, 9 + (m + i) % 4);
      const fim = addDays(inicio, 5 + (m * 2 + i) % 8);
      const confirmacao = addDays(inicio, -6);
      const locacao = reservar(
        equipamento, contratos[(m * 3 + i) % contratos.length],
        addDays(inicio, -8), confirmacao, addDays(inicio, -3), addDays(inicio, -1), inicio, fim, addDays(fim, 1), v,
      );
      if ((m + i * 2) % 7 === 2 && m % 3 === 2) {
        reservar(equipamento, contratos[(m + i + 3) % contratos.length], addDays(inicio, -4),
          null, addDays(fim, -2), fim, addDays(fim, 1), addDays(fim, 6), addDays(fim, 8), v + 1);
      }
      if (locacao.data_liberacao > periodEnd) continue;
      const avaria = v % 5 === 0 || v % 7 === 0;
      const unidadeFaltando = v % 7 === 0 ? 1 : 0;
      const horaSaida = i * 930 + m * 104 + v % 26;
      const decisao = avaria && v % 4 !== 0 ? observado(addDays(locacao.data_liberacao, 3 + v % 4)) : null;
      vistorias.push({
        vistoria_frota_id: codigo("VF", vistorias), locacao_id: locacao.locacao_id,
        data_vistoria: locacao.data_liberacao, condicao_saida: "Operacional",
        condicao_retorno: avaria ? "Com avaria" : "Operacional",
        acessorios_saida: 4 + i % 3, acessorios_retorno: 4 + i % 3 - unidadeFaltando,
        horimetro_saida: horaSaida, horimetro_retorno: horaSaida + 8 + v % 47,
        evidencia: avaria ? `Ficha fictícia ${locacao.locacao_id}: ${unidadeFaltando ? "acessório ausente" : "resguardo externo danificado"}` : null,
        valor_avaria_estimado: avaria ? 320 + v % 12 * 110 : 0,
        data_decisao: decisao, decisao_avaria: decisao ? (v % 3 === 0 ? "Rejeitada" : "Aprovada") : null,
      });
    }
  }
  // Situações diferentes no último dia histórico, com compromissos planejados para o próximo mês.
  for (const [i, inicioRelativo] of [[1, 4], [2, -1], [3, 1]]) {
    const inicio = addDays(periodEnd, inicioRelativo);
    reservar(frota[i], contratos[i + 2], addDays(periodEnd, -8), addDays(periodEnd, -5),
      addDays(periodEnd, i === 2 ? -3 : -1), addDays(inicio, -1), inicio,
      addDays(inicio, 7), addDays(inicio, 9), i + 44);
  }
  const proximoMes = monthStart(mesesBase);
  reservar(frota[0], contratos[6], addDays(periodEnd, -4), addDays(periodEnd, -2),
    addDays(proximoMes, 8), addDays(proximoMes, 10), addDays(proximoMes, 11), addDays(proximoMes, 19), addDays(proximoMes, 21), 51);
  paradas.push({
    parada_frota_id: codigo("PF", paradas), frota_id: frota[4].frota_id,
    data_registro: addDays(periodEnd, -5), data_inicio: addDays(periodEnd, -2), data_fim: addDays(periodEnd, 6),
    motivo: "Inspeção preventiva do sistema de elevação", valor_manutencao: 2850,
  });

  const regras = [];
  const excecoes = [];
  const ativos = [];
  const chamados = [];
  const pausas = [];
  const franquias = [];
  const atendimentos = [];
  for (let c = 0; c < 7; c++) {
    const contrato = contratos[(c * 5 + 1) % contratos.length];
    const integral = c % 3 === 0;
    const regra = {
      sla_ti_id: codigo("SL", regras), contrato_id: contrato.contrato_id, calendario: integral ? "24x7" : "Segunda a sexta",
      hora_inicio: integral ? 0 : c % 2 === 0 ? 8 : 9, hora_fim: integral ? 24 : 18,
      meta_resposta_min: integral ? 120 : 180 + c % 2 * 60,
      meta_resolucao_min: integral ? 720 : 600 + c % 3 * 120,
      permite_pausa_cliente: c % 4 !== 1, limite_alerta_pct: 0.80, dias_janela_reabertura: 7 + c % 2 * 3,
    };
    regras.push(regra);
    if (!integral) {
      for (const m of [2, 6, 11, 14, 17]) {
        excecoes.push({
          excecao_sla_id: codigo("EX", excecoes), sla_ti_id: regra.sla_ti_id,
          data_excecao: addDays(monthStart(m), 7 + c), motivo: "Janela não trabalhada do contrato fictício",
        });
      }
    }
    const ativosContrato = [
      ["Servidor de arquivos", "Arquivos", "Sede"], ["Gateway de rede", "Rede interna", "Unidade Norte"],
      ["Estação de engenharia", "CAD", "Unidade Sul"], ["Nó de autenticação", "Identidade", "Sede"],
    ].map(([ativo, sistema, unidade], i) => ({
      ativo_ti_id: `AT${String(c * 4 + i + 1).padStart(5, "0")}`, sla_ti_id: regra.sla_ti_id, ativo, sistema, unidade,
    }));
    ativos.push(...ativosContrato);
    for (let m = 0; m < mesesBase; m++) {
      const mes = monthStart(m);
      let saldoMes = 0;
      const franquia = {
        franquia_ti_id: codigo("FR", franquias), sla_ti_id: regra.sla_ti_id, competencia: mes,
        minutos_contratados: (15 + c * 2 + m % 4) * 60,
      };
      franquias.push(franquia);
      for (let q = 0; q < 9; q++) {
        const v = m * 3 + c * 5 + q;
        const dia = q === 8 ? monthEnd(m) : addDays(mes, 1 + q * 3);
        const alertaNoFechamento = c === 0 && (m === 17 || m === mesesBase - 1) && q === 8;
        const abertura = alertaNoFechamento ? comHorario(dia, 22, 15)
          : comHorario(dia, 8 + (q * 2 + c) % 13, (m + q) % 2 * 30);
        const incidente = q % 3 !== 2;
        const ativo = ativosContrato[q < 2 ? c % 4 : v % 4];
        const critico = incidente && (v % 4 === 0 || q === 0);
        const contato = minutos(abertura, [25, 95, 155, 275, 490, 1100][v % 6]);
        const elegivel = (q + c) % 4 !== 0 && !critico;
        const imediato = elegivel && v % 3 !== 1;
        const resolucao = imediato ? contato : minutos(contato, [150, 370, 540, 1140, 1500, 4200][v % 6]);
        const reabertura = imediato && (v % 8 === 1 || q === 4) ? observado(minutos(resolucao, (48 + v % 7 * 31) * 60)) : null;
        const definitiva = reabertura ? observado(minutos(reabertura, 345 + v % 7 * 90)) : null;
        const chamado = {
          chamado_id: codigo("TI", chamados), ativo_ti_id: ativo.ativo_ti_id,
          natureza: incidente ? "Incidente" : "Solicitação",
          categoria: incidente ? ["Falha de autenticação", "Perda de conectividade", "Erro de sincronização"][q < 2 ? c % 3 : v % 3]
            : ["Acesso e permissões", "Configuração de estação", "Orientação de uso"][v % 3],
          impacto: critico ? "Interrupção" : incidente ? "Degradação" : "Rotina",
          usuarios_afetados: incidente ? 2 + v * 13 % 39 : 1,
          data_abertura: abertura, data_primeira_resposta: observado(contato), data_resolucao_inicial: observado(resolucao),
          data_reabertura: reabertura, data_resolucao_final: definitiva,
          elegivel_primeiro_contato: elegivel,
          data_inicio_indisponibilidade: critico ? abertura : null,
          data_restabelecimento: critico ? observado(minutos(abertura, 95 + v % 8 * 67)) : null,
        };
        chamados.push(chamado);
        if (!imediato && contato < fimObservado && (q + m) % 4 === 0) {
          const fim = new Date(Math.min(resolucao.getTime(), minutos(contato, 110 + v % 6 * 55).getTime()));
          const autorizada = regra.permite_pausa_cliente && v % 5 !== 0;
          pausas.push({
            pausa_ti_id: codigo("PA", pausas), chamado_id: chamado.chamado_id,
            data_inicio_pausa: minutos(contato, 15), data_fim_pausa: observado(fim),
            motivo: autorizada ? "Aguardando retorno do cliente" : "Fila interna",
            autorizada,
          });
        }
        const dataAtendimento = observado(minutos(abertura, 45 + v % 4 * 22));
        if (!dataAtendimento) continue;
        const tempo = 65 + v % 6 * 38 + (critico ? 110 : 0);
        const competencia = new Date(dataAtendimento.getFullYear(), dataAtendimento.getMonth(), 1);
        if (competencia.getTime() === mes.getTime()) saldoMes += tempo;
        const aprovacao = saldoMes > franquia.minutos_contratados && v % 3 === 0
          ? observado(addDays(dataAtendimento, 3 + v % 4)) : null;
        atendimentos.push({
          atendimento_ti_id: codigo("AN", atendimentos), chamado_id: chamado.chamado_id,
          data_atendimento: dataAtendimento, minutos_registrados: tempo, data_aprovacao_excedente: aprovacao,
        });
      }
    }
  }
  return {
    Frota_Locacao: frota, Reservas_Locacao: reservas, Paradas_Frota: paradas, Vistorias_Locacao: vistorias,
    Contratos_SLA_TI: regras, Excecoes_SLA_TI: excecoes, Ativos_Suporte_TI: ativos, Chamados_TI: horariosExcel(chamados),
    Pausas_Chamados_TI: horariosExcel(pausas), Franquias_Suporte_TI: franquias, Atendimentos_TI: horariosExcel(atendimentos),
  };
}
