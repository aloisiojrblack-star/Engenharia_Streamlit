# Reforma tributária 2027 — cenário do projeto

Data de referência documental: **23/12/2026**.

Este documento explica as premissas implementadas; não é parecer jurídico, fiscal ou contábil. Alíquota efetiva, crédito, documento e obrigação dependem de regime, atividade, classificação, local, benefícios e regulamentação aplicável.

## Mudança de data em 2027

O cronograma geral previa a entrada da CBS e o teste do IBS em 2027. Em 21/12/2026, foi homologado acordo com eficácia nacional que preserva, durante janeiro e fevereiro de 2027, o regime vigente em 31/12/2026 e desloca o início de CBS, IBS e Imposto Seletivo para **01/03/2027**.

Fonte: [AGU — acordo adia início da reforma tributária](https://www.gov.br/agu/pt-br/comunicacao/noticias/ministro-toffoli-homologa-acordo-e-adia-inicio-da-reforma-tributaria).

O projeto usa essa data em `src/configuracao.py` e em testes de fronteira.

## Parâmetros gerais usados

| Período | PIS | Cofins | CBS | IBS | Observação |
|---|---:|---:|---:|---:|---|
| até 28/02/2027 | 0,65% | 3,00% | 0% | 0% | premissa demonstrativa de regime cumulativo; não universal |
| desde 01/03/2027 | 0% | 0% | 10,4% | 0,1% | padrão geral de transição usado no simulador |

A referência oficial divulgada para 2027 é CBS padrão de 10,4% e IBS de 0,1%, após a redução de 0,1 ponto percentual prevista para a CBS. Fonte: [Ministério da Fazenda — cartilha da CBS](https://www.gov.br/fazenda/pt-br/assuntos/noticias/2026/dezembro/cartilha-da-receita-federal-tira-duvidas-sobre-a-cbs-e-desmonta-boatos-sobre-a-reforma-tributaria/).

O PIS/Cofins anterior varia conforme regime e operação. Os 0,65% e 3,00% foram escolhidos apenas para tornar o comparativo didático. Antes de uso real, substitua os parâmetros pela situação apurada por profissional habilitado.

## Como era e como fica no simulador

A aba **Como era × como fica** compara a mesma base, regime, ISS, DAS/outros e créditos informados na tela para 28/02/2027 e 01/03/2027. A diferença é o valor posterior menos o anterior. A variação percentual divide a diferença pelo valor anterior e aparece como traço quando esse valor é zero. A coluna **Resultado** mostra a direção, inclusive para tributos novos.

No exemplo regular de R$ 10.000,00, com ISS de 5% e créditos zero, o total do documento passa de R$ 10.000,00 para R$ 11.050,00 (+10,50%). A carga simulada passa de R$ 865,00 para R$ 1.550,00 (+79,19%). São medidas diferentes, pois o total do documento agrega CBS/IBS destacados e a carga agrega os tributos da memória e desconta os créditos aplicáveis.

| Tema | Cenário anterior demonstrativo | Cenário desde 01/03/2027 |
|---|---|---|
| tributos do consumo federais | PIS e Cofins | CBS |
| componente subnacional em transição | ISS parametrizado | IBS 0,1% e ISS parametrizado |
| total do documento | valor base | valor base + CBS + IBS |
| crédito de fornecedor | não modelado neste MVP | potencial condicionado e rastreável |
| cálculo | taxas dentro da memória | CBS/IBS mostrados por fora |
| controle | agregado | tendência de conciliação por documento e split payment |

O cronograma oficial informa que a redução gradual de ICMS e ISS e o crescimento de IBS ocorrem entre 2029 e 2032, com conclusão em 2033. Fonte: [Receita Federal — entenda a reforma](https://www.gov.br/receitafederal/pt-br/acesso-a-informacao/acoes-e-programas/reforma-tributaria-do-consumo/entenda/entenda-a-reforma-tributaria-do-consumo/).

## Notas fiscais e recibos

Processos recomendados:

1. confirmar o documento eletrônico aplicável à operação e ao município;
2. atualizar emissor/ERP e testar em ambiente homologado;
3. guardar classificação, base, taxas, benefícios e vínculo contratual;
4. conciliar valor base, CBS, IBS, ISS, retenções e recebimento;
5. tratar rejeições e cancelamentos com trilha de auditoria;
6. não usar recibo para substituir nota quando houver obrigação de documento fiscal.

A Receita e o Comitê Gestor consolidaram regras de documentos eletrônicos, incluindo NF-e, NFC-e e NFS-e. Fonte: [Receita Federal — documentos fiscais eletrônicos](https://www.gov.br/receitafederal/pt-br/assuntos/noticias/2026/dezembro/reforma-tributaria-receita-federal-e-comite-gestor-do-ibs-consolidam-regras-sobre-documentos-fiscais-eletronicos/).

O projeto não emite nem transmite documento; apenas calcula uma prévia educacional.

## Fornecedores e créditos

O MVP só calcula crédito potencial quando três controles estão marcados:

- documento fiscal idôneo;
- tributo extinto/pago;
- uso na atividade empresarial.

Isso é deliberadamente simplificado. A Lei Complementar 214/2025 disciplina CBS/IBS, creditamento e split payment. Consulte o texto consolidado: [Planalto — LC 214](https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp214compilado.htm).

Em produção, cada crédito precisa de documento, fornecedor, classificação, período, valor, evento de extinção e justificativa de bloqueio ou apropriação.

## Pagamentos de funcionários

CBS é tributo sobre consumo, não um imposto calculado sobre salário. A folha e os pagamentos continuam exigindo regras trabalhistas, previdenciárias e de imposto de renda próprias. Por isso:

- a tela tributária não aplica CBS ao salário;
- a tela de escala simula divisor e valor-hora;
- a aba `Folha` é fictícia e não reproduz uma folha legal completa;
- qualquer integração de pagamento ou eSocial está fora do escopo.

## Regimes do simulador

- **Regular:** calcula os componentes da regra vigente e adiciona CBS/IBS por fora após o corte.
- **Simples tradicional:** não destaca CBS/IBS no documento do modelo; `DAS/outros` é um parâmetro manual.
- **Simples híbrido:** permite destaque CBS/IBS e um componente adicional parametrizado.

Esses nomes representam cenários de análise, não uma recomendação de opção tributária.

## Governança de mudança

Para atualizar uma regra:

1. registrar a fonte oficial e data de consulta;
2. alterar constante/parâmetro, nunca somente o texto da tela;
3. criar teste antes, no dia e depois da vigência;
4. atualizar Excel, documentação e changelog;
5. obter revisão fiscal/jurídica;
6. manter a versão anterior para auditoria.

