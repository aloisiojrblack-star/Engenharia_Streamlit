// Fatos financeiros sintéticos. Competência, faturamento e caixa têm chaves próprias.
export function gerarDadosFinancas({
  ordens, contratos, compras, folha, dadosComerciais, dadosEstoque, dadosLocacaoTI,
  addDays, monthStart, monthEnd, periodEnd, mesesBase, round2,
}) {
  const id = (prefixo, linhas) => `${prefixo}${String(linhas.length + 1).padStart(5, "0")}`;
  const observada = (data) => data && data <= periodEnd ? data : null;
  const mesDe = (data) => (data.getFullYear() - 2027) * 12 + data.getMonth();
  const valores = ["custo_materiais", "custo_mao_obra", "custo_terceiros", "custo_logistica", "despesa_variavel"];
  const itens = [];
  const medicoes = [];
  const notas = [];
  const titulos = [];
  const eventos = [];
  const saidas = [];
  const mobilizacoes = [];
  const orcamentos = [];
  const porContrato = new Map(contratos.map((c) => [c.contrato_id, c.cliente_ficticio]));
  const concluidas = ordens.filter((os) => os.data_conclusao && os.data_conclusao <= periodEnd);
  const saldoInicial = 3700000;

  const registrarResultado = (registro) => {
    const item = {
      resultado_fin_id: id("RF", itens), origem: registro.origem, origem_id: registro.origem_id,
      cliente_referencia_id: registro.cliente_referencia_id, contrato_id: registro.contrato_id ?? null,
      equipe_id: registro.equipe_id ?? null, tipo_servico: registro.tipo_servico, centro_custo: registro.centro_custo,
      data_competencia: registro.data_competencia, valor_receita_bruta: registro.valor_receita_bruta,
      valor_deducoes: registro.valor_deducoes ?? 0,
      custo_materiais: registro.custo_materiais ?? 0, custo_mao_obra: registro.custo_mao_obra ?? 0,
      custo_terceiros: registro.custo_terceiros ?? 0, custo_logistica: registro.custo_logistica ?? 0,
      despesa_variavel: registro.despesa_variavel ?? 0, custo_horas_extras: registro.custo_horas_extras ?? 0,
      horas_tecnicas: registro.horas_tecnicas ?? 0,
    };
    itens.push(item);
    return item;
  };
  const receitaLiquida = (linha) => round2(linha.valor_receita_bruta - linha.valor_deducoes);
  const registrarEvento = (titulo, tipo, data_evento, valor_evento = 0, data_novo_vencimento = null) => {
    if (!observada(data_evento)) return;
    eventos.push({
      evento_receber_id: id("ER", eventos), titulo_id: titulo.titulo_id, tipo, data_evento, valor_evento, data_novo_vencimento,
    });
  };
  const registrarTitulo = (origem, origem_id, cliente_referencia_id, emissao, vencimento, valor_titulo, contraparte) => {
    const titulo = {
      titulo_id: id("TR", titulos), origem, origem_id, cliente_referencia_id,
      contraparte: contraparte ?? porContrato.get(cliente_referencia_id),
      data_emissao: emissao, data_vencimento_original: vencimento, valor_titulo,
    };
    titulos.push(titulo);
    return titulo;
  };
  function programarBaixas(titulo, n) {
    const vencimento = titulo.data_vencimento_original;
    let novo = vencimento;
    if (n % 11 === 4) {
      const data = addDays(vencimento, -5);
      novo = addDays(vencimento, 21 + n % 9);
      registrarEvento(titulo, "Renegociação", data, 0, novo);
    }
    const credito = n % 10 === 3 ? round2(titulo.valor_titulo * 0.07) : 0;
    if (credito) registrarEvento(titulo, "Crédito", addDays(titulo.data_emissao, 5), credito);
    const saldo = round2(titulo.valor_titulo - credito);
    if (n % 9 === 7) return;
    const primeira = n % 4 === 0 || n % 4 === 3 ? round2(saldo * 0.62) : saldo;
    registrarEvento(titulo, "Pagamento", addDays(novo, [-3, 1, 7, 2, 13][n % 5]), primeira);
    if (primeira < saldo && n % 4 === 0) {
      registrarEvento(titulo, "Pagamento", addDays(novo, 22 + n % 7), round2(saldo - primeira));
    }
  }
  const registrarSaida = (categoria, referencia, compromisso, vencimento, pagamento, valor_saida) => {
    saidas.push({
      saida_fin_id: id("SF", saidas), categoria, referencia, data_compromisso: compromisso,
      data_vencimento: vencimento, data_pagamento: observada(pagamento), valor_saida: round2(valor_saida),
    });
  };

  const gruposOS = new Map();
  for (const os of concluidas) {
    const chave = `${mesDe(os.data_conclusao)}|${os.contrato_id}|${os.equipe_id}|${os.municipio_ficticio}`;
    if (!gruposOS.has(chave)) gruposOS.set(chave, []);
    gruposOS.get(chave).push(os);
  }
  const custoMobilizacao = new Map();
  for (const grupo of gruposOS.values()) {
    const ultimaConclusao = grupo.reduce((max, os) => os.data_conclusao > max ? os.data_conclusao : max, grupo[0].data_conclusao);
    const regiao = grupo[0].municipio_ficticio;
    for (const os of grupo) {
      const n = Number(os.os_id.slice(2));
      const km = 28 + n * 13 % 230;
      const viagem = {
        mobilizacao_fin_id: id("MF", mobilizacoes), os_id: os.os_id, contrato_id: os.contrato_id, equipe_id: os.equipe_id,
        data_mobilizacao: ultimaConclusao, regiao, km_ida_volta: km, valor_transporte: round2(km * 1.38 + 26),
        valor_diarias: 95 + n % 3 * 45, valor_hospedagem: km > 130 ? 240 + n % 5 * 36 : 0,
        horas_deslocamento: round2(km / 57), custo_hora_deslocamento: 44 + n % 5 * 8,
      };
      mobilizacoes.push(viagem);
      custoMobilizacao.set(os.os_id, round2(viagem.valor_transporte + viagem.valor_diarias + viagem.valor_hospedagem
        + viagem.horas_deslocamento * viagem.custo_hora_deslocamento));
    }
  }

  for (const [n, os] of concluidas.entries()) {
    const m = mesDe(os.data_conclusao);
    const centro = /obra|instala|pintura/i.test(os.atividade) ? "Obras e instalações" : "Serviços técnicos";
    const custoExtra = round2(os.custo_mao_obra * (n % 4 === 0 ? 0.18 : n % 5 === 0 ? 0.10 : 0));
    const despesaUrgencia = os.contrato_id === "CTR014" && m >= 15 ? 5200 + n % 3 * 560 : 0;
    registrarResultado({
      origem: "Serviços", origem_id: os.os_id, cliente_referencia_id: os.contrato_id, contrato_id: os.contrato_id,
      equipe_id: os.equipe_id, tipo_servico: os.atividade, centro_custo: centro, data_competencia: os.data_conclusao,
      valor_receita_bruta: os.receita_os, valor_deducoes: round2(os.receita_os * (0.025 + n % 4 * 0.0075)),
      custo_materiais: os.custo_materiais, custo_mao_obra: os.custo_mao_obra, custo_terceiros: os.custo_terceiros,
      custo_logistica: custoMobilizacao.get(os.os_id), despesa_variavel: round2(os.receita_os * 0.018 + despesaUrgencia),
      custo_horas_extras: custoExtra, horas_tecnicas: os.horas_realizadas,
    });
    const divisao = n % 4 === 0 ? [round2(os.receita_os * 0.62), round2(os.receita_os - round2(os.receita_os * 0.62))]
      : [os.receita_os];
    for (const [j, valor_executado] of divisao.entries()) {
      const indice = medicoes.length;
      const data_aprovacao = indice % 7 === 2 ? null : observada(addDays(os.data_conclusao, 2 + indice % 17));
      const medicao = {
        medicao_fin_id: id("MD", medicoes), os_id: os.os_id, contrato_id: os.contrato_id,
        item_medicao: j === 0 ? "Medição principal" : "Complemento executado",
        data_execucao: os.data_conclusao, valor_executado, data_aprovacao,
        valor_aprovado: data_aprovacao ? round2(valor_executado * (indice % 9 === 3 ? 0.82 : 1)) : 0,
      };
      medicoes.push(medicao);
      if (!data_aprovacao || indice % 6 === 3) continue;
      const primeira = indice % 5 === 0 ? round2(medicao.valor_aprovado * 0.58) : medicao.valor_aprovado;
      for (const [parcela, valor] of [primeira, round2(medicao.valor_aprovado - primeira)].entries()) {
        const emissao = observada(addDays(data_aprovacao, 1 + indice % 7 + parcela * 10));
        if (!emissao || valor <= 0 || (parcela === 1 && indice % 10 === 5)) continue;
        const referencia = id("NF", notas);
        const titulo = registrarTitulo("Serviços", referencia, os.contrato_id, emissao, addDays(emissao, 18 + indice % 19), valor);
        notas.push({ nota_item_id: referencia, medicao_fin_id: medicao.medicao_fin_id, titulo_id: titulo.titulo_id, valor_faturado: valor });
        programarBaixas(titulo, titulos.length);
      }
    }
  }

  const posicoes = new Map(dadosEstoque.Posicoes_Estoque.map((x) => [x.posicao_id, x.item_id]));
  const produtos = new Map(dadosEstoque.Itens_Estoque.map((x) => [x.item_id, x]));
  for (const [n, venda] of dadosEstoque.Vendas_Varejo.entries()) {
    const cliente = contratos[(n * 7 + Math.floor(n / 18)) % contratos.length].contrato_id;
    const item = produtos.get(posicoes.get(venda.posicao_id));
    for (const [quantidade, data] of [[venda.quantidade_vendida, venda.data_venda], [-venda.quantidade_devolvida, venda.data_devolucao]]) {
      if (!quantidade || !observada(data)) continue;
      const bruto = round2(quantidade * venda.valor_unitario_venda);
      const linha = registrarResultado({
        origem: "Comércio", origem_id: venda.venda_estoque_id, cliente_referencia_id: cliente,
        tipo_servico: item.familia, centro_custo: "Varejo", data_competencia: data, valor_receita_bruta: bruto,
        valor_deducoes: round2(bruto * venda.desconto_pct), custo_materiais: round2(quantidade * item.custo_unitario),
        despesa_variavel: round2(bruto * 0.022),
      });
      if (quantidade > 0) {
        const titulo = registrarTitulo("Comércio", linha.resultado_fin_id, cliente, data, data, receitaLiquida(linha));
        registrarEvento(titulo, "Pagamento", data, titulo.valor_titulo);
      } else {
        registrarSaida("Estorno de varejo", linha.resultado_fin_id, data, data, data, -receitaLiquida(linha));
      }
    }
  }

  const representadas = new Map(dadosComerciais.Representadas.map((r) => [r.representada_id, r]));
  const oportunidades = new Map(dadosComerciais.Oportunidades_Comerciais.map((o) => [o.oportunidade_id, o]));
  const clienteComercial = new Map(dadosComerciais.Clientes_Comerciais.map((c) => [c.cliente_id, c.contrato_referencia_id]));
  const basesAcumuladas = new Map();
  for (const parcela of dadosComerciais.Parcelas_Comissao) {
    const oportunidade = oportunidades.get(parcela.oportunidade_id);
    const representada = representadas.get(oportunidade.representada_id);
    const evento = representada.evento_comissao === "Faturamento" ? parcela.data_faturamento : parcela.data_recebimento;
    const anterior = basesAcumuladas.get(parcela.oportunidade_id) ?? 0;
    const atual = round2(anterior + parcela.valor_base);
    basesAcumuladas.set(parcela.oportunidade_id, atual);
    const receita = round2(round2(atual * oportunidade.taxa_comissao_pct) - round2(anterior * oportunidade.taxa_comissao_pct));
    if (!observada(evento)) continue;
    const cliente = clienteComercial.get(oportunidade.cliente_id);
    const linha = registrarResultado({
      origem: "Comissão", origem_id: parcela.parcela_comissao_id, cliente_referencia_id: cliente,
      tipo_servico: "Representação", centro_custo: "Representação", data_competencia: evento,
      valor_receita_bruta: receita, despesa_variavel: round2(receita * 0.09),
    });
    const titulo = registrarTitulo("Comissão", linha.resultado_fin_id, cliente, evento, addDays(evento, 18), receita, representada.fabricante);
    if (parcela.valor_pago > 0) registrarEvento(titulo, "Pagamento", parcela.data_pagamento_comissao, parcela.valor_pago);
  }

  for (const reserva of dadosLocacaoTI.Reservas_Locacao.filter((r) => r.data_confirmacao && r.data_inicio_locacao <= periodEnd)) {
    const meses = new Map();
    const linhaMes = (m) => {
      if (!meses.has(m)) meses.set(m, { dias: 0, logistica: 0 });
      return meses.get(m);
    };
    for (let dia = reserva.data_inicio_locacao; dia < reserva.data_fim_locacao && dia <= periodEnd; dia = addDays(dia, 1)) {
      linhaMes(mesDe(dia)).dias += 1;
    }
    linhaMes(mesDe(reserva.data_entrega)).logistica += reserva.valor_logistica_ida;
    if (reserva.data_fim_locacao <= periodEnd) linhaMes(mesDe(reserva.data_fim_locacao)).logistica += reserva.valor_logistica_volta;
    for (const [m, { dias, logistica }] of meses) {
      const data = monthEnd(m);
      const receita = round2(dias * reserva.valor_diaria_contratada);
      const linha = registrarResultado({
        origem: "Locação", origem_id: reserva.locacao_id, cliente_referencia_id: reserva.contrato_id,
        contrato_id: reserva.contrato_id, tipo_servico: "Equipamento sem operador", centro_custo: "Frota",
        data_competencia: data, valor_receita_bruta: receita, valor_deducoes: round2(receita * 0.027),
        custo_terceiros: round2(receita * 0.12), custo_logistica: logistica, despesa_variavel: round2(receita * 0.031),
      });
      if (receita > 0) {
        const titulo = registrarTitulo("Locação", linha.resultado_fin_id, reserva.contrato_id, data, addDays(data, 16), receitaLiquida(linha));
        programarBaixas(titulo, titulos.length + 1);
      }
    }
  }

  for (const compra of compras) {
    registrarSaida("Fornecedores", compra.compra_id, compra.data_compra, compra.data_pagamento,
      compra.data_pagamento, compra.valor_base);
  }
  for (let m = 0; m < mesesBase; m++) {
    const mes = monthStart(m);
    const sequenciaFolha = folha.filter((p) => p.competencia.getTime() === mes.getTime());
    const vencimento = addDays(monthEnd(m), 5);
    registrarSaida("Folha", `Folha ${m + 1}/${mesesBase}`, monthEnd(m), vencimento,
      vencimento, sequenciaFolha.reduce((s, f) => s + f.liquido_demonstrativo, 0));
    const dia = addDays(mes, 5 + m % 4);
    registrarSaida("Despesas fixas", `Base fixa ${m + 1}/${mesesBase}`, mes, dia, dia, 44000 + (m % 5) * 2300 + m * 225);
    const entrega = addDays(monthEnd(m), 13 + m % 5);
    registrarSaida("Compras comprometidas", `Insumos por encomenda ${m + 1}/${mesesBase}`, addDays(mes, 19), entrega,
      entrega, 26500 + m % 7 * 4500);
  }
  const baixado = new Map();
  const vencimento = new Map(titulos.map((t) => [t.titulo_id, t.data_vencimento_original]));
  for (const evento of eventos) {
    if (evento.tipo === "Renegociação") vencimento.set(evento.titulo_id, evento.data_novo_vencimento);
    else baixado.set(evento.titulo_id, (baixado.get(evento.titulo_id) ?? 0) + evento.valor_evento);
  }
  const primeiraSemana = addDays(periodEnd, 7 - periodEnd.getDay());
  const entradasSemana = titulos.filter((t) => vencimento.get(t.titulo_id) <= primeiraSemana)
    .reduce((s, t) => s + Math.max(0, t.valor_titulo - (baixado.get(t.titulo_id) ?? 0)), 0);
  const saldoCorte = saldoInicial + eventos.filter((e) => e.tipo === "Pagamento").reduce((s, e) => s + e.valor_evento, 0)
    - saidas.filter((s) => s.data_pagamento).reduce((s, e) => s + e.valor_saida, 0);
  registrarSaida("Compras comprometidas", "Parcela de aquisição de frota", addDays(periodEnd, -7),
    addDays(periodEnd, 2), null, Math.max(90000, saldoCorte + entradasSemana + 68000));

  const grupos = new Map();
  for (const linha of itens) {
    const m = mesDe(linha.data_competencia);
    const chave = `${m}|${linha.centro_custo}`;
    if (!grupos.has(chave)) grupos.set(chave, Object.fromEntries(valores.map((v) => [v, 0])));
    for (const v of valores) grupos.get(chave)[v] += linha[v];
  }
  const adicionarOrcamento = (m, centro, rubrica, natureza, previsto, realizado, qtdPrevista, qtdReal) => {
    orcamentos.push({
      orcamento_fin_id: id("BC", orcamentos), competencia: monthStart(m), centro_custo: centro,
      rubrica, natureza_desvio: natureza, valor_previsto: round2(previsto), valor_realizado: round2(realizado),
      quantidade_prevista: qtdPrevista, quantidade_realizada: qtdReal,
    });
  };
  for (const [chave, grupo] of grupos.entries()) {
    const [mesTexto, centro] = chave.split("|");
    const m = Number(mesTexto);
    for (const [i, campo] of valores.entries()) {
      let realizado = round2(grupo[campo]);
      if (realizado <= 0) continue;
      if (m % 5 === 0 && centro === "Obras e instalações" && campo === "custo_terceiros") {
        const escopo = round2(realizado * 0.14);
        adicionarOrcamento(m, centro, "Ampliação aprovada de escopo", "Mudança de escopo", 0, escopo, null, null);
        realizado = round2(realizado - escopo);
      }
      const previsto = round2(realizado / (0.88 + (m + i * 3) % 9 * 0.042));
      const quantidade = Math.max(1, Math.round(realizado / [55, 68, 190, 160, 95][i]));
      adicionarOrcamento(m, centro, ["Materiais", "Mão de obra", "Terceiros", "Logística", "Despesa variável"][i],
        i === 4 ? "Sem base unitária" : "Comparável", previsto, realizado,
        i === 4 ? null : Math.max(1, quantidade + ((m + i) % 7 - 3)), i === 4 ? null : quantidade);
    }
  }
  for (const fixo of saidas.filter((s) => s.categoria === "Despesas fixas")) {
    adicionarOrcamento(mesDe(fixo.data_compromisso), "Administração", "Despesas fixas", "Sem base unitária",
      47500, fixo.valor_saida, null, null);
  }

  return {
    Itens_Resultado_Fin: itens, Medicoes_Fin: medicoes, Itens_Notas_Fin: notas, Titulos_Receber: titulos,
    Eventos_Receber: eventos, Saidas_Fin: saidas, Mobilizacoes_Fin: mobilizacoes, Orcamento_Fin_CC: orcamentos,
    Parametros_Fin: [
      { parametro_fin: "saldo_caixa_abertura", valor: saldoInicial, descricao: "Saldo fictício em 31/12/2026" },
      { parametro_fin: "piso_caixa", valor: 0, descricao: "Piso demonstrativo de saldo semanal" },
      { parametro_fin: "recebimento_cenario_pct", valor: 0.75, descricao: "Parcela da variação de receita que entra em caixa no horizonte" },
      { parametro_fin: "pagamento_cenario_pct", valor: 0.90, descricao: "Parcela da variação de custos que sai de caixa no horizonte" },
    ],
  };
}
