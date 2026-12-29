# Cenários e roteiro de aceite

Os números e horários abaixo são fictícios. Use-os para exercitar a escala e substituir pelas condições confirmadas de cada unidade. Registre a lista de funções, a demanda e o resultado esperado antes de montar a grade.

## Cenários por operação

| Operação | Exemplo de configuração | Conferência na primeira entrega |
| --- | --- | --- |
| Escritório ou loja de segunda a sexta | Turno 08:00–17:00 com uma hora de intervalo, 40 horas líquidas em cinco dias. Atendimento mínimo de duas pessoas nos horários de maior movimento. Folgas sábado e domingo. | Consulte a escala semanal e simule uma ausência na quarta. Se o mínimo cair de duas para uma pessoa, sinalize a falta de uma. Confira o horário de retorno após o intervalo. |
| Loja de segunda a sábado | Turma A de segunda a sexta. Turma B de terça a sábado. Com turnos uniformes, cada turma tem cinco dias de trabalho. | Confira na segunda a cobertura da turma A e no sábado a da turma B. Se a turma de sábado não cobrir o pico, proponha redistribuir pessoas qualificadas ou revisar o efetivo. |
| Padaria de segunda a sexta | Produção 06:00–15:00 e atendimento 08:00–17:00, ambos com uma hora de intervalo no exemplo. A produção começa antes da abertura ao público. | Confira produção às 06:00 e balcão na abertura. Simule treinamento na produção e verifique se há alguém habilitado nos intervalos e na passagem de turno. |
| Supermercado com sete dias de operação | [Perfil de exemplo](../assets/perfil-empresa.exemplo.toml) com abertura, fechamento e mínimos por faixa. Configure caixa, reposição e liderança conforme a unidade. | Verifique feriados, rodízio de domingo na virada do mês, cobertura nos intervalos e autorização de cada grupo. Identifique a faixa e a função quando não houver substituto. |
| Obras com operação contínua | Duas ou mais turmas, efetivo por função e canteiro, turnos de referência e devolução de domingo somente se prevista. | Confirme que a presença em treinamento fica fora da cobertura produtiva, que a mesma função é coberta na substituição e que uma devolução bloqueada preserva a revisão anterior. |

### Detectar um caso sem solução rapidamente

Quando os turnos são disjuntos e cada pessoa só pode cobrir um por dia, some as vagas-turno exigidas e compare com os turnos disponíveis das pessoas qualificadas. O cenário que exige três caixas por turno, em dois turnos por dia durante sete dias, precisa de pelo menos 42 vagas-turno semanais. Oito caixas com cinco turnos cada fornecem no máximo 40, antes de ausências e restrições. Sinalize o déficit de pelo menos dois turnos e confira em quais faixas falta pessoal. Passar nessa conta é apenas condição inicial para testar a escala por faixa e pessoa.

## Roteiro para quem monta a escala

1. Escolha **Unidade**, **Equipe** e **Semana** ou **Mês**. Confira dias em que a unidade abre, quantidades mínimas e ausências antes de gerar a primeira versão.
2. Comece com as folgas padrão ou uma escala já confirmada. Para uma exceção, selecione a pessoa e a data. Em operação com muitos turnos, use a geração automática se disponível e ajuste o rascunho onde necessário.
3. Abra a revisão e compare mudanças de dia, horário, folga e cobertura. Em caso de falta de substituto, confirme equipe, função, regra e data de retorno da pessoa. Se o mínimo continuar descoberto, deixe a escala como rascunho e encaminhe a pendência a quem define a cobertura.
4. Confirme a escala quando a revisão estiver pronta. Consulte a versão aprovada e escolha o arquivo. Para comunicação, o PDF semanal deve trazer unidade, datas completas, turno/folga e revisão. Para análise, o XLSX diário deve trazer uma linha por pessoa e data ou por alocação quando houver mais de um turno autorizado. A grade mensal pode ser dividida em semanas no PDF para preservar a leitura.

## Matriz de testes

Execute os testes aplicáveis ao perfil. Use dados fictícios e registros esperados que possam ser comparados com a grade e o arquivo final.

| Cenário | Resultado esperado |
| --- | --- |
| Uma semana 5x2 uniforme de 42 h com regime de compensação validado no cenário | Cinco dias de 504 minutos líquidos. Com entrada às 07:00 e 60 minutos de intervalo, saída às 16:24. |
| Uma semana de 40 h com a mesma entrada e intervalo | Cinco dias de 480 minutos líquidos. Saída às 16:00. Caso atravesse uma mudança de vigência, cada dia usa sua regra. |
| Semana que cruza o mês ou o ano | Mostra o intervalo completo e mantém a mesma revisão quando consultada pelos dois meses. Valida dias consecutivos e a frequência dominical com os vizinhos do recorte. |
| Turno repartido em faixas com intervalo ou noturno, se aplicável | O período de intervalo fica fora da cobertura real. Na passagem da meia-noite, a alocação e o repouso ficam coerentes com a regra do destino. |
| Função insuficiente mesmo com efetivo total suficiente | Alerta sobre a função e a faixa faltantes. Mantém a versão anteriormente confirmada. |
| Pré-admissão, férias, licença e treinamento | Grade, totais e exportação refletem a ocorrência. Ausência fica sem horário de turno. Treinamento mantém as horas previstas e é tratado separadamente na cobertura. |
| Férias integrais, fracionadas e com abono | Com direito a 30 dias no exemplo, fecha os totais 30, 15 + 15 ou 20 + 10 de abono. Valida início, fim, prazo e conflito de datas. |
| Feriado no fim de semana | Mantém o dia da semana e identifica o feriado. Aplica o expediente e a autorização do grupo naquela unidade. |
| Troca com devolução indisponível ou compensação fora das regras | A prévia explica o conflito. Nenhum dos dias da troca é gravado em separado. |
| Dois aprovadores com a mesma prévia | A primeira confirmação grava uma revisão. A segunda detecta a versão anterior e exige nova conferência. |
| Acesso entre duas empresas ou unidade sem autorização | A tela, a gravação e o download negam acesso aos dados fora do escopo. O relatório operacional restringe detalhes de ocorrência, mesmo quando o usuário autorizador pode vê-los na tela de RH. |
| Saída em PDF e XLSX | Imprima e reabra os arquivos. Confira cabeçalhos, cores, pessoa, revisão, período, horários e precisão. Texto importado permanece texto no Excel, inclusive se começar com sinal de fórmula. |

### Referência de teste no Projeto Engenharia

- `tests/test_escala.py` cobre os modelos, vigências e horários da jornada.
- `tests/test_ajustes_escala.py` cobre trocas, geração, calendário e persistência local.
- `tests/test_pessoas_escala.py` cobre vacância pré-admissão, férias, licença, treinamento e cobertura.
- `tests/test_exportacao_escala.py` cobre semanas fechadas, PDF e XLSX.
- `tests/test_app.py` exercita a guia pelo AppTest, inclusive os turnos da obra na mudança de vigência.

### Registro de entrega

Para cada caso relevante, guarde a versão, o ambiente, o período, a unidade, o resultado esperado e o observado. Separe testes locais, navegador emulado e homologação real. Em produção, confirme que as revisões autorizadas sobrevivem a uma nova sessão e que o backup escolhido pode ser restaurado. Use evidências fictícias em repositórios públicos e materiais de treinamento.
