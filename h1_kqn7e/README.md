# h1_kqn7e

H1 (does general market stress explain the size of the peg deviation?). **Post hoc analysis plan**
registered on OSF (`kqn7e`, 16 Dec 2026) **before execution**. It is **not a pre-registration**: the daily
deviation had already been examined in other specifications (Table 4.3 of the thesis).

> H1 (o estresse geral do mercado explica o tamanho do desvio?). **Plano de análise posterior**,
> registrado no OSF (`kqn7e`, 16/12/2026) **antes da execução**. **Não é pré-registro.**

- `plan/` (in Portuguese): the two registered plans, byte-identical to the files attached to the OSF
  registration, and the text of the OSF fields (PT and EN).
  - `ESPECIFICACAO_H1_v5_2026-12-16.md`, SHA-256
    `a4d06959bd055bc83b4a3729796a985d61f82f36914fe2bfc2b4a6909900dbac`
  - `ESPECIFICACAO_SENSIBILIDADE_HAC_H1_v4_2026-12-16.md`, SHA-256
    `f9cbe511d35f3468dbc541b61c7c0764e644840e6c7e5e6c3c85c5721f0cdd77`
- `scripts/` (code in Portuguese), published **before** the analysis is run on the real deviation:
  - `140_...`: standard errors of Table 4.3 by three methods (fixed-lag Newey-West, automatic
    Newey-West, EWC);
  - `141_...`: continuous stress measure (daily change in the VIX), time-series diagnostics and the
    closed list of extra tests; `141_FUNCOES_travas_h1.py` and `142_FUNCOES_travas_kraken.py` hold the
    locks (single run, registered plan, committed code);
  - `138_...` and `139_...`: tests on **invented** deviations (false-alarm rates);
  - `119_FUNCOES_...`: Newey-West helper functions.
  Scripts 140 and 141 differ from the copies attached to the OSF registration only in the path of the
  plan, the history lines of the header and the lock that read the word MINUTA in the plan title. No
  computation changed.
- `logs/`: runs on invented data only (`--simular`, `--regra`, `--ensaio`). No run on real data yet.
- `SHA256SUMS.txt`: SHA-256 of every file in this folder.

- `scripts/69_ANALISE_lote1_h1_D67_D72.py`: the regression of Table 4.3 (1 Nov 2026), read by scripts
  140 and 141. Added on 18 Dec 2026 with explanatory comments only; the program tree is unchanged.

**Not here yet:** the freeze file `05_CONGELAMENTO_H1.json`; it will be added before the single run. The analysis uses licensed
daily data (Bloomberg composite); no data and no results are here.
