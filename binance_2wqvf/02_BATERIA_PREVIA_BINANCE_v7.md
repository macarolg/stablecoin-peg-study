# Bateria prévia de testes extras do caso Binance (v7) — anexo da atualização datada do registro OSF `2wqvf`

> Versão limpa, só com regras, coerente com a atualização datada do registro (rascunho v5 de 22/11/2026).
> Escrita **antes** de qualquer abertura dos dados do evento. Nenhum preço, dispersão, mediana ou gráfico
> dos dados em quarentena foi calculado ou visto. Tudo aqui é rotulado «post-blind».
> Hipótese: **H5** (numeração oficial do projeto: dispersão de preço entre corretoras como reflexo de falha
> de verificação do lastro). Papel do caso: **controle negativo (placebo imperfeito) da H5**.
> Não é usado para a H2. N efetivo = 1. Nenhum teste de significância, nenhum valor-p, nenhum intervalo de
> confiança, nenhum modelo de série temporal. O selo «robusto» não se aplica.

## 1. O que vem do registro e o que é posterior

| Elemento | Origem |
|---|---|
| âncora (29/10/2026 20:24 UTC); janelas [âncora, +5 h 30), [âncora, +24 h), [âncora, +14 d); base 01–28/10/2026 (sensibilidade 08–28/10); medidas M1–M6, D1, D2; posição k/N do placebo às 20:24 | registro de 12/11/2026 |
| definição de «elevado», classes, tabela 3 × 3, etiqueta de solidez, itens S e D abaixo, réplica descritiva da régua diária (§7), DVOL (§8) | **posterior ao registro** (escrito depois das exposições declaradas na atualização, item 7, e antes de ver qualquer dado do evento) |

## 2. Contagem, classes e núcleo

**Medida do núcleo:** D2 = (máx − mín) / mín × 10.000, em pontos-base, entre os preços de fechamento da
vela de 1 minuto de USDT/USD na Bitfinex, na Coinbase e na Kraken, nos minutos com negócio em ao menos
duas delas. Estatística: mediana da D2 na janela.

**Contagem.** k = número de janelas de base (mesma duração, início às 20:24 UTC de cada dia da base,
inteiramente dentro da base) com mediana **maior ou igual** à do evento; empate conta contra o evento.
Janela de base sem dado conta contra o evento, e esse é o k que define a classe; o k/N só entre as
janelas com dado é relatado ao lado. k e N vêm sempre escritos («k de N janelas de base»). k/N é uma
posição, **não um valor-p**.

**Limiares** (escolha posterior; não são nível de significância; frações exatas):

| Classe | Regra | N = 20 | N = 25 | N = 27 | N = 28 | N = 53 |
|---|---|---|---|---|---|---|
| elevado | k/N ≤ 1/20 | k ≤ 1 | k ≤ 1 | k ≤ 1 | k ≤ 1 | k ≤ 2 |
| fronteira | 1/20 < k/N < 5/27 | k = 2–3 | k = 2–4 | k = 2–4 | k = 2–5 | k = 3–9 |
| não elevado | k/N ≥ 5/27 | k ≥ 4 | k ≥ 5 | k ≥ 5 | k ≥ 6 | k ≥ 10 |

**Núcleo (tabela 3 × 3).** Linhas: janela de 5 h 30 (principal). Colunas: janela de 24 h.

| 5 h 30 ↓ / 24 h → | elevado | fronteira | não elevado |
|---|---|---|---|
| elevado | elevado | elevado | fronteira (divergente) |
| fronteira | fronteira | fronteira | fronteira |
| não elevado | fronteira (divergente) | não elevado | não elevado |

A janela de 14 dias é relatada só com k e N (N = 14), **sem classe**: as janelas de base de 14 dias
se sobrepõem em até 13 dos 14 dias e são quase a mesma janela repetida.

## 3. Leitura (fixada antes da abertura)

1. **Troca do critério registrado.** A regra registrada (Seção 9, item 3) exige dispersão elevada «nas
   duas moedas». Não há medida de dispersão do USDC entre corretoras no registro, e a única possível com
   os dados coletados (Kraken × Binance no USDC/USD) fica no bloco descritivo dos pares em dólar da
   Binance. A autora **troca** esse critério por uma leitura **só do USDT** (item 2 abaixo), por decisão
   posterior ao registro; a regra registrada fica sem aplicação. Limite que continua valendo: com só o
   USDT medido, não se separa a dúvida sobre o lastro da ação do emissor nem da segmentação do mercado
   de USDT.
2. **Leitura posterior para a H5** (rótulo «posterior; leitura de dispersão parcialmente exposta»):
   - núcleo **«elevado»**: a dispersão do USDT subiu num choque a uma corretora sem dúvida documentada
     sobre o lastro; isso **pesa contra a especificidade da H5, sob a premissa de controle negativo,
     limitada pelos rivais do item 3**;
   - núcleo **«não elevado»**: **não sustenta** a H5 (um controle negativo que não se move não confirma a
     hipótese); frase: «sem efeito mensurável nesta medida (N = 1)»;
   - núcleo **«fronteira»**: sem leitura.
3. **Rivais declarados antes da abertura** e relatados ao lado de qualquer classe: bloqueios de tokens
   pelos emissores dentro da janela (o primeiro na Ethereum às 21:01:35 UTC); relatório de emissor datado
   de 30/10 (conhecido só pela data; emissor e conteúdo não conferidos); segmentação própria do mercado de USDT (suspensão de saques na corretora atingida); estresse
   comum do mercado cripto (descrito pelo DVOL, §8, sem controle). **Os rivais não mudam a classe nem a
   leitura e não podem ser usados depois para afastar uma classe «elevado».**
4. **Poder declarado.** As saídas possíveis são «pesa contra a H5», «não sustenta a H5» e «sem
   leitura»; nenhuma sustenta a H5. O limiar de «elevado» é estrito (k ≤ 1 de 27) e a faixa sem leitura é larga (k de 2 a 4); os dois
   foram escolhidos depois das exposições de 14/11, e esse desenho reduz a chance de uma leitura
   contrária à H5.
5. Frases-modelo (k e N sempre preenchidos):
   - elevado: «Dispersão do USDT na classe "elevado" (k = … de N = …; limiar posterior). Critério
     registrado "nas duas moedas" trocado, depois do registro, por leitura só do USDT. Sob a premissa de
     controle negativo, limitada pelos rivais [lista], o resultado pesa contra a especificidade da H5; os
     rivais não mudam a classe nem a leitura.»
   - fronteira: «Dispersão do USDT na classe "fronteira" (k = … de N = …). Sem leitura.»
   - não elevado: «Dispersão do USDT na classe "não elevado" (k = … de N = …): sem efeito mensurável nesta
     medida (N = 1); não sustenta a H5.»
6. A etiqueta de solidez (§5) vai ao lado da frase e **não muda a frase**.

## 4. Itens da bateria

**S** = entra na etiqueta de solidez. **D** = só descritivo. «p99 da base» = p99 da D2 em todos os minutos
da base principal (01/10 00:00 a 29/10 00:00 UTC, exclusivo); o mesmo valor serve ao evento e a cada
janela de base.

| # | Item | Parâmetros | Concorda / fronteira / discorda | Papel |
|---|---|---|---|---|
| (a1) | Outra base: agosto–setembro de 2026 | D2 das 3 corretoras; base 01/08 00:00 a 24/09 00:00 UTC; janelas de 5 h 30 às 20:24; N = 53; base **não cega** | — | D |
| (a2) | Outra base: 08–28/10 | 5 h 30 às 20:24; N = 20 | concorda = mesma classe do núcleo; discorda = classe oposta; fronteira = o resto | S |
| (a3) | Janela de 72 h | às 20:24; N = 25 | — | D |
| (b1) | Placebos em todas as horas cheias | 5 h 30; todas as janelas que cabem em 01–28/10 (sobrepostas) | — | D |
| (b2) | Comparação com os episódios da dissertação | ver §7 (réplica descritiva) | — | D |
| (c1) | Outras estatísticas | média, p90 e p99 da D2 na janela e % de minutos acima do p99 da base; cada uma com k/27 às 20:24, 5 h 30 | concorda: 3 ou 4 das 4 na classe do núcleo; discorda: 2 ou mais na classe oposta; fronteira: o resto | S |
| (c2) | Só minutos com as 3 corretoras | 5 h 30; k/27 | concorda = mesma classe; discorda = classe oposta; fronteira = o resto | S |
| (d1) | Rival: hora do dia | controlado pelo placebo no mesmo horário (20:24) | — | — |
| (d2) | Antes e depois do primeiro bloqueio na Ethereum | trechos [20:24, 21:01) e [21:02, 01:54) UTC (37 e 292 minutos; o minuto 21:01, que contém o bloco do bloqueio, fica fora); cada trecho contra as janelas de base no mesmo horário e com a mesma duração (N = 28 e N = 27); classe pelo §2; trecho do evento com menos de 50% dos minutos com D2 calculada = «não aplicável»; os trechos não são comparados entre si | — | D |
| (d3) | Rival: estresse comum do mercado cripto | ver §8 (DVOL, descritivo) | — | D |
| (d4) | D2 de 14 dias sem os 12 minutos recoletados da Kraken | — | — | D |
| (e1) | Uma corretora decide o resultado? | os três pares que excluem cada corretora (Coinbase–Kraken; Bitfinex–Kraken; Bitfinex–Coinbase = D1); k/27 às 20:24, 5 h 30 | **só com o núcleo «elevado»**: concorda = os 3 pares «elevado»; discorda = algum par «não elevado»; fronteira = o resto | S |
| (f1) | Janela anterior à âncora | 5 h 30 anterior (29/10, 14:54–20:24 UTC) contra as janelas de base às 14:54; N = 28; a transação preparatória das 20:20:59 UTC fica dentro e a janela não é alterada | **só com o núcleo «elevado»**: concorda = janela anterior «não elevado»; discorda = janela anterior «elevado»; fronteira = o resto | S |
| (f2) | % de minutos sem negócio, por corretora | 5 h 30; k/27 às 20:24 | — | D |
| (g1) | Diferença de medianas em bps | mediana da D2 na janela − mediana das 27 medianas de base, com mínimo, p10, p90 e máximo das 27 medianas, rotulados «distribuição de placebos, não intervalo de confiança»; o mesmo para 24 h | — | D |

Os pares em dólar da própria Binance (USDT/USD e USDC/USD) **não entram** nesta bateria: ficam no bloco
descritivo separado da atualização (item 4), sem classe e sem leitura.

## 5. Etiqueta de solidez

Itens S aplicáveis: (a2), (c1), (c2) sempre; (e1) e (f1) só com o núcleo «elevado».

1. **Sólido:** todos os itens S aplicáveis «concordam».
2. **Frágil:** algum item S aplicável «discorda»; os itens são listados.
3. **Parcialmente sólido:** nenhum «discorda», algum em «fronteira»; os itens são listados.
4. **Núcleo «fronteira»:** sem etiqueta; tudo é descrição.

## 6. Kraken: minutos recoletados

Resultado principal com os minutos recoletados (nesses minutos vale a vela do arquivo suplementar; a vela
parcial antiga é descartada). «Sem esses minutos» = os 12 minutos retirados da série; relatado só como
descrição (item d4). Os 12 minutos não caem nas janelas de 5 h 30 e de 24 h.

## 7. Réplica descritiva da régua diária da dissertação (comparação com os outros episódios)

- **Medidas:** as da dissertação para a H5. D = 10⁴ |Pb − Pc| / mín(Pb, Pc) por minuto, **só com a dupla
  fixa Bitfinex–Coinbase**, a mesma no evento e no histórico (sem versão com três corretoras). A =
  máx(0, |g| − |b|), g = diferença Bitfinex–Coinbase em bps, b = mediana móvel de 28 dias da mediana
  diária de g, defasada 1 dia (mínimo de 14 dias com dado). Estatística: mediana, nos L dias, das
  medianas diárias. Posição R = k/N entre as janelas históricas de L dias consecutivos, com dado em todos
  os dias e sem dia de episódio.
- **Janela:** dias UTC inteiros. L = 14 (29/10 a 11/11/2026); também L = 8 e L = 11, com início em 29/10.
  O dia 29/10 inclui 20 h 24 anteriores à âncora; isso é declarado e não corrigido.
- **Dados fixados:** histórico = base de minuto da dissertação (2021 a julho de 2026, sem acréscimo),
  SHA-256 `97427ee7fdbed128ffa22ed6b17583a571b1621a05fae13afb966f2a139c2ed0`; evento = séries Bitfinex e
  Coinbase USDT/USD da coleta cega deste caso (outra coleta, outro script; diferença declarada como
  limite). Janelas dos episódios: FTX 06–16/11/2022; SVB 09–16/03/2023; Tarifas 01–11/04/2025; Open USD
  28/06–05/07/2026.
- **Código:** as funções da dissertação são importadas, sem cópia nem alteração. **Antes da abertura**, o
  script confere que reproduz o N e o k de cada episódio gravados no arquivo de conferência da
  dissertação (SHA-256 `daacc9f02ec1ea47815925440f2e31b049fd0bd29e59fd675277e99fbcaf37d4`); se não
  reproduzir, o item sai «não aplicável» e nada é ajustado.
- **Saída:** uma linha da Binance na mesma tabela dos quatro episódios, com k, N e R. **Sem leitura de
  direção:** os resultados dos episódios já são conhecidos, e nenhum corte de «semelhança» é definido. Não
  muda nenhuma classificação da dissertação. Nenhuma comparação de tamanho em bps entre episódios.

## 8. DVOL (volatilidade implícita do bitcoin), só descritivo

- **Fonte:** Deribit, `public/get_volatility_index_data`, currency = BTC, resolution = 1D; valor do dia =
  fechamento da vela diária (UTC), como no script de coleta da dissertação.
- **Coleta:** depois do envio da atualização datada; de 01/06/2026 a 12/11/2026; script novo, pasta nova
  em quarentena, manifesto SHA-256; o log mostra só contagens e datas, nenhum valor.
- **Conferência de continuidade:** nos dias de 01/06 a 03/07/2026, os valores baixados têm de coincidir
  com o arquivo diário já usado na dissertação (SHA-256
  `eb05a549c0ca1cfb0c04d563e7c808afc3872394e5141066e3cdb7d7e964caef`). Se não coincidirem, ou se faltar
  algum dia de 27/10 a 11/11, o item sai «não aplicável».
- **Critério de «dia de DVOL alto»** (o mesmo da dissertação): o nível **ou** a variação diária do DVOL do
  **dia anterior** entre os 5% mais altos. Os limiares são recalculados com as mesmas entradas da
  dissertação, sem os dias novos: o arquivo congelado acima e o calendário diário da base licenciada
  (SHA-256 `a30be60ac5f1d6a2963b4bfe2d935cd337258a9ecbc5200658209797b50f8892`, não redistribuída); o
  script confere que eles marcam os mesmos 128 dias da dissertação; se não marcarem, o item sai «não
  aplicável».
- **Saída:** para cada dia de 29/10 a 11/11/2026, se é «dia de DVOL alto»; quantos dias de DVOL alto há em
  L = 8, 11 e 14. A mesma contagem é feita, pelo mesmo código, para as janelas dos quatro episódios
  listadas no §7 (estatística nova, rotulada «posterior»). O critério é o da dissertação; a contagem por
  janela é nova.
- **Limites:** só o dia 29/10 (DVOL de 28/10) é anterior à âncora; a partir de 30/10 o DVOL pode ser
  consequência do próprio furto e é rotulado assim. **Descritivo:** nenhum resultado o contraria; não muda
  classe, etiqueta nem leitura; não é controle do estresse comum; nenhuma frase do tipo «o estresse
  explica». A taxa de financiamento de contratos perpétuos fica fora.

## 9. Execução

1. Scripts novos com cabeçalho completo, testados só com dados inventados e commitados no repositório
   público **antes da abertura**; o hash do commit vai para o log.
2. **Uma única execução**, depois de 25/11/2026 e depois do envio da atualização datada.
3. Erro que pare o script **antes** de qualquer número de preço: corrigido, com a diferença do código no
   log, e o script roda de novo. Erro achado **depois** de qualquer número visto: a correção é rotulada
   «posterior», as **duas** saídas são relatadas e nenhuma regra muda.
4. **Todos os resultados são relatados**, inclusive os contrários e os itens D.
5. Teste pensado depois da abertura é rotulado «posterior» e não entra na etiqueta.

## 10. Poder

A bateria pode **contrariar** o núcleo (base, estatística, composição, uma corretora, alta anterior ao
evento), mas **não pode sustentá-lo** além do que N = 1 permite. Os itens D, a réplica do §7 e o DVOL do §8
são descritivos: não podem contrariar nem sustentar a H5.
