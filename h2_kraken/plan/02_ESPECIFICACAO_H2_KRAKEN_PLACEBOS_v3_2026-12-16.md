# Especificação — H2 na Kraken com semanas de comparação (v3, 16/12/2026)

> **Estado:** coleta aprovada pela autora em 16/12/2026, condicionada à ordem da seção 11. Nada foi baixado nem calculado.
> **Hipótese (numeração oficial):** H2, especificidade ao emissor.
> **Natureza:** análise **descritiva e posterior**, não é teste de hipótese nem pré-registro confirmatório. Triagem: categoria C, réplica de uma especificação de categoria E (v3.1, 19/11/2026); as semanas comuns da Kraken ainda não foram vistas, e por isso o plano é registrado antes do download.
> **O que mudou da v2:** travas do carimbo, frase e exclusões escritas como estão no programa; saída para erro no meio; ordem de governança. **O que mudou da v1:** rótulo descritivo; regra de decisão trocada por frases escritas antes; leitura conjunta com a Bitfinex; travas de carimbo, degrau de preço e contagem; download só de dois arquivos.

## 1. Pergunta
Quanto oscilou, nas semanas comuns da Kraken, a diferença entre USDC e USDT, e onde fica a semana do SVB nessa história?

**Por que a Kraken:** a Bitfinex pertence ao mesmo grupo da Tether. Ballis e outros (2026, p. 15) evitam a Bitfinex por essa proximidade e usam a Kraken por minuto.

## 2. O que já foi visto
| Dado | Situação |
|---|---|
| Bitfinex: T do SVB = −167,45 bps; 214 semanas; nenhuma pior | visto em 19/11/2026 (script 106) |
| Kraken: T do SVB = −161,75 bps (média); −45,5 (mediana); 192 horas | visto em 19/11/2026 (script 106) |
| Kraken nas janelas e nos 28 dias anteriores dos quatro episódios | visto (scripts 26, 68, 83, 84, 106) |
| Kraken nas demais semanas de 2021 a 2026 | **não visto** |

## 3. Dados
- **Fonte:** arquivo histórico OHLCVT da Kraken, até 30/09/2026 ([página](https://support.kraken.com/articles/360047124832-downloadable-historical-ohlcvt-open-high-low-close-volume-trades-data), lida em 16/12/2026).
- **Arquivos:** `USDCUSD_1.csv` e `USDTUSD_1.csv` (cerca de 89 MB compactados), lidos por trecho da parte 03, sem baixar os 9,5 GB. Os nomes foram confirmados no índice do arquivo, sem ler preço.
- **Período:** 01/01/2021 a 31/07/2026. O que vier depois é cortado pelo carimbo de tempo antes de qualquer conta. O arquivo termina antes do evento de 29/10/2026 (registro 2wqvf), que continua fechado.
- **Guarda:** `dados/publicos/kraken_ohlcvt_2021_2026/`, fora do Git, com manifesto SHA-256. Preços não são republicados, porque a licença da Kraken não está clara.

## 4. Medida (igual à do script 106, sem nenhuma mudança)
- Preço da hora = último minuto com negócio; hora sem negócio fica vazia.
- d = (P − 1) × 10.000 bps. AD = d − mediana da própria moeda nos 28 dias que terminam no segundo dia antes do bloco.
- ΔAD = AD(USDC) − AD(USDT). T = média de ΔAD em blocos de 8 dias, nas horas com preço nas duas moedas.
- Base válida: 168 horas pareadas. Bloco válido: 96 de 192 horas.
- Mesma grade (início em 30/01/2021), sem sobreposição, mesma exclusão de 28 dias ao redor dos quatro episódios.
- **Regra D71 (W ≥ 2, 26 de 28 dias) não se aplica a T.** Ela protege a medida S, que conta saídas de uma faixa; T é uma média em bps e não usa faixa.

## 5. O que será relatado
N; k (semanas com T menor ou igual ao do SVB); posição (k+1)/(N+1); mínimo, mediana, máximo e desvio-padrão dos T comuns; blocos por ano. **A posição não é valor-p.**

**Frases escritas antes de ver o resultado:**
| Se | O texto dirá |
|---|---|
| k = 0 | «Na Kraken, nenhuma das N semanas comuns teve diferença tão negativa.» |
| k ≥ 1 e posição ≤ 5% | «Na Kraken, k das N semanas comuns tiveram diferença igual ou mais negativa (datas).» |
| posição entre 5% e 20% | «Na Kraken, a semana do SVB não se destaca com clareza; a raridade depende da corretora.» |
| posição > 20% | «Na Kraken, a semana do SVB não foi rara; a raridade é própria da Bitfinex.» |
| alguma trava falha, ou N < 40 | «A comparação na Kraken não pôde ser avaliada (motivo).» |

Nos três últimos casos, a frase entra no Resumo e na Conclusão com o mesmo destaque do resultado da Bitfinex. Nenhum bloco é retirado depois de visto.

## 6. Bateria fechada (tudo é relatado)
| # | Teste | Como | O que enfraquece a leitura |
|---|---|---|---|
| a | Outra base | 28 dias com folga de 5 dias | posição > 5% |
| b | Outra grade | os 8 deslocamentos | posição > 5% em algum |
| c | Outra amostra | só semanas válidas nas duas corretoras | posição > 5% |
| d | Outra estatística | mediana de ΔAD | posição > 5% |
| e | Estresse comum | resíduo do ajuste por VIX e DVOL, e só por VIX (08/08/2022 a 02/07/2026) | posição > 5% |
| f | Preço velho | só horas com negócio das duas moedas nos 15 minutos finais | posição > 5% |
| g | Dois sentidos | módulo de T | posição > 5% |
| h | Uma moeda por vez | média de AD do USDC e do USDT | mostra que só uma moeda puxa a diferença |
| i | Corretora contra corretora | T da Kraken e da Bitfinex na mesma semana; correlação | só descritivo, sem limite: mostra se as corretoras oscilam juntas |
| j | Mudança de público | semanas antes e depois da retirada do USDT para clientes europeus ([aviso da Kraken](https://support.kraken.com/articles/stablecoin-offerings-for-eea-clients), que hoje não traz a data). Corte em 02/04/2025: cai no meio da zona já excluída das Tarifas (05/03 a 09/05/2025), e por isso um erro de semanas na data não muda nenhum grupo | posição > 5% em algum dos dois períodos |

Piso de 40 semanas em todos os testes (30 em e). Abaixo disso: «não avaliável». Cada linha sai como «extrema» (posição até 5%) ou «enfraquece» (acima de 5%). São até 22 linhas; nenhuma muda a frase da seção 5, mas toda linha que enfraquece é citada no texto ao lado dela. **Não se aplica:** medida S (W = 1).

## 7. Limite, dito antes
O T do SVB na Kraken já é conhecido e é cerca de nove vezes a maior oscilação comum da Bitfinex (18,4 bps). Por isso é improvável que a semana deixe de ser extrema. **O exercício não prova a H2 e não acrescenta um choque (N efetivo = 1).** Ele mede o tamanho da oscilação comum fora da Bitfinex.

## 8. Travas (na ordem; nenhuma mostra o T das semanas comuns)
1. CRC32 de cada arquivo igual ao do índice da Kraken; SHA-256 gravado.
2. **Carimbo:** no intervalo exato de cada base antiga (Kraken dos scripts 26 e 83, e o arquivo novo), pelo menos 99% dos minutos têm de ser os mesmos, e o fechamento, idêntico em pelo menos 99,9% deles. Só duas convenções são testadas: o carimbo marca o início do minuto, ou o fim (corrige-se 1 minuto). Vale a única que passar; se nenhuma ou as duas passarem, para. As duas moedas têm de pedir a mesma convenção.
3. T do SVB reproduz −161,75 bps com tolerância de 1 bp. Se falhar, «não avaliável», sem outro ajuste.
4. Menor degrau de preço de cada moeda, por ano.
5. Blocos válidos por ano, contados só pelo carimbo.
6. Antes de tudo, ensaio com dados inventados: sem efeito; efeito pequeno; e um caso em que o SVB não é extremo (a frase tem de mudar).
7. Execução única. Nenhum parâmetro muda depois.
8. **Se der erro no meio:** o programa só refaz com motivo escrito, que fica no log. Se algum resultado já tiver sido gravado, só aceita correção com motivo, e a saída nova é marcada «POSTERIOR» e relatada ao lado da primeira.
9. **O que foi registrado é o que roda:** a impressão digital do plano e dos seis programas fica em `04_CONGELAMENTO_KRAKEN.json`, anexado ao OSF. Programa mudado depois só roda com motivo escrito, e a saída traz «CODIGO_ALTERADO» no nome.
10. **Trava que falha não some:** o programa grava a última frase da seção 5, com o motivo.

## 9. Entrada no texto e prazo
Seção 4.2, Tabela A.1 e Limitações. **Travas passadas até 19/12; resultado até 22/12/2026.** Sem isso, fica para depois da banca e entra só como limitação.

## 10. Programas
| Arquivo | Faz |
|---|---|
| `scripts/142_FUNCOES_travas_kraken.py` | só libera com plano congelado, código do OSF e tudo no Git |
| `scripts/142_COLETA_kraken_ohlcvt_usdc_usdt.py` | baixa os dois arquivos e confere a integridade; não mostra preço |
| `scripts/143_ANALISE_h2_kraken_semanas_comparacao.py` | travas, resultado e bateria |
| `scripts/143_TESTE_dados_inventados_kraken.py` | ensaio com dados inventados |

As contas usam as funções do script 106, sem cópia. Os scripts 106 e 107 não são reexecutados.

## 11. Ordem de governança
| # | Etapa | Situação em 16/12/2026 |
|---|---|---|
| 1 | Desenho e frases para cada resultado | feito (seções 1 a 5) |
| 2 | Plano de coleta | feito (seção 3) |
| 3 | Bateria e testes extras fechados | feito (seção 6) |
| 4 | Testes com dados inventados | feito (seção 12) |
| 5 | Revisão crítica do plano e do código | feita, com ajustes aplicados (seção 12) |
| 6 | Aprovação final, congelamento e commit | pendente (autora) |
| 7 | Registro no OSF | pendente (autora) |
| 8 | Coleta e travas | trancado até a etapa 7 |
| 9 | Execução única e relato de tudo | trancado até a etapa 8 |

## 12. Testes e revisão
**Ensaio com dados inventados** (`scripts/logs/143T_20261216_1827.log`): 43 de 43 conferências passaram, entre elas a conta refeita por outro caminho, a troca de frase, as travas, a integridade do arquivo e o programa inteiro do começo ao fim. Em 300 histórias por cenário:

| Cenário inventado | Semana entre as 5% mais negativas |
|---|---|
| sem efeito | 5,7% das vezes |
| sem efeito, USDC em 60% das horas | 5,7% |
| sem efeito, USDC quase parado | 6,4% |
| efeito de −5 bps | 58,0% |
| efeito de −20 bps e de −160 bps | 100% |

**O que o ensaio não prova:** o formato real do arquivo da Kraken, que só as travas vão conferir, e nada sobre a H2.

**Revisão crítica do plano e do código em 16/12/2026:** apto com ajustes. Os ajustes pedidos foram feitos no mesmo dia e testados no ensaio acima; não houve nova revisão depois deles. Antes do registro, o programa 143 foi acionado uma vez só para conferir a trava, com um código de OSF fictício, e recusou rodar, sem ler dados.

Sem posicionamento do orientador até 16/12/2026.
