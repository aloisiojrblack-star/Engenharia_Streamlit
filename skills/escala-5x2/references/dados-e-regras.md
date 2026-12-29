# Dados, regras e permissões

Use esta referência ao preparar a importação, definir uma regra por vigência ou implantar a escala para uma empresa. O [perfil de exemplo](../assets/perfil-empresa.exemplo.toml) contém dados sintéticos. As chaves são uma proposta de configuração para adaptar no destino.

## Contrato de dados

| Entidade | Campos essenciais | Validação |
| --- | --- | --- |
| Unidade | `empresa_id`, `unidade_id`, nome, município, UF, fuso, dias e janelas de operação | Chave única dentro da empresa. Calendário e horários vinculados à unidade. |
| Pessoa e vínculo | `pessoa_id`, `empresa_id`, `unidade_id`, equipe, cargo, funções autorizadas, data de admissão e desligamento quando houver, regra de jornada | Use identificador estável. Cargo serve à exibição. Função ou competência condiciona a alocação. Confira a vigência da lotação e a habilitação para substituições. |
| Regra de jornada | ID, vigência, grupo abrangido, carga em minutos, folgas, intervalos, repouso entre turnos, política dominical, fonte, data e responsável pela aprovação | Detecte sobreposição de vigências para o mesmo âmbito. A carga contratual e o limite aplicável são campos distintos. |
| Turno e demanda | `turno_id`, dia, início, fim, intervalo com janela, unidade, função, mínimo por faixa | Horário local na entrada. Trate turnos que atravessam a meia-noite se estiverem no escopo. Exija mínimos compatíveis com a função, a faixa e a unidade. |
| Calendário | Data local, município ou UF, tipo de dia, nome, fonte, regra de funcionamento e vigência | Distinga feriado, ponto facultativo, suspensão de expediente e data a confirmar. Uma mesma data pode ter tratamento distinto por unidade. |
| Férias e outros eventos | `ocorrencia_id`, `pessoa_id`, tipo, início e fim inclusivos, status, impacto sobre presença e cobertura | Confira vínculo, datas e sobreposição de eventos incompatíveis. Separe planejamento de afastamento confirmado. O cadastro de planejamento dispensa diagnóstico, CID e laudo. |
| Escala e revisão | `empresa_id`, `unidade_id`, `pessoa_id`, `data`, `turno_id` quando aplicável, estado, revisão, autor e momento da confirmação | Dentro da escala diária de turno único, uma linha por pessoa e data em cada revisão. Se o contrato permitir mais de um turno ao dia, use o identificador de cada alocação e teste sobreposição. |

Na importação, preserve chaves como texto, leia datas com formato definido pela fonte e apresente rejeições por linha e coluna. Verifique duplicatas, referências inexistentes, datas invertidas e horários ilegíveis. Guarde a identificação da remessa para permitir conferência e evitar duplicação em reenvios. A remessa aprovada é a entrada do planejamento.

### Correspondência com a base do Projeto Engenharia

| Origem Excel | Campos a aproveitar |
| --- | --- |
| `Colaboradores` e `Equipes` | `colaborador_id`, `nome_ficticio`, `equipe_id`, `cargo`, `funcao`, `data_admissao`, `grupo_escala`, `turno`. A descrição da equipe vem de `Equipes`. |
| `Membros_Obras`, `Obras` e `Ciclos_Obra` | `membro_id`, `obra_id`, `nome_ficticio`, `cargo`, `funcao`, `turma`, `data_admissao`. `Obras` fornece canteiro, equipe, intervalo e efetivo mínimo. Os ciclos fornecem fases e folgas. |
| `Ferias_5x2` | `ferias_id`, `pessoa_id`, `inicio_aquisitivo`, `fim_aquisitivo`, `disponivel_desde`, `prazo_concessivo`, `dias_direito`, `parcela`, `dias_gozo`, `dias_abono`, `fracionamento_aceito`, `data_inicio`, `data_fim`. |
| `Ocorrencias_5x2` | `ocorrencia_id`, `pessoa_id`, `tipo`, `data_inicio`, `data_fim`. O vínculo admite IDs das equipes gerais e dos membros de obra. |

No destino, mapeie a separação entre `colaborador_id` e `membro_id` para o identificador de pessoa do cliente. Use a lotação efetiva de cada data. Se a empresa movimenta uma pessoa entre unidades, conte uma única presença por faixa e impeça alocações simultâneas.

## Regras da programação

1. Gere a grade nominal com a jornada contratual, as folgas e os turnos válidos naquela data. Trate horas e intervalos internamente em minutos. Exemplo de cálculo: 42 horas uniformes em cinco dias correspondem a 504 minutos líquidos por dia, ou 8h24. Confirme a regra de compensação aplicável antes de usar essa distribuição. [MTE, orientações ao empregador](https://www.gov.br/trabalho-e-emprego/pt-br/acesso-a-informacao/perguntas-frequentes/escala-5x2/o-que-o-empregador-deve)
2. Projete as ocorrências e a admissão. Férias, licenciados, afastados e pessoas fora da vigência do vínculo ficam indisponíveis nas datas correspondentes. Treinamento mantém as horas de presença nos dias previstos e fica fora do efetivo produtivo quando não cobre a função. Preserve o rótulo da ocorrência, inclusive quando ela coincidir com uma folga nominal.
3. Calcule a cobertura separadamente. Conte somente pessoas qualificadas, disponíveis e alocadas na faixa. Desconte intervalos quando eles descobrirem a operação. Confira as fronteiras de turno, dias consecutivos, repouso semanal, sequência de domingos e regras das viradas. Uma cota de domingos dentro do mês é um parâmetro de planejamento. Valide também a frequência de repouso em janelas que cruzam meses.
4. Valide a proposta após editar, antes de confirmar e após alterações concorrentes. A validação manual e a automática devem usar as mesmas regras. Uma troca de domingo e sua devolução, quando previstas pelo cliente, devem ser registradas juntas com os demais ajustes necessários.
5. Para férias, calcule o direito e o prazo com aritmética de meses de calendário. Considere as regras aplicáveis ao início do gozo, à duração, ao fracionamento e ao abono. O exemplo de direito integral usa 30 dias corridos, com opções de 30, 15 + 15 com concordância, ou 20 de gozo + 10 de abono a pedido do empregado. Registre cada parcela e verifique o total do ciclo. [CLT, arts. 129–135 e 143](https://www.planalto.gov.br/ccivil_03/decreto-lei/del5452compilado.htm)

### Parâmetros trabalhistas por cliente

- Registre categoria, município, vínculo, condição especial aplicável e instrumento coletivo. Confira jornada, dias de repouso, intervalos, rodízio, férias, trabalho em domingos e feriados e vigência. Guardar a fonte junto com a regra permite explicar uma revisão após mudança normativa. [FAQ oficial da Escala 5x2](https://www.gov.br/trabalho-e-emprego/pt-br/assuntos/fim-da-escala-6-x-1/escala-5x2) e [CLT](https://www.planalto.gov.br/ccivil_03/decreto-lei/del5452compilado.htm)
- Para o comércio, verifique o enquadramento da atividade, inclusive em unidades com produção própria. Confira os requisitos do trabalho aos domingos e feriados no município, o ato aplicável e os instrumentos coletivos. Separe no cadastro a decisão sobre abrir a unidade, a autorização para escalar cada grupo e a forma de tratar compensações ou pagamentos. [Lei nº 10.101/2000](https://www.planalto.gov.br/ccivil_03/leis/l10101compilado.htm) e [MTE, feriados no comércio](https://www.gov.br/trabalho-e-emprego/pt-br/noticias-e-conteudo/2026/julho/portaria-regulamenta-o-trabalho-no-comercio-durante-os-feriados)
- Se a exigência depender de norma ainda pendente de conferência, marque o período como pendente para publicação. Continue a simulação com cenário identificado. Quando uma regra mudar, mantenha a versão já publicada e reavalie as propostas futuras afetadas antes de liberar outra revisão.

## Permissões e persistência

| Perfil de exemplo | Acesso a conferir |
| --- | --- |
| Planejamento | Montar e revisar rascunhos das unidades atribuídas. Visualizar disponibilidade operacional. |
| RH ou aprovador | Confirmar revisões conforme autorização. Consultar motivos de ocorrência apenas quando necessários à função. |
| Gestor de unidade | Ler escala e cobertura das unidades atribuídas. Exportar relatório operacional autorizado. |
| Colaborador | Ler a escala publicada dentro do escopo de consulta definido pela empresa. |

A visualização operacional pode usar `Indisponível` no lugar de informações de saúde. Aplique minimização aos dados de entrada, telas, arquivos, logs, cache e backups. Defina acesso, retenção e descarte com o responsável pelo tratamento. Dados referentes à saúde demandam análise específica, inclusive de base legal e salvaguardas. [LGPD, arts. 5º, 6º, 11 e 46](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709compilado.htm)

Em operação compartilhada, use a empresa e a unidade no escopo das consultas e das revisões. Quando alguém confirmar, compare a revisão esperada e grave a nova revisão junto com seu histórico na mesma transação. Se outra pessoa confirmou uma versão entre a prévia e a gravação, peça nova revisão da proposta. Exporte a versão consultada e mantenha autoria e data. Guarde credenciais no ambiente de execução e teste a restauração com dados fictícios antes de migrar.
