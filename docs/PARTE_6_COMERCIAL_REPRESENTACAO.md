# Parte 6 — Comercial, representação e intermediação

Abra **Comercial e intermediação** no menu e escolha a etapa. A tela apresenta indicadores e uma visualização por vez. **Filtros comerciais** reúne os recortes disponíveis e **Como ler** explica a regra da etapa. Em **Registros**, a tabela tem rolagem interna e o CSV contém os dados da seleção.

Em telas estreitas, use o botão no topo para abrir o menu lateral. No orçamento, deslize a tabela para alcançar as colunas editáveis de quantidade e custo.

| Código | Etapa | Regra de cálculo e decisão apoiada |
|---|---|---|
| P051 | Funil comercial | Seleciona pela abertura e reconstrói a etapa no dia final. Mostra a próxima ação e seu prazo. Na representação, a receita potencial é a comissão. Na intermediação, são os honorários. |
| P052 | Conversão de propostas | Seleciona propostas pela data de envio. Divide ganhas por ganhas + perdidas até a data final. Mostra abertas no gráfico e as causas das perdas por segmento em **Motivos de perda**. |
| P053 | Orçamento de serviços | Multiplica quantidade por custo unitário e soma as linhas arredondadas aos centavos. Aplica o desconto ao preço bruto e divide a margem em reais pelo preço líquido, quando positivo. O simulador permite alterar horas por especialidade, materiais, equipamento, terceiros, viagens, preço e condições de pagamento. |
| P054 | Precisão dos orçamentos | Seleciona medições no período de propostas já ganhas. Compara horas, material em kg, viagens e custo estimado com a execução. Marca subestimação quando o consumo real excede a respectiva previsão. |
| P055 | Representação comercial | Acompanha máquinas, equipamentos, embarcações e aeronaves por fabricante. O valor do bem e a receita potencial de comissão aparecem em campos distintos. |
| P056 | Comissões a receber | Seleciona oportunidades ganhas até a data final e filtra pela data prevista da parcela. A aquisição depende do faturamento ou do recebimento, conforme a condição demonstrativa da oportunidade. Mostra comissão prevista, adquirida, paga e saldo adquirido a receber. |
| P057 | Intermediação de negócios | Identifica cliente e prestador, estágio e conclusão. Honorários passam a ser devidos na conclusão. Abate recebimentos até a data final. O filtro **Somente honorários pendentes** mostra saldos positivos. |
| P058 | Renovação de contratos | Seleciona ciclos por vencimento. Calcula limite de contato como vencimento menos dias de aviso, mostra receita e margem mensais de referência e lista as OS abertas nos 90 dias corridos até a posição selecionada, incluindo o dia de corte. |
| P059 | Venda cruzada | Mostra instalações entregues sem manutenção vigente para o cliente e o ativo. Para locações vigentes sem cobertura de suporte, sinaliza clientes com pelo menos duas OS de suporte no período e exibe os dois registros mais recentes como evidência. |
| P060 | Previsão comercial | Aplica a probabilidade da etapa à receita de oportunidades ainda abertas. A carteira acompanha parcelas de oportunidades já ganhas, programadas após o corte e sem faturamento até esse dia. As séries usam, respectivamente, a previsão de fechamento e a programação de faturamento. |

## Premissas e conferência

- Os pagamentos simulados em P053 dividem o preço líquido em centavos. Os centavos restantes acrescentam um centavo a cada uma das primeiras parcelas, até fechar a soma. O prazo informado é o da primeira parcela. O cenário considera preço comercial, sem juros, taxas ou tributos.
- Em P056, a comissão de cada parcela é a diferença entre a comissão arredondada da base acumulada atual e a da base acumulada anterior. Isso permite reconciliar o total de parcelas à comissão da oportunidade mesmo ao filtrar vencimentos.
- A data de posição em P058 é independente da janela de vencimentos. Os ciclos são referências fictícias de renovação associadas à carteira de contratos.
- Em P060, o padrão é a posição de 31/03/2028 e o horizonte de abril a junho de 2028. Previsões de fechamento já vencidas ficam em um contador para revisão comercial. As probabilidades são premissas da aba `Probabilidades_Funil`. Não há calibração estatística com dados reais.
- A base tem operação sintética de janeiro de 2027 a junho de 2028. Datas futuras de programação e vigência podem ultrapassar esse período.

## Roteiro para o portfólio

1. Abra **P051 → Registros** e selecione **Representação** em **Filtros comerciais**. Confira o valor do negócio, a comissão potencial e a próxima ação.
2. Abra **P053 → Simular**. Escolha um orçamento, altere um custo ou o desconto e clique em **Recalcular orçamento**. Baixe a memória em CSV.
3. Abra **P056 → Registros** e compare as comissões adquiridas e pagas. Antecipe o fim do período para conferir quais eventos já ocorreram na data simulada.
4. Abra **P060 → Gráfico** e confirme o horizonte padrão. Alterne para **Carteira assinada** para ver quais parcelas sustentam a segunda série.

## Base e validação

A entrega adiciona 12 tabelas, com 18 clientes, 4 representadas, 4 probabilidades de etapa, 216 oportunidades, 72 orçamentos, 432 itens, 26 medições, 67 parcelas de comissão, 36 negócios intermediados, 12 ciclos de renovação, 25 coberturas e 164 parcelas de carteira. Os cadastros, valores e condições foram gerados para demonstração.

As regras estão em `src/parte6_comercial.py`. O notebook reproduz a previsão mensal e a posição das comissões por fabricante. A validação local inclui conciliação dos valores, datas de corte, navegação nas dez etapas e recálculo do orçamento. [Dicionário de dados](DICIONARIO_DADOS.md) · [Protocolo de validação](VALIDACAO_TESTES.md).

No Windows, o Chromium conferiu gráfico do funil, registros e formulário de orçamento nas larguras de 390, 768 e 1366 px. A largura de celular foi emulada. A conferência em Safari e em aparelhos físicos fica para a homologação.
