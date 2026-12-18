# -*- coding: utf-8 -*-
"""
SCRIPT: 69_ANALISE_lote1_h1_D67_D72.py
STATUS: [RESULTADO PRELIMINAR — DECISÕES PROVISÓRIAS D67 e D72 (28/10/2026), NÃO validadas pelo orientador]
        Criado em 01/11/2026 por decisão da autora de reexecutar o Lote 1 de forma controlada,
        conforme a pré-especificação, em pasta isolada e sem sobrescrever as saídas anteriores.
OBJETIVO: refazer a comparação da H1 do script 57 (base diária) com as regras
          provisórias D67 (dias dos episódios: FTX 06–16/11/2022; SVB 09–16/03/2023)
          e D72 (fins de semana ficam, com o VIX da sexta-feira e uma variável de
          fim de semana; só dias úteis vira sensibilidade), como manda a
          PRE_ESPECIFICACAO_REEXECUCAO_56_57_2026-10-28 §6. NÃO altera o 57 nem
          as saídas dele.
HIPÓTESE(S) ATENDIDA(S) (numeração oficial, 04. OBESIAN/MAPA_HIPOTESES_H1-H8.md):
  - H1: o pânico macrofinanceiro (VIX) não explica a magnitude do desvio.
ENTRADAS (caminho relativo à raiz; só leitura):
  - dados/brutos_bloomberg/base_regressao_completa.parquet (1.425 dias; colunas
    USDT_depeg_bps, USDC_depeg_bps [ABSOLUTOS], VIX, BTC). SHA-256 esperado
    a30be60ac5f1d6a2963b4bfe2d935cd337258a9ecbc5200658209797b50f8892 (FICHA_57).
  - outputs/tabelas/h1_regressao_ULTIMA.csv (saída do 57, 15/10/2026), só para o
    teste de regressão do passo 2.
SAÍDAS (pasta isolada; nada sobrescrito):
  - outputs/tabelas/LOTE1_2026-11-01/69_regressao_vs_57_<ts>.csv
  - outputs/tabelas/LOTE1_2026-11-01/69_h1_grupos_<ts>.csv
  - outputs/tabelas/LOTE1_2026-11-01/69_h1_regressao_<ts>.csv
  - scripts/logs/69_<AAAAMMDD_HHMM>.log
DECISÕES METODOLÓGICAS (com a fonte de cada uma):
  - Classificação ex ante igual à do 57 (percentis 95 do ΔVIX e do VIX; 5 % do
    retorno do bitcoin do DIA ANTERIOR). Os limiares são calculados nos dias
    COM VIX observado, exatamente como no 57, para que a troca de regra (D72)
    não mude os limiares — efeito esperado: os mesmos limiares do 57.
  - D72: em fim de semana e feriado (VIX vazio), usa-se o último VIX observado
    (o da sexta-feira; forward-fill). Efeito nos números: ΔVIX de sábado e
    domingo = 0 e o de segunda = segunda − sexta; dias sem pregão passam a
    entrar na regressão com D_macro calculado e com D_sem_pregao = 1.
    Repetir o VIX da sexta SUBESTIMA o estresse do fim de semana (D72, declarar).
    Feriados com VIX vazio recebem o mesmo tratamento; a contagem vai ao log.
  - D67: dias de episódio FTX 06–16/11/2022 (11 dias), SVB 09–16/03/2023 (8),
    Tarifas 02–11/04/2025 (10), Open USD 30/06–05/07/2026 (6). Conferência
    esperada (pré-especificação §6): D_FTX = 11 e D_SVB = 8.
  - Regressão MQO com erros HAC (Newey-West, maxlags = floor(4 (n/100)^(2/9)),
    como no 57). Com poucos episódios, o p-valor não é a evidência principal.
  - O desvio na base diária é ABSOLUTO: fala-se de magnitude, nunca de sinal.
AMBIENTE: Python 3.13 · pandas 3.x · numpy 2.x · statsmodels (versões no log).
LITERATURA DE APOIO (o que cada escolha deste programa tem por trás; conferir a ficha antes de citar):
  - Erro padrão robusto (HAC): Newey e West (1987), núcleo de Bartlett. A regra do número de
    defasagens, floor(4 (n/100)^(2/9)), é o parâmetro inicial de Newey e West (1994, eq. 2.2, p. 634),
    usado aqui como regra FIXA, e não a seleção automática do artigo
    (03. LITERATURA/01_FICHAMENTOS/FICHAMENTO_neweyAutomaticLagSelection1994.md).
  - Limite dessa escolha: Lazarus, Lewis, Stock e Watson (2018) mostram que poucas defasagens com
    valor-p da normal rejeitam demais quando a série tem memória
    (FICHAMENTO_lazarusHARInferenceRecommendations2018.md). Por isso os valores-p daqui são
    aproximados, e o plano posterior registrado (OSF kqn7e) refaz a margem de erro por outros métodos.
  - Regressão diária do tamanho do desvio em indicadores de mercado: desenho próximo do de Oefele
    et al. (2024), que usam painel de várias moedas (FICHAMENTO_oefeleAreStablecoinsMoney2024.md).
    Aqui há uma série por moeda, e o resultado é de ASSOCIAÇÃO, não de causa.
  - Marcadores de janela de episódio: tradição do estudo de eventos (MacKinlay, 1997). Com 6 a 11
    dias por janela, os coeficientes das janelas DESCREVEM magnitude; não testam os episódios.
  - Os limiares de 5% (percentil 95 do VIX e da sua variação; 5% piores retornos do bitcoin) são
    convenção do projeto, herdada do script 57; não vêm de um artigo.
HISTÓRICO:
  - 2026-11-01 — criado; teste de regressão contra o 57 antes de qualquer
    resultado novo; executado uma vez. Ficha: documentos/FICHA_SCRIPT_69.md.
  - 2026-12-18 — só cabeçalho e comentários: a origem passa a ser descrita como decisão da autora, sem
    frase literal; acrescentados a seção LITERATURA DE APOIO e comentários explicativos em cada bloco,
    a pedido da autora. Nenhuma linha de código mudou (árvore do programa idêntica; o script 117
    reproduz 44 de 44 termos com esta versão).

USO (da raiz):  python .\\scripts\\69_ANALISE_lote1_h1_D67_D72.py
"""
import hashlib
import platform
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels
import statsmodels.formula.api as smf

# ------------------------------------------------- 0. ENDEREÇOS
# Onde está cada arquivo. Nada é calculado aqui.
#   BASE  = tabela diária da Bloomberg (1.425 dias): tamanho do desvio de USDT e USDC, VIX e bitcoin.
#   REF57 = resultado do script 57 (15/10/2026), usado como gabarito no teste do bloco 2.
#   OUT   = pasta isolada das saídas; TS = data e hora no nome de cada arquivo (nada é sobrescrito).
RAIZ = Path(__file__).resolve().parents[1]
BASE = RAIZ / "dados" / "brutos_bloomberg" / "base_regressao_completa.parquet"
REF57 = RAIZ / "outputs" / "tabelas" / "h1_regressao_ULTIMA.csv"
OUT = RAIZ / "outputs" / "tabelas" / "LOTE1_2026-11-01"
OUT.mkdir(parents=True, exist_ok=True)
TS = datetime.now().strftime("%Y%m%d_%H%M%S")
ROTULO = "[RESULTADO PRELIMINAR — D67/D72 PROVISÓRIAS]"
LOGDIR = RAIZ / "scripts" / "logs"
LOGFILE = LOGDIR / f"69_{datetime.now().strftime('%Y%m%d_%H%M')}.log"


# _Tee: tudo o que aparece na tela vai também para o arquivo de log (a prova da execução).
class _Tee:
    def __init__(self, *d): self.d = d
    def write(self, t):
        for x in self.d: x.write(t)
    def flush(self):
        for x in self.d: x.flush()


# sha256: impressão digital do arquivo (código de 64 caracteres que muda se um único byte mudar).
# Serve para provar qual base e qual programa foram usados. Não altera nenhum número.
def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


_log = open(LOGFILE, "w", encoding="utf-8")
sys.stdout = _Tee(sys.__stdout__, _log)
sys.stderr = _Tee(sys.__stderr__, _log)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30); pd.set_option("display.max_rows", 300)
print(f"SCRIPT: 69_ANALISE_lote1_h1_D67_D72.py | inicio: {datetime.now().isoformat(timespec='seconds')}")
print(f"MAQUINA: {platform.node()} | Python {platform.python_version()} | pandas {pd.__version__} | numpy {np.__version__} | statsmodels {statsmodels.__version__}")
print(f"SCRIPT SHA-256: {sha256(Path(__file__))}")
for p in [BASE, REF57]:
    print(f"ARQUIVO LIDO: {p.relative_to(RAIZ)} | SHA-256: {sha256(p)}")

# ------------------------------------------------- 1. BASE E CLASSIFICAÇÃO (idêntica ao 57)
b = pd.read_parquet(BASE)
b.index = pd.to_datetime(b.index); b = b.sort_index()
print(f"BASE DIARIA: {len(b)} dias, {b.index.min().date()} a {b.index.max().date()} | dias sem VIX: {int(b['VIX'].isna().sum())}")


# montar: prepara a tabela da regressão. Recebe as janelas de episódio (jan) e a regra do fim de
# semana (d72). Devolve a tabela com os marcadores de sim/não («dummies») e os três limiares.
# ATENÇÃO: os scripts 117, 140 e 141 leem ESTA função daqui, para usar exatamente a mesma regra.
def montar(jan, d72):
    # Fica só com o que a H1 usa: tamanho do desvio das duas moedas (em bps), VIX e preço do bitcoin.
    d = b[["USDT_depeg_bps", "USDC_depeg_bps", "VIX", "BTC"]].copy()
    d["dVIX_obs"] = d["VIX"].diff()                         # como no 57 (vazio quando falta VIX)
    # Retorno do bitcoin no dia, em % (diferença do logaritmo do preço).
    d["ret_BTC"] = np.log(d["BTC"]).diff() * 100
    # Retorno do DIA ANTERIOR: a regressão pergunta se a queda de ontem acompanha o desvio de hoje.
    # Efeito nos números: o primeiro dia fica sem valor e sai da regressão.
    d["ret_BTC_ant"] = d["ret_BTC"].shift(1)
    # Limiares de «dia de estresse», calculados só nos dias com VIX observado: os 5% maiores saltos
    # do VIX, os 5% maiores níveis do VIX e os 5% piores retornos do bitcoin.
    lim_dvix, lim_vix, lim_btc = d["dVIX_obs"].quantile(.95), d["VIX"].quantile(.95), d["ret_BTC_ant"].quantile(.05)
    # Marcador de dia sem pregão: 1 quando não há VIX (sábado, domingo, feriado).
    d["D_sem_pregao"] = d["VIX"].isna().astype(int)
    if d72:
        vix = d["VIX"].ffill()                              # D72: VIX da sexta-feira nos dias sem pregão
        dvix = vix.diff()
    else:
        vix, dvix = d["VIX"], d["dVIX_obs"]                 # regra do 57
    # D_macro = 1 se o salto OU o nível do VIX passou do limiar (estresse geral do mercado).
    d["D_macro"] = ((dvix >= lim_dvix) | (vix >= lim_vix)).astype(int)
    # D_cripto = 1 se o bitcoin caiu, no dia anterior, tanto quanto nos 5% piores dias.
    d["D_cripto"] = (d["ret_BTC_ant"] <= lim_btc).astype(int)
    # Um marcador por janela de episódio: 1 nos dias entre a data inicial e a final, inclusive.
    for n, (a, z) in jan.items():
        d[f"D_{n}"] = ((d.index >= pd.Timestamp(a)) & (d.index <= pd.Timestamp(z))).astype(int)
    # D_episodio = 1 se o dia cai em qualquer janela (usado para a versão «sem os dias de episódio»).
    d["D_episodio"] = d[[f"D_{n}" for n in jan]].max(axis=1)
    return d, (lim_dvix, lim_vix, lim_btc)


# regredir: estima as regressões da H1 para as duas moedas e devolve uma tabela de resultados.
#   y (o que se explica)  = tamanho do desvio do dia, em bps, sem sinal.
#   explicativas          = D_macro, D_cripto, (D_sem_pregao) e, na versão completa, as quatro janelas.
#   Leitura do coeficiente de D_macro: quantos bps o desvio médio é maior (ou menor) nos dias de
#   estresse geral, mantidas as outras marcações. A H1 espera que ele NÃO seja positivo e relevante.
def regredir(d, rot_conv, so_uteis, extra_fds):
    res = []
    for ativo in ["USDT", "USDC"]:
        # Tira os dias sem preço da moeda ou sem retorno do bitcoin da véspera (efeito: 1.425 → 1.423
        # dias no USDT e 1.419 no USDC). Na versão «só pregão», tira também os dias sem VIX.
        dd = d.dropna(subset=[f"{ativo}_depeg_bps", "ret_BTC_ant"]).copy()
        if so_uteis:
            dd = dd[dd["D_sem_pregao"] == 0]
        dd["y"] = dd[f"{ativo}_depeg_bps"]
        # ml = quantos dias para trás o erro padrão robusto olha: 7 com cerca de 1.400 dias, 6 com 1.000.
        n = len(dd); ml = int(np.floor(4 * (n / 100) ** (2 / 9)))
        fds = " + D_sem_pregao" if extra_fds else ""
        for rot, f in [("completa", f"y ~ D_macro + D_cripto{fds} + D_FTX + D_SVB + D_TARIFAS + D_OUSD"),
                       ("sem_episodios", f"y ~ D_macro + D_cripto{fds}")]:
            dx = dd[dd["D_episodio"] == 0] if rot == "sem_episodios" else dd
            # smf.ols = mínimos quadrados ordinários. cov_type="HAC" = erro padrão de Newey-West, que
            # tolera erros parecidos em dias vizinhos e oscilação desigual. Muda a margem de erro e o
            # valor-p; NÃO muda o coeficiente.
            m = smf.ols(f, data=dx).fit(cov_type="HAC", cov_kwds={"maxlags": ml})
            for t in m.params.index:
                res.append({"convencao": rot_conv, "ativo": ativo, "especificacao": rot, "n_dias": int(m.nobs), "maxlags_HAC": ml,
                            "R2": round(m.rsquared, 3), "termo": t, "coef_bps": round(m.params[t], 3),
                            "ep_HAC": round(m.bse[t], 3), "p_HAC": round(m.pvalues[t], 3)})
    return pd.DataFrame(res)


# ------------------------------------------------- 2. TESTE DE REGRESSÃO: regra B1 do 57 tem de reproduzir o 57
# Antes de qualquer número novo, o programa refaz a conta com as datas ANTIGAS (regra B1, do script 57)
# e exige que saia igual ao 57. Só assim se sabe que qualquer diferença depois vem das regras novas
# (D67 e D72) e não de erro de programação. Se não bater, o programa para.
JAN_B1 = {"FTX": ("2022-11-08", "2022-11-16"), "SVB": ("2023-03-10", "2023-03-16"),
          "TARIFAS": ("2025-04-02", "2025-04-11"), "OUSD": ("2026-06-30", "2026-07-05")}
d_b1, lims = montar(JAN_B1, d72=False)
r_b1 = regredir(d_b1, "B1_57", so_uteis=False, extra_fds=False)
ref = pd.read_csv(REF57)
ref = ref[ref["especificacao"].isin(["completa", "sem_episodios"])]
m = r_b1.merge(ref, on=["ativo", "especificacao", "termo"], suffixes=("", "_57"))
m["ok"] = (m["coef_bps"] - m["coef_bps_57"]).abs().le(0.0015) & (m["n_dias"] == m["n_dias_57"])
m[["ativo", "especificacao", "termo", "coef_bps", "coef_bps_57", "n_dias", "n_dias_57", "ok"]].to_csv(OUT / f"69_regressao_vs_57_{TS}.csv", index=False)
print(f"\n=== 2. TESTE DE REGRESSAO contra o 57 (log 57_20261015_0038): {int(m['ok'].sum())}/{len(m)} coeficientes identicos "
      f"(linhas de referencia: {len(ref)}) | limiares dVIX>={lims[0]:.2f} VIX>={lims[1]:.2f} BTC(t-1)<={lims[2]:.2f}% ===")
if not m["ok"].all() or len(m) != len(ref):
    print(m[~m["ok"]].to_string(index=False)); print("PARADA: nao reproduz o 57; nenhum resultado D67/D72 calculado."); sys.exit(2)
print("OK: reproduz o 57; as diferencas abaixo vem SO das regras D67 e D72.")

# ------------------------------------------------- 3. D67 + D72 (principal) e D67 só dias úteis (sensibilidade)
# Janelas oficiais dos episódios (decisão D67): datas inicial e final de cada uma. Com d72=True, o fim
# de semana recebe o VIX da sexta-feira (decisão D72); isso SUBESTIMA o estresse do fim de semana.
# Duas versões: principal (todos os dias) e sensibilidade (só dias de pregão).
JAN_D67 = {"FTX": ("2022-11-06", "2022-11-16"), "SVB": ("2023-03-09", "2023-03-16"),
           "TARIFAS": ("2025-04-02", "2025-04-11"), "OUSD": ("2026-06-30", "2026-07-05")}
d, _ = montar(JAN_D67, d72=True)
print(f"\nConferencia pre-especificada (§6): D_FTX = {int(d['D_FTX'].sum())} dias (esperado 11) | D_SVB = {int(d['D_SVB'].sum())} (esperado 8) | "
      f"D_TARIFAS = {int(d['D_TARIFAS'].sum())} | D_OUSD = {int(d['D_OUSD'].sum())}")
print(f"Dias sem pregao (VIX vazio): {int(d['D_sem_pregao'].sum())}, dos quais sabados/domingos: "
      f"{int(((d['D_sem_pregao'] == 1) & (d.index.dayofweek >= 5)).sum())}; feriados: {int(((d['D_sem_pregao'] == 1) & (d.index.dayofweek < 5)).sum())}")
print(f"Dias de D_macro: regra do 57 = {int(d_b1['D_macro'].sum())} | com D72 = {int(d['D_macro'].sum())}")
r_p = regredir(d, "D67_D72_principal", so_uteis=False, extra_fds=True)
d_u, _ = montar(JAN_D67, d72=False)
r_u = regredir(d_u, "D67_so_dias_uteis_sensibilidade", so_uteis=True, extra_fds=False)
reg = pd.concat([r_p, r_u], ignore_index=True); reg.insert(0, "nivel_evidencia", ROTULO)
reg.to_csv(OUT / f"69_h1_regressao_{TS}.csv", index=False)
print("\n=== 3. REGRESSAO |depeg| ~ D_macro + D_cripto (+ D_sem_pregao) (+ episodios), HAC ===")
print(reg.to_string(index=False))

# grupos (magnitude mediana) — principal
# Descrição simples, sem regressão: separa os dias em «episódio», «estresse macro», «queda do bitcoin»,
# «os dois» e «normal», e mostra o desvio mediano, o percentil 90 e o máximo de cada grupo.
d["grupo"] = np.select([d["D_episodio"] == 1, (d["D_macro"] == 1) & (d["D_cripto"] == 1), d["D_macro"] == 1, d["D_cripto"] == 1],
                       ["episodio", "macro+cripto", "macro", "cripto"], default="normal")
d.loc[d["ret_BTC_ant"].isna(), "grupo"] = "sem_classificacao"
lin = []
for ativo in ["USDT", "USDC"]:
    for g, gg in d.groupby("grupo"):
        x = gg[f"{ativo}_depeg_bps"].dropna()
        lin.append({"ativo": ativo, "grupo": g, "dias": len(x), "mediana_bps": round(x.median(), 2), "p90_bps": round(x.quantile(.9), 2), "max_bps": round(x.max(), 2)})
    for n in JAN_D67:
        x = d.loc[d[f"D_{n}"] == 1, f"{ativo}_depeg_bps"].dropna()
        lin.append({"ativo": ativo, "grupo": f"episodio:{n}", "dias": len(x), "mediana_bps": round(x.median(), 2), "p90_bps": round(x.quantile(.9), 2), "max_bps": round(x.max(), 2)})
gr = pd.DataFrame(lin); gr.insert(0, "nivel_evidencia", ROTULO)
gr.to_csv(OUT / f"69_h1_grupos_{TS}.csv", index=False)
print("\n=== 4. MAGNITUDE do desvio por grupo de dias (D67 + D72) ===")
print(gr.to_string(index=False))
print(f"\n=== REGISTRO FINAL ===")
for f in sorted(OUT.glob(f"69_*_{TS}.csv")):
    print(f"  GERADO: {f.relative_to(RAIZ)} ({f.stat().st_size:,} bytes) SHA-256 {sha256(f)}")
print(f"FIM: {datetime.now().isoformat(timespec='seconds')} | log em {LOGFILE.relative_to(RAIZ)}")
