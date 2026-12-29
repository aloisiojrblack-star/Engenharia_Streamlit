// Dados fictícios de RH. A distribuição de cargos usa uma semente separada da base operacional.
const CARGOS_EQUIPES = [
  ["Mecânico industrial", "Técnico de manutenção", "Lubrificador"],
  ["Eletricista instalador", "Técnico eletrotécnico", "Montador de painéis"],
  ["Técnico de automação", "Instrumentista", "Projetista de automação"],
  ["Engenheiro civil", "Assistente de planejamento", "Técnico de edificações", "Técnico de segurança do trabalho"],
  ["Pintor predial", "Pintor industrial", "Preparador de superfícies"],
  ["Auxiliar de limpeza técnica", "Supervisor de facilities", "Almoxarife"],
  ["Analista de suporte de TI", "Técnico de suporte", "Assistente administrativo"],
  ["Engenheiro de projetos", "Analista de orçamento", "Assistente financeiro", "Comprador", "Assistente de RH"],
];
const CARGOS_CANTEIRO = [
  ["Encarregado de obras", "Mestre de obras"],
  ["Técnico de edificações", "Técnico de campo"],
  ["Pedreiro", "Carpinteiro", "Armador"],
  ["Servente de obras", "Auxiliar de produção", "Operador de betoneira"],
];

export function gerarDadosPessoas(colaboradores, membros, rng, addDays) {
  const pessoas = [...colaboradores, ...membros];
  const admissoesEspeciais = {
    COL036: new Date(2027, 4, 17), MOB016: new Date(2027, 4, 17), COL007: new Date(2026, 1, 9),
  };
  const ocorrencias = [
    ["COL007", "Licença-maternidade", new Date(2027, 5, 7), 120],
    ["COL004", "Afastamento por doença", new Date(2027, 4, 17), 10],
    ["MOB005", "Afastamento por acidente", new Date(2028, 5, 5), 24],
    ["COL036", "Treinamento admissional", admissoesEspeciais.COL036, 7],
    ["MOB016", "Treinamento admissional", admissoesEspeciais.MOB016, 14],
  ].map(([pessoa, tipo, inicio, dias], i) => ({
    ocorrencia_id: `OC${i + 1}`, pessoa_id: pessoa, tipo, data_inicio: inicio, data_fim: addDays(inicio, dias - 1),
  }));
  const ferias = [];
  const feriados = new Set([
    "1/1", "1/25", "4/21", "5/1", "7/9", "9/7", "10/12", "11/2", "11/15", "11/20", "12/25",
  ]);
  const dataChave = (dia) => `${dia.getMonth() + 1}/${dia.getDate()}`;
  function inicioPossivel(data, pessoa, indice) {
    const proximos = [0, 1, 2].map((dia) => addDays(data, dia));
    if (proximos.some((dia) => feriados.has(dataChave(dia)))) return false;
    if (!pessoa.membro_id) return data.getDay() >= 1 && data.getDay() <= 3;
    const diasDaObra = Math.round((data - new Date(2027, 0, 4)) / 86_400_000);
    const fase = Math.floor(diasDaObra / 7) % 2;
    const folga = fase === (indice % 8 < 4 ? 0 : 1) ? [3, 0] : [2, 6];
    return proximos.every((dia) => !folga.includes(dia.getDay()));
  }
  for (const [indice, pessoa] of pessoas.entries()) {
    const id = pessoa.colaborador_id ?? pessoa.membro_id;
    const cargos = pessoa.colaborador_id ? CARGOS_EQUIPES[Number(pessoa.equipe_id.slice(2)) - 1]
      : CARGOS_CANTEIRO[(indice - colaboradores.length) % 4];
    pessoa.cargo = rng.pick(cargos);
    const mesAdmissao = (Math.floor(indice / 8) * 2 + (indice % 8) * 5) % 9;
    pessoa.data_admissao = admissoesEspeciais[id] ?? new Date(2026, mesAdmissao, 9 + indice % 10);
    for (const ano of [2027, 2028]) {
      const inicioAquisitivo = new Date(ano - 1, pessoa.data_admissao.getMonth(), pessoa.data_admissao.getDate());
      if (inicioAquisitivo < pessoa.data_admissao) continue;
      const adquirido = new Date(ano, inicioAquisitivo.getMonth(), inicioAquisitivo.getDate());
      const prazo = addDays(new Date(ano + 1, adquirido.getMonth(), adquirido.getDate()), -1);
      const modelo = indice % 3;
      const inicioMes = id === "COL007" ? 9 : adquirido.getMonth() + 1;
      let candidato = new Date(ano, inicioMes, 3 + (indice % 3) * 4);
      for (const [parcela, dias] of (modelo === 0 ? [30] : modelo === 1 ? [20] : [15, 15]).entries()) {
        const conflito = (data) => ocorrencias.some((o) => o.pessoa_id === id && o.data_fim >= data &&
          o.data_inicio <= addDays(data, dias - 1));
        while (!inicioPossivel(candidato, pessoa, indice - colaboradores.length) || conflito(candidato)) {
          candidato = addDays(candidato, 1);
          if (candidato > prazo) throw new Error(`Sem data de férias no período concessivo de ${id}.`);
        }
        const fim = addDays(candidato, dias - 1);
        if (fim > prazo) throw new Error(`Férias fora do período concessivo de ${id}.`);
        ferias.push({
          ferias_id: `FE${String(ferias.length + 1).padStart(3, "0")}`, pessoa_id: id,
          inicio_aquisitivo: inicioAquisitivo, fim_aquisitivo: addDays(adquirido, -1),
          disponivel_desde: adquirido, prazo_concessivo: prazo, dias_direito: 30,
          parcela: parcela + 1, dias_gozo: dias, dias_abono: modelo === 1 ? 10 : 0,
          fracionamento_aceito: modelo === 2, data_inicio: candidato, data_fim: fim,
        });
        candidato = addDays(candidato, 40);
      }
    }
  }
  return { Ferias_5x2: ferias, Ocorrencias_5x2: ocorrencias };
}
