# OSF, H1: o que colar em cada campo (PT e EN)

> **Só registrar depois da aprovação final do plano.** Quem registra é a autora. Modelo: «Secondary Data Preregistration».
> **Anexo único:** `OSF_H1.zip`, com os dois planos, os sete programas e `05_CONGELAMENTO_H1.json`. Nunca anexar dados da Bloomberg.
> Não altera os registros Rt26b, 2wqvf e 9vaq4.

## Tela 1: Metadata

### Title
**PT:** Plano de análise posterior (dados já examinados): estresse geral do mercado e desvio diário de USDT e USDC

**EN:** Post hoc analysis plan (previously examined data): market-wide stress and the daily deviation of USDT and USDC

### Description
**PT:** Este registro não é um pré-registro confirmatório. Os dados diários já foram examinados em outras especificações. Ele fixa, antes de novas contas, uma lista fechada de análises e a regra para lê-las. A pergunta é se o estresse geral do mercado, medido pela variação diária do VIX, está associado ao tamanho do desvio de USDT e USDC em relação a US$ 1.

**EN:** This is not a confirmatory preregistration. The daily data have already been examined under other specifications. This record fixes, before any new computation, a closed list of analyses and the rule for reading them. The question is whether market-wide stress, measured by the daily change in the VIX, is associated with the size of the deviation of USDT and USDC from US$ 1.

### License
**PT:** CC-By Attribution 4.0 International

**EN:** CC-By Attribution 4.0 International

## Tela 2: Study Information

### Research Questions
**PT:** 1. A variação diária do VIX está associada ao tamanho do desvio diário do USDT em relação a US$ 1?
2. A variação diária do VIX está associada ao tamanho do desvio diário do USDC em relação a US$ 1?

**EN:** 1. Is the daily change in the VIX associated with the size of the daily deviation of USDT from US$ 1?
2. Is the daily change in the VIX associated with the size of the daily deviation of USDC from US$ 1?

### Hypotheses
**PT:** H1. Fora dos episódios, dias de maior alta do VIX não têm desvio absoluto maior. O teste é bilateral. Um coeficiente positivo e estatisticamente diferente de zero contraria a hipótese. Não detectar relação não a confirma.

**EN:** H1. Outside the episode windows, days with larger VIX increases do not show a larger absolute deviation. The test is two-sided. A positive coefficient statistically different from zero contradicts the hypothesis. Failing to detect a relation does not confirm it.

## Tela 3: Data Description

### Descrição da base (confira o nome do campo na tela)
**PT:** Fechamento diário composto da Bloomberg (BGN) de USDT e USDC em dólar, VIX e bitcoin, de 08/08/2022 a 02/07/2026. A análise usa os 1.006 dias com VIX publicado.

**EN:** Bloomberg daily composite close (BGN) for USDT and USDC in US dollars, VIX and bitcoin, from 8 August 2022 to 2 July 2026. The analysis uses the 1,006 days with a published VIX.

### Data Availability (marcar a opção)
**PT:** The dataset is not publicly available

**EN:** The dataset is not publicly available

### Data Access (opcional)
**PT:** Dados licenciados da Bloomberg, obtidos no terminal da FGV. A licença não permite publicá-los. Os programas e os resultados agregados serão publicados.

**EN:** Licensed Bloomberg data, obtained from the FGV terminal. The licence does not allow publication. Code and aggregate results will be made public.

### Data Identifiers (opcional)
**PT:** Bloomberg: XDTUSD BGN Curncy (USDT); XUCUSD BGN Curncy (USDC); VIX Index; bitcoin. SHA-256: a30be60ac5f1d6a2963b4bfe2d935cd337258a9ecbc5200658209797b50f8892

**EN:** Bloomberg: XDTUSD BGN Curncy (USDT); XUCUSD BGN Curncy (USDC); VIX Index; bitcoin. SHA-256: a30be60ac5f1d6a2963b4bfe2d935cd337258a9ecbc5200658209797b50f8892

### Access Date
**PT:** 02/07/2026

**EN:** 2 July 2026

### Data Collection Procedures
**PT:** Séries diárias baixadas do terminal Bloomberg em 02/07/2026. Os preços de USDT e USDC são o fechamento composto BGN, calculado pela Bloomberg com várias fontes; a lista e o peso das fontes não são divulgados. Limites: não há fins de semana na análise; o fechamento não mostra o que acontece durante o dia; o programa que montou a base final não foi preservado, mas os valores foram conferidos com os arquivos originais da coleta.

**EN:** Daily series downloaded from the Bloomberg terminal on 2 July 2026. USDT and USDC prices are the BGN composite close, computed by Bloomberg from several sources; the list and weights are not disclosed. Limits: weekends are excluded; the close does not show intraday movements; the program that assembled the final dataset was not preserved, but its values were checked against the original downloaded files.

## Tela 4: Variables

### Manipulated Variables (opcional)
**PT:** Não se aplica: estudo observacional com dados de mercado. Nenhuma variável é manipulada.

**EN:** Not applicable: observational study with market data. No variable is manipulated.

### Measured Variables
**PT:** Resultado: |d|, com d = (preço de fechamento − 1) × 10.000, em pontos-base, para USDT e para USDC.
Explicativa: ΔVIX = variação do VIX entre dois pregões seguidos, dividida pelo seu desvio-padrão (1,70 ponto).
Controles: indicador de queda do bitcoin no dia anterior (1 se o retorno está nos 5% menores, 0 nos demais) e quatro indicadores de episódio (FTX, SVB, Tarifas e Open USD; 1 nos dias do episódio, 0 nos demais).

**EN:** Outcome: |d|, where d = (closing price − 1) × 10,000, in basis points, for USDT and for USDC.
Predictor: ΔVIX = change in the VIX between consecutive trading days, divided by its standard deviation (1.70 points).
Controls: an indicator for a bitcoin drop on the previous day (1 if the return is in the bottom 5%, 0 otherwise) and four episode indicators (FTX, SVB, Tariffs, Open USD; 1 on episode days, 0 otherwise).

### Missing Data (opcional)
**PT:** De 1.006 dias, o USDT não tem falta e o USDC não tem preço em 4. Esses dias saem só da regressão do USDC. Nada é preenchido. Amostra esperada no item principal: 1.006 dias no USDT e 1.002 no USDC.

**EN:** Out of 1,006 days, USDT has none missing and USDC has no price on 4. Those days are dropped from the USDC regression only. Nothing is filled in. Expected sample for the primary item: 1,006 days for USDT and 1,002 for USDC.

### Unit Of Analysis (opcional)
**PT:** O dia de pregão, de 09/08/2022 a 02/07/2026. Fins de semana e feriados sem VIX ficam fora. Os dias dos quatro episódios ficam na amostra, com indicador próprio.

**EN:** The trading day, from 9 August 2022 to 2 July 2026. Weekends and holidays without a VIX value are excluded. Days in the four episodes stay in the sample with their own indicators.

### Statistical Outliers (opcional)
**PT:** Nenhum extremo é retirado do item principal. Um item extra (D5) repete a conta sem o 1% de dias em que o VIX mais mudou. Outro (E2) usa a regressão da mediana, menos sensível a extremos.

**EN:** No outlier is removed from the primary item. One additional item (D5) repeats the computation without the 1% of days with the largest VIX changes. Another (E2) uses median regression, which is less sensitive to extremes.

### Sampling Weights (opcional)
**PT:** Não há pesos amostrais. Cada dia tem o mesmo peso.

**EN:** No sampling weights. Each day has equal weight.

## Tela 5: Knowledge of Data

### Prior Publication/Dissemination (opcional)
**PT:** Dissertação de mestrado da autora, FGV EESP, protocolada em 25/11/2026: regressão diária do desvio absoluto de USDT e USDC contra indicadores binários de estresse (Tabela 4.3 e Apêndice B).

**EN:** The author's master's dissertation, FGV EESP, filed on 25 November 2026: daily regression of the absolute deviation of USDT and USDC on binary stress indicators (Table 4.3 and Appendix B).

### Prior Knowledge
**PT:** Já foram vistos: a regressão diária com um indicador binário de estresse, que inclui os 5% maiores da variação do VIX (coeficiente no USDT: −1,59 bps; erro-padrão: 0,60); a mesma regressão sem os dias de episódio e só com pregões; um exercício com o índice MOVE. Não foram vistos: a relação com a variação contínua do VIX, os diagnósticos da série diária e os erros-padrão por outros métodos.

**EN:** Already seen: the daily regression with a binary stress indicator, which includes the top 5% of VIX changes (USDT coefficient: −1.59 bps; standard error: 0.60); the same regression without the episode days and on trading days only; an exercise with the MOVE index. Not seen: the relation with the continuous VIX change, the diagnostics of the daily series, and the standard errors under other methods.

## Tela 6: Analyses

### Statistical Models
**PT:** Item principal (P1), mínimos quadrados ordinários, uma regressão por moeda:
|d|(t) = a + b·ΔVIX(t) + c·Bitcoin(t−1) + indicadores dos quatro episódios + e(t).
b é quantos pontos-base o desvio médio muda quando o VIX sobe um desvio-padrão. Erros-padrão por dois métodos: largura automática, na forma de Newey e West (1994), e EWC (Lazarus e outros, 2018).
Bloco separado: erros-padrão da tabela já apresentada na dissertação por outros métodos, com regra própria (plano v4, anexo).

**EN:** Primary item (P1), ordinary least squares, one regression per coin:
|d|(t) = a + b·ΔVIX(t) + c·Bitcoin(t−1) + indicators for the four episodes + e(t).
b is the change in the average deviation, in basis points, when the VIX rises by one standard deviation. Standard errors from two methods: automatic bandwidth, following Newey and West (1994), and EWC (Lazarus et al., 2018).
Separate block: standard errors of the table already shown in the dissertation under other methods, with its own rule (plan v4, attached).

### Effect Size (opcional)
**PT:** Não se fixa um efeito mínimo, porque não há base para escolhê-lo sem usar resultados já vistos. O coeficiente sai com intervalo de 95% ao lado do desvio médio da amostra.

**EN:** No minimum effect size is set, because there is no basis for choosing one without using results already seen. The coefficient is reported with its 95% interval next to the sample mean deviation.

### Statistical Power (opcional)
**PT:** Estimado com desvio inventado e as datas reais (300 repetições por cenário). Um efeito de 0,1 desvio-padrão do desvio foi acusado em 99% a 100% das vezes. Sem efeito, a regra deu a leitura correta em cerca de 85%. O desvio inventado tem menos extremos que o real; o poder real pode ser menor.

**EN:** Estimated with invented deviations and the actual dates (300 repetitions per scenario). An effect of 0.1 standard deviations of the outcome was flagged 99% to 100% of the time. With no effect, the rule gave the correct reading about 85% of the time. The invented deviations have fewer extremes than the real ones; actual power may be lower.

### Inference Criteria (opcional)
**PT:** Nível de 5%, bilateral. Leituras, nesta ordem: (1) «Contrariada»: P1 positivo, com valor-p de Holm abaixo de 5%, em qualquer moeda e método. (2) «Associação negativa»: P1 negativo, com o mesmo critério. (3) «Inconclusiva»: algum dos oito itens extras desfavorável, com Holm dentro dos oito. (4) «Não detectado»: os demais casos. Os extras só rebaixam a leitura. Tudo será relatado.

**EN:** 5% level, two-sided. Readings, in this order: (1) "Contradicted": P1 positive with a Holm-adjusted p-value below 5%, in either coin and either method. (2) "Negative association": P1 negative under the same criterion. (3) "Inconclusive": any of the eight additional items unfavourable, Holm-adjusted within the eight. (4) "Not detected": all other cases. The additional items can only lower the reading. Everything will be reported.

### Assumption Violation/Model Non-Convergence (opcional)
**PT:** Se o teste de Breusch-Godfrey rejeitar a 5% no item E1, entra uma segunda defasagem, uma única vez. Com memória de 0,9 ou mais, o efeito total do E1 não é interpretado. Erro-padrão que não puder ser calculado conta como «não significativo» e é relatado. Se a execução parar no meio, guarda-se o log, registra-se a correção aqui e só então se refaz, com o motivo escrito.

**EN:** If the Breusch-Godfrey test rejects at 5% in item E1, a second lag is added, once only. With persistence of 0.9 or more, the total effect in E1 is not interpreted. A standard error that cannot be computed counts as "not significant" and is reported. If execution stops midway, the log is kept, the correction is recorded here, and only then is the analysis rerun, with the reason written down.

### Reliability And Robustness Testing (opcional)
**PT:** Oito itens extras, quatro por moeda: D5, sem o 1% de dias de maior variação do VIX; E1, com o desvio do pregão anterior; E2, regressão da mediana; E3, desvio com sinal. Descritivos: gráfico, autocorrelação, Breusch-Godfrey, ADF, KPSS, cada metade da amostra e USDC menos USDT.

**EN:** Eight additional items, four per coin: D5, excluding the 1% of days with the largest VIX changes; E1, with the previous trading day's deviation; E2, median regression; E3, signed deviation. Descriptive only: plot, autocorrelation, Breusch-Godfrey, ADF, KPSS, each half of the sample, and USDC minus USDT.

### Exploratory Analysis (opcional)
**PT:** Nenhuma prevista. O que for feito depois deste registro será marcado como posterior.

**EN:** None planned. Anything done after this registration will be labelled post hoc.
