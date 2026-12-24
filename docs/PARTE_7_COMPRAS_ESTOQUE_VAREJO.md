# Parte 7 — Compras, estoque, ferramentas e varejo

Abra **Compras, estoque e varejo** no menu. Se a barra superior agrupar páginas em **more**, abra esse menu para localizar a Parte 7. Escolha uma etapa e use **Gráfico** ou **Registros**. A tela organiza os filtros em um botão e mantém a rolagem dentro das tabelas. O CSV exporta o recorte exibido. No celular, use o botão no topo para abrir o menu lateral.

| Código | Etapa | Regra de cálculo |
|---|---|---|
| P061 | Painel de varejo | Reconhece vendas na data da operação e devoluções na data em que ocorreram, pelo preço líquido de desconto. Deduz o custo padrão das unidades líquidas para apurar a margem. **Por loja e família** mostra o resumo conciliável. |
| P062 | Estoque disponível | Soma o saldo inicial e os movimentos até a data de posição. Disponível é o físico menos as reservas ativas e os bloqueios de avaria, com mínimo de zero por posição. A reserva é ativa desde o dia da reserva até a véspera da liberação. |
| P063 | Ruptura e reposição | Usa o consumo líquido de vendas e OS nos últimos 90 dias disponíveis. Projeta o saldo diário pelo prazo de reposição de cada item. Recebimentos futuros entram na data prometida. Pedidos já vencidos e ainda abertos ficam destacados. Saldo projetado negativo indica ruptura e saldo entre zero e o estoque de segurança aciona alerta. |
| P064 | Curva ABC | Classifica itens por valor líquido de vendas e consumo em até 12 meses, ao custo padrão. O item que cruza 80% fica em A e o que cruza 95% fica em B. As posições sem saída líquida têm categoria própria. A criticidade operacional vem do cadastro do item. |
| P065 | Giro e estoque parado | Divide custo líquido das saídas de venda e consumo pelo estoque médio valorizado. A média pondera quantos dias cada saldo diário permaneceu na janela. O capital parado é o estoque final de posições sem movimentação no período. |
| P066 | Ferramentas em custódia | Mostra retirada, responsável, obra, OS, previsão, devolução e condição conhecida na data de posição. **Próximas OS** sinaliza retorno atrasado ou posterior ao serviço, dependência de retorno no prazo e bloqueio por avaria. Cada posição de empréstimo tem uma ferramenta física no cenário. |
| P067 | Requisições por OS | Seleciona pela solicitação, mostrando as etapas conhecidas até o fim do período. Consumo líquido é a quantidade consumida menos a devolvida. O custo é atribuído ao contrato da OS pelo custo padrão e está disponível em **Por contrato**. |
| P068 | Comparar cotações de compra | Atende à demanda em embalagens inteiras e observa o mínimo exigido. Custo entregue soma o preço das embalagens e o frete. Custo unitário divide pelo total de peças recebíveis. Mostra quantidade excedente, prazo de entrega e condição de pagamento. |
| P069 | Desempenho de fornecedores | OTIF é o percentual de pedidos recebidos no prazo e completos, entre pedidos com vencimento no período. Pedidos vencidos sem entrega contam no denominador. Devoluções por qualidade até o corte são medidas separadamente. **Ocorrências** lista os pedidos que falharam em OTIF ou tiveram devolução. |
| P070 | Contagem e divergências | Compara a contagem com o saldo do sistema no mesmo dia e ordena pela divergência financeira absoluta. A visão **Ajustes** lista decisões aprovadas e as quantidades lançadas na data da decisão. **Simular** permite calcular e baixar um ajuste hipotético de conferência. |

## Dados e premissas

- O diário é a trilha dos movimentos confirmados. Vendas, devoluções, consumo em OS, compras recebidas, empréstimos, retornos e ajustes têm referências para a origem.
- Os custos dos itens são padrões fictícios do cadastro. Cotações e pedidos guardam seus próprios preços. P067 usa uma visão própria de conciliação de materiais por contrato.
- Cada pedido do cenário tem até um registro de recebimento e um de devolução. Quantidades ainda não recebidas permanecem em aberto. Uma devolução não reabre automaticamente o pedido.
- Os ajustes aprovados do Excel têm data posterior à contagem e movimentam somente na data da decisão. A simulação no navegador gera uma memória em CSV da sessão.
- A base cobre janeiro de 2027 a junho de 2028. Entregas prometidas e reservas de OS podem avançar além do último dia observado.
- São 11 tabelas, com 24 itens, 4 depósitos, 36 posições, 1.355 movimentos, 432 vendas, 376 reservas, 469 pedidos, 144 requisições, 60 registros de custódia, 54 cotações e 180 contagens.

## Demonstração

1. Em **P063 → Registros**, use a posição de **30/06/2028**. Localize **Parafuso M8 inox** na **Loja Horizonte** e compare a data de ruptura com a próxima entrega.
2. Em **P066 → Próximas OS**, confira quais serviços dependem da devolução ou da liberação técnica.
3. Em **P068**, selecione uma solicitação e abra **Registros**. Compare a compra por peça, caixa e kit, incluindo frete, excedente e prazo.
4. Em **P070 → Ajustes**, confira uma divergência aprovada. Em **Simular**, altere a quantidade e baixe o resultado da conferência.

As regras ficam em `src/parte7_estoque.py` e a conciliação do diário está em `src/validacao_estoque.py`. O notebook reproduz os cenários de ruptura e contagem. [Dicionário de dados](DICIONARIO_DADOS.md) · [Protocolo de validação](VALIDACAO_TESTES.md).

No Windows, o Chromium conferiu gráfico, registros, formulário e download nas larguras de 390, 768 e 1366 px. A largura de celular foi emulada. A conferência em Safari e em aparelhos físicos fica para a homologação.
