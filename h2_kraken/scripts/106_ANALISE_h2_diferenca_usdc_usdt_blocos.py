# -*- coding: utf-8 -*-
"""
SCRIPT: 106_ANALISE_h2_diferenca_usdc_usdt_blocos.py
STATUS: [RESULTADO PRELIMINAR] — análise POSTERIOR (categoria E da triagem A–E), com
        especificação fixada e commitada ANTES da execução. NÃO é pré-registro
        confirmatório. EXECUÇÃO ÚNICA (especificação, seção 8).
OBJETIVO: medir se, na semana do SVB (09–16/03/2023), o USDC ficou mais barato que o
          USDT, cada um medido contra o seu nível habitual na Bitfinex, numa magnitude
          rara para a própria corretora (posição do SVB entre blocos de 8 dias de
          «placebo»), e se essa raridade resiste depois de descontar o estresse comum
          (VIX e DVOL).
HIPÓTESE(S) ATENDIDA(S) (numeração oficial, 04. OBESIAN/MAPA_HIPOTESES_H1-H8.md):
  - H2: um choque às reservas de um único emissor leva o mercado a deixar de tratar
    USDC e USDT como equivalentes.
  - H1 (só como rival): estresse comum (VIX/DVOL) explicaria o mesmo desvio.
ESPECIFICAÇÃO VIGENTE (fonte de TODAS as decisões abaixo):
  documentos/2026-11-19_ESPECIFICACAO_ECONOMETRIA_H2/ESPECIFICACAO_H2_DIFERENCA_USDC_USDT_v3_1.md
  commit bdb87c9; SHA-256 43da79acbaf79c5a03a37552ea3552193cc1b2dc5c9c5334ac35a3fa9fc44c6c
  (o script RECUSA rodar se o hash for outro).
ENTRADAS (caminho relativo à raiz; só leitura; TODAS passam pela trava da quarentena):
  - dados/publicos/intraday_longo/bitfinex_USDCUSD/*.parquet (67 meses; script 29)
  - dados/publicos/intraday_longo/bitfinex_USDTUSD/*.parquet (67 meses; script 29;
    par tUSTUSD da Bitfinex = USDT da Tether, NÃO é a Terra/UST)
  - dados/brutos_bloomberg/base_regressao_completa.parquet (SÓ a coluna VIX e o
    calendário de datas, como nos scripts 68/69)
  - dados/publicos/estresse_cripto/estresse_cripto_diario.parquet (SÓ dvol_fech; script 59)
  - dados/publicos/intraday_eventos/kraken_USDCUSD_SVB.parquet e kraken_USDTUSD_SVB.parquet
    (só descrição, robustez 6)
  - dados/publicos/_QUARENTENA_COLETA_2026-11/KRAKEN_BASE_28D/velas_analisaveis/
    kraken_{USDCUSD,USDTUSD}_SVB_20230208_20230320_exec20261109_065233.parquet
    (única exceção à quarentena; já lida e usada na Tabela 8 em 09/11/2026)
SAÍDAS (nada é sobrescrito; <ts> = AAAAMMDD_HHMMSS):
  - outputs/tabelas/H2_BLOCOS_2026-11/106_principal_<ts>.csv         (tabela principal)
  - outputs/tabelas/H2_BLOCOS_2026-11/106_blocos_<ts>.csv            (todos os blocos, as 2 bases)
  - outputs/tabelas/H2_BLOCOS_2026-11/106_robustez1_..._robustez8_<ts>.csv
  - outputs/tabelas/H2_BLOCOS_2026-11/106_horas_pareadas_<ts>.csv    (conferência em R; dado público)
  - outputs/tabelas/H2_BLOCOS_2026-11/106_flags_estresse_dia_<ts>.csv (derivado da Bloomberg:
    SÓ LOCAL, NUNCA COMMITAR)
  - outputs/figuras/H2_BLOCOS_2026-11/106_hist_Tb_<ts>.png (histograma dos T_b + linha do SVB)
  - outputs/figuras/H2_BLOCOS_2026-11/106_evento_<ts>.png  (estudo de evento −10..+10)
  - scripts/logs/106_<AAAAMMDD_HHMM>.log
DECISÕES METODOLÓGICAS (cada uma com a fonte = seção da especificação v3.1):
  - Dados e período (§2): Bitfinex, minuto; 01/01/2021 a 31/07/2026 UTC. Preço da hora =
    fechamento do último minuto COM negócio na hora UTC; hora sem negócio fica SEM preço
    (nenhum preenchimento). d = (preço − 1)·10.000 bps, com sinal.
  - Janela e base (§3): janela de 8 dias UTC (192 h). Base = 28 dias terminando no
    SEGUNDO dia antes da janela (1 dia de folga). AD = d − mediana de d da MESMA moeda
    nas horas COM preço da base. Base válida: ≥ 168 horas com preço nas DUAS moedas
    (pareadas). ΔAD_h = AD_USDC − AD_USDT. T_b = MÉDIA de ΔAD nas horas pareadas do bloco.
    Bloco válido: ≥ 96 horas pareadas e base válida. Base cortada em 01/01/2021.
  - Placebos (§4): blocos de 8 dias sem sobreposição, grade a partir de 30/01/2021 00:00
    UTC; exclui bloco cuja janela toque [início−28 d; fim+28 d] de FTX (06–16/11/2022),
    SVB (09–16/03/2023), Tarifas (02–11/04/2025) ou Open USD (30/06–05/07/2026)
    (Tabela 6 da v7.1 / D67), e bloco cuja base+folga toque um dia de janela de episódio.
    Nenhuma exclusão por conteúdo.
  - Estatística 1 (§5): k = nº de placebos válidos com T_b ≤ T_SVB; N = nº de placebos
    válidos; P_bruto = (k+1)/(N+1) — POSIÇÃO EMPÍRICA, não valor-p.
  - Estatística 2 (§5): só blocos com os 8 dias em 08/08/2022–02/07/2026. fM = fração dos
    8 dias com VIX ≥ 27,28 ou variação ≥ 2,40, com o VIX do último fechamento ANTERIOR a
    00:00 UTC do dia; fD = fração dos 8 dias com DVOL alto (critério dos scripts 57/68:
    nível ou variação do dia ANTERIOR no percentil 95; sem defasagem adicional).
    MQO só nos placebos: T = a + bM·fM + bD·fD + u; variável com < 3 placebos com valor
    > 0 sai da regressão (convenção da pesquisa). Resíduo do SVB comparado aos resíduos
    dos placebos: k_aj, N_aj, P_aj = (k_aj+1)/(N_aj+1).
  - Regra de leitura (§6), aplicada em ordem, a primeira condição satisfeita decide;
    variante com folga de 5 dias (base termina no 6º dia antes), com o seu próprio N.
  - Robustezes 1–8 (§7): todas reportadas, fora da regra.
  - Teste de sanidade (§8): antes de qualquer bloco, reproduz EM MINUTOS as medianas do
    AD do SVB na Bitfinex (USDC −29,9 e USDT +25,0 bps; tolerância ±0,1). Base e janela
    como na Tabela 8: base 08/02–07/03/2023 (minutos), janela 09/03–16/03/2023 (minutos).
    Se falhar: o script PARA e a leitura é «não avaliável».
  - Trava da quarentena (§8): só os caminhos listados em ENTRADAS são abertos; qualquer
    outro caminho de *QUARENTENA*, *BINANCE2910*, *BDIB*, binance_por_dentro ou
    minuto_cex faz o script PARAR COM ERRO ANTES de ler.
  - LEITURAS LITERAIS adotadas onde a especificação não detalha (declaradas, não são
    parâmetros novos): (i) a mediana-base de cada moeda usa as horas com preço DAQUELA
    moeda na base (como está escrito: «da mesma moeda nas horas com preço da base»);
    (ii) a variação do VIX do dia D = VIX_D − VIX_(D−1), ambos já defasados como acima;
    (iii) dias sem indicador por falta de histórico (8 e 9/08/2022) contam como «sem
    estresse» (comparação com valor vazio é falsa, como nos scripts 57/68); só afeta
    blocos que contenham esses dias (não os da grade primária); (iv) se o próprio bloco
    do SVB for inválido, a leitura é «não avaliável»; (v) robustez 2: a hora de uma
    moeda só vale se o último negócio dela na hora foi nos minutos 45–59; (vi)
    robustez 4: janela de 8 dias a partir do início do episódio (FTX 06/11/2022;
    Tarifas 02/04/2025; Open USD 30/06/2026), para ser comparável ao T_b; (vii)
    robustez 8: além do erro-padrão HC1 pedido, o log traz o erro-padrão clássico,
    porque com UM bloco tratado (variável binária de uma observação) o HC1 degenera.
AMBIENTE: Python 3.13 · pandas 3.x · numpy 2.x · statsmodels · matplotlib (versões no log).
HISTÓRICO:
  - 2026-11-19 — criado por Claude (Sonnet 5.5) a pedido da autora, seguindo à risca a
    especificação v3.1; nenhuma execução antes do OK da autora.
VARIÁVEIS CRIADAS: d (bps) = (preço−1)·1e4; AD (bps) = d − mediana-base; dAD (bps) =
    AD_USDC − AD_USDT; T_b (bps) = média de dAD no bloco; fM, fD (fração 0–1).
EQUAÇÃO ESTIMADA: T_b = a + bM·fM_b + bD·fD_b + u_b (placebos); robustez 8: T_b = α +
    γ·SVB_b + βM·fM_b + βD·fD_b + e_b.
DEPENDE DE: scripts 29 (Bitfinex), 59 (DVOL), base Bloomberg (scripts 68/69 usam as mesmas).
COMO EXECUTAR (da raiz, UMA vez):  python -X utf8 .\\scripts\\106_ANALISE_h2_diferenca_usdc_usdt_blocos.py
TESTES E VALIDAÇÕES: teste de sanidade no SVB (acima); hash da especificação; contagens
    de horas pareadas e de blocos no log; conferência em R: scripts/106_conferencia_em_R.R.
USADO EM: Cap. 5 (Resultados), seção da H2 — [RESULTADO PRELIMINAR], análise posterior.
LIMITAÇÕES DE REPRODUÇÃO: lê a base Bloomberg local (não publicável); sem ela, só o ranking
    bruto é reproduzível.
COMMIT DE REFERÊNCIA: a anotar no HISTÓRICO após o commit (autorização da autora).
"""
import argparse
import hashlib
import platform
import sys
import warnings
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]

# ============================================================ 0. CONSTANTES DA ESPECIFICAÇÃO
ESPEC = RAIZ / "documentos" / "2026-11-19_ESPECIFICACAO_ECONOMETRIA_H2" / "ESPECIFICACAO_H2_DIFERENCA_USDC_USDT_v3_1.md"
ESPEC_SHA = "43da79acbaf79c5a03a37552ea3552193cc1b2dc5c9c5334ac35a3fa9fc44c6c"

T0_DADOS = pd.Timestamp("2021-01-01")            # §2 e §6: corte de toda base
FIM_DADOS = pd.Timestamp("2026-08-01")           # exclusivo: dados até 31/07/2026 23:59 UTC
JANELA_DIAS = 8                                  # §3
BASE_DIAS = 28                                   # §3
FOLGA_PRIM = 1                                   # §3: base termina no 2º dia antes (1 dia de folga)
FOLGA_VAR = 5                                    # §6: variante, base termina no 6º dia antes
MIN_BASE_PAR = 168                               # §3: horas pareadas na base
MIN_JAN_PAR = 96                                 # §3: 50% de 192 h
GRADE0 = pd.Timestamp("2021-01-30")              # §4
SVB_INI = pd.Timestamp("2023-03-09")             # §3 (Tabela 6 da v7.1)
CAL_INI, CAL_FIM = pd.Timestamp("2022-08-08"), pd.Timestamp("2026-07-02")   # §5 (dias inclusivos)
VIX_CORTE, DVIX_CORTE = 27.28, 2.40              # §5 (Seção 4.3 da v7.1, regra «todos os dias»)
MIN_BLOCOS_VAR = 3                               # §5: convenção da pesquisa
EPISODIOS = {"FTX": (pd.Timestamp("2022-11-06"), pd.Timestamp("2022-11-16")),     # dias inclusivos (D67)
             "SVB": (pd.Timestamp("2023-03-09"), pd.Timestamp("2023-03-16")),
             "TARIFAS": (pd.Timestamp("2025-04-02"), pd.Timestamp("2025-04-11")),
             "OUSD": (pd.Timestamp("2026-06-30"), pd.Timestamp("2026-07-05"))}
SANIDADE = {"USDC": -29.9, "USDT": 25.0}         # §8 (Tabela 8)
SANIDADE_TOL = 0.1
D1, H1 = pd.Timedelta(days=1), pd.Timedelta(hours=1)

# ============================================================ 1. TRAVA DA QUARENTENA (§8)
# Lista de caminhos permitidos (minúsculas, relativos à raiz). Qualquer outro caminho para.
PERMITIDOS = [
    "dados/publicos/intraday_longo/bitfinex_usdcusd/",
    "dados/publicos/intraday_longo/bitfinex_usdtusd/",
    "dados/brutos_bloomberg/base_regressao_completa.parquet",
    "dados/publicos/estresse_cripto/estresse_cripto_diario.parquet",
    "dados/publicos/intraday_eventos/kraken_usdcusd_svb.parquet",
    "dados/publicos/intraday_eventos/kraken_usdtusd_svb.parquet",
    "dados/publicos/_quarentena_coleta_2026-11/kraken_base_28d/velas_analisaveis/",
]
EXCECAO_QUARENTENA = "dados/publicos/_quarentena_coleta_2026-11/kraken_base_28d/velas_analisaveis/"
PROIBIDOS = ["quarentena", "binance2910", "bdib", "binance_por_dentro", "minuto_cex"]


class Parada(Exception):
    """Parada controlada: o script encerra sem produzir resultado."""


def checa_caminho(p):
    """Confere o caminho ANTES de qualquer leitura. Para com erro se for proibido ou
    se não estiver na lista de permitidos (a lista é mais estrita que a proibição)."""
    rel = Path(p).resolve().relative_to(RAIZ).as_posix().lower()
    if not rel.startswith(EXCECAO_QUARENTENA):
        for pad in PROIBIDOS:
            if pad in rel:
                raise Parada(f"TRAVA DA QUARENTENA: caminho proibido ({pad!r}): {rel}")
    if not any(rel == perm or (perm.endswith("/") and rel.startswith(perm)) for perm in PERMITIDOS):
        raise Parada(f"TRAVA DA QUARENTENA: caminho fora da lista de permitidos: {rel}")
    return rel


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


ABERTOS = []     # lista de (caminho, sha256) — vai ao log


def ler_parquet(p, columns=None):
    """ÚNICA porta de leitura de dados do script: confere a trava, registra o SHA-256 e lê."""
    rel = checa_caminho(p)
    h = sha256(p)
    ABERTOS.append((rel, h))
    print(f"ARQUIVO LIDO: {Path(p).resolve().relative_to(RAIZ).as_posix()} | SHA-256: {h}")
    return pd.read_parquet(p, columns=columns)


# ============================================================ 2. PREÇOS HORÁRIOS (§2)
def minutos_bitfinex(par):
    """Lê todos os meses de um par e devolve minutos únicos, em ordem, de 01/01/2021 a
    31/07/2026 UTC. Duplicatas (carimbo repetido na virada de mês) são contadas no log.
    Efeito nos números: nenhum minuto é inventado; só se descartam repetições."""
    pasta = RAIZ / "dados" / "publicos" / "intraday_longo" / f"bitfinex_{par}"
    partes = [ler_parquet(f, columns=["time", "close"]) for f in sorted(pasta.glob("*.parquet"))]
    m = pd.concat(partes, ignore_index=True)
    m["time"] = pd.to_datetime(m["time"], utc=True).dt.tz_convert("UTC").dt.tz_localize(None)
    n0 = len(m)
    dup = m[m.duplicated("time", keep=False)]
    difere = int((dup.groupby("time")["close"].nunique() > 1).sum()) if len(dup) else 0
    m = m.sort_values("time").drop_duplicates("time", keep="last")
    m = m[(m["time"] >= T0_DADOS) & (m["time"] < FIM_DADOS)].reset_index(drop=True)
    print(f"  {par}: {n0} linhas lidas; {n0 - len(m)} removidas (duplicatas/fora do período); "
          f"carimbos repetidos com preço DIFERENTE: {difere}; minutos com negócio: {len(m)}")
    return m


def sanidade(mU, mT):
    """Teste de sanidade (§8): medianas do AD em MINUTOS no SVB, base 08/02–07/03/2023 e
    janela 09–16/03/2023 (como na Tabela 8). Devolve (passou, medianaUSDC, medianaUSDT)."""
    res = {}
    for nome, m in (("USDC", mU), ("USDT", mT)):
        d = (m.set_index("time")["close"] - 1.0) * 1e4                 # desvio em bps, com sinal
        base = d[(d.index >= pd.Timestamp("2023-02-08")) & (d.index < pd.Timestamp("2023-03-08"))]
        jan = d[(d.index >= pd.Timestamp("2023-03-09")) & (d.index < pd.Timestamp("2023-03-17"))]
        res[nome] = float((jan - base.median()).median())
    ok = all(abs(res[k] - SANIDADE[k]) <= SANIDADE_TOL for k in res)
    return ok, res["USDC"], res["USDT"]


def horario(m):
    """Série horária: preço da hora = fechamento do ÚLTIMO minuto com negócio na hora UTC.
    Também guarda o minuto desse último negócio (para a robustez 2). Hora sem negócio = NaN
    (nenhum preenchimento). Efeito: no máximo 1 preço por hora; horas vazias ficam vazias."""
    x = m.copy()
    x["hora"] = x["time"].dt.floor("h")
    g = x.groupby("hora").agg(close=("close", "last"), ult=("time", "last"))
    g["d"] = (g["close"] - 1.0) * 1e4
    g["min_ult"] = g["ult"].dt.minute
    idx = pd.date_range(T0_DADOS, FIM_DADOS - H1, freq="h")
    return g[["d", "min_ult"]].reindex(idx)


def monta_H(mU, mT):
    hU, hT = horario(mU), horario(mT)
    return pd.DataFrame({"dU": hU["d"], "dT": hT["d"], "mU": hU["min_ult"], "mT": hT["min_ult"]})


def aplica_preco_velho(H):
    """Robustez 2: a hora de uma moeda só vale se o último negócio dela foi nos minutos 45–59."""
    X = H.copy()
    X.loc[~(X["mU"] >= 45), "dU"] = np.nan
    X.loc[~(X["mT"] >= 45), "dT"] = np.nan
    return X


# ============================================================ 3. BLOCOS (§3, §4)
def estat_bloco(H, S, folga):
    """Estatísticas de UM bloco com janela [S, S+8 dias). Base = 28 dias que terminam
    `folga` dias antes de S (exclusivo), cortada em 01/01/2021."""
    b_fim = S - folga * D1
    b_ini = max(b_fim - BASE_DIAS * D1, T0_DADOS)
    base = H.loc[b_ini:b_fim - H1]
    par_b = base[["dU", "dT"]].dropna()
    medU, medT = base["dU"].dropna().median(), base["dT"].dropna().median()   # cada moeda, suas horas
    jan = H.loc[S:S + JANELA_DIAS * D1 - H1, ["dU", "dT"]].dropna()
    dAD = (jan["dU"] - medU) - (jan["dT"] - medT)
    valido = (len(par_b) >= MIN_BASE_PAR) and (len(jan) >= MIN_JAN_PAR)
    return {"inicio": S, "base_ini": b_ini, "base_fim": b_fim, "horas_pareadas_base": len(par_b),
            "horas_pareadas_janela": len(jan), "T_media": float(dAD.mean()) if len(dAD) else np.nan,
            "T_mediana": float(dAD.median()) if len(dAD) else np.nan,
            "ADU_media": float((jan["dU"] - medU).mean()) if len(jan) else np.nan,
            "ADT_media": float((jan["dT"] - medT).mean()) if len(jan) else np.nan,
            "valido": bool(valido)}


def toca(a_ini, a_fim, b_ini, b_fim):
    """Dois intervalos [ini, fim) se sobrepõem?"""
    return a_ini < b_fim and b_ini < a_fim


def motivo_exclusao(S, folga):
    """§4: None se o bloco entra; senão o motivo. (Não há exclusão por conteúdo.)"""
    for nome, (a, z) in EPISODIOS.items():
        if toca(S, S + JANELA_DIAS * D1, a - 28 * D1, z + 29 * D1):            # [início−28 d; fim+28 d]
            return f"janela toca zona ±28 d de {nome}"
        if toca(max(S - (BASE_DIAS + folga) * D1, T0_DADOS), S, a, z + D1):    # base + folga toca janela
            return f"base+folga toca janela de {nome}"
    return None


def candidatos(grade0):
    """Inícios de bloco: grade0 + 8k dias, enquanto os 8 dias couberem até 31/07/2026."""
    s, out = grade0, []
    while s + JANELA_DIAS * D1 <= FIM_DADOS:
        out.append(s)
        s += JANELA_DIAS * D1
    return out


def tabela_blocos(H, grade0, folga, rotulo):
    """Todos os blocos candidatos da grade, com status (excluído / inválido / válido)."""
    linhas = []
    for S in candidatos(grade0):
        mot = motivo_exclusao(S, folga)
        r = estat_bloco(H, S, folga)
        r["status"] = "excluido_episodio" if mot else ("valido" if r["valido"] else "invalido_cobertura")
        r["motivo"] = mot or ""
        r["variante"] = rotulo
        linhas.append(r)
    return pd.DataFrame(linhas)


# ============================================================ 4. ESTRESSE DIÁRIO (§5)
def flags_estresse(bloom_vix, dvol):
    """Marcações diárias (índice = dia UTC). Devolve DataFrame com macro, dvol e dentro_cal."""
    vix = bloom_vix.copy()
    vix.index = pd.to_datetime(vix.index).normalize()
    # VIX do dia D = último fechamento ANTERIOR a 00:00 UTC de D: forward-fill (fim de semana/feriado
    # repetem a sexta) e desloca 1 dia. Efeito: segunda recebe o fechamento de sexta (declarado no texto).
    vix_l = vix.ffill().shift(1)
    dvix_l = vix_l.diff()
    macro = ((vix_l >= VIX_CORTE) | (dvix_l >= DVIX_CORTE)).astype(int)         # vazio -> False
    # DVOL: critério dos scripts 57/68 (nível OU variação do dia ANTERIOR no percentil 95; percentis
    # sobre o calendário da base diária). A marcação do dia D já usa o dia anterior: sem defasagem extra.
    cr = dvol.copy()
    cr.index = pd.to_datetime(cr.index).normalize()
    dd = pd.DataFrame(index=vix.index).join(cr[["dvol_fech"]], how="left")
    dd["ant"] = dd["dvol_fech"].shift(1)
    dd["dant"] = dd["dvol_fech"].diff().shift(1)
    lim_d, lim_l = dd["dant"].quantile(.95), dd["ant"].quantile(.95)
    dv = ((dd["dant"] >= lim_d) | (dd["ant"] >= lim_l)).astype(int)
    out = pd.DataFrame({"VIX_lag": vix_l, "dVIX_lag": dvix_l, "macro": macro, "dvol": dv})
    # conferências para o log: cortes recalculados pelo método do script 69 (dias com VIX observado)
    chk = {"lim_vix_recalc": float(vix.dropna().quantile(.95)), "lim_dvix_recalc": float(vix.diff().quantile(.95)),
           "lim_dvol_var": float(lim_d), "lim_dvol_nivel": float(lim_l)}
    return out, chk


def fracoes(flags, S):
    """fM e fD do bloco (média das marcações dos 8 dias) e se os 8 dias estão no calendário."""
    dias = pd.date_range(S.normalize(), periods=JANELA_DIAS, freq="D")
    dentro = bool(dias[0] >= CAL_INI and dias[-1] <= CAL_FIM)
    if not dentro:
        return np.nan, np.nan, False
    sub = flags.reindex(dias)
    return float(sub["macro"].mean()), float(sub["dvol"].mean()), True


# ============================================================ 5. POSIÇÃO E AJUSTE (§5)
def posicao(placebos, T_svb, col):
    """Estatística 1: k, N e P_bruto = (k+1)/(N+1) — posição empírica, não valor-p."""
    N = len(placebos)
    k = int((placebos[col] <= T_svb).sum())
    return k, N, (k + 1) / (N + 1)


def ajuste(plac, svb, col, vars_cand):
    """Estatística 2: MQO só nos placebos; resíduo do SVB contra os resíduos dos placebos.
    Variável com < 3 placebos com valor > 0 sai da regressão (§5). Se saírem todas, o modelo
    fica só com a constante (equivale ao ranking bruto na amostra do calendário)."""
    usadas, saidas = [], []
    for v in vars_cand:
        n_pos = int((plac[v] > 0).sum())
        (usadas if n_pos >= MIN_BLOCOS_VAR else saidas).append((v, n_pos))
    nomes = [v for v, _ in usadas]
    X = np.column_stack([np.ones(len(plac))] + [plac[v].values for v in nomes])
    y = plac[col].values
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    u = y - X @ beta
    xs = np.array([1.0] + [svb[v] for v in nomes])
    r_svb = svb[col] - xs @ beta
    k = int((u <= r_svb).sum())
    N = len(plac)
    return {"k_aj": k, "N_aj": N, "P_aj": (k + 1) / (N + 1), "r_SVB": float(r_svb),
            "coef": dict(zip(["const"] + nomes, map(float, beta))), "vars_usadas": nomes,
            "vars_fora": [f"{v} (só {n} blocos com valor>0)" for v, n in saidas],
            "residuos_placebos": u}


def rodar(H, grade0, col="T_media", vars_cand=("fM", "fD"), flags=None, folga=FOLGA_PRIM):
    """Pipeline completo para uma grade e uma folga: devolve dict com tabelas e estatísticas."""
    tab = tabela_blocos(H, grade0, folga, f"folga{folga}")
    fm = [fracoes(flags, S) for S in tab["inicio"]] if flags is not None else [(np.nan, np.nan, False)] * len(tab)
    tab["fM"], tab["fD"], tab["no_calendario"] = [x[0] for x in fm], [x[1] for x in fm], [x[2] for x in fm]
    plac = tab[tab["status"] == "valido"]
    svb = estat_bloco(H, SVB_INI, folga)
    svb.update(zip(("fM", "fD", "no_calendario"), fracoes(flags, SVB_INI) if flags is not None else (np.nan, np.nan, False)))
    out = {"tab": tab, "svb": svb, "N": len(plac)}
    if svb["valido"]:
        out["k"], _, out["P_bruto"] = posicao(plac, svb[col], col)
        if flags is not None and svb["no_calendario"]:
            pa = plac[plac["no_calendario"]]
            out["aj"] = ajuste(pa, svb, col, list(vars_cand))
            out["plac_aj"] = pa
    return out


# ============================================================ 6. LEITURA (§6)
def leitura(sanidade_ok, prim, var):
    """Tabela da seção 6, em ordem; a primeira condição satisfeita decide."""
    svb = prim["svb"]
    if not sanidade_ok:
        return 1, "Não avaliável (teste de sanidade falhou)"
    if not svb["valido"]:
        return 1, "Não avaliável (bloco do SVB inválido pela cobertura)"
    if "aj" not in prim:
        return 1, "Não avaliável (SVB fora do calendário de estresse)"
    N, Naj = prim["N"], prim["aj"]["N_aj"]
    if N < 40 or Naj < 30:
        return 1, f"Não avaliável (N={N} < 40 ou N_aj={Naj} < 30)"
    T, Pb, Pa = svb["T_media"], prim["P_bruto"], prim["aj"]["P_aj"]
    if T >= 0 or Pb > 0.20:
        return 2, "Contrária à H2"
    if Pb <= 0.05 and Pa > 0.20:
        return 3, "Rival não descartado"
    var_ok = bool(var["svb"]["valido"] and var["svb"]["T_media"] < 0 and var.get("P_bruto", 1.0) <= 0.10)
    if T < 0 and Pb <= 0.05 and Pa <= 0.05 and var_ok:
        return 4, "Compatível com a H2"
    if Pb <= 0.05 and Pa <= 0.05 and not var_ok:
        return 5, "Inconclusiva (sensível à base)"
    return 6, "Inconclusiva"


# ============================================================ 7. ROBUSTEZ 6 (Kraken) — só descritivo
def horaria_simples(df):
    """Última vela com negócio por hora, em bps. df: time(UTC), close."""
    x = df.copy()
    x["time"] = pd.to_datetime(x["time"], utc=True).dt.tz_convert("UTC").dt.tz_localize(None)
    x = x.sort_values("time").drop_duplicates("time", keep="last")
    x["hora"] = x["time"].dt.floor("h")
    return (x.groupby("hora")["close"].last() - 1.0) * 1e4


def kraken_svb():
    """Média de ΔAD na janela do SVB na Kraken, base curta (06–07/03) e base de 28 dias (08/02–07/03)."""
    ev = RAIZ / "dados" / "publicos" / "intraday_eventos"
    q = RAIZ / "dados" / "publicos" / "_QUARENTENA_COLETA_2026-11" / "KRAKEN_BASE_28D" / "velas_analisaveis"
    ser_ev, ser_28 = {}, {}
    for a, par in (("U", "USDCUSD"), ("T", "USDTUSD")):
        ser_ev[a] = horaria_simples(ler_parquet(ev / f"kraken_{par}_SVB.parquet", columns=["time", "close"]))
        ser_28[a] = horaria_simples(ler_parquet(
            q / f"kraken_{par}_SVB_20230208_20230320_exec20261109_065233.parquet", columns=["time", "close"]))
    linhas = []
    for nome, b_ini, fonte in (("base curta 06–07/03", pd.Timestamp("2023-03-06"), ser_ev),
                               ("base de 28 dias 08/02–07/03", pd.Timestamp("2023-02-08"), ser_28)):
        b_fim = pd.Timestamp("2023-03-08")
        med = {a: fonte[a][(fonte[a].index >= b_ini) & (fonte[a].index < b_fim)].median() for a in "UT"}
        jan = pd.DataFrame({a: ser_ev[a][(ser_ev[a].index >= SVB_INI) & (ser_ev[a].index < SVB_INI + 8 * D1)] for a in "UT"}).dropna()
        dAD = (jan["U"] - med["U"]) - (jan["T"] - med["T"])
        linhas.append({"corretora": "Kraken", "base": nome, "mediana_base_USDC_bps": med["U"], "mediana_base_USDT_bps": med["T"],
                       "horas_pareadas_janela": len(jan), "media_dAD_bps": float(dAD.mean()), "mediana_dAD_bps": float(dAD.median()),
                       "nota": "só descritivo; fora da regra"})
    return pd.DataFrame(linhas)


# ============================================================ 8. PRINCIPAL
def main():
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    logdir = RAIZ / "scripts" / "logs"
    logdir.mkdir(parents=True, exist_ok=True)
    logfile = logdir / f"106_{datetime.now().strftime('%Y%m%d_%H%M')}.log"

    class _Tee:                                       # escreve na tela e no log ao mesmo tempo
        def __init__(self, *d): self.d = d
        def write(self, t):
            for x in self.d: x.write(t)
        def flush(self):
            for x in self.d: x.flush()
    _log = open(logfile, "w", encoding="utf-8")
    sys.stdout = _Tee(sys.__stdout__, _log)
    sys.stderr = _Tee(sys.__stderr__, _log)
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40); pd.set_option("display.max_rows", 400)

    import statsmodels
    import statsmodels.api as sm
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from scipy import stats as sst

    print(f"SCRIPT: 106_ANALISE_h2_diferenca_usdc_usdt_blocos.py | inicio: {datetime.now().isoformat(timespec='seconds')}")
    print(f"MAQUINA: {platform.node()} | Python {platform.python_version()} | pandas {pd.__version__} | numpy {np.__version__} "
          f"| statsmodels {statsmodels.__version__} | matplotlib {matplotlib.__version__}")
    print(f"SCRIPT SHA-256: {sha256(Path(__file__))}")
    print("ROTULO: [RESULTADO PRELIMINAR] — análise posterior à observação descritiva, com especificação fixada antes da execução; NÃO é pré-registro. Categoria E.")

    # ---- 0. hash da especificação
    h = sha256(ESPEC)
    print(f"ESPECIFICACAO: {ESPEC.relative_to(RAIZ).as_posix()} | SHA-256: {h}")
    if h != ESPEC_SHA:
        raise Parada(f"hash da especificação diferente do esperado ({ESPEC_SHA}); PARE e avise a autora")

    outT = RAIZ / "outputs" / "tabelas" / "H2_BLOCOS_2026-11"; outT.mkdir(parents=True, exist_ok=True)
    outF = RAIZ / "outputs" / "figuras" / "H2_BLOCOS_2026-11"; outF.mkdir(parents=True, exist_ok=True)

    # ---- 1. minutos Bitfinex
    print("\n=== 1. LEITURA DOS MINUTOS (Bitfinex) ===")
    mU, mT = minutos_bitfinex("USDCUSD"), minutos_bitfinex("USDTUSD")

    # ---- 2. teste de sanidade ANTES de qualquer bloco
    ok, sU, sT = sanidade(mU, mT)
    print(f"\n=== 2. TESTE DE SANIDADE (medianas do AD em minutos, SVB, Bitfinex) === USDC {sU:+.2f} (esperado −29,9) | "
          f"USDT {sT:+.2f} (esperado +25,0) | tolerância ±{SANIDADE_TOL} -> {'PASSOU' if ok else 'FALHOU'}")
    if not ok:
        print("LEITURA FINAL: Não avaliável (teste de sanidade falhou). O script PARA aqui; nenhum bloco foi calculado.")
        pd.DataFrame([{"leitura": "Não avaliável (sanidade falhou)", "sanidade_USDC": sU, "sanidade_USDT": sT}]).to_csv(
            outT / f"106_principal_{ts}.csv", index=False)
        print(f"FIM (parada) | log em {logfile.relative_to(RAIZ).as_posix()}")
        return 2

    # ---- 3. série horária e contagens
    print("\n=== 3. SÉRIE HORÁRIA E HORAS PAREADAS ===")
    H = monta_H(mU, mT)
    par = H[["dU", "dT"]].dropna()
    print(f"  horas no período: {len(H)} | com preço USDC: {int(H['dU'].notna().sum())} | com preço USDT: {int(H['dT'].notna().sum())} "
          f"| PAREADAS (as duas): {len(par)}")
    print("  horas pareadas por ano: " + ", ".join(f"{a}: {n}" for a, n in par.groupby(par.index.year).size().items()))
    Hf = aplica_preco_velho(H)
    parf = Hf[["dU", "dT"]].dropna()
    print(f"  [robustez 2] horas pareadas com negócio nos minutos 45–59 nas duas moedas: {len(parf)} ({100 * len(parf) / max(len(par), 1):.1f}% das pareadas)")
    H.reset_index(names="hora").to_csv(outT / f"106_horas_pareadas_{ts}.csv", index=False)

    # ---- 4. estresse
    print("\n=== 4. ESTRESSE (VIX e DVOL) ===")
    bl = ler_parquet(RAIZ / "dados" / "brutos_bloomberg" / "base_regressao_completa.parquet", columns=["VIX"])
    dv = ler_parquet(RAIZ / "dados" / "publicos" / "estresse_cripto" / "estresse_cripto_diario.parquet", columns=["dvol_fech"])
    flags, chk = flags_estresse(bl["VIX"], dv)
    fc = flags.loc[CAL_INI:CAL_FIM]
    print(f"  cortes recalculados (método do script 69): VIX p95 = {chk['lim_vix_recalc']:.4f} (spec: 27,28) | variação p95 = {chk['lim_dvix_recalc']:.4f} (spec: 2,40)")
    print(f"  DVOL: limite de variação = {chk['lim_dvol_var']:.4f} | limite de nível = {chk['lim_dvol_nivel']:.4f}")
    print(f"  dias no calendário: {len(fc)} | dias com estresse macro (regra defasada): {int(fc['macro'].sum())} | dias com DVOL alto: {int(fc['dvol'].sum())} (spec cita 105)")
    flags.to_csv(outT / f"106_flags_estresse_dia_{ts}.csv")

    # ---- 5. principal e variante
    print("\n=== 5. BLOCOS, RANKING BRUTO E AJUSTADO ===")
    prim = rodar(H, GRADE0, flags=flags, folga=FOLGA_PRIM)
    var = rodar(H, GRADE0, flags=flags, folga=FOLGA_VAR)
    svb, aj = prim["svb"], prim.get("aj")
    print(f"  SVB (base 28 dias até 07/03): horas pareadas na base = {svb['horas_pareadas_base']} | na janela = {svb['horas_pareadas_janela']} | válido = {svb['valido']}")
    print(f"  T_SVB = {svb['T_media']:+.2f} bps (média de ΔAD) | AD médio USDC = {svb['ADU_media']:+.2f} | AD médio USDT = {svb['ADT_media']:+.2f}")
    print(f"  blocos candidatos: {len(prim['tab'])} | por status: {prim['tab']['status'].value_counts().to_dict()}")
    print(f"  N = {prim['N']} | k = {prim.get('k')} | P_bruto = {prim.get('P_bruto', float('nan')):.4f}")
    if aj:
        print(f"  N_aj = {aj['N_aj']} | k_aj = {aj['k_aj']} | P_aj = {aj['P_aj']:.4f} | r_SVB = {aj['r_SVB']:+.2f} bps")
        print(f"  regressão dos placebos: coeficientes {aj['coef']} | variáveis fora: {aj['vars_fora'] or 'nenhuma'}")
        print(f"  fM do SVB = {svb['fM']:.3f} | fD do SVB = {svb['fD']:.3f}")
    print(f"  [variante folga 5 d] SVB válido = {var['svb']['valido']} | T_SVB = {var['svb']['T_media']:+.2f} | N_var = {var['N']} "
          f"| k_var = {var.get('k')} | P_bruto_var = {var.get('P_bruto', float('nan')):.4f}")
    linha, texto = leitura(True, prim, var)
    print(f"\n*** LEITURA FINAL (tabela da §6, linha {linha}): {texto} ***")
    print("    P_bruto e P_aj são POSIÇÕES EMPÍRICAS, não valores-p. Teto: «evidência preliminar de reprecificação específica do emissor, "
          "rara para a corretora e não reproduzida pelos indicadores de estresse usados (VIX e DVOL) (análise posterior)».")

    prin = {"rotulo": "[RESULTADO PRELIMINAR] análise posterior; não é pré-registro", "T_SVB_bps": svb["T_media"], "horas_pareadas_base_SVB": svb["horas_pareadas_base"],
            "horas_pareadas_janela_SVB": svb["horas_pareadas_janela"], "N": prim["N"], "k": prim.get("k"), "P_bruto": prim.get("P_bruto"),
            "N_aj": aj["N_aj"] if aj else None, "k_aj": aj["k_aj"] if aj else None, "P_aj": aj["P_aj"] if aj else None,
            "r_SVB_bps": aj["r_SVB"] if aj else None, "coef_regressao_placebos": str(aj["coef"]) if aj else None,
            "vars_fora": "; ".join(aj["vars_fora"]) if aj else None, "fM_SVB": svb.get("fM"), "fD_SVB": svb.get("fD"),
            "var5_T_SVB_bps": var["svb"]["T_media"], "var5_N": var["N"], "var5_k": var.get("k"), "var5_P_bruto": var.get("P_bruto"),
            "sanidade_USDC_bps": sU, "sanidade_USDT_bps": sT, "leitura_linha": linha, "leitura": texto}
    pd.DataFrame([prin]).to_csv(outT / f"106_principal_{ts}.csv", index=False)
    blocos = pd.concat([prim["tab"], var["tab"]], ignore_index=True)
    if aj:                                            # resíduo de cada placebo na amostra ajustada (variante principal)
        res = dict(zip(prim["plac_aj"]["inicio"], aj["residuos_placebos"]))
        blocos["residuo_ajustado"] = np.where(blocos["variante"] == f"folga{FOLGA_PRIM}", blocos["inicio"].map(res), np.nan)
    blocos.to_csv(outT / f"106_blocos_{ts}.csv", index=False)

    # ---- 6. robustezes
    print("\n=== 6. ROBUSTEZES 1–8 (fora da regra; todas reportadas) ===")
    # R1: 8 deslocamentos da grade
    r1 = []
    for off in range(8):
        g0 = GRADE0 + off * D1
        p = rodar(H, g0, flags=flags, folga=FOLGA_PRIM)
        r1.append({"deslocamento_dias": off, "grade_inicio": g0.date().isoformat(), "N": p["N"], "P_bruto": p.get("P_bruto"),
                   "N_aj": p["aj"]["N_aj"] if "aj" in p else None, "P_aj": p["aj"]["P_aj"] if "aj" in p else None})
    r1 = pd.DataFrame(r1); r1.to_csv(outT / f"106_robustez1_deslocamentos_grade_{ts}.csv", index=False)
    print("R1 deslocamentos da grade:\n" + r1.to_string(index=False))
    print(f"   P_bruto: mín {r1['P_bruto'].min():.4f} máx {r1['P_bruto'].max():.4f} | P_aj: mín {r1['P_aj'].min():.4f} máx {r1['P_aj'].max():.4f}")

    # R2: preço velho
    p2 = rodar(Hf, GRADE0, flags=flags, folga=FOLGA_PRIM)
    r2 = pd.DataFrame([{"horas_pareadas_total_filtradas": len(parf), "horas_pareadas_janela_SVB": p2["svb"]["horas_pareadas_janela"],
                        "SVB_valido": p2["svb"]["valido"], "T_SVB": p2["svb"]["T_media"], "N": p2["N"], "P_bruto": p2.get("P_bruto"),
                        "N_aj": p2["aj"]["N_aj"] if "aj" in p2 else None, "P_aj": p2["aj"]["P_aj"] if "aj" in p2 else None}])
    r2.to_csv(outT / f"106_robustez2_preco_velho_{ts}.csv", index=False)
    print("R2 preço velho (negócio nos últimos 15 min nas duas moedas):\n" + r2.to_string(index=False))

    # R3: mediana no lugar da média
    p3 = rodar(H, GRADE0, col="T_mediana", flags=flags, folga=FOLGA_PRIM)
    r3 = pd.DataFrame([{"T_SVB_mediana": p3["svb"]["T_mediana"], "N": p3["N"], "k": p3.get("k"), "P_bruto": p3.get("P_bruto"),
                        "N_aj": p3["aj"]["N_aj"] if "aj" in p3 else None, "P_aj": p3["aj"]["P_aj"] if "aj" in p3 else None}])
    r3.to_csv(outT / f"106_robustez3_mediana_{ts}.csv", index=False)
    print("R3 mediana de ΔAD:\n" + r3.to_string(index=False))

    # R4: FTX, Tarifas, Open USD — descritivo (janela de 8 dias a partir do início; não entram na estimação)
    r4 = []
    for nome in ("FTX", "TARIFAS", "OUSD"):
        S = EPISODIOS[nome][0]
        e = estat_bloco(H, S, FOLGA_PRIM)
        fMe, fDe, dentro = fracoes(flags, S)
        res_e = np.nan
        if aj and dentro:
            xs = np.array([1.0] + [{"fM": fMe, "fD": fDe}[v] for v in aj["vars_usadas"]])
            beta = np.array([aj["coef"]["const"]] + [aj["coef"][v] for v in aj["vars_usadas"]])
            res_e = e["T_media"] - xs @ beta
        r4.append({"episodio": nome, "janela_8d_inicio": S.date().isoformat(), "valido": e["valido"], "horas_pareadas_janela": e["horas_pareadas_janela"],
                   "T_bps": e["T_media"], "fM": fMe, "fD": fDe, "no_calendario": dentro, "residuo_bps": res_e,
                   "nota": "descritivo; fora da estimação de bM e bD"})
    r4 = pd.DataFrame(r4); r4.to_csv(outT / f"106_robustez4_outros_episodios_{ts}.csv", index=False)
    print("R4 outros episódios (descritivo):\n" + r4.to_string(index=False))

    # R5: ajuste só com o VIX
    if "plac_aj" in prim:
        a5 = ajuste(prim["plac_aj"], svb, "T_media", ["fM"])
        r5 = pd.DataFrame([{"N_aj": a5["N_aj"], "k_aj": a5["k_aj"], "P_aj_so_VIX": a5["P_aj"], "r_SVB": a5["r_SVB"], "vars_fora": "; ".join(a5["vars_fora"])}])
    else:
        r5 = pd.DataFrame([{"nota": "SVB fora do calendário ou inválido"}])
    r5.to_csv(outT / f"106_robustez5_so_VIX_{ts}.csv", index=False)
    print("R5 ajuste só com VIX:\n" + r5.to_string(index=False))

    # R6: Kraken
    r6 = kraken_svb(); r6["media_dAD_Bitfinex_mesma_janela_bps"] = svb["T_media"]
    r6.to_csv(outT / f"106_robustez6_kraken_svb_{ts}.csv", index=False)
    print("R6 Kraken no SVB (descritivo):\n" + r6.to_string(index=False))

    # R7: estudo de evento −10..+10 (base termina no dia −11)
    b_fim = SVB_INI - 10 * D1
    b_ini = b_fim - BASE_DIAS * D1
    base = H.loc[b_ini:b_fim - H1]
    medU, medT = base["dU"].dropna().median(), base["dT"].dropna().median()
    r7 = []
    for e in range(-10, 11):
        d0 = SVB_INI + e * D1
        j = H.loc[d0:d0 + D1 - H1, ["dU", "dT"]].dropna()
        r7.append({"dia_relativo": e, "data": d0.date().isoformat(), "horas_pareadas": len(j),
                   "media_dAD_bps": float(((j["dU"] - medU) - (j["dT"] - medT)).mean()) if len(j) else np.nan,
                   "AD_USDC_bps": float((j["dU"] - medU).mean()) if len(j) else np.nan, "AD_USDT_bps": float((j["dT"] - medT).mean()) if len(j) else np.nan})
    r7 = pd.DataFrame(r7); r7.to_csv(outT / f"106_robustez7_estudo_evento_{ts}.csv", index=False)
    print(f"R7 estudo de evento (base {b_ini.date()}–{(b_fim - D1).date()}; só gráfico, sem efeito na leitura):\n" + r7.to_string(index=False))

    # R8: regressão no formato do curso (fora da regra)
    r8 = []
    def reg(df, vs, nome):
        X = sm.add_constant(df[["SVB"] + vs].astype(float))
        m_hc1 = sm.OLS(df["T_media"].astype(float), X).fit(cov_type="HC1")
        m_cl = sm.OLS(df["T_media"].astype(float), X).fit()
        g, se1, sec, dfr = float(m_hc1.params["SVB"]), float(m_hc1.bse["SVB"]), float(m_cl.bse["SVB"]), int(m_cl.df_resid)
        t1 = g / se1 if se1 > 0 else np.nan
        tc = g / sec if sec > 0 else np.nan
        return {"modelo": nome, "n": len(df), "gamma_hat_bps": g, "se_HC1": se1, "t_HC1": t1,
                "p_unilateral_HC1_H1_gamma<0": float(sst.t.cdf(t1, dfr)) if np.isfinite(t1) else np.nan,
                "IC95_HC1_inf": g - sst.t.ppf(.975, dfr) * se1, "IC95_HC1_sup": g + sst.t.ppf(.975, dfr) * se1,
                "se_classico": sec, "t_classico": tc,
                "p_unilateral_classico": float(sst.t.cdf(tc, dfr)) if np.isfinite(tc) else np.nan,
                "IC95_classico_inf": g - sst.t.ppf(.975, dfr) * sec, "IC95_classico_sup": g + sst.t.ppf(.975, dfr) * sec,
                "gl_residuais": dfr, "nota": "fora da regra; com UM tratado o HC1 degenera e o IC é estreito demais (CONLEY; TABER, 2011)"}
    plac_all = prim["tab"][prim["tab"]["status"] == "valido"].copy(); plac_all["SVB"] = 0
    svb_row = {"inicio": SVB_INI, "T_media": svb["T_media"], "fM": svb.get("fM"), "fD": svb.get("fD"), "SVB": 1}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        if "plac_aj" in prim:
            amostra = pd.concat([prim["plac_aj"].assign(SVB=0), pd.DataFrame([svb_row])], ignore_index=True)
            r8.append(reg(amostra, aj["vars_usadas"], f"ajustada ({'+'.join(aj['vars_usadas']) or 'sem controles'})"))
        amostra_b = pd.concat([plac_all, pd.DataFrame([svb_row])], ignore_index=True)
        r8.append(reg(amostra_b, [], "bruta (sem fM e fD, período todo)"))
    r8 = pd.DataFrame(r8); r8.to_csv(outT / f"106_robustez8_regressao_formato_curso_{ts}.csv", index=False)
    print("R8 regressão no formato do curso (FORA da regra; ver nota):\n" + r8.T.to_string())

    # ---- 7. figuras
    fig, ax = plt.subplots(figsize=(8, 4.5))
    pl = prim["tab"][prim["tab"]["status"] == "valido"]["T_media"]
    ax.hist(pl, bins=40, color="#9bb7d4", edgecolor="white")
    ax.axvline(svb["T_media"], color="#c0392b", lw=2, label=f"SVB (T = {svb['T_media']:+.1f} bps)")
    ax.set_xlabel("T_b = média de ΔAD no bloco de 8 dias (bps); negativo = USDC mais barato que o USDT")
    ax.set_ylabel("nº de blocos de placebo")
    ax.set_title(f"Bitfinex: blocos de placebo (N = {len(pl)}) × SVB — [RESULTADO PRELIMINAR]", fontsize=10)
    ax.legend(); fig.tight_layout(); fig.savefig(outF / f"106_hist_Tb_{ts}.png", dpi=150); plt.close(fig)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(r7["dia_relativo"], r7["AD_USDC_bps"], marker="o", ms=3, label="AD médio USDC")
    ax.plot(r7["dia_relativo"], r7["AD_USDT_bps"], marker="o", ms=3, label="AD médio USDT")
    ax.plot(r7["dia_relativo"], r7["media_dAD_bps"], marker="s", ms=4, color="k", label="ΔAD médio (USDC − USDT)")
    ax.axvline(0, color="#c0392b", ls="--", lw=1); ax.axhline(0, color="gray", lw=.6)
    ax.set_xlabel("dia relativo a 09/03/2023 (UTC)"); ax.set_ylabel("bps (horas pareadas)")
    ax.set_title("Estudo de evento −10 a +10 dias (base até o dia −11) — descritivo", fontsize=10)
    ax.legend(); fig.tight_layout(); fig.savefig(outF / f"106_evento_{ts}.png", dpi=150); plt.close(fig)

    # ---- 8. registro final
    print("\n=== REGISTRO FINAL ===")
    print(f"ARQUIVOS ABERTOS: {len(ABERTOS)} (todos com SHA-256 impresso acima). Nenhum caminho de quarentena proibido foi aberto.")
    for f in sorted(outT.glob(f"106_*_{ts}.csv")) + sorted(outF.glob(f"106_*_{ts}.png")):
        print(f"  GERADO: {f.relative_to(RAIZ).as_posix()} ({f.stat().st_size:,} bytes) SHA-256 {sha256(f)}")
    print(f"LEITURA FINAL: linha {linha} — {texto}")
    print(f"FIM: {datetime.now().isoformat(timespec='seconds')} | log em {logfile.relative_to(RAIZ).as_posix()}")
    return 0


if __name__ == "__main__":
    argparse.ArgumentParser(description="Script 106 — execução única; sem argumentos.").parse_args()
    try:
        sys.exit(main())
    except Parada as e:
        print(f"PARADA CONTROLADA: {e}")
        sys.exit(3)
