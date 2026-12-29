# Escala 5x2 — cenário do projeto

Data de referência documental: **23/12/2026**.

O projeto parte da Emenda Constitucional 141/2026 e do início informado em 16/12/2026. A aplicação é uma ferramenta de planejamento e não substitui convenção coletiva, acordo, controle de ponto ou análise trabalhista individual.

Para adaptar a guia a outra empresa, integrar o código a outro projeto ou iniciar um aplicativo independente, use a [skill Escala 5x2](../skills/escala-5x2/SKILL.md) e o [roteiro técnico de implantação](../skills/escala-5x2/references/implantacao.md).

## Linha do tempo aplicada

| Vigência | Escala | Limite semanal | Divisor usado |
|---|---|---:|---:|
| até 15/12/2026 | referência anterior 6x1 | 44 h | 220 |
| 16/12/2026 a 15/12/2027 | 5x2 de transição | 42 h | 210 |
| desde 16/12/2027 | 5x2 definitiva | 40 h | 200 |

O Ministério do Trabalho e Emprego informa a redução para 42 horas no primeiro ano, 40 horas depois, dois dias de repouso e preservação salarial. Fonte: [MTE — fim da escala 6x1](https://www.gov.br/trabalho-e-emprego/pt-br/assuntos/fim-da-escala-6-x-1).

Texto constitucional: [Planalto — Emenda Constitucional 141/2026](https://www.planalto.gov.br/ccivil_03/constituicao/emendas/emc/emc141.htm).

## Como era e como fica

| Tema | Referência 6x1 | Transição 5x2 |
|---|---|---|
| dias de trabalho por semana | até 6 | 5 |
| repousos semanais | 1 | 2 |
| horas semanais | 44 | 42 e depois 40 |
| divisor mensal de referência | 220 | 210 e depois 200 |
| salário mensal | referência contratada | não reduzido no simulador |
| valor-hora com salário constante | menor | cresce ao reduzir o divisor |

Exemplo com salário mensal fictício de R$ 4.400:

- divisor 220: R$ 20,00/h;
- divisor 210: R$ 20,95/h;
- divisor 200: R$ 22,00/h.

## Gerador de escala

`src/escala_trabalho.py` cria sete registros por pessoa. Na tela, **Cobertura** mostra trabalho e folga por turma e o total de pessoas por dia. **Escala individual** mostra o detalhe por pessoa. As duas visões permitem baixar a semana em PDF ou Excel. **Salário-hora** simula o efeito do divisor.

A escala usa a semana operacional de segunda a domingo. Escolha **Ano**, **Mês** e **Semana de referência**, por exemplo **04/01/2027 a 10/01/2027**. Uma semana que cruza dois meses aparece inteira nos dois seletores. Os primeiros dias de janeiro de 2027, anteriores à primeira semana completa da base, podem ser consultados na visão mensal. **Cobertura** e **Escala individual** também oferecem dezembro de 2026 como referência histórica. Na montagem ou consulta mensal, escolha **Ano** e **Mês**.

| Modelo 5x2 | Trabalho | Folgas |
|---|---|---|
| Segunda a sábado com duas turmas | Turma A de segunda a sexta e turma B de terça a sábado | Turma A sábado e domingo. Turma B domingo e segunda |
| Segunda a sexta | Segunda a sexta | Sábado e domingo |
| Terça a sábado | Terça a sábado | Domingo e segunda |
| Cobertura diária | Cinco dias por turma | Duas folgas alocadas por turma |

As semanas completas de transição distribuem 42 horas em cinco dias de 8h24 na simulação. A etapa seguinte distribui 40 horas em cinco dias de 8h. Uma semana que atravessa um marco é identificada na tela e usa a referência de cada dia. O cenário anterior usa 8 horas de segunda a sexta e 4 horas no sábado. [Orientações do MTE sobre repousos e transição](https://www.gov.br/trabalho-e-emprego/pt-br/assuntos/fim-da-escala-6-x-1).

O gerador de referência é uma heurística de demonstração. Os registros representam turnos diurnos fictícios. As 8h24 diárias pressupõem compensação de jornada no cenário. Férias, feriados, adicionais, insalubridade e instrumentos coletivos específicos precisam ser conferidos antes de aplicar a escala a uma empresa.

Os canteiros iniciam às 07:00. O modelo **Seg–sex com fim de semana livre** e a função de analista nas equipes gerais usam entrada às 08:00. Os demais turnos gerais usam o início cadastrado. Em dias de folga, as duas colunas de horário ficam vazias. **Cobertura** resume a primeira entrada e a última saída do dia.

| Vigência do modelo 5x2 | Horas líquidas por dia | Canteiro | Escritório |
| --- | --- | --- | --- |
| De 16/12/2026 a 15/12/2027 | 8h24 | 07:00–16:24 | 08:00–17:24 |
| Desde 16/12/2027 | 8h | 07:00–16:00 | 08:00–17:00 |

As faixas incluem 1 hora de intervalo no cenário. Na semana da mudança, as colunas do canteiro indicam a faixa aplicável a cada dia. As 8h24 correspondem à distribuição uniforme de 42 horas em cinco dias. Uma jornada contratual de 40 horas pode continuar com 8h por dia. [Orientações do MTE, pergunta 15](https://www.gov.br/trabalho-e-emprego/pt-br/assuntos/fim-da-escala-6-x-1/escala-5x2).

## Ajustes e montagem mensal

O botão **Baixar manual da Escala 5x2 (PDF)**, depois do painel, entrega o [guia ilustrado de treinamento](../output/pdf/manual_escala_5x2.pdf), com capturas dos controles e exercícios com dados fictícios. Na tela atual, o menu **Organizar Escalas** ocupa o lugar de **Veja**.

### Pessoas, férias e outras ocorrências

Abra **Pessoas e ocorrências** para conferir o cadastro ou filtrar as ocorrências por lotação, tipo e mês. Os cargos são distribuídos com semente fixa, por especialidade, e as datas de admissão são fictícias. Nos canteiros, a função operacional continua identificando a cobertura exigida pelo diário de obra.

- **Férias.** Os exemplos pressupõem direito a 30 dias corridos. A cada 12 meses de contrato forma-se o período aquisitivo, seguido dos 12 meses de concessão. A base simula 30 dias corridos, 20 dias de gozo com 10 convertidos em abono a pedido do empregado e 15 + 15 dias com concordância. O fracionamento admite até três períodos, um de pelo menos 14 dias e os demais de pelo menos cinco dias cada. Na operação real, confira o repouso individual, os feriados e as demais regras de concessão. [CLT, arts. 129–135 e 143](https://www.planalto.gov.br/ccivil_03/decreto-lei/del5452compilado.htm)
- **Licença-maternidade e afastamentos.** A empregada fictícia Fernanda Meireles fica de licença por 120 dias corridos, de 07/06 a 04/10/2027. A base inclui 10 dias de afastamento por doença e 24 por acidente, sem diagnósticos, laudos ou apuração de benefício. [CLT, art. 392](https://www.planalto.gov.br/ccivil_03/decreto-lei/del5452compilado.htm) e [INSS, incapacidade temporária](https://www.gov.br/inss/pt-br/direitos-e-deveres/beneficios-por-incapacidade/auxilio-por-incapacidade-temporaria)
- **Admissão e treinamento.** Antes da admissão, a pessoa fica fora do efetivo. No treinamento admissional, os dias previstos de trabalho mantêm horário, mas não contam como cobertura produtiva. Os exemplos começam em 17/05/2027, em uma equipe geral e no canteiro Serra Clara.

**Consultar escala** mostra a ocorrência no dia e os horários quando aplicáveis. A cobertura das obras sinaliza dias abaixo do efetivo mínimo ou sem uma função exigida. A montagem preserva os dias com ocorrência e confere a cobertura produtiva antes da confirmação. No preenchimento em lote, o painel informa quantas linhas foram preservadas porque a alteração atingiria um dia com ocorrência. As trocas também verificam a disponibilidade na compensação e na devolução do próximo domingo. Os ajustes locais continuam vinculados à versão da planilha em que foram confirmados.

### Consultar a escala e gerar um rascunho

- **Consultar escala** exibe a grade por pessoa para a semana ou mês escolhido. Selecione **Horários por dia** para ver o início, o fim e as horas líquidas por pessoa e data. Escolha **PDF** para imprimir ou **Excel (XLSX)** para editar e filtrar os dados. O arquivo acompanha o recorte e a visão escolhidos. A grade mensal no PDF é dividida em blocos semanais. A tela identifica se há ajustes confirmados no recorte. O calendário cobre janeiro de 2027 a dezembro de 2028, com as datas de atividade de cada canteiro.
- Em **Folgas por semana**, a equipe escolhida aparece em blocos de segunda a domingo. Cada pessoa ocupa uma linha com os dias e as datas de folga. O calendário inclui as semanas que atravessam a virada do mês, com uma nota se a semana estiver incompleta na base. O nome do feriado aparece quando ele coincide com uma folga. Férias, licenças e afastamentos permanecem na consulta da grade. A prévia, o PDF e o Excel usam as mesmas folgas da escala vigente, incluindo as trocas confirmadas.
- Em **Calendário individual**, cada pessoa ocupa uma linha e cada data ocupa uma coluna, com cabeçalhos semanais de segunda a domingo. `T` indica trabalho, `X` folga semanal, `FE` férias, `AF` afastamento, `LM` licença-maternidade, `TR` treinamento e `PA` pré-admissão. Um traço indica data sem escala registrada. O asterisco marca o feriado e o código do dia mostra a situação da pessoa. Os totais por colaborador e por data somam os `X` de todo o ciclo exibido. **Baixar calendário do período** reproduz o recorte em PDF ou Excel, com a revisão indicada no cabeçalho.
- Em **Ajustar escala → Montar semana** ou **Montar mês**, preencha as folgas manualmente, em lote ou por **Geração automática**. Informe, quando disponíveis, os dias em que a equipe pode trabalhar. O gerador procura minimizar, em cada semana, a variação do efetivo produtivo entre os dias de operação. Em semanas com ocorrências, o equilíbrio das folgas nominais tem peso secundário. A aleatoriedade desempata alternativas próximas. As regras de cobertura por função, os dias protegidos, os repousos, as cotas de domingos e os dias fixados fora do recorte continuam obrigatórios.
- Abra **Distribuição diária da proposta automática** para comparar folgas do ciclo e efetivo produtivo. A referência dos dois canteiros de oito pessoas adota `2, 2, 2, 2, 2, 2, 4` em cada semana de operação, com pares por função e rodízio dominical. O efetivo pode variar em feriados ou quando houver ocorrências. A geração tenta preservar a meta quando cobertura, cota ou datas fora do recorte permitem. A cota demonstrativa dos canteiros admite até três domingos no mês, com descanso dominical alternado na referência. Em cinco domingos com quatro postos, são necessários 20 turnos. Uma cota de dois por pessoa oferece 16. Revisões do ciclo anterior valem nas semanas que receberam alterações. As demais semanas usam o ciclo equilibrado. O **Calendário individual**, o PDF e o Excel mostram **Folgas do ciclo/dia** e **Folgas X por dia** quando a equipe é de obra. O total por colaborador soma os **X** visíveis.
- Datas e células de sábados e domingos usam o mesmo verde-claro. Quando um feriado cai no fim de semana, a cor do feriado prevalece e o rótulo mantém o dia da semana. A grade editável traz colunas de sábado, domingo e feriados por semana.
- Os feriados nacionais fixos e 9 de julho, Data Magna do Estado de São Paulo, entram automaticamente. [Lei nº 10.607/2002](https://www.planalto.gov.br/ccivil_03/leis/2002/l10607.htm) · [Lei nº 6.802/1980](https://www.planalto.gov.br/ccivil_03/leis/l6802.htm) · [Lei nº 14.759/2023](https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2023/lei/l14759.htm) · [Lei estadual nº 9.497/1997](https://www.al.sp.gov.br/repositorio/legislacao/lei/1997/compilacao-lei-9497-05.03.1997.html).
- O aniversário da cidade de São Paulo entra automaticamente em **25/01/2027** (segunda-feira) e **25/01/2028** (terça-feira). O rótulo identifica a abrangência municipal da capital. [Lei municipal nº 14.485/2007, art. 10](https://legislacao.prefeitura.sp.gov.br/lei-20000-de-19-de-julho-de-2007/consolidado).
- Use **Feriados municipais** para registrar na sessão as datas confirmadas para a unidade. Para Guarulhos, os exemplos são **08/12/2027** e **08/12/2028**, com o nome **Aniversário de Guarulhos**. A Sexta-feira da Paixão e Corpus Christi aparecem como datas a confirmar conforme o calendário municipal. [Diário Oficial de Guarulhos](https://diariooficial.guarulhos.sp.gov.br/uploads/pdf/1539999038.pdf#page=1) · [Lei nº 9.093/1995](https://www.planalto.gov.br/ccivil_03/leis/l9093.htm).
- O Carnaval aparece em **8 e 9 de fevereiro de 2027** e **28 e 29 de fevereiro de 2028** como ponto facultativo de referência. A Quarta-feira de Cinzas também é sinalizada para conferência de expediente. Quando a legislação local confirmar um feriado, registre-o em **Feriados municipais**. [Decreto paulista nº 71.128/2026](https://normas.sp.gov.br/id/urn%3Alex%3Abr%3Bsao.paulo%3Aestadual%3Adecreto%3A2026-12-21%3B71128) · [Planejamento anual de 2028 do STJ](https://www.stj.jus.br/sites/portalp/SiteAssets/documentos/77025_calendario_stj_2027_Decisoes_21-10-2026%20%281%29.pdf#page=30).
- **Baixar feriados 2027–2028 (PDF)** entrega uma página por ano com o calendário geral, o aniversário de São Paulo e Guarulhos como exemplo municipal. Os cadastros da sessão aparecem na escala. Para regenerar o arquivo de referência, execute `python -m scripts.gerar_calendario_escala` em um ambiente de desenvolvimento com ReportLab.

### Sábado, domingo, feriado e horas extras

#### Abrir um plantão em feriado

1. Confira o feriado em **Consultar escala**. Um feriado oficial ou municipal cadastrado fecha o expediente, inclusive nos canteiros. **F** indica feriado, **PF** plantão confirmado e **CF** folga compensatória. O contador da matriz usa **X** para folgas ordinárias visíveis. O ciclo nominal mantém dois descansos de referência mesmo quando um deles coincide com o feriado. Pontos facultativos seguem o expediente até haver regra local aplicável.
2. Abra **Ajustar escala → Plantão em feriado** e selecione equipe, data e colaboradores disponíveis naquele turno. Informe o fundamento da autorização, incluindo a norma coletiva quando aplicável. A validação preserva os descansos programados e impede convocar pessoas com indisponibilidade registrada.
3. Indique **Pagamento em dobro** ou **Folga compensatória**. Para compensar, selecione outro dia de trabalho disponível. A cobertura e a função obrigatória são conferidas na data compensatória. Quando houver banco de horas válido, registre a referência do instrumento junto à folga. A apuração de horas excedentes e da folha segue o acordo aplicável e o controle de jornada. [Lei nº 605/1949, arts. 8º e 9º](https://www.planalto.gov.br/ccivil_03/leis/l0605.htm) · [CLT, arts. 59 e 70](https://www.planalto.gov.br/ccivil_03/decreto-lei/del5452compilado.htm) · [Guia do MTE](https://www.gov.br/trabalho-e-emprego/pt-br/assuntos/fim-da-escala-6-x-1/escala-5x2).
4. Clique em **Revisar plantão** e **Confirmar e salvar**. A revisão é gravada no SQLite local ou na sessão da demonstração. Se o feriado for municipal cadastrado na sessão, mantenha esse calendário ativo para consultar a revisão. Para cancelar o plantão, retire todos os nomes, confira a prévia e confirme o retorno ao expediente fechado.

No regime geral, a transição passa de até 44 horas e um repouso na escala anterior para até 42 horas e dois repousos semanais de 24 horas desde 16/12/2026. O teto geral é de 40 horas desde 16/12/2027. O salário é preservado. Confira a compensação aplicável à jornada acima de oito horas normais no dia, o intervalo mínimo geral de 11 horas entre jornadas e as regras específicas da categoria. O simulador usa semanas com dois repousos e admite até seis dias seguidos de trabalho. [EC nº 141/2026](https://www.planalto.gov.br/ccivil_03/constituicao/emendas/emc/emc141.htm) · [MTE, dúvidas sobre a escala 5x2](https://www.gov.br/trabalho-e-emprego/pt-br/assuntos/fim-da-escala-6-x-1/escala-5x2).

| Situação | O que verificar |
| --- | --- |
| Sábado previsto na jornada | Pode ser um dia normal. Se sábado for repouso previsto ou feriado, valem as regras dessa condição. |
| Domingo previsto na jornada | Exige que a atividade permita trabalho dominical, escala mensal de revezamento e repousos distribuídos de forma regular. No comércio, pelo menos um domingo de descanso a cada três semanas. Nas demais atividades, preferencialmente pelo menos um a cada quatro semanas. Para empregadas abrangidas pelo art. 386 da CLT, observe o revezamento quinzenal. |
| Feriado trabalhado | Verifique a autorização e o calendário local. No comércio em geral, confira a convenção coletiva e a legislação municipal. No regime geral, feriado ou repouso trabalhado sem compensação cabível tem remuneração em dobro. Para repouso trabalhado, a Portaria orienta compensação na mesma semana, ressalvados os regimes aplicáveis. |
| Horas além da jornada normal | A apuração de horas extras considera os limites contratuais e legais, compensação válida e o adicional mínimo de 50%, observada condição coletiva mais favorável. O dia da semana, por si só, não cria hora extra. A dobra de feriado ou repouso tem fundamento distinto e já existia na regra anterior. |

Dois fins de semana seguidos podem caber em alguns regimes de revezamento. Trabalhar todos os domingos de forma recorrente com folgas fixas na segunda e quarta não atende a frequência das categorias com rodízio obrigatório e contraria a preferência de repouso dominical das demais atividades. A cota do aplicativo é um limite didático e pode ser mais restritiva. [Portaria MTE nº 2.041/2026, arts. 4º e 5º](https://www.gov.br/trabalho-e-emprego/pt-br/assuntos/legislacao/portarias-1/portarias-vigentes-3/Portaria2041de19denovembrode2026compiladaem11.12.26.pdf) · [CLT, arts. 59, 66, 67 e 386](https://www.planalto.gov.br/ccivil_03/decreto-lei/del5452compilado.htm) · [Comércio, Lei nº 10.101/2000](https://www.planalto.gov.br/ccivil_03/leis/l10101compilado.htm) · [Lei nº 605/1949](https://www.planalto.gov.br/ccivil_03/leis/l0605.htm) · [Súmula 146 do TST](https://www.tst.jus.br/documents/d/guest/irr-308-_acordao-pdf#page=9).

**Exemplo.** Com folgas na segunda e quinta, sexta feriado, sábado e domingo trabalhados e novas folgas na terça e quinta seguintes, há quatro dias consecutivos de sexta a segunda. Ainda é preciso conferir autorização, rodízio dominical e horas. As duas folgas da semana seguinte não registram, por si sós, a compensação da sexta-feira feriado. Confira se houve folga compensatória válida e vinculada ao feriado ou a remuneração devida. [Orientações do MTE](https://www.gov.br/trabalho-e-emprego/pt-br/assuntos/fim-da-escala-6-x-1/escala-5x2).

O **empregado** tem direito a descansos e intervalos, salário preservado e remuneração ou compensação devida. Deve cumprir a escala regular, registrar a jornada quando aplicável e apontar divergências. O **empregador** deve comunicar o horário, verificar autorização e norma coletiva, preservar os repousos, organizar o rodízio quando exigido e registrar, compensar ou remunerar corretamente as horas. A grade do simulador mostra alocação planejada. O expediente, o ponto e a folha devem ser conferidos antes de aplicar o calendário em uma operação real. [Orientações do MTE ao empregador](https://www.gov.br/trabalho-e-emprego/pt-br/acesso-a-informacao/perguntas-frequentes/escala-5x2/o-que-o-empregador-deve).

### Trocas individuais e por equipe

Em **Escala 5x2 → Ajustar escala**, selecione o calendário e a equipe.

1. Em **Trocar dias**, selecione qualquer dia com trabalho e folga na equipe. Escolha a pessoa a substituir e um substituto disponível. Em **Por equipe**, selecione várias trocas, com cada pessoa participando de um único par. Nas obras, os pares têm a mesma função.
2. Em uma troca no domingo, a pessoa substituída trabalha no domingo seguinte e a substituta folga. O sistema procura folgas compensatórias na mesma semana e no mesmo mês de cada data, preservando a cobertura diária, as horas e os dias previstos para cada pessoa.
3. Em **Montar mês**, escolha **Em branco** ou **Usar escala atual**. Preencha duas folgas por pessoa e por semana. O preenchimento em lote ajuda a definir folgas para várias pessoas. Edite a grade para acertar as exceções. Nas semanas que atravessam o mês, os dias do mês vizinho já registrados ajudam a validar a combinação.
4. Abra **Calendário e cotas** para ver o saldo de domingos planejados, os dias trabalhados e as folgas. Em **Limites do cenário**, confira a cota mensal e a frequência dominical da simulação. A equipe geral segue o critério quinzenal conservador. Os perfis fictícios de obra cadastrados com repouso quinzenal também têm esse limite.
5. Clique em **Revisar alteração** ou **Revisar escala mensal**. A janela compara cada dia alterado e mostra a contagem de domingos por pessoa e mês. Só **Confirmar e salvar** grava a revisão. A escala semanal e as exportações em PDF e Excel passam a usar a grade confirmada.

Para demonstrar uma troca, selecione **Obras Horizonte · Vale do Cedro**, **10/01/2027** e **Gilberto Farias**. Confira a entrada de **Jorge Meireles**, a devolução em **17/01/2027** e as duas folgas compensatórias na revisão. Para demonstrar uma montagem em branco, escolha uma equipe geral, o modelo **Seg–sáb com duas turmas** e **02/2027**. Preencha sábado e domingo como folgas em lote, escolha cobertura mínima nos dias úteis e revise as mudanças.

O editor verifica cinco dias de trabalho, dois de repouso e até seis dias seguidos de trabalho. Na montagem mensal, confere a cobertura mínima informada. Nos canteiros, confere também o efetivo e as funções da equipe. A cota mensal é um parâmetro de planejamento do cenário. A norma exige revisar a frequência dominical conforme a categoria e as condições aplicáveis. Trabalho em domingos e feriados depende dos requisitos de autorização. [Portaria MTE nº 2.041/2026, arts. 2º a 5º](https://www.gov.br/trabalho-e-emprego/pt-br/assuntos/legislacao/portarias-1/portarias-vigentes-3/Portaria2041de19denovembrode2026compiladaem11.12.26.pdf) · [CLT, arts. 66, 67 e 386](https://www.planalto.gov.br/ccivil_03/decreto-lei/del5452compilado.htm) · [Lei nº 10.101/2000, art. 6º](https://www.planalto.gov.br/ccivil_03/leis/l10101.htm).

O iniciador local do Windows abre o servidor no endereço de loopback e permite guardar as revisões em `dados_locais/escala_5x2.sqlite3`. O arquivo guarda alterações por identificador fictício, equipe, modelo e versão da base. Na publicação e em execução de rede, os ajustes ficam isolados por sessão. O Excel continua sendo a referência de demonstração.

## Processo recomendado para uma empresa

1. inventariar jornadas, contratos, sindicatos e locais;
2. mapear demanda por hora/dia e competências mínimas;
3. simular cobertura e custo sem reduzir salário;
4. validar descanso, intervalos e adicionais;
5. negociar/registrar instrumentos coletivos quando aplicável;
6. comunicar pessoas e lideranças;
7. configurar ponto, folha, escalas e alertas;
8. acompanhar horas extras, absenteísmo, SLA, segurança e satisfação;
9. revisar desvios com RH/jurídico e representantes envolvidos.

## Testes de fronteira

A suíte confirma:

- 15/12/2026 → divisor 220;
- 16/12/2026 → divisor 210;
- 15/12/2027 → 42 horas e divisor 210;
- 16/12/2027 → 40 horas e divisor 200;
- cada pessoa gerada em uma semana completa 5x2 recebe cinco dias de trabalho e duas folgas;
- o modelo de duas turmas tem trabalho de segunda a sábado e folga para todos no domingo.

## Uso responsável

O painel deve apoiar diálogo e planejamento, não vigilância individual ou metas que incentivem risco. Produtividade deve ser analisada junto com segurança, qualidade, retrabalho, complexidade e condições de trabalho.

## Remanejar entre obras

1. Abra **Ajustar Escala → Remanejar entre obras** e escolha as obras de destino e origem. Selecione ano, mês e semana, depois a função e o colaborador da origem. O cadastro de integrantes dos canteiros determina as funções disponíveis.
2. Confira as colunas da prévia. **Equipe** mostra a quantidade total de pessoas em operação, e **Função** mostra quantas exercem a função selecionada. Escolha os dias de apoio e confira a coluna **Disponibilidade**. A pessoa usa seus turnos já escalados, com os horários e descansos vigentes. Folgas, férias, treinamentos, feriados e turnos já cedidos impedem a movimentação naquele dia.
3. Clique em **Revisar remanejamento** e confirme somente quando a origem preservar seu efetivo mínimo e a cobertura das funções obrigatórias. A confirmação atualiza as duas revisões juntas. Na consulta, a origem mostra **RM** e o destino mostra **AP**. A demonstração guarda a revisão na sessão. A execução local usa uma transação SQLite.

No exemplo de **29/03 a 04/04/2027**, Vale do Cedro precisa de cobertura por férias. Serra Clara também conta com apenas um auxiliar ativo naquela semana, pois o outro está em pré-admissão. A prévia mostra a perda da função na origem em um dia em que o auxiliar está escalado, e o remanejamento fica bloqueado. Um cenário viável na mesma base é **02/06/2027**, quando Serra Clara tem dois auxiliares no turno e pode ceder um deles mantendo a cobertura.
