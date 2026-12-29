// Cenários determinísticos da Parte 4. O construtor principal escreve e audita o Excel.
export function gerarDadosObras({ contratos, addDays, monthEnd, round2, periodEnd, mesesBase }) {
  const inicio = new Date(2027, 0, 4);
  const corte = new Date(2028, 3, 30);
  const dias = (a, b) => Math.round((a - b) / 86_400_000);
  const fracao = (data, de, ate) => Math.max(0, Math.min(1, (dias(data, de) + 1) / (dias(ate, de) + 1)));
  const equipes = [
    { equipe_id: "EQ009", equipe: "Obras Horizonte", especialidade: "Obra civil e montagem", gestor_ficticio: "Cecília Antunes", centro_custo: "CC-109", ativa: true },
    { equipe_id: "EQ010", equipe: "Obras Serra", especialidade: "Pintura industrial e engenharia", gestor_ficticio: "Murilo Brandão", centro_custo: "CC-110", ativa: true },
  ];
  const obras = [
    ["OB001", "Ampliação do Centro Logístico Vale do Cedro", "Vale do Cedro", contratos[16], equipes[0]],
    ["OB002", "Modernização da Planta Industrial Serra Clara", "Serra Clara", contratos[17], equipes[1]],
  ].map(([obraId, nome, unidade, contrato, equipe]) => ({
    obra_id: obraId, obra: nome, unidade, contrato_id: contrato.contrato_id,
    equipe_id: equipe.equipe_id, responsavel: equipe.gestor_ficticio, porte: "Grande",
    data_inicio: inicio, data_fim: periodEnd, data_corte: corte,
    valor_orcamento: contrato.valor_referencia, efetivo_minimo: 4,
  }));
  const ciclos = [
    { ciclo_id: "CA1", turma: "A", fase: 1, folga_1: "Quarta", folga_2: "Domingo", horas_por_dia: 8 },
    { ciclo_id: "CB1", turma: "B", fase: 1, folga_1: "Terça", folga_2: "Sábado", horas_por_dia: 8 },
    { ciclo_id: "CA2", turma: "A", fase: 2, folga_1: "Terça", folga_2: "Sábado", horas_por_dia: 8 },
    { ciclo_id: "CB2", turma: "B", fase: 2, folga_1: "Quarta", folga_2: "Domingo", horas_por_dia: 8 },
  ];
  const nomes = [
    "Cecília Antunes", "Jorge Meireles", "Amanda Neris", "Ítalo Cabral",
    "Vera Passos", "Gilberto Farias", "Lara Teixeira", "André Teles",
    "Murilo Brandão", "Sérgio Dantas", "Débora Sampaio", "Nilo Rocha",
    "Marisa Valverde", "Luís Padilha", "Bianca Barros", "Enzo Silveira",
  ];
  const funcoes = ["Encarregado(a)", "Técnico(a) de obra", "Oficial de obra", "Auxiliar de obra"];
  const membros = nomes.map((nome, indice) => ({
    membro_id: `MOB${String(indice + 1).padStart(3, "0")}`,
    obra_id: obras[Math.floor(indice / 8)].obra_id,
    nome_ficticio: nome, cargo: null, data_admissao: null, turma: indice % 8 < 4 ? "A" : "B", funcao: funcoes[indice % 4],
  }));
  const fases = [
    ["Mobilização", 0, 34, 0.08],
    ["Fundações", 35, 139, 0.22],
    ["Estrutura", 140, 258, 0.27],
    ["Instalações prediais", 259, 356, 0.20],
    ["Pintura e acabamento", 357, 485, 0.18],
    ["Entrega e aceite", 486, 513, 0.05],
  ];
  const etapas = [];
  const acompanhamento = [];
  const medicoes = [];
  const pintura = [];
  const diario = [];
  const aditivos = [];
  const documentos = [];
  for (const [i, obra] of obras.entries()) {
    for (const [j, [etapa, de, ate, peso]] of fases.entries()) {
      const etapaId = `${obra.obra_id}-E${j + 1}`;
      const atraso = [0, 4 + i, 10 + i * 4, 14 + i * 6, 18 + i * 7, 18 + i * 7][j];
      const inicioPrevisto = addDays(inicio, de + (j === 0 ? 0 : atraso));
      const fimPrevisto = addDays(inicio, ate + atraso);
      const fimExecutado = fimPrevisto <= corte ? addDays(fimPrevisto, j ? -1 : 0) : null;
      const orcamento = round2(obra.valor_orcamento * peso);
      etapas.push({
        etapa_id: etapaId, obra_id: obra.obra_id, etapa, ordem: j + 1,
        predecessora_id: j ? `${obra.obra_id}-E${j}` : null, marco_contratual: [2, 5].includes(j),
        data_inicio_base: addDays(inicio, de), data_fim_base: addDays(inicio, ate),
        data_inicio_previsao: inicioPrevisto, data_fim_previsao: fimPrevisto,
        data_inicio_real: inicioPrevisto <= corte ? inicioPrevisto : null, data_fim_real: fimExecutado,
        peso_pct: peso, valor_orcado: orcamento,
      });
      for (let m = 0; m < mesesBase; m++) {
        const data = monthEnd(m);
        const plano = fracao(data, addDays(inicio, de), addDays(inicio, ate));
        const fisico = fracao(data, inicioPrevisto, fimExecutado ?? fimPrevisto);
        const registrado = data <= corte;
        const realizado = round2(orcamento * fisico * (0.94 + 0.045 * ((j + i) % 4)));
        const pctPedido = [0.08, 0.26, 0.44, 0.78, 1, 1][Math.min(5, Math.floor(fisico * 5))];
        const pedidos = round2(orcamento * 0.37 * pctPedido);
        const apropriado = Math.min(realizado, round2(pedidos * fisico));
        const restante = Math.max(pedidos - apropriado,
          round2((1 - fisico) * orcamento * (1 + 0.018 * (m - 7) * ((j % 3) - 1))));
        acompanhamento.push({
          acompanhamento_id: `${etapaId}-M${m + 1}`, etapa_id: etapaId,
          data_referencia: data, fisico_planejado_pct: plano,
          fisico_realizado_pct: registrado ? fisico : null,
          custo_incorrido: registrado ? realizado : null,
          valor_pedidos: registrado ? pedidos : null,
          valor_pedidos_apropriado: registrado ? apropriado : null,
          estimativa_conclusao: registrado ? round2(restante) : null,
        });
        if (registrado && j > 0 && data >= inicioPrevisto) {
          const unidade = ["", "m³", "t", "ponto", "m²", "un"][j];
          const contratado = [0, 150, 84, 130, 4200, 12][j] * (i + 1);
          const executado = round2(contratado * fisico);
          const medido = round2(executado * (fisico === 1 && data > addDays(fimPrevisto, 40) ? 1 : 0.94));
          const aprovado = round2(medido * (medido === contratado ? 1 : 0.93));
          const faturado = round2(aprovado * (aprovado === contratado ? 1 : 0.83));
          medicoes.push({
            medicao_id: `${etapaId}-M${m + 1}`, etapa_id: etapaId, data_referencia: data,
            item: etapa, unidade, valor_unitario: round2(orcamento / contratado),
            qtd_contratada: contratado, qtd_executada: executado, qtd_medida: medido,
            qtd_aprovada: aprovado, qtd_faturada: faturado,
          });
        }
      }
      const codigo = `ENG-${obra.obra_id}-${j + 1}`;
      for (const revisao of [0, 1, 2]) {
        const emitida = addDays(inicio, Math.max(0, de - 46) + 17 * revisao);
        documentos.push({
          revisao_id: `${codigo}-R${revisao}`, etapa_id: etapaId, documento_codigo: codigo,
          tipo_documento: ["Desenho", "Memorial", "Especificação"][j % 3], revisao,
          data_emissao: emitida, data_aprovacao: revisao === 2 ? null : addDays(emitida, 4),
          data_vinculo: revisao === j % 2 ? addDays(inicioPrevisto, 2) : null,
          responsavel: obra.responsavel,
        });
      }
      if (j >= 1 && j <= 4) {
        const situacao = ["Aprovado", "Em análise", "Rejeitado", "Em análise"][j - 1];
        aditivos.push({
          aditivo_id: `${obra.obra_id}-AD${j}`, etapa_id: etapaId, data_solicitacao: addDays(inicioPrevisto, 10),
          escopo: ["Reforço de base", "Suportes extras", "Mudança de ponto", "Proteção adicional"][j - 1],
          valor_estimado: orcamento * 0.10, impacto_dias: 2 + j * (i + 1), situacao,
          data_decisao: situacao === "Em análise" ? null : addDays(inicioPrevisto, 26),
          data_execucao: situacao === "Rejeitado" ? null : addDays(inicioPrevisto, 20),
          valor_executado: situacao === "Rejeitado" ? 0 : orcamento * 0.04,
        });
      }
    }
    for (let p = 0; p < 12; p++) {
      const cond = p % 3;
      const area = 260 + (p % 4) * 48 + i * 66;
      const demaos = [2, 3, 2][cond];
      const modo = cond === 2 ? "Sistema completo" : "Por demão";
      const rendimento = [10, 9, 4.5][cond];
      const perda = [0.08, 0.13, 0.09][cond];
      const consumo = area * (modo === "Por demão" ? demaos : 1) / rendimento * (1 + perda);
      pintura.push({
        pintura_id: `${obra.obra_id}-PT${p + 1}`, etapa_id: `${obra.obra_id}-E5`,
        data_execucao: addDays(inicio, 386 + i * 4 + p * 6), frente: `Setor ${String.fromCharCode(65 + p)}`,
        superficie: ["Alvenaria", "Aço", "Concreto"][cond],
        preparacao: ["Selador", "Jateamento", "Lixamento"][cond],
        faixa_altura: ["Até 3 m", "Acima de 3 m", "Até 3 m"][cond],
        demaos, produto: ["Acrílico industrial", "Epóxi", "Sistema PU"][cond],
        modo_rendimento: modo, rendimento_m2_l: rendimento, perda_pct: perda, area_aplicada_m2: area,
        area_aceita_m2: round2(area * (0.91 + (p % 5) * 0.02)), horas_equipe: 9 + p % 6 + i,
        litros_consumidos: round2(consumo * (0.86 + ((p + i) % 6) * 0.057)),
      });
    }
    const diasSemana = ["Domingo", "Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado"];
    for (let dia = 0; dia <= dias(corte, inicio); dia++) {
      const data = addDays(inicio, dia);
      const etapa = etapas.find((e) => e.obra_id === obra.obra_id && data <= e.data_fim_previsao);
      const diaNome = diasSemana[data.getDay()];
      const folga = ciclos.some((c) => c.fase === Math.floor(dia / 7) % 2 + 1 && [c.folga_1, c.folga_2].includes(diaNome));
      const parada = (dia + i * 3) % 19 === 9;
      diario.push({
        diario_id: `${obra.obra_id}-D${dia + 1}`, obra_id: obra.obra_id, etapa_id: etapa.etapa_id, data,
        efetivo_registrado: (folga ? 4 : 8) + ((dia + i) % 31 === 0 && !folga ? -1 : 0),
        clima: parada ? "Chuva forte" : (dia % 4 === 0 ? "Nublado" : "Tempo firme"),
        servico: parada ? "Remanejamento para área interna" : etapa.etapa,
        entrega: dia % 10 === 0 ? "Material recebido" : "Sem entrega",
        frente_parada: parada, impedimento: parada ? "Frente externa parada por chuva" : null,
        evidencia_id: i === 0 && dia === dias(corte, inicio) ? "FOTO-OB001" : null,
      });
    }
  }
  return {
    equipes,
    abas: {
      Obras: obras, Membros_Obras: membros, Ciclos_Obra: ciclos, Etapas_Obras: etapas,
      Acompanhamento_Obras: acompanhamento, Medicoes_Obras: medicoes, Pintura_Obras: pintura,
      Diario_Obras: diario, Aditivos_Obras: aditivos, Documentos_Obras: documentos,
    },
  };
}
