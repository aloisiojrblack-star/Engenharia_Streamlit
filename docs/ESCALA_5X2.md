# Escala 5x2 — cenário do projeto

Data de referência documental: **23/12/2026**.

O projeto parte da Emenda Constitucional 141/2026 e do início informado em 16/12/2026. A aplicação é uma ferramenta de planejamento e não substitui convenção coletiva, acordo, controle de ponto ou análise trabalhista individual.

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

`src/escala_trabalho.py` cria sete registros por pessoa. Na tela, **Cobertura** mostra trabalho e folga por turma e o total de pessoas por dia. **Escala individual** mostra o detalhe por pessoa e permite baixar o CSV. **Salário-hora** simula o efeito do divisor.

| Modelo 5x2 | Trabalho | Folgas |
|---|---|---|
| Segunda a sábado com duas turmas | Turma A de segunda a sexta e turma B de terça a sábado | Turma A sábado e domingo. Turma B domingo e segunda |
| Segunda a sexta | Segunda a sexta | Sábado e domingo |
| Terça a sábado | Terça a sábado | Domingo e segunda |
| Cobertura diária | Cinco dias por turma | Duas folgas alocadas por turma |

As semanas completas de transição distribuem 42 horas em cinco dias de 8h24 na simulação. A etapa seguinte distribui 40 horas em cinco dias de 8h. Uma semana que atravessa um marco é identificada na tela e usa a referência de cada dia. O cenário anterior usa 8 horas de segunda a sexta e 4 horas no sábado. [Orientações do MTE sobre repousos e transição](https://www.gov.br/trabalho-e-emprego/pt-br/assuntos/fim-da-escala-6-x-1).

O gerador de referência é uma heurística de demonstração. Os registros representam turnos diurnos fictícios. As 8h24 diárias pressupõem compensação de jornada no cenário. Férias, feriados, adicionais, insalubridade e instrumentos coletivos específicos precisam ser conferidos antes de aplicar a escala a uma empresa.

## Ajustes e montagem mensal

Em **Escala 5x2 → Ajustar escala**, selecione o calendário e a equipe.

1. Em **Trocar dias**, selecione qualquer dia com trabalho e folga na equipe. Escolha a pessoa a substituir e um substituto disponível. Em **Por equipe**, selecione várias trocas, com cada pessoa participando de um único par. Nas obras, os pares têm a mesma função.
2. Em uma troca no domingo, a pessoa substituída trabalha no domingo seguinte e a substituta folga. O sistema procura folgas compensatórias na mesma semana e no mesmo mês de cada data, preservando a cobertura diária, as horas e os dias previstos para cada pessoa.
3. Em **Montar mês**, escolha **Em branco** ou **Usar escala atual**. Preencha duas folgas por pessoa e por semana. O preenchimento em lote ajuda a definir folgas para várias pessoas. Edite a grade para acertar as exceções. Nas semanas que atravessam o mês, os dias do mês vizinho já registrados ajudam a validar a combinação.
4. Abra **Calendário e cotas** para ver o saldo de domingos planejados, os dias trabalhados e as folgas. Em **Limites do cenário**, confira a cota mensal e a frequência dominical da simulação. A equipe geral segue o critério quinzenal conservador. Os perfis fictícios de obra cadastrados com repouso quinzenal também têm esse limite.
5. Clique em **Revisar alteração** ou **Revisar escala mensal**. A janela compara cada dia alterado e mostra a contagem de domingos por pessoa e mês. Só **Confirmar e salvar** grava a revisão. A escala semanal e os CSVs passam a usar a grade confirmada.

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
