# MINUTA v4: plano do teste da margem de erro na regressão diária (H1), 16/12/2026

> MINUTA, já com os ajustes da revisão independente de 16/12/2026. Nada roda com o desvio real das stablecoins antes de: (1) revisão independente; (2) aprovação da autora; (3) commit deste plano e do script 140, com autorização dela.

**Rótulo:** plano de sensibilidade posterior (categoria C), fixado antes de calcular os erros-padrão alternativos. Os coeficientes e os erros-padrão com 7 e 6 defasagens já foram vistos. **Não é pré-registro.** Substitui as minutas v1 a v3, que ficam guardadas.

## 1. Pergunta

As conclusões da H1 (o estresse geral do mercado explica o tamanho do desvio?) dependem do modo de calcular a margem de erro? Em particular, o −1,59 do VIX no USDT continua diferente de zero?

## 2. O que já foi visto e o que não foi

- **Visto:** coeficientes, erros-padrão e valores-p com 7 e 6 defasagens (scripts 69 e 117); dias e sequências de dias marcados de cada indicador (script 139): VIX, 109 dias em 44 sequências; bitcoin, 72 em 66; dia sem pregão, 418 em 207.
- **Não visto:** qualquer outro erro-padrão; o valor da autocorrelação dos resíduos desta regressão. A persistência do desvio já era conhecida em outra análise (testes de Ljung-Box e KPSS), e a grade até 0,98 foi escolhida sabendo disso.

## 3. O que não muda

Modelo, variáveis, amostra, limiares e coeficientes. **A Tabela 4.3 continua com 7 e 6 defasagens, qualquer que seja o resultado.** Os novos erros-padrão entram ao lado, no Apêndice B. As quatro janelas de episódio têm um evento cada e ficam sem erro-padrão.

## 4. Como o método foi escolhido: testes com dados inventados

Dois testes, com 2.000 repetições por cenário. O script 138 inventou tudo. O script 139 usou as datas reais dos indicadores e um desvio inventado. Mediu-se o **alarme falso**: de cada 100 vezes em que não há efeito, em quantas o método diz que há. O certo é 5.

Alarme falso do VIX no calendário real (script 139, média de três formatos de erro):

| Semelhança entre dias vizinhos | 7 fixas | automática (1994) | 48, valor crítico próprio | EWC (2018) |
|---|---|---|---|---|
| nenhuma (0) | 6,0 | 7,1 | 7,8 | 7,4 |
| 0,3 | 6,7 | 8,0 | 8,8 | 8,2 |
| 0,6 | 9,8 | 9,8 | 10,3 | 9,7 |
| 0,9 | 23,0 | 16,5 | 15,1 | 13,8 |
| 0,95 | 32,0 | 20,9 | 17,0 | 16,7 |
| 0,98 | 40,8 | 25,7 | 20,0 | 21,2 |

- Até 0,6, os métodos quase empatam, e a regra fixa de 7 é a melhor até 0,3. A partir de 0,9, ela é a pior.
- **Nenhum método acerta os 5% no VIX.** O sinal é raro e vem em blocos.
- Para o bitcoin e o dia sem pregão, todos ficam perto de 5% até 0,6.
- O poder, depois de igualado o alarme falso, é quase o mesmo.
- Margem da simulação: cerca de ±1 ponto em cada número.

**Descartados antes de ver o resultado real, com o motivo:** permutação por deslocamento (23% a 25% de alarme falso, em média, quando o erro é maior nos dias marcados); pré-branqueamento (não se aplica ao dia sem pregão com persistência alta e não supera os outros no VIX); 14 fixas (fica entre a de 7 e a automática); agrupar por semana (corte arbitrário); regressão da mediana e modelo com o desvio do dia anterior (mudam a pergunta); Andrews (1991) (mesma família da automática); *bootstrap* (não testado aqui).

## 5. O que será calculado (lista fechada)

| Item | Método | Parâmetros | Papel |
|---|---|---|---|
| B0 | 7 e 6 fixas | tolerância absoluta de 0,0015 contra `117_estatisticas_modelo_20261122_000412.csv` | se não reproduzir, para |
| **P1** | **automática, na forma de Newey e West (1994)** | Bartlett; n = ⌊4(T/100)^(2/9)⌋; largura ⌊γ̂·T^(1/3)⌋; peso 1 só no termo examinado (adaptação desta pesquisa; o artigo usa todas as variáveis menos a constante); valor crítico 1,960 | decide |
| **P2** | **EWC** (Lazarus, Lewis, Stock e Watson, 2018) | B = ⌊0,4·T^(2/3)⌋ cossenos; valor crítico da t de Student com B graus | decide |
| S1 | automática com n dobrado | 2n | sensibilidade |
| S2 | largura longa com valor crítico próprio | ⌊1,3·√T⌋ − 1 defasagens; crítico simulado com semente fixa | sensibilidade |
| D1 | semelhança entre dias vizinhos | autocorrelação de ordem 1 do resíduo | só situa o resultado na tabela da seção 4 |

**Por que dois itens decidem:** P1 é o método do artigo que a dissertação cita, e P2 é o que menos errou, em conjunto, com persistência alta. **Basta um dos dois ser desfavorável para contar contra a afirmação.** Assim, não há como escolher depois o método mais conveniente, e a regra não protege a hipótese.

**Sem piso e sem teto** para a largura. Se a conta da automática não fechar, o item é «não calculável», e P2 decide sozinho.

**Colunas:** as quatro da Tabela 4.3 e, como exploratórias, as duas sem os dias de episódio. Nas colunas só pregão não há o termo de dia sem pregão. A simulação foi feita só para a coluna do USDT com todos os dias; para as outras, a tabela da seção 4 é aproximação.

## 6. Regra de leitura (escrita antes de ver qualquer número)

Nível de 5%, bilateral.

| Afirmação | Muda se | O que o texto passa a dizer |
|---|---|---|
| A1. Nenhum coeficiente de estresse (VIX ou bitcoin) é positivo e diferente de zero | algum positivo for diferente de zero em P1 **ou** P2 | «contrariada pela letra nesse componente, em análise posterior», com a lista dos métodos |
| A2. O −1,59 (VIX, USDT, todos os dias) é diferente de zero | deixar de ser em P1 **ou** P2 | «com 7 defasagens, p = 0,009; com os outros métodos, o coeficiente não se distingue de zero a 5%», com a lista dos métodos |
| A3. O dia sem pregão não difere de zero (critério auxiliar da H8) | for positivo e diferente de zero em P1 **ou** P2 | contraria pela letra o critério auxiliar da H8 |
| A4. Sem os dias de episódio, o VIX no USDT (−1,26) é diferente de zero | como A2 | só o Apêndice B |
| A5. Sem os dias de episódio, bitcoin e dia sem pregão no USDT não são positivos e diferentes de zero | como A1 | só o Apêndice B |

- **P1 e P2 discordam:** vale o desfavorável, e os dois números são publicados.
- **Contrário só em S1 ou S2:** «sensível ao método», listado.
- **Contrário só nas colunas só pregão:** vale para a especificação de sensibilidade, e isso é dito.
- **Algum coeficiente hoje não significativo fica negativo e diferente de zero:** relatado; nenhuma hipótese muda.
- **A classificação da H1 não muda por causa da A2:** o −1,59 tem o sinal oposto ao do pânico e nunca sustentou a hipótese.
- Todo valor-p do VIX é publicado com o alarme falso simulado, na linha da seção 4 igual ou imediatamente acima do D1. Se o D1 passar de 0,98: «fora da faixa simulada; alarme falso de 20% ou mais em todos os métodos».
- Tudo é relatado, inclusive o que contrariar.

## 7. O teste pode falhar?

- **A2: sim.** Basta o erro-padrão passar de 0,809 em P1 (34% maior que o atual) ou de 0,789 em P2 (31%).
- **A1 e A3: quase não.** O erro-padrão teria de cair 30% ou mais. São tratadas como descritivas.
- **A4: sim.** Basta o erro-padrão subir 13%.
- **A5: sim, está na fronteira.** O bitcoin (+1,23, p = 0,054) passa a diferente de zero se o erro-padrão cair cerca de 2%.

## 8. O que o resultado permite dizer

- **Como descrever o estudo:** «sensibilidade posterior; plano registrado antes de calcular os novos erros-padrão; métodos escolhidos por simulação, sem usar o desvio; coeficientes e erros-padrão com 7 defasagens já conhecidos».
- **Pode:** «a conclusão depende, ou não depende, do modo de calcular a margem de erro, no conjunto testado».
- **Não pode:** «pré-registrado», «cego», «confirmatório», «robusto», «validado», «o pânico não explica».
- **Frase que entra na dissertação em qualquer caso:** «Em testes com desvio inventado (erro autorregressivo de ordem 1, em três formatos) e as datas reais do indicador de VIX, todos os métodos avaliados apontaram efeito inexistente em mais de 5% das vezes (de 6% a 41%, conforme o método e a semelhança entre os dias). Os valores-p desse termo são, portanto, aproximados e provavelmente otimistas.»

## 9. Arquivos

- Contas: `scripts/119_FUNCOES_sensibilidade_hac.py`. Testes: `scripts/138_…` e `scripts/139_…`, com logs. Execução: `scripts/140_ANALISE_h1_margem_de_erro_tres_metodos.py`.
- O script 140 recusa rodar se este plano, ele próprio ou o 119 não estiverem commitados ou forem diferentes da versão registrada, e grava o código (SHA-256) de cada arquivo lido.
- Rótulo da saída: [RESULTADO PRELIMINAR], sensibilidade posterior. Não conta para [ROBUSTO].
- **Registro no OSF:** feito junto com o plano v5 (bloco A), pela autora, antes de rodar o script 140, com o título «plano de análise posterior», e nunca «pré-registro».

## Referências

LAZARUS, E.; LEWIS, D. J.; STOCK, J. H.; WATSON, M. W. HAR inference: recommendations for practice. Journal of Business & Economic Statistics, v. 36, n. 4, p. 541–559, 2018 [sem ficha no acervo; fichar antes de citar na dissertação].

NEWEY, W. K.; WEST, K. D. Automatic lag selection in covariance matrix estimation. Review of Economic Studies, v. 61, n. 4, p. 631–653, 1994 (p. 634, 635 e 641).
