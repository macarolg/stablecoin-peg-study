# MINUTA v5: plano de análise posterior da H1, com estresse contínuo, diagnósticos e testes extras (16/12/2026)

> MINUTA, já com os ajustes da revisão independente de 16/12/2026. Nada roda com o desvio real antes de, nesta ordem: (1) revisão independente; (2) aprovação da autora; (3) commit deste plano e dos scripts; (4) registro no OSF, feito pela autora; (5) execução única.

**O que é:** plano de análise **posterior** (categoria C). O desvio diário já foi examinado em outras especificações. **Não é pré-registro.** Este plano reúne o plano v4 (bloco A) e acrescenta os blocos B, C e D.

## 1. Pergunta

O estresse geral do mercado explica o tamanho do desvio das stablecoins (H1)?

## 2. Por que refazer

A Tabela 4.3 usa um sinal de liga e desliga: 1 quando o nível OU a variação do VIX está nos 5% maiores. Olhando só o calendário do VIX, sem o desvio, viu-se que:

- o **nível** alto tem 51 dias de pregão, mas em só **8 blocos**, e 27 desses dias são de 2022: confunde-se com a época;
- a **variação** alta tem 51 dias em **48 blocos**, espalhados por todos os anos.

A variação diária do VIX, usada inteira e não só nos 5% maiores, aproveita os 1.006 dias de pregão. Em testes com desvio inventado e as datas reais, o alarme falso (o certo é 5%) foi de 4% a 13% com ela, contra 7% a 26% com o sinal de liga e desliga, nos mesmos dois métodos (scripts 141 e 139).

## 3. O que já foi visto

- **Visto:** os resultados da Tabela 4.3 e do Apêndice B; o exercício com o índice MOVE; o calendário e a correlação entre os indicadores de mercado.
- **Visto em parte:** o sinal de liga e desliga da Tabela 4.3 já incluía os 5% maiores da variação do VIX, e o sinal dele é conhecido (negativo no USDT). Trocar a variável e a amostra depois disso tem elementos de categoria E. Por isso o título no OSF é «plano de análise posterior».
- **Não visto:** a relação do desvio com a variação contínua do VIX; os diagnósticos da série diária; qualquer item dos blocos A a D.
- **Dados em quarentena não são usados** (coletas de 27/11 e 11/12/2026, Binance e queimas de USDC). Os registros Rt26b, 2wqvf e 9vaq4 não mudam.

## 4. Dados e variáveis

- **Amostra:** dias com VIX publicado, de 09/08/2022 a 02/07/2026 (1.006 pregões). O fim de semana fica fora, e a sexta-feira não é repetida.
- **Desvio:** d = (fechamento Bloomberg BGN − 1) × 10.000, em bps. O item principal usa |d|; os itens E3 e E4 usam o sinal.
- **Estresse:** ΔVIX = variação entre dois pregões seguidos, dividida pelo seu desvio-padrão (1,70 ponto).
- **Controles:** queda do bitcoin no dia anterior (5% inferior) e as quatro janelas de episódio, como na Tabela 4.3.
- **Estimador:** mínimos quadrados ordinários. O coeficiente diz quantos bps o desvio médio muda quando o VIX sobe um desvio-padrão. É associação, não causa.
- **Margem de erro, por dois métodos:** automático, na forma de Newey e West (1994), e EWC (Lazarus, Lewis, Stock e Watson, 2018). Um resultado desfavorável em qualquer um conta contra.

**O que fica de fora da medida:** só há dias de pregão; portanto, o sábado 11/03/2023, pior dia do USDC, não entra. E as janelas de episódio absorvem parte dos maiores saltos do VIX, como o das tarifas de 2025. O item principal mede o estresse **fora dos episódios**.

**A Tabela 4.3 não muda**, qualquer que seja o resultado.

## 5. Lista fechada

| Bloco | Item | O que é | Papel |
|---|---|---|---|
| A | v4 | margem de erro da Tabela 4.3 por outros métodos (`ESPECIFICACAO_SENSIBILIDADE_HAC_H1_v4_2026-12-16.md`, script 140) | regra própria, na v4 |
| B | D1 | gráfico de d e do VIX, dia a dia | descritivo |
| B | D2 | o resíduo de hoje se parece com o de ontem? Autocorrelação e Breusch-Godfrey com 5 defasagens | situa o resultado na tabela da simulação |
| B | D3 | a série volta a um nível? ADF (até 20 defasagens, AIC) e KPSS (largura automática), em \|d\| e ΔVIX | descritivo; se discordarem, «indício de mudança de nível» |
| B | D4 | item principal em cada metade da amostra, com o mesmo número de dias | descritivo: mostra se o resultado é de uma época |
| B | D5 | item principal sem o 1% de dias em que o VIX mais mudou | extra: conta se positivo |
| C | **P1** | **principal: \|d\| contra ΔVIX contínuo** | decide |
| D | E1 | com o desvio do pregão anterior (ARDL): \|d\|ₜ = a + r·\|d\|ₜ₋₁ + b₀·ΔVIXₜ + b₁·ΔVIXₜ₋₁ + controles + e. O que conta é o efeito total, (b₀ + b₁)/(1 − r). Se Breusch-Godfrey rejeitar a 5%, entra uma segunda defasagem, uma única vez. Com memória de 0,9 ou mais, o efeito total é «não interpretável» e não conta | extra: conta se positivo |
| D | E2 | dia típico: regressão da mediana, sem os dias de episódio; erro-padrão por sorteio de blocos de 10 pregões, 999 vezes | extra: conta se positivo |
| D | E3 | desvio com sinal | extra: conta nos dois sentidos, desconto ou prêmio |
| D | E4 | USDC menos USDT | descritivo: se o estresse separar as moedas, isso é relatado ao lado da H2 |

## 6. Regra de leitura (escrita antes de ver qualquer número)

Nível de 5%, bilateral. Holm é uma correção: quanto mais testes, mais exigente fica cada um. As leituras valem nesta ordem:

1. **«Contrariada»:** em P1, coeficiente **positivo** com valor-p de Holm (duas moedas) abaixo de 5%, em qualquer moeda e em qualquer dos dois métodos.
2. **«Associação negativa»:** em P1, coeficiente **negativo** com o mesmo critério. O desvio é menor quando o VIX sobe. Isso não é pânico, mas também não é ausência de relação.
3. **«Inconclusiva»:** P1 não mostra nada, mas algum dos oito extras (D5, E1, E2 e E3, nas duas moedas) é desfavorável, com Holm dentro dos oito.
4. **«Não detectado»:** nenhum dos casos acima.

- **Não há margem de «efeito pequeno».** Uma primeira versão usava ±10 bps, pela taxa de resgate da Tether. Saiu na revisão: era tão larga que o teste não podia falhar. No lugar, o texto mostra o intervalo de 95% ao lado do desvio médio da amostra, e o leitor julga o tamanho.
- **Qual margem de erro conta em cada extra:** EWC em D5, E1 e E3; sorteio de blocos em E2. Nos extras, o método automático é gravado quando existe, mas não decide. O EWC foi o que deu menos alarme falso nos testes com desvio inventado; a escolha foi feita antes de ver o resultado.
- Os itens extras só rebaixam a leitura, nunca a melhoram.
- Nada promove a H1 a «confirmada», nem a [ROBUSTO].
- Todos os itens são publicados, inclusive os desfavoráveis. O que não rodar até 28/12/2026 é listado como «não executado por prazo».

## 7. O que o texto passa a dizer

| Leitura | Frase |
|---|---|
| Contrariada | «Com uma medida contínua de estresse, o desvio é maior quando o VIX sobe, o que contraria a H1 em análise posterior.» |
| Associação negativa | «Com uma medida contínua, o desvio é menor quando o VIX sobe. Isso não apoia a explicação do pânico, mas os dados não dizem o motivo da associação.» |
| Inconclusiva | «Os dados diários não permitem dizer se o estresse geral explica parte do desvio», com a lista dos itens desfavoráveis. |
| Não detectado | «Não se detectou relação entre a variação do VIX e o desvio, fora dos episódios», com o intervalo de 95% e o desvio médio. |

## 8. O que fica de fora, e por quê

- **Títulos do Tesouro, índice do dólar (DXY), SOFR, ouro:** a correlação deles com ΔVIX vai de −0,11 a 0,10. Como controles, quase não mudariam o coeficiente do VIX. Como comparação, falta uma previsão teórica clara.
- **Índice MOVE:** já foi usado e visto; continua como está.
- **Queimas e emissão de USDC:** medem o resgate (H8) e têm registro próprio, ainda sem análise.
- **Oráculos:** medem a transmissão do preço (H4), e não o pânico.
- **Extensão para 2021 com a Bitfinex:** troca a fonte do preço e o par do USDC tem pouca negociação. Pesquisa futura.
- **GARCH:** pergunta sobre a oscilação, e não sobre o tamanho do desvio. **Resposta em vários dias:** intervalos largos demais. **Mudança de regime:** reencontraria os próprios episódios. **Probabilidade de desvio grande (logit):** limite arbitrário e poucos casos. **Teste de equivalência:** o limite de «efeito pequeno» seria escolhido depois de conhecer o erro-padrão. **Nível do VIX:** 8 blocos, confundido com a época.

## 9. Testes feitos com desvio inventado

- Script 139: sinal de liga e desliga, alarme falso do VIX de 6% a 41%.
- Script 141, modo simular: variação contínua, alarme falso de 4% a 13% nos dois métodos que decidem. É maior (8% a 13%, no EWC) quando o desvio tem extremos e oscila mais nos dias agitados. Os valores-p continuam aproximados, e o texto dirá isso.
- Script 141, modo ensaio: 14 de 14 casos de resposta conhecida corretos na regra de leitura.
- Script 141, modo regra (300 repetições por cenário): sem nenhum efeito, a regra acerta («não detectado») em 85% a 86% das vezes; erra para «contrariada» em 5% a 6%, para «associação negativa» em 4% a 6% e para «inconclusiva» em 4% a 5%. Com um efeito pequeno, de 0,1 desvio-padrão do desvio por desvio-padrão de ΔVIX, acusa o efeito em 99% a 100%. Portanto, o teste pode falhar nos dois sentidos. Limite: o desvio inventado tem menos extremos que o real; o acerto real pode ser menor.

## 10. Travas e arquivos

- `scripts/119_FUNCOES_sensibilidade_hac.py`, `138_…`, `139_…`, `140_…` e `141_ANALISE_h1_estresse_continuo_e_diagnosticos.py`.
- Os scripts 140 e 141 só executam com o código do registro no OSF, com tudo no Git e **iguais à versão registrada**: a impressão digital dos dois planos e dos sete programas fica em `05_CONGELAMENTO_H1.json`, anexado ao OSF. Programa mudado depois só roda com motivo escrito, que fica no log.
- O 140 roda só depois do registro, como o 141.
- Uma execução só: a trava é gravada antes das contas.
- **Erro no meio:** guarda-se o log que falhou, registra-se a correção no DATALOG e como atualização no OSF, e só então se refaz, com o motivo em `--apos-erro`. A trava nunca é apagada.
- Para se o preço com sinal não bater com o módulo da base.
- Rótulo: [RESULTADO PRELIMINAR], análise posterior.

## Referências

LAZARUS, E.; LEWIS, D. J.; STOCK, J. H.; WATSON, M. W. HAR inference: recommendations for practice. Journal of Business & Economic Statistics, v. 36, n. 4, p. 541–559, 2018 [fichar antes de citar na dissertação].

NEWEY, W. K.; WEST, K. D. Automatic lag selection in covariance matrix estimation. Review of Economic Studies, v. 61, n. 4, p. 631–653, 1994.
