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

É uma heurística de demonstração. Ela não considera automaticamente:

- intervalo intrajornada e interjornada;
- jornada noturna e adicionais;
- feriados, férias, afastamentos ou treinamento;
- atividades insalubres/perigosas;
- turnos ininterruptos e regras especiais;
- compensação, banco de horas ou convenção coletiva;
- necessidade mínima de profissional habilitado por frente.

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
