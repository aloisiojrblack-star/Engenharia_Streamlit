// Dados sintéticos e determinísticos da Parte 6, separados das bases operacionais.
export function gerarDadosComerciais({ contratos, instalacoes, addDays, monthStart, round2, periodEnd, mesesBase }) {
  const codigo = (prefixo, n) => `${prefixo}${String(n).padStart(4, "0")}`;
  const observada = (data) => data <= periodEnd ? data : null;
  const dividir = (valor, total) => {
    const centavos = Math.round(valor * 100);
    const parcela = Math.floor(centavos / total);
    return Array.from({ length: total }, (_, i) => (parcela + Number(i < centavos % total)) / 100);
  };
  const clientes = contratos.map((contrato, i) => ({
    cliente_id: codigo("CL", i + 1), contrato_referencia_id: contrato.contrato_id,
    cliente_ficticio: contrato.cliente_ficticio, segmento: contrato.segmento,
  }));
  const fabricantes = [
    ["Metalnova Parafusos", "Máquinas", "Faturamento"],
    ["Vetor Âmbar Industrial", "Equipamentos", "Recebimento"],
    ["Estaleiro Baía Violeta", "Embarcações", "Recebimento"],
    ["Aeronáutica Serra Nívea", "Aeronaves", "Faturamento"],
  ].map(([fabricante, categoria_bem, evento_comissao], i) => ({
    representada_id: codigo("REP", i + 1), fabricante, categoria_bem, evento_comissao,
  }));
  const probabilidades = [["Prospecção", 0.15], ["Qualificação", 0.35], ["Proposta", 0.60], ["Negociação", 0.80]]
    .map(([etapa, probabilidade_pct]) => ({ etapa, probabilidade_pct }));
  const modalidades = ["Serviços", "Serviços", "Representação", "Venda própria", "Intermediação", "Representação"];
  const atividades = ["Manutenção industrial", "Instalações elétricas", "Pintura industrial", "Engenharia de campo"];
  const perdas = ["Preço", "Prazo incompatível", "Escopo revisado", "Concorrência"];
  const oportunidades = [];
  const orcamentos = [];
  const itens = [];
  const execucoes = [];
  const parcelas = [];
  const intermediados = [];
  const carteira = [];
  for (let m = 0; m < mesesBase; m++) {
    for (let i = 0; i < 12; i++) {
      const n = oportunidades.length + 1;
      const id = codigo("OP", n);
      const cliente = clientes[(m * 5 + i * 7) % clientes.length];
      const modalidade = modalidades[i % modalidades.length];
      const atividade = modalidade === "Serviços" ? atividades[(m + i) % atividades.length] :
        modalidade === "Representação" ? "Representação comercial" :
        modalidade === "Intermediação" ? "Intermediação de serviços" : "Comércio de ferragens e ferramentas";
      const aberta = addDays(monthStart(m), 2 + i);
      const destino = (m * 3 + i * 7) % 10;
      const abertaAteCorte = destino >= 7;
      const estagio = abertaAteCorte ? (m + i) % 4 : 3;
      const qualificada = estagio >= 1 ? observada(addDays(aberta, 4)) : null;
      const enviada = estagio >= 2 ? observada(addDays(aberta, 9)) : null;
      const negociada = estagio >= 3 ? observada(addDays(aberta, 15)) : null;
      const decisao = abertaAteCorte ? null : observada(addDays(aberta, 24 + (m + i) % 46));
      const resultado = decisao ? destino <= 3 ? "Ganha" : "Perdida" : null;
      const prevista = addDays(aberta, 34 + (m * 4 + i * 3) % 70);
      const representada = modalidade === "Representação" ? fabricantes[(m + Math.floor(i / 3)) % fabricantes.length] : null;
      const taxa = representada ? round2(0.04 + (m + i) % 4 * 0.01) : null;
      let valorNegocio = modalidade === "Venda própria" ? 5200 + (m * 971 + i * 313) % 29400 :
        modalidade === "Intermediação" ? 20000 + (m * 2957 + i * 241) % 128000 :
        145000 + ((m * 41377 + i * 49831) % 915000) * (representada?.categoria_bem === "Aeronaves" ? 4 : 1);
      let receitaPrevista = modalidade === "Representação" ? round2(valorNegocio * taxa) : valorNegocio;

      if (modalidade === "Serviços") {
        const orcamentoId = codigo("ORC", orcamentos.length + 1);
        const linhas = [
          ["Mão de obra", "Técnico de campo", "h", 40 + (m * 7 + i * 3) % 91, 95 + i % 4 * 10],
          ["Mão de obra", "Engenharia", "h", 13 + (m + i * 4) % 40, 164 + i % 4 * 17],
          ["Materiais", "Insumos de serviço", "kg", 45 + (m * 11 + i * 17) % 125, 26 + m % 5 * 6],
          ["Equipamentos", "Equipamento de apoio", "diária", 4 + (m + i) % 8, 235 + m % 4 * 89],
          ["Terceiros", "Apoio contratado", "serviço", 1 + i % 2, 840 + m % 6 * 190],
          ["Deslocamento", "Viagens de campo", "viagem", 2 + (m + i) % 7, 160 + i % 5 * 48],
        ];
        const custo = linhas.reduce((total, linha) => total + linha[3] * linha[4], 0);
        const desconto = [0, 0.03, 0.05, 0.08][(m + i) % 4];
        const valorBruto = round2(custo / (0.72 + (m + i) % 5 * 0.023));
        valorNegocio = receitaPrevista = round2(valorBruto * (1 - desconto));
        orcamentos.push({
          orcamento_id: orcamentoId, oportunidade_id: id, data_orcamento: aberta,
          valor_bruto: valorBruto, desconto_pct: desconto, parcelas: 1 + (m + i) % 4, dias_primeira_parcela: [15, 30, 45][i % 3],
        });
        for (const [categoria, item, unidade, quantidade, custo_unitario] of linhas) {
          itens.push({
            item_orcamento_id: codigo("ITC", itens.length + 1), orcamento_id: orcamentoId,
            categoria, item, unidade, quantidade, custo_unitario,
          });
        }
        const executada = resultado === "Ganha" ? observada(addDays(decisao, 20 + i * 3)) : null;
        if (executada) {
          const horas = linhas[0][3] + linhas[1][3];
          const kg = linhas[2][3];
          const viagens = linhas[5][3];
          execucoes.push({
            execucao_proposta_id: codigo("EPC", execucoes.length + 1), orcamento_id: orcamentoId, data_medicao: executada,
            horas_realizadas: round2(horas * (0.87 + (m + i * 2) % 8 * 0.055)),
            material_kg_real: round2(kg * (0.94 + (m + i) % 6 * 0.044)),
            viagens_realizadas: Math.max(1, viagens + (m + i) % 5 - 1),
            custo_real: round2(custo * (0.97 + (m + i * 3) % 9 * 0.028)),
          });
        }
      }

      if (modalidade === "Intermediação") {
        receitaPrevista = round2(valorNegocio * (0.05 + m % 4 * 0.01));
        const concluida = resultado === "Ganha" ? observada(addDays(decisao, 9 + i)) : null;
        const recebida = concluida && (m + i) % 3 !== 0 ? observada(addDays(concluida, 12 + i)) : null;
        intermediados.push({
          intermediacao_id: codigo("INT", intermediados.length + 1), oportunidade_id: id,
          prestador_ficticio: ["Serviços Vale de Vidro", "Oficina Planalto Íris", "Instaladora Nascente Lótus"][(m + i) % 3],
          objeto: ["Instalação programada", "Vistoria técnica", "Serviço civil de apoio"][m % 3],
          valor_honorario: receitaPrevista, data_conclusao: concluida, data_recebimento: recebida,
          valor_recebido: recebida ? round2(receitaPrevista * ((m + i) % 4 === 0 ? 0.6 : 1)) : 0,
        });
      }

      if (resultado === "Ganha" && representada) {
        const bases = dividir(valorNegocio, 2 + (m + i) % 2);
        let baseAcumulada = 0;
        for (const [p, base] of bases.entries()) {
          const anterior = round2(baseAcumulada * taxa);
          baseAcumulada = round2(baseAcumulada + base);
          const comissaoParcela = round2(round2(baseAcumulada * taxa) - anterior);
          const previstaParcela = addDays(decisao, 14 + p * 28);
          const faturada = observada(addDays(previstaParcela, (m + i + p) % 4 - 2));
          const recebida = faturada && (m + i + p) % 5 !== 0 ? observada(addDays(faturada, 14 + p * 5)) : null;
          const evento = representada.evento_comissao === "Faturamento" ? faturada : recebida;
          const paga = evento && (m + i + p) % 4 !== 0 ? observada(addDays(evento, 9 + (m % 8))) : null;
          parcelas.push({
            parcela_comissao_id: codigo("PC", parcelas.length + 1), oportunidade_id: id, parcela: p + 1,
            valor_base: base, data_prevista: previstaParcela, data_faturamento: faturada, data_recebimento: recebida,
            data_pagamento_comissao: paga, valor_pago: paga ? round2(comissaoParcela * ((m + p) % 3 === 0 ? 0.5 : 1)) : 0,
          });
        }
      }

      if (resultado === "Ganha") {
        // O valor da carteira é apenas a receita da empresa, inclusive na representação.
        for (const [p, valor] of dividir(receitaPrevista, 2).entries()) {
          const programada = addDays(decisao, 25 + p * 37);
          carteira.push({
            carteira_id: codigo("CRT", carteira.length + 1), oportunidade_id: id, parcela: p + 1,
            data_programada: programada, valor_carteira: valor,
            data_faturamento: (m + i + p) % 7 !== 0 ? observada(addDays(programada, 2 + p)) : null,
          });
        }
      }

      oportunidades.push({
        oportunidade_id: id, cliente_id: cliente.cliente_id, modalidade, atividade,
        representada_id: representada?.representada_id ?? null,
        data_abertura: aberta, data_qualificacao: qualificada, data_envio_proposta: enviada, data_negociacao: negociada,
        data_fechamento_previsto: prevista, data_decisao: decisao, resultado,
        motivo_perda: resultado === "Perdida" ? perdas[(m + i * 3) % perdas.length] : null,
        valor_negocio: valorNegocio, valor_receita_empresa: receitaPrevista, taxa_comissao_pct: taxa,
      });
    }
  }

  const renovacoes = contratos.filter((contrato) => contrato.tipo_contrato === "Mensal recorrente").flatMap((contrato, i) =>
    [0, 1].map((ciclo) => {
      const vencimento = addDays(monthStart(4 + i + ciclo * 7), 12 + i);
      const aviso = [30, 45, 60][i % 3];
      return {
        renovacao_id: codigo("REN", i * 2 + ciclo + 1), contrato_id: contrato.contrato_id, ciclo: ciclo + 1,
        data_vencimento_ciclo: vencimento, dias_aviso: aviso, valor_receita_mensal: round2(contrato.valor_referencia / 30),
        margem_referencia_pct: contrato.margem_meta_pct,
        data_contato: (i + ciclo) % 3 === 0 ? addDays(vencimento, -aviso - 4) : null,
      };
    }),
  );
  const clientePorContrato = new Map(clientes.map((c) => [c.contrato_referencia_id, c.cliente_id]));
  const coberturas = [];
  for (const [i, instalacao] of instalacoes.filter((linha) => linha.data_fim_real).entries()) {
    if (i % 2 !== 0) continue;
    coberturas.push({
      cobertura_id: codigo("COB", coberturas.length + 1), cliente_id: clientePorContrato.get(instalacao.contrato_id),
      ativo_id: instalacao.ativo_id, tipo_cobertura: "Manutenção",
      data_inicio: addDays(instalacao.data_fim_real, 4), data_fim: new Date(2028, 11, 31),
      referencia: `Cobertura demonstrativa ${instalacao.instalacao_id}`,
    });
  }
  for (const [i, cliente] of clientes.entries()) {
    if (i % 3 === 1) continue;
    coberturas.push({
      cobertura_id: codigo("COB", coberturas.length + 1), cliente_id: cliente.cliente_id, ativo_id: null,
      tipo_cobertura: "Locação", data_inicio: monthStart(i % 5), data_fim: new Date(2028, 11, 31),
      referencia: `Locação técnica ${cliente.cliente_id}`,
    });
    if (i % 3 === 2) {
      coberturas.push({
        cobertura_id: codigo("COB", coberturas.length + 1), cliente_id: cliente.cliente_id, ativo_id: null,
        tipo_cobertura: "Suporte", data_inicio: monthStart(10), data_fim: new Date(2028, 11, 31),
        referencia: `Suporte recorrente ${cliente.cliente_id}`,
      });
    }
  }
  return {
    Clientes_Comerciais: clientes, Representadas: fabricantes, Probabilidades_Funil: probabilidades,
    Oportunidades_Comerciais: oportunidades, Orcamentos_Comerciais: orcamentos, Itens_Orcamentos: itens,
    Execucao_Propostas: execucoes, Parcelas_Comissao: parcelas, Negocios_Intermediados: intermediados,
    Ciclos_Renovacao: renovacoes, Coberturas_Comerciais: coberturas, Carteira_Comercial: carteira,
  };
}
