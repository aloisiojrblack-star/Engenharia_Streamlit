---
name: escala-5x2
description: Planeja, implanta ou adapta uma guia ou aplicativo independente de Escala 5x2 para equipes no Brasil. Use para configurar jornadas, folgas, revezamento, cobertura, férias e afastamentos, ou para gerar, revisar e exportar escalas semanais e mensais em obras, escritórios, supermercados, lojas e padarias.
---

# Escala de Trabalho 5x2

Use este fluxo para integrar a escala a um projeto existente, estruturar um aplicativo independente ou preparar uma escala e seu relatório. Preserve a linguagem, a infraestrutura e a forma de trabalho já escolhidas para o projeto.

## Roteiro

1. Identifique o resultado pedido. Para uma escala ou relatório, use o calendário e a equipe fornecidos. Para um módulo, localize as regras, o cadastro, as permissões e a persistência existentes. Para um aplicativo independente, comece pelo cadastro, montagem, revisão e consulta da primeira unidade.
2. Preencha o [perfil de empresa](assets/perfil-empresa.exemplo.toml) ou traduza os parâmetros para a configuração do projeto. Confirme município, vigência, jornada por grupo, intervalos, dias de operação, demanda por faixa e função, autorizações, rodízio dominical e fonte das ausências. Use valores fictícios explícitos quando o pedido for demonstrativo. Para aplicação real, trate regra, autorização ou vigência pendente como bloqueio da publicação afetada e prossiga com as etapas independentes.
3. Mantenha separadas a escala planejada, a presença e a cobertura produtiva. Projete as ocorrências por pessoa e data antes de medir capacidade. Treinamento ocupa o turno previsto e pode ficar fora da cobertura operacional. Use o calendário e a regra de cada data, inclusive na virada de mês ou de vigência.
4. Gere a proposta manualmente ou com otimização quando necessário. Aplique as validações também à proposta editada. Explique a data, a faixa e a função quando faltar cobertura. Preserve as folgas e restrições nos limites do recorte. Qualquer devolução de domingo é uma regra de negócio configurável, sujeita à disponibilidade nas duas datas.
5. Mostre a comparação antes/depois antes da confirmação. Em alterações persistentes, confira a revisão atual no momento de gravar e registre a autoria. Quando o pedido permitir, exporte a escala aprovada com período, unidade, revisão e horários. Autorize os downloads com o mesmo escopo da tela e use apenas os campos necessários.
6. Execute os testes correspondentes ao perfil. Registre as regras usadas, as decisões de configuração e o que foi validado em cada ambiente. Preserve dados sintéticos em exemplos públicos.

## Referências por tarefa

| Quando ler | Referência |
| --- | --- |
| Integrar a guia, extrair código do Projeto Engenharia ou iniciar um produto independente | [Implantação técnica passo a passo](references/implantacao.md) |
| Mapear Excel ou banco, definir parâmetros e validar horários, ocorrências e acesso | [Dados, regras e permissões](references/dados-e-regras.md) |
| Aplicar a lojas, padarias, supermercados, escritórios ou obras e testar o resultado | [Cenários e roteiro de aceite](references/cenarios-e-testes.md) |

## Exemplos para começar

- `Use $escala-5x2 para adaptar nosso Streamlit a uma loja de segunda a sexta. Comece com dados fictícios, alterações manuais e relatório semanal.`
- `Use $escala-5x2 para iniciar um aplicativo separado para um supermercado de duas unidades. Modele caixa, reposição e abertura por faixa e verifique a cobertura antes de publicar.`
- `Use $escala-5x2 para revisar a escala mensal desta padaria. Mostre turnos descobertos, folgas e alternativas para o afastamento registrado.`
