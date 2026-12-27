// Geração determinística dos fatos da Parte 7 e do diário de estoque.
export function gerarDadosEstoque({ ordens, fornecedores, colaboradores, obras, addDays, monthStart, round2, periodEnd, mesesBase }) {
  const id = (prefixo, linhas) => `${prefixo}${String(linhas.length + 1).padStart(5, "0")}`;
  const observado = (data) => data && data <= periodEnd ? data : null;
  const depositos = [
    { deposito_id: "DP01", deposito: "Loja Horizonte", tipo_deposito: "Loja" },
    { deposito_id: "DP02", deposito: "Loja Estação", tipo_deposito: "Loja" },
    { deposito_id: "DP03", deposito: "Almoxarifado Central", tipo_deposito: "Serviços" },
    { deposito_id: "DP04", deposito: "Ferramentaria", tipo_deposito: "Empréstimos" },
  ];
  const itens = [
    ["Parafuso M8 inox", "Ferragens", 1.45], ["Bucha de fixação 10 mm", "Ferragens", 0.89],
    ["Dobradiça zincada", "Ferragens", 8.90], ["Trena de 5 m", "Ferramentas", 17.25],
    ["Chave combinada de 13 mm", "Ferramentas", 11.50], ["Alicate universal", "Ferramentas", 32.25],
    ["Organizador de bancada", "Utilidades", 22.90], ["Bandeja plástica", "Utilidades", 15.88],
    ["Lanterna portátil", "Utilidades", 31.49], ["Fita multiuso", "Variedades", 5.13],
    ["Gancho adesivo", "Variedades", 4.62], ["Abraçadeira reutilizável", "Variedades", 2.18],
    ["Fusível de comando 2 A", "Elétrica", 3.20, true], ["Rolamento 6204", "Mecânica", 29.90, true],
    ["Cartucho de vedação", "Mecânica", 18.70], ["Disjuntor tripolar 32 A", "Elétrica", 86.70],
    ["Sensor indutivo M12", "Elétrica", 115.80, true], ["Kit de juntas legado", "Mecânica", 137.95],
    ["Multímetro de campo", "Instrumentos", 398], ["Torquímetro de bancada", "Instrumentos", 760],
    ["Furadeira industrial", "Equipamentos de equipe", 685], ["Extrator de polias", "Equipamentos de equipe", 410],
    ["Megômetro portátil", "Instrumentos", 1098], ["Serra de bancada", "Equipamentos de equipe", 1219],
  ].map(([item, familia, custo_unitario, critico = false], i) => ({
    item_id: `SKU${String(i + 1).padStart(3, "0")}`, item, familia, unidade: "un",
    finalidade: i < 12 ? "Venda" : i < 18 ? "Consumo em serviço" : "Empréstimo",
    custo_unitario, critico,
  }));
  const posicoes = [];
  const movimentos = [];
  const vendas = [];
  const reservas = [];
  const pedidos = [];
  const requisicoes = [];
  const custodia = [];
  const cotacoes = [];
  const contagens = [];
  const registrar = (posicao, data_movimento, tipo_movimento, quantidade, referencia) => {
    if (!data_movimento || quantidade === 0) return;
    movimentos.push({
      movimento_id: id("ME", movimentos), posicao_id: posicao.posicao_id, data_movimento,
      tipo_movimento, quantidade, referencia,
    });
  };

  function comprar(posicao, item, mes, variacao, quantidade) {
    const data_pedido = addDays(monthStart(mes), 1 + variacao % 3);
    const data_prometida = addDays(data_pedido, 6 + variacao % 8);
    const data_recebimento = observado(addDays(data_prometida, [-2, 0, 0, 4, 1][variacao % 5]));
    const quantidade_recebida = data_recebimento ? quantidade - (variacao % 7 === 0 ? 2 : 0) : 0;
    const data_devolucao = data_recebimento && variacao % 9 === 0 ? observado(addDays(data_recebimento, 4)) : null;
    const pedido = {
      pedido_estoque_id: id("PE", pedidos), posicao_id: posicao.posicao_id,
      fornecedor_id: fornecedores[(variacao + mes) % fornecedores.length].fornecedor_id,
      data_pedido, data_prometida, quantidade_pedida: quantidade, data_recebimento, quantidade_recebida,
      data_devolucao, quantidade_devolvida: data_devolucao ? 1 : 0,
      valor_unitario_pedido: round2(item.custo_unitario * (0.98 + (variacao % 6) * 0.016)),
    };
    pedidos.push(pedido);
    registrar(posicao, data_recebimento, "Recebimento de compra", quantidade_recebida, pedido.pedido_estoque_id);
    registrar(posicao, data_devolucao, "Devolução ao fornecedor", -pedido.quantidade_devolvida, pedido.pedido_estoque_id);
  }

  for (const [i, item] of itens.entries()) {
    const locais = i < 12 ? depositos.slice(0, 2) : [depositos[i < 18 ? 2 : 3]];
    for (const [loja, deposito] of locais.entries()) {
      const visado = i === 0 && loja === 0;
      const posicao = {
        posicao_id: id("PS", posicoes), item_id: item.item_id, deposito_id: deposito.deposito_id,
        saldo_inicial: visado ? 18 : i < 12 ? 38 + i : i < 18 ? 35 : 1,
        estoque_seguranca: visado ? 8 : i < 18 ? 4 + i % 5 : 0,
        prazo_reposicao_dias: i < 18 ? 12 + (i % 4) * 4 : 20,
      };
      posicoes.push(posicao);
      if (i < 12) {
        for (let m = 0; m < mesesBase; m++) {
          const variacao = m * 7 + i * 3 + loja;
          let quantidade = 6 + variacao % 7;
          comprar(posicao, item, m, visado ? m * 7 + 1 : variacao, visado ? quantidade : 11 + variacao % 5);
          if (visado && m === 17) {
            // Cenário de reposição com estoque baixo e reserva ainda ativa em 30/06.
            quantidade += 13;
          }
          const data_venda = addDays(monthStart(m), 19 + i % 5);
          const devolvida = !visado && variacao % 6 === 0 ? 1 : 0;
          const venda = {
            venda_estoque_id: id("VE", vendas), posicao_id: posicao.posicao_id, data_venda,
            quantidade_vendida: quantidade, valor_unitario_venda: round2(item.custo_unitario * (1.55 + i % 4 * 0.11)),
            desconto_pct: variacao % 4 === 0 ? 0.08 : 0,
            data_devolucao: devolvida ? addDays(data_venda, 3) : null, quantidade_devolvida: devolvida,
          };
          vendas.push(venda);
          registrar(posicao, data_venda, "Venda", -quantidade, venda.venda_estoque_id);
          registrar(posicao, venda.data_devolucao, "Devolução de cliente", devolvida, venda.venda_estoque_id);
          if (m % 2 === 1 || visado) {
            reservas.push({
              reserva_id: id("RE", reservas), posicao_id: posicao.posicao_id,
              data_reserva: addDays(data_venda, -4), data_liberacao: data_venda,
              quantidade_reservada: quantidade, referencia: venda.venda_estoque_id, data_necessidade: null,
            });
          }
        }
        if (visado) {
          reservas.push({
            reserva_id: id("RE", reservas), posicao_id: posicao.posicao_id,
            data_reserva: addDays(periodEnd, -1), data_liberacao: addDays(periodEnd, 4),
            quantidade_reservada: 2, referencia: "Reserva de balcão fictícia", data_necessidade: null,
          });
          pedidos.push({
            pedido_estoque_id: id("PE", pedidos), posicao_id: posicao.posicao_id,
            fornecedor_id: fornecedores[0].fornecedor_id, data_pedido: addDays(periodEnd, -4),
            data_prometida: addDays(periodEnd, 10), quantidade_pedida: 25,
            data_recebimento: null, quantidade_recebida: 0, data_devolucao: null, quantidade_devolvida: 0,
            valor_unitario_pedido: item.custo_unitario,
          });
        }
      }
      if (i >= 12 && i < 16) {
        for (let m = 0; m < mesesBase; m++) {
          if (m % 2 === 0) comprar(posicao, item, m, m * 2 + i, 14 + (i % 4));
          const mes = ordens.slice(m * 40, (m + 1) * 40);
          for (let q = 0; q < 2; q++) {
            const os = mes[(i * 5 + q * 7) % mes.length];
            const data_solicitacao = os.data_abertura;
            const data_separacao = observado(addDays(data_solicitacao, 1));
            const data_consumo = (m + i + q) % 7 === 0 ? null : observado(addDays(data_solicitacao, 4));
            const data_devolucao = data_consumo && (m + i + q) % 4 === 0 ? observado(addDays(data_consumo, 2)) : null;
            const quantidade_solicitada = 2 + (m + i + q) % 3;
            const req = {
              requisicao_id: id("RQ", requisicoes), posicao_id: posicao.posicao_id, os_id: os.os_id,
              data_solicitacao, quantidade_solicitada, data_separacao,
              quantidade_separada: data_separacao ? quantidade_solicitada : 0,
              data_consumo, quantidade_consumida: data_consumo ? quantidade_solicitada - q : 0,
              data_devolucao, quantidade_devolvida: data_devolucao ? 1 : 0,
            };
            requisicoes.push(req);
            registrar(posicao, data_consumo, "Consumo em OS", -req.quantidade_consumida, req.requisicao_id);
            registrar(posicao, data_devolucao, "Devolução de OS", req.quantidade_devolvida, req.requisicao_id);
            if (data_separacao) {
              reservas.push({
                reserva_id: id("RE", reservas), posicao_id: posicao.posicao_id, data_reserva: data_separacao,
                data_liberacao: data_consumo ?? addDays(data_separacao, 8),
                quantidade_reservada: req.quantidade_separada, referencia: req.requisicao_id, data_necessidade: null,
              });
            }
          }
        }
      }
      if (i >= 18) {
        for (let m = 0; m < mesesBase; m += 2) {
          const retirada = addDays(monthStart(m), 2 + i % 6);
          const prevista = addDays(retirada, 5);
          const devolucao = observado(addDays(prevista, (m + i) % 4 === 0 ? 4 : -1));
          const registro = {
            custodia_id: id("FT", custodia), posicao_id: posicao.posicao_id,
            colaborador_id: colaboradores[(m * 3 + i) % colaboradores.length].colaborador_id,
            obra_id: obras[(m + i) % obras.length].obra_id,
            os_id: ordens[m * 40 + i].os_id, data_retirada: retirada, data_retorno_previsto: prevista,
            data_devolucao: devolucao, condicao_devolucao: devolucao ? ((m + i) % 5 === 0 ? "Com avaria" : "Em condições") : null,
            data_liberacao_tecnica: liberacaoTecnica(devolucao, m + i),
          };
          custodia.push(registro);
          registrar(posicao, retirada, "Empréstimo", -1, registro.custodia_id);
          registrar(posicao, devolucao, "Retorno de ferramenta", 1, registro.custodia_id);
        }
        const proxima = addDays(periodEnd, 2 + i % 3);
        const retirada = addDays(periodEnd, -2 - i % 4);
        const devolucao = i % 3 === 2 ? addDays(periodEnd, -1) : null;
        const registro = {
          custodia_id: id("FT", custodia), posicao_id: posicao.posicao_id,
          colaborador_id: colaboradores[i].colaborador_id, obra_id: obras[i % obras.length].obra_id,
          os_id: ordens.at(i - 40).os_id, data_retirada: retirada, data_retorno_previsto: addDays(periodEnd, i === 18 ? 6 : i % 3 + 1),
          data_devolucao: devolucao, condicao_devolucao: devolucao ? "Com avaria" : null,
          data_liberacao_tecnica: null,
        };
        custodia.push(registro);
        registrar(posicao, retirada, "Empréstimo", -1, registro.custodia_id);
        registrar(posicao, devolucao, "Retorno de ferramenta", 1, registro.custodia_id);
        reservas.push({
          reserva_id: id("RE", reservas), posicao_id: posicao.posicao_id,
          data_reserva: addDays(periodEnd, -6), data_liberacao: addDays(proxima, 1),
          quantidade_reservada: 1, referencia: ordens.at(i % 6 - 19).os_id, data_necessidade: proxima,
        });
      }
    }
  }

  function liberacaoTecnica(devolucao, indice) {
    return devolucao && indice % 5 === 0 ? observado(addDays(devolucao, 5)) : null;
  }

  for (let m = 0; m < mesesBase; m++) {
    const posicao = posicoes[(m * 7) % 28];
    const item = itens.find((linha) => linha.item_id === posicao.item_id);
    const solicitacao = `CT${String(m + 1).padStart(4, "0")}`;
    const quantidade = 17 + m % 17;
    for (let j = 0; j < 3; j++) {
      const embalagem = j === 0 ? 1 : j === 1 ? 6 : 12;
      cotacoes.push({
        cotacao_id: id("CQ", cotacoes), solicitacao, posicao_id: posicao.posicao_id,
        fornecedor_id: fornecedores[(m * 2 + j * 5) % fornecedores.length].fornecedor_id,
        data_cotacao: addDays(monthStart(m), 12 + j), quantidade_necessaria: quantidade,
        embalagem: ["Peça", "Caixa", "Kit"][j], unidades_embalagem: embalagem,
        quantidade_minima_embalagens: j === 0 ? 5 : j === 1 ? 2 : 3,
        valor_embalagem: round2(item.custo_unitario * embalagem * (0.98 - j * 0.07 + m % 5 * 0.025)),
        valor_frete: [0, 18, 6][j], prazo_entrega_dias: 3 + (m + j * 4) % 12,
        prazo_pagamento_dias: [0, 28, 14][j],
      });
    }
  }

  for (let m = 2; m < mesesBase; m += 3) {
    const data_contagem = addDays(monthStart(m), m === 17 ? 27 : 23);
    for (const [i, posicao] of posicoes.filter((p) => p.deposito_id !== "DP04").entries()) {
      const esperado = posicao.saldo_inicial + movimentos
        .filter((mov) => mov.posicao_id === posicao.posicao_id && mov.data_movimento <= data_contagem)
        .reduce((saldo, mov) => saldo + mov.quantidade, 0);
      const itemParado = ["SKU017", "SKU018"].includes(posicao.item_id);
      const delta = itemParado ? 0 : [0, -1, 0, 2, -2, 0, 1][(i + m) % 7];
      const quantidade_contada = Math.max(0, esperado + delta);
      const decisao = observado(addDays(data_contagem, 2 + i % 3));
      const ajuste = {
        contagem_id: id("IE", contagens), posicao_id: posicao.posicao_id,
        data_contagem, quantidade_contada, data_decisao: quantidade_contada === esperado ? null : decisao,
        resultado: !decisao || quantidade_contada === esperado ? null : (i % 5 === 0 ? "Rejeitado" : "Aprovado"),
        colaborador_id: colaboradores[(i + m) % colaboradores.length].colaborador_id,
      };
      contagens.push(ajuste);
      if (ajuste.resultado === "Aprovado") {
        registrar(posicao, decisao, "Ajuste aprovado", quantidade_contada - esperado, ajuste.contagem_id);
      }
    }
  }

  return {
    Itens_Estoque: itens, Depositos: depositos, Posicoes_Estoque: posicoes, Movimentos_Estoque: movimentos,
    Vendas_Varejo: vendas, Reservas_Estoque: reservas, Pedidos_Estoque: pedidos, Requisicoes_OS: requisicoes,
    Custodia_Ferramentas: custodia, Cotacoes_Compra: cotacoes, Contagens_Estoque: contagens,
  };
}
