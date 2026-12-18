# -*- coding: utf-8 -*-
"""
SCRIPT: 141_ANALISE_h1_estresse_continuo_e_diagnosticos.py
STATUS: NÃO EXECUTADO com o desvio real. Plano de análise posterior (categoria C). Não é pré-registro.
OBJETIVO: refazer a pergunta da H1 com uma medida de estresse que usa TODOS os dias de pregão (a variação diária
          do VIX), em vez de um sinal de liga e desliga, e fazer os diagnósticos de séries temporais que faltam.
HIPÓTESE(S) ATENDIDA(S) (numeração oficial, 04. OBESIAN/MAPA_HIPOTESES_H1-H8.md):
  - H1: o estresse geral do mercado explica o tamanho do desvio?
  - H2 (só no item descritivo E4): o estresse separa as duas moedas sem dúvida sobre um emissor?
ENTRADAS (só leitura; nenhum dado em quarentena):
  - documentos/H1-posterior com estresse contínuo OSF Kqn7e/ESPECIFICACAO_H1_v5_2026-12-16.md (o plano; fonte de TODAS as decisões)
  - dados/brutos_bloomberg/base_regressao_completa.parquet (a mesma do script 69)
  - dados/brutos_bloomberg/daily_essential/stablecoins_daily.parquet (fechamento BGN, para ter o sinal do desvio)
  - scripts/69_ANALISE_lote1_h1_D67_D72.py (função «montar» e janelas, lidas sem copiar)
  - scripts/119_FUNCOES_sensibilidade_hac.py (contas de Newey-West)
SAÍDAS:
  - --simular : outputs/tabelas/H1_V5_2026-12/141_simulacao_<ts>.csv e log
  - --regra   : outputs/tabelas/H1_V5_2026-12/141_regra_<ts>.csv e log (chance de cada leitura)
  - --executar: outputs/tabelas/H1_V5_2026-12/141_{coeficientes,diagnosticos,leitura}_<ts>.csv,
                outputs/figuras/H1_V5_2026-12/141_desvio_diario_<ts>.png e log
DECISÕES METODOLÓGICAS: seções 4 a 6 do plano v5. Transformações que mudam números:
  - ΔVIX é a variação entre dois dias de PREGÃO seguidos, dividida pelo seu desvio-padrão. No script 69, a
    segunda-feira ficava sem variação na amostra só de pregão, porque o domingo não tem VIX.
  - Só dias de pregão: o fim de semana não repete a sexta-feira.
  - «Dia anterior», nos modelos com defasagem, é o pregão anterior.
AMBIENTE: Python 3.13; numpy; pandas; statsmodels; scipy; matplotlib (versões no log).
HISTÓRICO:
  - 2026-12-16 — só o endereço do plano mudou (pasta «H1-posterior com estresse contínuo OSF Kqn7e»); nenhuma conta mudou.
  - 2026-12-16: criado; rodado só com desvio inventado (--simular e --ensaio).
  - 2026-12-16: ajustes da revisão independente: sai a margem de 10 bps; entra a leitura «associação negativa»;
    E3 conta nos dois sentidos; D5 corta os extremos do VIX, e não do desvio; D4 divide a amostra ao meio; sai o
    nível do VIX; Holm nos itens extras; travas completas; modo --regra.
  - 2026-12-16: segunda revisão: versão presa ao que for registrado no OSF (141_FUNCOES_travas_h1.py); saída para
    erro no meio; avisos das bibliotecas vão para o log; o ensaio passa a ter log. Nenhuma conta mudou.
  - 2026-12-16: registro kqn7e feito no OSF. O plano anexado traz a palavra MINUTA no título e não pode mais mudar;
    a trava passa a comparar o plano com a impressão digital do arquivo registrado. Nenhuma conta mudou.
USO (da raiz):
  python -X utf8 scripts/141_ANALISE_h1_estresse_continuo_e_diagnosticos.py --simular
  python -X utf8 scripts/141_ANALISE_h1_estresse_continuo_e_diagnosticos.py --ensaio
  python -X utf8 scripts/141_ANALISE_h1_estresse_continuo_e_diagnosticos.py --executar --osf <código do registro>
"""
import ast
import hashlib
import importlib.util
import math
import platform
import subprocess
import sys
import warnings
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels
import statsmodels.api as sm
from scipy import signal, stats
from statsmodels.stats.diagnostic import acorr_breusch_godfrey
from statsmodels.tsa.stattools import adfuller, kpss

warnings.simplefilter("once")                   # cada aviso das bibliotecas aparece uma vez, no log
RAIZ = Path(__file__).resolve().parents[1]
PLANO = RAIZ / "documentos" / "H1-posterior com estresse contínuo OSF Kqn7e" / "ESPECIFICACAO_H1_v5_2026-12-16.md"
BASE = RAIZ / "dados" / "brutos_bloomberg" / "base_regressao_completa.parquet"
PRECO = RAIZ / "dados" / "brutos_bloomberg" / "daily_essential" / "stablecoins_daily.parquet"
SHA_BASE = "a30be60ac5f1d6a2963b4bfe2d935cd337258a9ecbc5200658209797b50f8892"
S69 = RAIZ / "scripts" / "69_ANALISE_lote1_h1_D67_D72.py"
FUNC = RAIZ / "scripts" / "119_FUNCOES_sensibilidade_hac.py"
TAB = RAIZ / "outputs" / "tabelas" / "H1_V5_2026-12"; FIG = RAIZ / "outputs" / "figuras" / "H1_V5_2026-12"
MODO = [m for m in ("--simular", "--regra", "--ensaio", "--executar") if m in sys.argv]
SHA_PRECO = "ce03015c4ff4b09b5da36df54f2c2695a87ee35f1a0ab957162af32a0aa300f0"
TRAVA = TAB / "141_EXECUTADO.txt"               # criado antes das contas: impede uma segunda execução


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def git(*a): return subprocess.run(["git", *a], cwd=RAIZ, capture_output=True, text=True)
def parar(m): print(f"PARADA: {m}"); sys.exit(2)


# ---------------------------------------------------------------- 0. TRAVAS
if len(MODO) != 1: parar("escolha um modo: --simular, --regra, --ensaio ou --executar.")
MODO = MODO[0]; REAL = MODO == "--executar"; OSF = ""
if REAL:
    sp = importlib.util.spec_from_file_location("t141", RAIZ / "scripts" / "141_FUNCOES_travas_h1.py"); TRV = importlib.util.module_from_spec(sp); sp.loader.exec_module(TRV)
    OSF = TRV.opcao("--osf")                        # a liberação e a trava única são gravadas logo antes das contas
if sha(BASE) != SHA_BASE or sha(PRECO) != SHA_PRECO: parar("a base diária ou a série de preços mudou.")
spec = importlib.util.spec_from_file_location("f119", FUNC)
F = importlib.util.module_from_spec(spec); spec.loader.exec_module(F)
TS = datetime.now().strftime("%Y%m%d_%H%M%S")
LOG = None if __name__ != "__main__" else open(RAIZ / "scripts" / "logs" / f"141_{TS[:13]}.log", "w", encoding="utf-8")


def diz(t=""):
    if __name__ != "__main__": return                        # processos auxiliares ficam calados
    print(t)
    if LOG: LOG.write(str(t) + "\n"); LOG.flush()


warnings.showwarning = lambda m, c, *a, **k: diz(f"[AVISO DA BIBLIOTECA] {c.__name__}: {str(m).strip().splitlines()[0]}")
diz(f"SCRIPT 141 {MODO} {OSF} | inicio {datetime.now().isoformat(timespec='seconds')} | Python {platform.python_version()} | numpy {np.__version__} | pandas {pd.__version__} | statsmodels {statsmodels.__version__} | git {git('rev-parse', 'HEAD').stdout.strip()}")
for p in (Path(__file__), PLANO, BASE, PRECO, S69, FUNC): diz(f"SHA-256 {p.relative_to(RAIZ).as_posix()}: {sha(p) if p.exists() else 'ainda não existe'}")

# ---------------------------------------------------------------- 1. BASE: só dias de pregão
b = pd.read_parquet(BASE); b.index = pd.to_datetime(b.index); b = b.sort_index()
arv = ast.parse(S69.read_text(encoding="utf-8"))
fn = next(n for n in arv.body if isinstance(n, ast.FunctionDef) and n.name == "montar")
ns = {"pd": pd, "np": np, "b": b}; exec(compile(ast.Module(body=[fn], type_ignores=[]), str(S69), "exec"), ns)
JAN = ast.literal_eval(next(n for n in arv.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "JAN_D67").value)
d, _ = ns["montar"](JAN, d72=True); JN = [f"D_{n}" for n in JAN]
g = d[d["VIX"].notna()].copy()                              # dias com VIX publicado
g["dvix"] = g["VIX"].diff(); g = g[g["dvix"].notna()]       # variação entre pregões seguidos (segunda − sexta)
DP = g["dvix"].std(); g["z"] = g["dvix"] / DP; g["z1"] = g["z"].shift(1); g["lnvix"] = np.log(g["VIX"]); g["lnvix"] -= g["lnvix"].mean()
rng = np.random.default_rng(20261216)
pr = pd.read_parquet(PRECO); pr = pr[pr.field == "PX_LAST"].copy(); pr["date"] = pd.to_datetime(pr["date"])
pr = pr.pivot(index="date", columns="label", values="value")
for m in ("USDT", "USDC"):
    if REAL:
        s = (pr[m].reindex(g.index) - 1) * 1e4; ok = s.notna() & g[f"{m}_depeg_bps"].notna()
        if (s[ok].abs() - g.loc[ok, f"{m}_depeg_bps"]).abs().max() > 1e-6: parar(f"o preço com sinal do {m} não bate com o módulo da base.")
        g[f"s_{m}"] = s.where(g[f"{m}_depeg_bps"].notna())
    else:                                                   # desvio inventado, com memória, e nenhuma ligação com o VIX
        e = signal.lfilter([1], [1, -.5], rng.standard_t(4, size=len(g) + 200))[200:]; g[f"s_{m}"] = 2 + 2 * e
    g[f"a_{m}"] = g[f"s_{m}"].abs()
g["dif"] = g["s_USDC"] - g["s_USDT"]
diz(f"\nAmostra: {len(g)} dias de pregão, {g.index.min().date()} a {g.index.max().date()}; 1 desvio-padrão de ΔVIX = {DP:.3f} pontos" + ("" if REAL else "; DESVIO INVENTADO"))


# ---------------------------------------------------------------- 2. CONTAS
def cossenos(T):
    B = int(.4 * T ** (2 / 3)); return B, np.sqrt(2 / T) * np.cos(np.pi * np.outer(np.arange(1, B + 1), np.arange(T) + .5) / T)


def ajuste(y, X):
    """MQO. Devolve coeficientes, resíduos, (X'X)^-1 e a influência de cada dia em cada coeficiente."""
    bb, u, XtXi = F.ols(X, y); return bb, u, XtXi, (X * u[:, None]) @ XtXi


def ep_ewc(psi):
    """Matriz de covariância pelo EWC (2018) e graus de liberdade."""
    B, C = cossenos(len(psi)); L = C @ psi; return len(psi) * (L.T @ L) / B, B


def ep_nw(psi, X, u, j):
    """Erro-padrão do coeficiente j por Newey-West com a largura automática de 1994 (peso 1 só no termo examinado)."""
    m, _ = F.m_automatico(X[:, j] * u, F.n_inicial(len(u)))
    if m is None: return float("nan"), None
    p = psi[:, j]; return math.sqrt(p @ p + 2 * sum((1 - k / (m + 1)) * (p[k:] @ p[:-k]) for k in range(1, m + 1))), m


def linha(item, moeda, coef, eps, T, **k):
    """Uma linha por método: estimativa, erro-padrão, valor-p bilateral e intervalos de 95% e 90%."""
    r = []
    for metodo, ep, gl in eps:
        q = (lambda a: stats.norm.ppf(a)) if gl is None else (lambda a: stats.t.ppf(a, gl))
        p = float("nan") if ep != ep else 2 * (stats.norm.sf(abs(coef / ep)) if gl is None else stats.t.sf(abs(coef / ep), gl))
        r.append(dict(item=item, moeda=moeda, metodo=metodo, T=T, coeficiente=coef, erro_padrao=ep, valor_p=p, ic95_inf=coef - q(.975) * ep, ic95_sup=coef + q(.975) * ep,
                      ic90_inf=coef - q(.95) * ep, ic90_sup=coef + q(.95) * ep, **k))
    return r


def regressao(item, moeda, dados, y, xs):
    """Regressão com constante; devolve as linhas do primeiro regressor de xs, os resíduos e a matriz X."""
    dd = dados.dropna(subset=[y] + xs); xs = [x for x in xs if dd[x].std() > 0]
    X = np.column_stack([np.ones(len(dd)), dd[xs].to_numpy(float)]); bb, u, XtXi, psi = ajuste(dd[y].to_numpy(float), X)
    V, B = ep_ewc(psi); nw, m = ep_nw(psi, X, u, 1)
    return linha(item, moeda, bb[1], [("EWC", math.sqrt(V[1, 1]), B), ("NW automático", nw, None)], len(dd), largura_nw=m), u, X


# ---------------------------------------------------------------- 3. SIMULAÇÃO: alarme falso do regressor contínuo
if MODO == "--simular" and __name__ == "__main__":
    X = np.column_stack([np.ones(len(g)), g[["z", "D_cripto"] + JN].to_numpy(float)]); T = len(X); XtXi = np.linalg.inv(X.T @ X); B, C = cossenos(T); tc = stats.t.ppf(.975, B); R = 2000; sai = []
    gr = np.random.default_rng(20261217); agit = 1 + .5 * np.abs(X[:, 1])     # erro maior nos dias de VIX agitado
    for forma in ("normal", "pesada e maior em dia agitado"):
        for rho in (0, .3, .6, .9, .95, .98):
            ac = dict(EWC=0, NW7=0, NWauto=0)
            for _ in range(R):
                e = gr.normal(size=T + 500) if forma == "normal" else gr.standard_t(3, size=T + 500)
                y = signal.lfilter([1], [1, -rho], e)[500:]; y = y if forma == "normal" else y * agit
                bb = XtXi @ (X.T @ y); u = y - X @ bb; psi = (X * u[:, None]) @ XtXi; p = psi[:, 1]
                ac["EWC"] += abs(bb[1]) > tc * math.sqrt(T * np.mean((C @ p) ** 2))
                nw = lambda m: math.sqrt(p @ p + 2 * sum((1 - k / (m + 1)) * (p[k:] @ p[:-k]) for k in range(1, m + 1)))
                ac["NW7"] += abs(bb[1]) > 1.96 * nw(7); m, _ = F.m_automatico(X[:, 1] * u, F.n_inicial(T)); ac["NWauto"] += m is not None and abs(bb[1]) > 1.96 * nw(m)
            sai.append(dict(forma=forma, rho=rho, **{k: 100 * v / R for k, v in ac.items()}))
    sai = pd.DataFrame(sai); TAB.mkdir(parents=True, exist_ok=True); a = TAB / f"141_simulacao_{TS}.csv"; sai.to_csv(a, index=False, encoding="utf-8")
    diz("\n=== ALARME FALSO do ΔVIX contínuo, % (certo = 5; 2.000 repetições) ===\n" + sai.round(2).to_string(index=False) + f"\nGERADO: {a.relative_to(RAIZ).as_posix()} SHA-256 {sha(a)}\nFIM"); sys.exit(0)

# ---------------------------------------------------------------- 4. ITENS DO PLANO
COM = ["D_cripto"] + JN; MEIO = g.index[len(g) // 2]           # D4: duas metades iguais, sem escolher a data


def mediana(a, c): return sm.QuantReg(a, c).fit(q=.5, max_iter=5000).params[1]


def calcula(g, sorteios, gen, completo=True):
    """Todos os itens do plano. completo=False pula os descritivos (usado na simulação da regra)."""
    L, D = [], []
    for m in ("USDT", "USDC"):
        y = f"a_{m}"; r, u, X = regressao("P1", m, g, y, ["z"] + COM); L += r
        corte = g["z"].abs().quantile(.99)                     # D5: sem o 1% de dias em que o VIX mais mudou
        L += regressao("D5", m, g[g["z"].abs() <= corte], y, ["z"] + COM)[0] + regressao("E3", m, g, f"s_{m}", ["z"] + COM)[0]
        # E1: com o desvio do pregão anterior (ARDL). Efeito total = (δ0 + δ1) / (1 − soma dos ρ), pelo método delta
        q = g.copy(); q["l1"] = q[y].shift(1); q["l2"] = q[y].shift(2); lag = ["l1"]
        for tentativa in (1, 2):
            dd = q.dropna(subset=[y, "z", "z1", "l2"] + COM); xs = ["z", "z1"] + lag + COM; XX = np.column_stack([np.ones(len(dd)), dd[xs].to_numpy(float)])
            bb, uu, XtXi, psi = ajuste(dd[y].to_numpy(float), XX); pbg = float(acorr_breusch_godfrey(sm.OLS(dd[y].to_numpy(float), XX).fit(), nlags=5)[1])
            if pbg >= .05 or tentativa == 2: break
            lag = ["l1", "l2"]                                  # acréscimo único previsto no plano
        V, B = ep_ewc(psi); k = len(lag); rho = bb[3:3 + k].sum(); tot = (bb[1] + bb[2]) / (1 - rho); gr = np.zeros(len(bb)); gr[1] = gr[2] = 1 / (1 - rho); gr[3:3 + k] = tot / (1 - rho)
        L += linha("E1 no dia", m, bb[1], [("EWC", math.sqrt(V[1, 1]), B)], len(dd), memoria=rho)
        L += linha("E1 total", m, tot, [("EWC", math.sqrt(gr @ V @ gr), B)], len(dd), memoria=rho)
        # E2: dia típico (mediana), sem os dias de episódio; erro-padrão por sorteio de blocos de 10 pregões
        dd = g[g["D_episodio"] == 0].dropna(subset=[y, "z", "D_cripto"]); XX = np.column_stack([np.ones(len(dd)), dd[["z", "D_cripto"]].to_numpy(float)]); yy = dd[y].to_numpy(float); n = len(yy)
        bs = []
        for _ in range(sorteios):
            i = (gen.integers(0, n - 9, size=math.ceil(n / 10))[:, None] + np.arange(10)).ravel()[:n]; bs.append(mediana(yy[i], XX[i]))
        dpb = float(np.std(bs, ddof=1)); L += linha("E2", m, mediana(yy, XX), [("blocos", dpb if dpb > 1e-8 else float("nan"), None)], n)
        if not completo: continue
        mod = sm.OLS(g.dropna(subset=[y, "z"] + COM)[y].to_numpy(float), X).fit(); bg = acorr_breusch_godfrey(mod, nlags=5); s = g[y].dropna()
        D += [dict(diag=a, moeda=m, medida=b_, valor=float(v)) for a, b_, v in (
            ("D2", "autocorrelação de ordem 1 do resíduo", np.corrcoef(u[1:], u[:-1])[0, 1]), ("D2", "Breusch-Godfrey(5), valor-p", bg[1]),
            ("D3", "ADF, valor-p (hipótese: anda sem rumo)", adfuller(s, maxlag=20, regression="c", autolag="AIC")[1]), ("D3", "KPSS, valor-p entre 0,01 e 0,10 (hipótese: volta ao nível)", kpss(s, regression="c", nlags="auto")[1]),
            ("E1", f"memória com {k} defasagem(ns)", rho), ("E1", "Breusch-Godfrey(5), valor-p", pbg), ("P1", "média de |d| na amostra, bps", s.mean()), ("P1", "desvio-padrão de |d| na amostra, bps", s.std()))]
        L += regressao("D4 1a metade", m, g[g.index < MEIO], y, ["z"] + COM)[0] + regressao("D4 2a metade", m, g[g.index >= MEIO], y, ["z"] + COM)[0]
    if completo:
        s = g["z"]; D += [dict(diag="D3", moeda="ΔVIX", medida="ADF, valor-p", valor=float(adfuller(s, maxlag=20, autolag="AIC")[1])), dict(diag="D3", moeda="ΔVIX", medida="KPSS, valor-p", valor=float(kpss(s, regression="c", nlags="auto")[1]))]
        L += regressao("E4 USDC menos USDT", "diferença", g, "dif", ["z"] + COM)[0]
    return pd.DataFrame(L), pd.DataFrame(D)


# ---------------------------------------------------------------- 5. REGRA DE LEITURA (seção 6 do plano)
EXTRAS = (("D5", "EWC", 1), ("E1 total", "EWC", 1), ("E2", "blocos", 1), ("E3", "EWC", 0))   # 1 = só positivo conta; 0 = os dois sentidos


def holm(p):
    """Correção de Holm: quanto mais testes, mais exigente fica o menor valor-p. Não calculável conta como 1."""
    p = np.array([1.0 if x != x else x for x in p], float); o = np.argsort(p); aj = np.empty(len(p)); ant = 0.0
    for k, i in enumerate(o): ant = max(ant, min(1.0, (len(p) - k) * p[i])); aj[i] = ant
    return aj


def le(t):
    """Contrariada > associação negativa > inconclusiva > não detectado. Basta um método ser desfavorável."""
    contra, neg, aviso = [], [], []
    for met, q in t[t["item"] == "P1"].groupby("metodo"):
        for (_, l), a in zip(q.iterrows(), holm(q.valor_p)):
            if a < .05: (contra if l.coeficiente > 0 else neg).append(f"{l.moeda} ({met})")
    ex = pd.concat([t[(t["item"] == i) & (t.metodo == m)].assign(lado=s) for i, m, s in EXTRAS])
    for (_, l), a in zip(ex.iterrows(), holm(ex.valor_p)):
        if l["item"] == "E1 total" and l.memoria >= .9: continue   # memória alta demais: efeito total não interpretável
        if a < .05 and (l.lado == 0 or l.coeficiente > 0): aviso.append(f"{l['item']} {l.moeda}")
    fim = "CONTRARIADA" if contra else "ASSOCIAÇÃO NEGATIVA" if neg else "INCONCLUSIVA" if aviso else "NÃO DETECTADO"
    return fim, contra, neg, aviso


def inventa(g, rho, efeito, gen):
    """Desvio inventado, com memória e extremos. efeito = quanto |d| sobe, em desvios-padrão de |d|, por 1 desvio-padrão de ΔVIX."""
    h = g.copy()
    for m in ("USDT", "USDC"):
        s = 2 + 2 * math.sqrt(1 - rho ** 2) * signal.lfilter([1], [1, -rho], gen.standard_t(4, size=len(h) + 300))[300:]
        a = np.abs(s); a = a + efeito * a.std() * h["z"].to_numpy(); h[f"a_{m}"] = a; h[f"s_{m}"] = np.where(s < 0, -a, a)
    h["dif"] = h["s_USDC"] - h["s_USDT"]; return h


def uma(args):
    rho, ef, sem = args; gen = np.random.default_rng(sem); return rho, ef, le(calcula(inventa(g, rho, ef, gen), 60, gen, completo=False)[0])[0]


if MODO == "--regra" and __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    R = 300; tarefas = [(rho, ef, 1000 * k + int(100 * rho) + int(1e6 * (ef + 1))) for rho in (.3, .9) for ef in (0, .1, .2, -.2) for k in range(R)]
    with ProcessPoolExecutor(max_workers=8) as ex: res = pd.DataFrame(list(ex.map(uma, tarefas, chunksize=10)), columns=["memoria", "efeito", "leitura"])
    q = (res.groupby(["memoria", "efeito"]).leitura.value_counts(normalize=True).unstack(fill_value=0) * 100).round(1).reset_index()
    TAB.mkdir(parents=True, exist_ok=True); a = TAB / f"141_regra_{TS}.csv"; q.to_csv(a, index=False, encoding="utf-8")
    diz(f"\n=== CHANCE DE CADA LEITURA, % ({R} repetições; desvio inventado; efeito em desvios-padrão de |d| por desvio-padrão de ΔVIX) ===\n" + q.to_string(index=False) + f"\nGERADO: {a.relative_to(RAIZ).as_posix()} SHA-256 {sha(a)}\nFIM"); sys.exit(0)
if __name__ != "__main__": MODO = "--filho"                     # processos auxiliares da simulação param aqui
if MODO in ("--ensaio", "--executar"):
    if REAL: diz(f"AUTORIZAÇÃO: {TRV.libera(TRAVA, bool(list(TAB.glob('141_leitura_*.csv'))), parar)}")
    L, D = calcula(g, 999 if REAL else 60, rng)
if MODO == "--ensaio":                                          # confere a regra com respostas conhecidas
    base = L.copy(); base["valor_p"] = .5; base["coeficiente"] = .1; base["memoria"] = .3
    def caso(item, coef, p, moeda="USDT", metodo="EWC", mem=.3):
        t = base.copy(); i = (t["item"] == item) & (t.moeda == moeda) & (t.metodo == metodo); assert i.any(); t.loc[i, ["coeficiente", "valor_p", "memoria"]] = coef, p, mem; return le(t)[0]
    N, I = "NÃO DETECTADO", "INCONCLUSIVA"
    for feito, certo in ((le(base)[0], N), (caso("P1", 3, .01), "CONTRARIADA"), (caso("P1", 3, .03), N), (caso("P1", -3, .01), "ASSOCIAÇÃO NEGATIVA"), (caso("P1", 3, .01, metodo="NW automático"), "CONTRARIADA"),
                         (caso("D5", 3, .001), I), (caso("D5", -3, .001), N), (caso("D5", 3, .02), N), (caso("E3", -3, .001), I), (caso("E3", 3, .001, "USDC"), I), (caso("E2", 3, .001, metodo="blocos"), I),
                         (caso("E1 total", 3, .001), I), (caso("E1 total", 3, .001, mem=.95), N), (caso("E2", 3, float("nan"), metodo="blocos"), N)): assert feito == certo, (feito, certo)
    chk = g.dropna(subset=["a_USDT", "z"] + COM); XX = np.column_stack([np.ones(len(chk)), chk[["z"] + COM].to_numpy(float)]); ref = sm.OLS(chk["a_USDT"].to_numpy(float), XX).fit()
    assert abs(ref.params[1] - L[(L["item"] == "P1") & (L.moeda == "USDT")].coeficiente.iloc[0]) < 1e-9
    diz("Regra de leitura: 14 de 14 casos de resposta conhecida corretos; coeficiente igual ao da biblioteca.")
if MODO in ("--ensaio", "--executar"):
    fim, contra, neg, aviso = le(L)
    diz("\n=== COEFICIENTES (bps por desvio-padrão de ΔVIX) ===\n" + L.round(3).to_string(index=False)); diz("\n=== DIAGNÓSTICOS ===\n" + D.round(4).to_string(index=False))
    diz(f"\n=== LEITURA (regra escrita antes) ===\nH1 com estresse contínuo: {fim}\npositivo no item principal: {contra or 'nenhum'}\nnegativo no item principal: {neg or 'nenhum'}\ndesfavoráveis nos itens extras: {aviso or 'nenhum'}")
if REAL and __name__ == "__main__":
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    TAB.mkdir(parents=True, exist_ok=True); FIG.mkdir(parents=True, exist_ok=True)
    f, ax = plt.subplots(3, 1, figsize=(9, 7), sharex=True)
    for a, (c, t) in zip(ax, (("s_USDT", "USDT: desvio do fechamento (bps)"), ("s_USDC", "USDC: desvio do fechamento (bps)"), ("VIX", "VIX"))): a.plot(g.index, g[c], lw=.8, color="#33486b"); a.set_title(t, loc="left", fontsize=10); a.grid(alpha=.3)
    f.tight_layout(); arq = FIG / f"141_desvio_diario_{TS}.png"; f.savefig(arq, dpi=200); diz(f"GERADO: {arq.relative_to(RAIZ).as_posix()} SHA-256 {sha(arq)}")
    lei = pd.DataFrame([dict(hipotese="H1", leitura=fim, positivo="; ".join(contra), negativo="; ".join(neg), extras="; ".join(aviso), osf=OSF)])
    for nome, t in (("coeficientes", L), ("diagnosticos", D), ("leitura", lei)):
        a = TAB / f"141_{nome}_{TS}.csv"; t.assign(rotulo="[RESULTADO PRELIMINAR] análise posterior (categoria C)").to_csv(a, index=False, encoding="utf-8"); diz(f"GERADO: {a.relative_to(RAIZ).as_posix()} SHA-256 {sha(a)}")
if __name__ == "__main__": diz(f"FIM {datetime.now().isoformat(timespec='seconds')}")
