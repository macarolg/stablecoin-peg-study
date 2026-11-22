# FICHA DOS SCRIPTS 109 A 113 — coleta cega da Frente 2 (H8, registro OSF `osf.io/9vaq4`)

> **Status (20/11/2026):** código testado com dados inventados (`scripts/110_TESTE_dados_inventados_coleta_cega_ponta_a_ponta.py`, log `scripts/logs/110_TESTE_dados_inventados_20261120_0351.log`, **36/36**), antes do primeiro download real; commit local `0dd464b`. A etapa `conferencia_blockscout` foi acrescentada depois (o texto registrado cita Blockscout ou Etherscan) e testada com dados inventados antes do uso real (log `scripts/logs/110_TESTE_dados_inventados_20261120_0413.log`, **38/38**; com o limite de 10 chamadas simulado, log `scripts/logs/110_TESTE_dados_inventados_20261120_0433.log`, **39/39**). A coleta real começou depois desse commit (logs `scripts/logs/110_*`, `113_*`). Triagem A–E: **A** (execução de procedimento já registrado no OSF; nenhum dado de emissão, queima ou oferta foi aberto). Nenhum número desta ficha vai para a dissertação. Uma ficha só para os cinco scripts porque eles formam uma única cadeia (coleta → leitura → manifesto).

## 1. O que a cadeia responde, em uma frase

Ela junta, **sem olhar**, os dados que o teste T2′ da H8 vai usar (queimas e emissões de USDC, a oferta do USDC em dois horários por dia, preços da Kraken, VIX e bitcoin), guarda tudo crua numa pasta de quarentena e gera a «impressão digital» (SHA-256) de cada arquivo para provar que nada mudou até a análise.

## 2. De onde vem cada coisa

| O que | Arquivo | Script que gera | Fonte externa |
|---|---|---|---|
| lista de contratos da ponte CCTP (V1 e V2) | `documentos/2026-11-19_PLANO_COLETA_DEX_QUARENTENA/LISTA_CCTP_ETHEREUM_CIRCLE_20261120.csv` | 109 | documentação oficial da Circle (developers.circle.com), acesso 20/11/2026 06:40 UTC |
| registros crus de emissão e queima do USDC | `dados/publicos/_QUARENTENA_RESGATE/eventos/{emissao,queima}/*.json.gz` + `indice_*.csv` | 110 (etapa `eventos`) | RPC público Tenderly |
| oferta (totalSupply) às 17:00 de Nova York e no fim do dia UTC | `.../oferta/retratos_*.jsonl` | 110 (etapa `oferta`) | RPC públicos dRPC e Tenderly |
| conferência com a segunda fonte | `.../conferencia/conferencia_*.csv` | 110 (etapa `conferencia`) | dRPC |
| conferência com a terceira fonte | `.../conferencia/conferencia_blockscout_*.csv` | 110 (etapa `conferencia_blockscout`) | eth.blockscout.com (API pública) |
| negócios USDC/USD da Kraken | `.../kraken/paginas/*.json.gz` + `indice_kraken.csv` | 113 `kraken` | api.kraken.com (pública) |
| velas de 1 minuto do bitcoin | `.../btc_bitfinex/paginas/*.json.gz` + `indice_btc.csv` | 113 `btc` | api-pub.bitfinex.com |
| VIX diário | `.../vix/VIXCLS_*.csv` | 113 `vix` | FRED (série VIXCLS) |
| manifesto SHA-256 | `documentos/2026-11-19_PLANO_COLETA_DEX_QUARENTENA/MANIFESTO_SHA256_QUARENTENA_RESGATE_*.csv` | 112 | — |

## 3. O que cada parte faz (linguagem de leigo)

| Script / função | Faz |
|---|---|
| 109 | baixa as duas páginas oficiais da Circle, guarda uma cópia com hash e tira delas os endereços da linha «Ethereum» da seção «Mainnet» |
| 110 `ClienteRPC` | conversa com o nó da Ethereum; se o servidor recusar por excesso de pedidos, espera e tenta de novo |
| 110 `Blocos.antes_de` | acha o último bloco antes de um horário, olhando só o relógio dos blocos |
| 110 `executa_eventos` | pede os registros de emissão (vindos do endereço zero) e de queima (indo para o endereço zero), trecho por trecho; grava a resposta **como veio**; confere só a estrutura e conta |
| 110 `executa_oferta` | para cada dia, acha o bloco certo e pede a oferta naquele bloco; grava o número **em hexadecimal, sem converter** |
| 110 `executa_conferencia` | sorteia (semente fixa 20261120) 150 janelas de 100 blocos e compara, registro a registro, a coleta com a segunda fonte, sem decodificar; confere também carimbos de tempo e 40 retratos de oferta como texto |
| 110 `executa_conferencia_blockscout` | repete janelas do mesmo sorteio no Blockscout e compara registro a registro; como o Blockscout sem chave aceita só 10 chamadas por vez, roda em fatias de 5 janelas (`--pular`, `--quantas`), numa ordem embaralhada por semente fixa |
| 111 | o **único** lugar onde o hexadecimal vira número; recusa a pasta real sem permissão explícita; entrega ao 108 exatamente o formato que ele espera |
| 112 | lista todos os arquivos da quarentena com tamanho e SHA-256; nunca sobrescreve |
| 113 | baixa Kraken (negócios, mês a mês), bitcoin (velas de 1 minuto) e VIX, crus |

## 4. Como reproduzir do zero (da raiz, nesta ordem)

```
python -X utf8 .\scripts\110_TESTE_dados_inventados_coleta_cega_ponta_a_ponta.py
python -X utf8 .\scripts\109_COLETA_lista_cctp_circle_ethereum.py
python -X utf8 .\scripts\110_COLETA_usdc_queima_emissao_cega.py eventos
python -X utf8 .\scripts\110_COLETA_usdc_queima_emissao_cega.py oferta --anos 2021,2022 --primario drpc
   (repetir para 2023, 2024, 2025 e 2026; podem rodar ao mesmo tempo)
python -X utf8 .\scripts\113_COLETA_kraken_vix_btc_controles_h8.py vix
python -X utf8 .\scripts\113_COLETA_kraken_vix_btc_controles_h8.py btc
python -X utf8 .\scripts\113_COLETA_kraken_vix_btc_controles_h8.py kraken --pausa 0.2
python -X utf8 .\scripts\110_COLETA_usdc_queima_emissao_cega.py conferencia
python -X utf8 .\scripts\110_COLETA_usdc_queima_emissao_cega.py conferencia_blockscout --pular 0 --quantas 5
   (repetir com --pular 5, 10, 15... a cada ~35 minutos: o Blockscout sem chave aceita só 10 chamadas por vez)
python -X utf8 .\scripts\110_COLETA_usdc_queima_emissao_cega.py situacao
python -X utf8 .\scripts\112_PREPARA_manifesto_sha256_quarentena_resgate.py
```
Todos os coletores são retomáveis: se pararem (queda, horário-limite `--parar-as`), basta rodar o mesmo comando.

## 5. O que significa cada coluna

- `indice_{emissao,queima}.csv`: tipo; bloco inicial e final do trecho; nº de registros; nº de blocos distintos; registros sem carimbo de tempo; registros marcados como removidos; registros com estrutura inesperada; nome do arquivo; bytes; SHA-256; provedor; hora UTC da coleta.
- `retratos_*.jsonl` (uma linha por retrato): tipo (`17ET` ou `fimdiaUTC`), dia, alvo (segundos Unix), bloco, carimbo do bloco e do seguinte (prova de que o bloco é o último antes do alvo), totalSupply **cru em hexadecimal**, hora da coleta.
- `conferencia_*.csv`: janela de blocos, tipo, nº de registros na coleta e na segunda fonte, `identicos` (verdadeiro/falso); duas linhas finais com os carimbos de tempo e os retratos conferidos.
- Manifesto: caminho relativo, tamanho em bytes, SHA-256, data de modificação.

## 6. Limitações e pendências

- A conferência em duas fontes é **por amostra** (o dRPC grátis só aceita 100 blocos por consulta); a coleta completa vem de um provedor só.
- Os horários de corte usam o calendário do Fed do script 108 (anos 2021–2025 marcados [A CONFIRMAR] lá).
- A Kraken não tem velas antigas prontas; as velas de 1 minuto são montadas a partir dos negócios na leitura (111).
- **A leitura (111) e a análise (108) só podem rodar com os dados reais depois de a autora anexar o manifesto ao registro 9vaq4 no OSF.** Até lá, ninguém abre a quarentena.
- USDT (só descritivo no registro) não foi coletado nesta noite.
