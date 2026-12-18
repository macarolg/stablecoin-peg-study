# -*- coding: utf-8 -*-
"""
SCRIPT: 139_TESTE_erro_padrao_h1_calendario_real_desvio_inventado.py
STATUS: teste com DESVIO INVENTADO. Usa só o calendário real dos indicadores (VIX, bitcoin, dia sem pregão,
        janelas). O desvio das stablecoins é apagado da memória antes de qualquer conta.
OBJETIVO: repetir a comparação do script 138 com as datas verdadeiras em que cada indicador vale 1, porque o
        erro de cada método depende de quantos dias são marcados e de como eles se agrupam.
HIPÓTESE(S) ATENDIDA(S) (numeração oficial, 04. OBESIAN/MAPA_HIPOTESES_H1-H8.md):
  - H1: o estresse geral do mercado explica o tamanho do desvio? (só se testa a ferramenta)
ENTRADAS (só leitura):
  - dados/brutos_bloomberg/base_regressao_completa.parquet (a mesma do script 69; só os indicadores)
  - scripts/69_ANALISE_lote1_h1_D67_D72.py (função «montar» e janelas, lidas sem copiar)
  - scripts/119_FUNCOES_sensibilidade_hac.py (contas de Newey-West)
SAÍDAS:
  - outputs/tabelas/SENSIBILIDADE_HAC_H1_2026-11/139_comparacao_metodos_<ts>.csv e 139_calendario_<ts>.csv
  - scripts/logs/139_<AAAAMMDD_HHMM>.log
DECISÕES METODOLÓGICAS (fonte: parecer sobre o plano v3, 16/12/2026; plano em
  documentos/ESPECIFICACAO_SENSIBILIDADE_HAC_H1_v4_2026-12-16.md):
  - Persistência do erro (rho): 0; 0,3; 0,6; 0,9; 0,95; 0,98. O valor real NÃO foi medido.
  - Três formatos de erro: «normal»; «pesada» = t com 3 graus de liberdade e erro 2 vezes maior nos dias
    marcados; «aglomerada» = volatilidade que vem em ondas (GARCH 0,10 e 0,85, choques t com 5 graus).
  - As quatro janelas de episódio entram no modelo, como na Tabela 4.3.
  - Métodos: NW fixo 7; NW automático (1994); o mesmo com n dobrado; com pré-branqueamento; NW com 48
    defasagens e valor crítico «b fixo»; EWC (2018).
  - Alarme falso: % de vezes em que o método aponta efeito que não existe (certo = 5%). Poder ajustado: % de
    vezes em que acha um efeito que existe, depois de dar a todos os métodos o mesmo alarme falso de 5%.
AMBIENTE: Python 3.13; numpy; pandas; scipy (versões no log).
HISTÓRICO:
  - 2026-12-16: criado, para atender às duas correções pedidas pelo parecer sobre a simulação do script 138.
USO (da raiz): python -X utf8 scripts/139_TESTE_erro_padrao_h1_calendario_real_desvio_inventado.py
"""
import ast
import hashlib
import importlib.util
import math
import platform
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import signal, stats

RAIZ = Path(__file__).resolve().parents[1]
FUNC = RAIZ / "scripts" / "119_FUNCOES_sensibilidade_hac.py"
S69 = RAIZ / "scripts" / "69_ANALISE_lote1_h1_D67_D72.py"
BASE = RAIZ / "dados" / "brutos_bloomberg" / "base_regressao_completa.parquet"
spec = importlib.util.spec_from_file_location("f119", FUNC)
F = importlib.util.module_from_spec(spec); spec.loader.exec_module(F)
OUT = RAIZ / "outputs" / "tabelas" / "SENSIBILIDADE_HAC_H1_2026-11"
TS = datetime.now().strftime("%Y%m%d_%H%M%S")
ENSAIO = "--ensaio" in sys.argv                          # ensaio: poucas repetições, sem gravar nada
R = 40 if ENSAIO else 2000
LOG = None if ENSAIO else open(RAIZ / "scripts" / "logs" / f"139_{TS[:13]}.log", "w", encoding="utf-8")
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def diz(t=""):
    print(t)
    if LOG: LOG.write(str(t) + "\n"); LOG.flush()


# ---------------------------------------------------------------- 1. CALENDÁRIO REAL DOS INDICADORES
# A função «montar» do script 69 cria os indicadores. Ela precisa da base inteira, mas o desvio é usado aqui
# só para saber em que dias existe preço; em seguida todas as colunas de desvio e de preço são apagadas.
b = pd.read_parquet(BASE); b.index = pd.to_datetime(b.index); b = b.sort_index()
arv = ast.parse(S69.read_text(encoding="utf-8"))
fn = next(n for n in arv.body if isinstance(n, ast.FunctionDef) and n.name == "montar")
ns = {"pd": pd, "np": np, "b": b}; exec(compile(ast.Module(body=[fn], type_ignores=[]), str(S69), "exec"), ns)
JAN = ast.literal_eval(next(n for n in arv.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "JAN_D67").value)
d, _ = ns["montar"](JAN, d72=True)
IND = ["D_macro", "D_cripto", "D_sem_pregao", "D_FTX", "D_SVB", "D_TARIFAS", "D_OUSD"]
d = d.loc[d["USDT_depeg_bps"].notna() & d["ret_BTC_ant"].notna(), IND].astype(float)
del b, ns                                                 # o desvio sai da memória aqui
X = np.column_stack([np.ones(len(d)), d.to_numpy()]); T, K = X.shape
XtXi = np.linalg.inv(X.T @ X)
TERMOS = {1: "VIX", 2: "bitcoin", 3: "dia sem pregão"}
diz(f"SCRIPT 139 | inicio {datetime.now().isoformat(timespec='seconds')} | Python {platform.python_version()} | numpy {np.__version__}")
for p in (Path(__file__), FUNC, S69, BASE): diz(f"SHA-256 {p.name}: {sha(p)}")
cal = pd.DataFrame([dict(termo=n, dias=len(d), dias_marcados=int(X[:, j].sum()),
                         sequencias=int(((X[:, j] == 1) & (np.r_[0, X[:-1, j]] == 0)).sum())) for j, n in TERMOS.items()])
diz(f"T = {T}; repetições = {R}. O desvio das stablecoins NÃO foi usado.\n\n=== CALENDÁRIO ===\n{cal.to_string(index=False)}\n")

# ---------------------------------------------------------------- 2. MÉTODOS
B = int(0.4 * T ** (2 / 3)); COS = np.sqrt(2 / T) * np.cos(np.pi * np.outer(np.arange(1, B + 1), np.arange(T) + .5) / T)
CT = stats.t.ppf(.975, B); M48 = int(1.3 * math.sqrt(T)) - 1; N0 = F.n_inicial(T)


def critico_b_fixo(n_sim):
    """Valor crítico de 5% quando a largura é fração fixa da amostra (média de ruído puro, pesos de Bartlett)."""
    g = np.random.default_rng(1); t2 = np.empty(n_sim); S_ = M48 + 1
    for i in range(n_sim):
        x = g.normal(size=T); c = np.concatenate([np.zeros(S_ + 1), np.cumsum(x - x.mean())]); c = np.concatenate([c, np.full(S_, c[-1])])
        t2[i] = abs(x.mean()) * T / math.sqrt(np.sum((c[S_:] - c[:-S_]) ** 2) / S_)
    return float(np.quantile(t2, .95))


CB = critico_b_fixo(2000 if ENSAIO else 50000)
CRIT = {"NW fixo 7": 1.959964, "NW automático": 1.959964, "NW automático, n dobrado": 1.959964,
        "automático pré-branqueado": 1.959964, "NW 48, b fixo": CB, "EWC": CT}
diz(f"EWC: {B} cossenos, crítico {CT:.3f}; NW {M48} defasagens, crítico b fixo {CB:.3f}; n inicial {N0}\n")


def erros_padrao(u, j):
    """Erro-padrão do coeficiente j por cada método. h = influência de cada dia no coeficiente."""
    h = X * u[:, None]; w = np.zeros(K); w[j] = 1; f = h @ w; psi = h @ XtXi[:, j]
    ac = [psi @ psi]                                       # autocovariâncias da influência: bastam para todo NW

    def nw(m):
        while len(ac) <= m: k = len(ac); ac.append(psi[k:] @ psi[:-k])
        return math.sqrt(ac[0] + 2 * sum((1 - k / (m + 1)) * ac[k] for k in range(1, m + 1)))
    r = {"NW fixo 7": nw(7)}
    for nome, n in (("NW automático", N0), ("NW automático, n dobrado", 2 * N0)):
        m, _ = F.m_automatico(f, n); r[nome] = np.nan if m is None else nw(m)
        if n == N0: larg = np.nan if m is None else m
    cov, _, _ = F.cov_hac_preb(XtXi, h, w); r["automático pré-branqueado"] = np.nan if cov is None else math.sqrt(cov[j, j])
    r["NW 48, b fixo"] = nw(M48); r["EWC"] = math.sqrt(T * np.mean((COS @ psi) ** 2))
    return r, larg


# conferência: a conta rápida com a influência tem de igualar a matriz completa do script 119
_u = np.random.default_rng(0).normal(size=T); _u -= X @ (XtXi @ (X.T @ _u))
for j in TERMOS: assert abs(erros_padrao(_u, j)[0]["NW fixo 7"] / math.sqrt(F.cov_hac(XtXi, X * _u[:, None], 7)[j, j]) - 1) < 1e-9

# ---------------------------------------------------------------- 3. SIMULAÇÃO
rng = np.random.default_rng(20261216); marc = np.where(X[:, 1] + X[:, 2] > 0, 2.0, 1.0); AQ = 500


def choques(forma):
    if forma == "normal": return rng.normal(size=T + AQ)
    if forma == "pesada": return rng.standard_t(3, size=T + AQ) / math.sqrt(3)
    z = rng.standard_t(5, size=T + AQ) / math.sqrt(5 / 3); e = np.empty(T + AQ); v = 1.0
    for i in range(T + AQ): e[i] = math.sqrt(v) * z[i]; v = .05 + .10 * e[i] ** 2 + .85 * v
    return e


linhas = []
for forma in ("normal", "pesada", "aglomerada"):
    for rho in (0, .3, .6, .9, .95, .98):
        est = {j: [] for j in TERMOS}; larg = {j: [] for j in TERMOS}; bs = {j: [] for j in TERMOS}
        for _ in range(R):
            u = signal.lfilter([math.sqrt(1 - rho ** 2)], [1, -rho], choques(forma))[AQ:]   # descarta o começo
            if forma == "pesada": u = u * marc
            bb = XtXi @ (X.T @ u); res = u - X @ bb
            for j in TERMOS:
                r, m = erros_padrao(res, j); est[j].append(r); larg[j].append(m); bs[j].append(bb[j])
        for j, nome in TERMOS.items():
            ep = pd.DataFrame(est[j]).astype(float); bj = np.array(bs[j]); efeito = 2.8 * bj.std()   # poder ideal: 80%
            for met in ep.columns:
                ok = ep[met].notna().to_numpy(); t0 = np.abs(bj[ok] / ep[met][ok]); t1 = np.abs((bj[ok] + efeito) / ep[met][ok])
                linhas.append(dict(forma=forma, rho=rho, termo=nome, metodo=met, alarme_falso=(t0 > CRIT[met]).mean() if ok.any() else np.nan,
                                   poder_ajustado=(t1 > np.quantile(t0, .95)).mean() if ok.any() else np.nan, nao_aplicavel=1 - ok.mean(),
                                   ep_sobre_verdadeiro=np.nanmean(ep[met]) / bj.std() if ok.any() else np.nan, largura_mediana=np.nanmedian(larg[j])))
        diz(f"pronto: erro {forma}, rho {rho}")
tab = pd.DataFrame(linhas); pt = lambda v, i, c="metodo", a="mean": tab.pivot_table(index=i, columns=c, values=v, aggfunc=a)
diz("\n=== ALARME FALSO, % (certo = 5); média dos 3 formatos de erro ===\n" + (pt("alarme_falso", ["termo", "rho"]) * 100).round(1).to_string())
diz("\n=== ALARME FALSO DO VIX, %, por formato ===\n" + (tab[tab.termo == "VIX"].pivot_table(index=["forma", "rho"], columns="metodo", values="alarme_falso") * 100).round(1).to_string())
diz("\n=== PODER AJUSTADO, % ===\n" + (pt("poder_ajustado", ["termo", "rho"]) * 100).round(1).to_string())
diz("\n=== ERRO-PADRÃO MÉDIO ÷ VERDADEIRO (certo = 1) ===\n" + pt("ep_sobre_verdadeiro", ["termo", "rho"]).round(2).to_string())
diz("\n=== % NÃO APLICÁVEL ===\n" + (pt("nao_aplicavel", ["termo", "rho"]) * 100).round(1).to_string())
diz("\n=== LARGURA AUTOMÁTICA mediana ===\n" + tab.pivot_table(index="rho", columns="termo", values="largura_mediana").round(1).to_string())
if not ENSAIO:
    for nome, t in (("comparacao_metodos", tab), ("calendario", cal)):
        a = OUT / f"139_{nome}_{TS}.csv"; t.to_csv(a, index=False, encoding="utf-8"); diz(f"GERADO: {a.relative_to(RAIZ)} SHA-256 {sha(a)}")
diz(f"FIM {datetime.now().isoformat(timespec='seconds')}")
