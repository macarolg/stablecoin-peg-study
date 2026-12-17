# stablecoin-peg-study

Replication package for a master's thesis (FGV EESP, 2026) on USD stablecoins, oracles and
verifiability. This repository holds **code, execution logs and SHA-256 manifests only**.

> Pacote de replicação de uma dissertação de mestrado (FGV EESP, 2026) sobre stablecoins em
> dólar, oráculos e verificabilidade. Contém **apenas código, logs de execução e manifestos
> SHA-256**. Os scripts e as fichas estão comentados em português.

## What is NOT here

- **No raw data.** Market and on-chain data are re-downloadable from the public sources named in
  each script header.
- **No licensed data (e.g., Bloomberg).** Analyses that use licensed data list the series used;
  anyone with access to the provider can rebuild them.
- No API keys or credentials.

## Contents

| Folder | Hypothesis | What it is |
|---|---|---|
| `h8_redemption/` | H8 (does the US banking close lock the USDC redemption channel?) | Blind data collection for the pre-registered test T2′ |
| `binance_2wqvf/` | H5 (cross-exchange price dispersion), Binance case as an imperfect placebo | Rules fixed before opening the blind data (attachment to the dated update of OSF registration `2wqvf`) |
| `h2_kraken/` | H2 (reserve shock), comparison on a second exchange | Descriptive post hoc plan and code, registered before the download (OSF `fcwn2`) |

### `binance_2wqvf/`

- **Pre-registration:** OSF registration `2wqvf` (12 Nov 2026) and its dated update. The OSF holds the
  update text only; the full rules are in the attachment below.
- `02_BATERIA_PREVIA_BINANCE_v7.md` (in Portuguese): reading rule, test battery and execution rules,
  written **before** the quarantined Binance data were opened. Everything is labelled "post-blind".
  SHA-256: `70fe1e77be554a5dd8b668a7ab3527fb48aa96bffba3b66492aec6b564368383`.
- No data and no results are here.

### `h8_redemption/`

- **Pre-registration:** OSF registration `9vaq4` (Secondary Data Preregistration, 20 Nov 2026).
- `scripts/`: 109 (Circle CCTP contract list), 110 (blind USDC mint/burn collector) and its test
  with invented data, 111 (reader for the locked analysis), 112 (SHA-256 manifest), 113 (controls:
  Kraken, VIX from FRED, bitcoin from Bitfinex).
- `logs/`: execution logs (counts and hashes only; the data were not opened). Files ending in
  `LARGADA_DUPLICADA_DESCARTADA` record a duplicated start that was discarded.
- `manifest/`: `MANIFESTO_SHA256_QUARENTENA_RESGATE_20261120_2315.csv` lists the 19,725 collected
  files (558,653,713 bytes). SHA-256 of the manifest:
  `4813001188c9655d229671dd391ff91f1161770969c0dbf62113cfc22bb1c410`.
  `LISTA_CCTP_ETHEREUM_CIRCLE_20261120.csv` is the contract list fixed before the first download.
- `docs/`: script sheet (ficha) of script 110.

To check the manifest: `sha256sum MANIFESTO_SHA256_QUARENTENA_RESGATE_20261120_2315.csv`
(Linux/macOS) or `Get-FileHash -Algorithm SHA256 <file>` (Windows PowerShell).

The analysis script (108) will be added after the analysis is run, as stated in the registration.

### `h2_kraken/`

- **Registration:** OSF registration `fcwn2` (16 Dec 2026, public). It is a **descriptive, post hoc** plan, not a
  confirmatory test: the value for the Silicon Valley Bank week on Kraken was already known; the ordinary
  weeks on Kraken had not been examined.
- `plan/` (in Portuguese): the full plan and `04_CONGELAMENTO_KRAKEN.json`, with the SHA-256 of the plan and
  of the six scripts, identical to the files attached to the registration.
- `scripts/`: 142 (download and safeguards), 143 (analysis and its test on **invented** data), and two scripts
  they depend on (106 and 76).
- `logs/`: log of the test on invented data (43 of 43 checks passed).
- `SHA256SUMS.txt`: SHA-256 of every file in this folder.
- No prices and no results are here. One check uses licensed VIX data, which is not published.

## Environment

Python 3.13 (Windows 11). Package versions are in each script header.
