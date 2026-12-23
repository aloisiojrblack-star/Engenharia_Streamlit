# Parte 3 — instalações, elétrica e comissionamento

## Objetivo

A Parte 3 transforma P021–P030 em uma tela única, compacta e responsiva. O usuário escolhe a etapa, o período e alterna entre um gráfico e os registros reconciliáveis sem acumular visuais na vertical. A tabela tem altura limitada e rolagem interna para favorecer notebook, tablet, celular e gravação de vídeo.

Todos os nomes, projetos, locais, responsáveis, tags e resultados são fictícios. A tela apoia análise; não libera mobilização, parada, energização, comissionamento ou aceite contratual.

## Etapas implementadas

| Código | Etapa | Indicadores centrais | Origem principal |
|---|---|---|---|
| P021 | Carteira de instalações | instalações, andamento, conclusão, bloqueios, prazo | `Instalacoes` |
| P022 | Prontidão do local | requisitos, prontidão, pendências e vencimentos | `Prontidao_Instalacoes` |
| P023 | Janelas de parada | janelas aptas, duração, materiais e autorização | `Janelas_Parada` |
| P024 | Avanço de montagem | quantidades prevista, instalada e aceita | `Avanco_Montagem` |
| P025 | Ativos elétricos | situação, inspeções, anomalias e intervenções | `Ativos_Eletricos` |
| P026 | Inspeções elétricas | gravidade, prazo, correção e encerramento | `Inspecoes_Eletricas` |
| P027 | Testes de aceitação | execução, primeira aprovação, correção e pendências | `Testes_Aceitacao` |
| P028 | Pendências de comissionamento | bloqueios, vencimento, idade e instalações afetadas | `Pendencias_Comissionamento` |
| P029 | Horas de instalação | horas orçadas, apontadas e desvio | `Horas_Instalacao` |
| P030 | Entrega técnica | completude, documentação, treinamento e aceite | `Entregas_Tecnicas` |

## Regras de cálculo

### Prontidão

`prontidão geral = itens prontos ÷ requisitos avaliados`

Um local só é contado como pronto quando todos os seus requisitos estão em `Pronto`. Item pendente com data limite anterior ao fim do filtro é classificado como vencido. O indicador não substitui inspeção de campo ou autorização formal.

### Viabilidade da janela

Uma janela é `Apta` somente quando, simultaneamente:

- o cliente a autorizou;
- os materiais estão disponíveis;
- a duração prevista não excede as horas autorizadas.

`folga em horas = horas autorizadas − duração prevista`

Aptidão no painel não equivale a permissão de trabalho, bloqueio e etiquetagem, análise de risco ou liberação de área.

### Avanço ponderado

Para cada etapa de montagem:

`avanço aceito da etapa = quantidade aceita ÷ quantidade prevista`

`parcela ponderada = avanço aceito da etapa × peso da etapa`

`avanço ponderado da instalação = soma das parcelas ÷ soma dos pesos`

Na base demonstrativa, os pesos somam 100% por instalação e as quantidades obedecem `aceita ≤ instalada ≤ prevista`.

### Ativos e inspeções elétricas

As inspeções são relacionadas por `ativo_eletrico_id`. Anomalia aberta é uma inspeção cujo status ainda não é `Encerrada`; vencida é a anomalia não encerrada após o prazo de correção. O histórico de manutenção é ligado ao ativo industrial e cada evento é contado uma única vez no indicador executivo, mesmo quando há mais de um componente elétrico associado.

As gravidades da base são sintéticas e não constituem diagnóstico técnico.

### Testes de aceitação

`taxa de primeira aprovação = aprovados na primeira tentativa ÷ testes executados`

Os marcadores `primeira_aprovacao` e `aprovacao_apos_correcao` são mutuamente exclusivos. Testes `Reprovado` ou `Pendente` permanecem no saldo que impede a conclusão demonstrativa.

### Pendências de comissionamento

Uma pendência aberta é considerada vencida após seu prazo. A idade usa a data de encerramento para itens concluídos e o fim do filtro para itens abertos. Apenas o impacto `Bloqueia aceite` impede a entrega no indicador demonstrativo.

### Horas de instalação

`desvio em horas = horas apontadas − horas orçadas`

`desvio percentual = desvio em horas ÷ horas orçadas`

Horas planejadas sem execução permanecem com zero apontado; não são convertidas em registro ausente.

### Entrega técnica

`completude = itens entregues ÷ itens previstos`

Uma instalação é completa apenas quando todos os itens previstos — documentação, testes, treinamento e aceite do cliente — estão marcados como `Entregue`.

## Modelo e validações

A base adiciona 24 instalações, 144 requisitos de prontidão, 48 janelas, 96 registros de avanço, 72 ativos elétricos, 108 inspeções, 96 testes, 72 pendências, 96 registros de horas e 96 itens de entrega.

As chaves são únicas e as relações com contratos, ativos, equipes e instalações são validadas antes da renderização. Datas permanecem dentro do intervalo de 01/01/2027 a 30/06/2028. Os testes verificam fórmulas, limites, relações e as dez etapas no `AppTest` do Streamlit.

## Limitações de segurança e uso

- Não inserir dados reais de clientes, trabalhadores, ativos, instalações ou responsáveis no arquivo público.
- Não usar o status da tela como autorização de parada, trabalho elétrico, energização ou aceite.
- Não substituir procedimentos legais, normas técnicas, profissional habilitado, PT, bloqueio ou validação contratual.
- Integração futura exige autenticação, autorização por papel e contrato, trilha de auditoria, segregação de ambientes e mínimo privilégio.
