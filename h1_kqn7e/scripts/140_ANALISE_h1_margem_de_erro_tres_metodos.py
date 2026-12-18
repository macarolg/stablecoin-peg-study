# -*- coding: utf-8 -*-
"""
SCRIPT: 140_ANALISE_h1_margem_de_erro_tres_metodos.py
STATUS: NÃO EXECUTADO com dados reais. Sensibilidade posterior (categoria C). Não é pré-registro.
OBJETIVO: recalcular a margem de erro dos coeficientes da H1 por outros métodos, sem mudar os coeficientes, e
          aplicar a regra de leitura escrita antes.
HIPÓTESE(S) ATENDIDA(S) (numeração oficial, 04. OBESIAN/MAPA_HIPOTESES_H1-H8.md):
  - H1: o estresse geral do mercado explica o tamanho do desvio? (VIX e queda do bitcoin)
  - H8 (critério auxiliar): o desvio é maior em dia sem pregão?
ENTRADAS (só leitura):
  - documentos/H1-posterior com estresse contínuo OSF Kqn7e/ESPECIFICACAO_SENSIBILIDADE_HAC_H1_v4_2026-12-16.md (o plano; fonte de TODAS as decisões)
  - dados/brutos_bloomberg/base_regressao_completa.parquet (a mesma do script 69)
  - scripts/69_ANALISE_lote1_h1_D67_D72.py (função «montar» e janelas, lidas sem copiar)
  - scripts/119_FUNCOES_sensibilidade_hac.py (contas de Newey-West)
  - outputs/tabelas/LOTE1_2026-11-01/117_estatisticas_modelo_20261122_000412.csv (conferência B0)
  - outputs/tabelas/SENSIBILIDADE_HAC_H1_2026-11/139_comparacao_metodos_20261216_002316.csv (alarme falso simulado)
SAÍDAS:
  - outputs/tabelas/SENSIBILIDADE_HAC_H1_2026-11/140_erros_padrao_<ts>.csv, 140_autocorrelacao_<ts>.csv e
    140_leitura_<ts>.csv
  - scripts/logs/140_<AAAAMMDD_HHMM>.log
  O erro-padrão das janelas de episódio não é gravado (um evento cada).
DECISÕES METODOLÓGICAS: seções 5 e 6 do plano v4.
AMBIENTE: Python 3.13; numpy; pandas; statsmodels; scipy (versões no log).
HISTÓRICO:
  - 2026-12-16 — só o endereço do plano mudou (pasta «H1-posterior com estresse contínuo OSF Kqn7e»); nenhuma conta mudou.
  - 2026-12-16: criado; testado só com desvio inventado (--ensaio).
  - 2026-12-16: ajustes da revisão independente: basta P1 ou P2 ser desfavorável; alarme falso simulado ao lado
    dos números do VIX; teste do caso «não calculável».
  - 2026-12-16: segunda revisão: exige o registro no OSF e a versão registrada; grava a trava antes das contas e os
    resultados antes de mostrá-los. Nenhuma conta mudou.
  - 2026-12-16: a trava compara o plano com a impressão digital do arquivo registrado no OSF (kqn7e).
USO (da raiz):
  python -X utf8 scripts/140_ANALISE_h1_margem_de_erro_tres_metodos.py --ensaio     (desvio inventado; não grava)
  python -X utf8 scripts/140_ANALISE_h1_margem_de_erro_tres_metodos.py --executar --osf <código>   (só depois do registro)
"""
import ast
import hashlib
import importlib.util
import math
import platform
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels
import statsmodels.formula.api as smf
from scipy import stats

RAIZ = Path(__file__).resolve().parents[1]
PLANO = RAIZ / "documentos" / "H1-posterior com estresse contínuo OSF Kqn7e" / "ESPECIFICACAO_SENSIBILIDADE_HAC_H1_v4_2026-12-16.md"
BASE = RAIZ / "dados" / "brutos_bloomberg" / "base_regressao_completa.parquet"
SHA_BASE = "a30be60ac5f1d6a2963b4bfe2d935cd337258a9ecbc5200658209797b50f8892"
S69 = RAIZ / "scripts" / "69_ANALISE_lote1_h1_D67_D72.py"
FUNC = RAIZ / "scripts" / "119_FUNCOES_sensibilidade_hac.py"
REF = RAIZ / "outputs" / "tabelas" / "LOTE1_2026-11-01" / "117_estatisticas_modelo_20261122_000412.csv"
SIM = RAIZ / "outputs" / "tabelas" / "SENSIBILIDADE_HAC_H1_2026-11" / "139_comparacao_metodos_20261216_002316.csv"
SHA_SIM = "3c8ec88a0c3e33701e61df9ee9fedd851c4fc5ad94b94d39e370a268eb63628b"
OUT = RAIZ / "outputs" / "tabelas" / "SENSIBILIDADE_HAC_H1_2026-11"
ENSAIO, EXEC = "--ensaio" in sys.argv, "--executar" in sys.argv


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def git(*a):
    return subprocess.run(["git", *a], cwd=RAIZ, capture_output=True, text=True)


def parar(msg):
    print(f"PARADA: {msg}"); sys.exit(2)


# ---------------------------------------------------------------- 0. TRAVAS
# Por quê: o plano tem de estar registrado antes de qualquer conta com o desvio real.
if ENSAIO == EXEC:
    parar("escolha --ensaio (desvio inventado) ou --executar (dados reais, só depois do registro).")
if EXEC:
    sp = importlib.util.spec_from_file_location("t141", RAIZ / "scripts" / "141_FUNCOES_travas_h1.py"); TRV = importlib.util.module_from_spec(sp); sp.loader.exec_module(TRV)
    AUT = TRV.libera(OUT / "140_EXECUTADO.txt", bool(list(OUT.glob("140_leitura_*.csv"))), parar)
if sha(BASE) != SHA_BASE: parar("a base diária não é a mesma do script 69.")
if sha(SIM) != SHA_SIM: parar("a tabela da simulação (script 139) mudou.")
spec = importlib.util.spec_from_file_location("f119", FUNC)
F = importlib.util.module_from_spec(spec); spec.loader.exec_module(F)
TS = datetime.now().strftime("%Y%m%d_%H%M%S")
LOG = open(RAIZ / "scripts" / "logs" / f"140_{TS[:13]}.log", "w", encoding="utf-8") if EXEC else None


def diz(t=""):
    print(t)
    if LOG: LOG.write(str(t) + "\n"); LOG.flush()


diz(f"SCRIPT 140 | {'EXECUÇÃO' if EXEC else 'ENSAIO COM DESVIO INVENTADO'} | inicio {datetime.now().isoformat(timespec='seconds')}")
diz(f"Python {platform.python_version()} | numpy {np.__version__} | pandas {pd.__version__} | statsmodels {statsmodels.__version__} | git {git('rev-parse', 'HEAD').stdout.strip()}")
for p in (Path(__file__), PLANO, FUNC, S69, BASE, REF, SIM): diz(f"SHA-256 {p.relative_to(RAIZ).as_posix()}: {sha(p)}")

# ---------------------------------------------------------------- 1. BASE (mesma montagem do script 69)
b = pd.read_parquet(BASE); b.index = pd.to_datetime(b.index); b = b.sort_index()
arv = ast.parse(S69.read_text(encoding="utf-8"))
fn = next(n for n in arv.body if isinstance(n, ast.FunctionDef) and n.name == "montar")
ns = {"pd": pd, "np": np, "b": b}; exec(compile(ast.Module(body=[fn], type_ignores=[]), str(S69), "exec"), ns)
JAN = ast.literal_eval(next(n for n in arv.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "JAN_D67").value)
NOMES = {"D_macro": "VIX", "D_cripto": "bitcoin", "D_sem_pregao": "dia sem pregão"}
JANELAS = " + D_FTX + D_SVB + D_TARIFAS + D_OUSD"

# ---------------------------------------------------------------- 2. MÉTODOS (seção 5 do plano)
CB = {}


def critico_b_fixo(T, m, n_sim):
    """Valor crítico de 5% quando a largura é fração fixa da amostra (média de ruído puro, semente fixa)."""
    g = np.random.default_rng(1); t = np.empty(n_sim); S = m + 1
    for i in range(n_sim):
        x = g.normal(size=T); c = np.concatenate([np.zeros(S + 1), np.cumsum(x - x.mean())]); c = np.concatenate([c, np.full(S, c[-1])])
        t[i] = abs(x.mean()) * T / math.sqrt(np.sum((c[S:] - c[:-S]) ** 2) / S)
    return float(np.quantile(t, .95))


def calcula(X, u, j, XtXi, fixa):
    """Para o coeficiente j, devolve (item, erro-padrão, valor crítico, defasagens ou cossenos).
    psi = influência de cada dia no coeficiente: a margem de erro sai da soma dessas influências."""
    T = len(u); psi = (X * u[:, None]) @ XtXi[:, j]; f = X[:, j] * u; n0 = F.n_inicial(T)

    def nw(m):
        return math.sqrt(psi @ psi + 2 * sum((1 - k / (m + 1)) * (psi[k:] @ psi[:-k]) for k in range(1, m + 1)))
    r = [("7/6 fixas", nw(fixa), 1.959964, fixa)]
    for item, n in (("P1 automática", n0), ("S1 automática, n dobrado", 2 * n0)):
        m, _ = F.m_automatico(f, n); r.append((item, float("nan") if m is None else nw(m), 1.959964, m))
    B = int(0.4 * T ** (2 / 3)); t = np.arange(T) + .5
    lam = np.array([math.sqrt(2 / T) * (np.cos(math.pi * k * t / T) @ psi) for k in range(1, B + 1)])
    r.append(("P2 EWC", math.sqrt(T * np.mean(lam ** 2)), float(stats.t.ppf(.975, B)), B))
    m = int(1.3 * math.sqrt(T)) - 1
    if T not in CB: CB[T] = critico_b_fixo(T, m, 1000 if ENSAIO else 50000)
    r.append(("S2 longa, crítico próprio", nw(m), CB[T], m))
    return r


def valor_p(item, z, larg):
    """P2 usa a t de Student; S2 só tem valor crítico simulado, sem valor-p; os demais usam a normal."""
    if math.isnan(z) or item.startswith("S2"): return float("nan")
    return 2 * stats.t.sf(abs(z), larg) if item.startswith("P2") else F.p_normal(z)


# ---------------------------------------------------------------- 3. REGRESSÕES E CONFERÊNCIA B0
linhas, rho1, dif, conf = [], [], 0, 0
ref = pd.read_csv(REF); gerador = np.random.default_rng(7)
for d72, conv, rot in ((True, "D67_D72_principal", "todos os dias"), (False, "D67_so_dias_uteis_sensibilidade", "só pregão")):
    d, _ = ns["montar"](JAN, d72=d72)
    for moeda in ("USDT", "USDC"):
        dd = d.dropna(subset=[f"{moeda}_depeg_bps", "ret_BTC_ant"]).copy()
        if not d72: dd = dd[dd["D_sem_pregao"] == 0]
        dd["y"] = dd[f"{moeda}_depeg_bps"]
        if ENSAIO: dd["y"] = gerador.standard_t(4, size=len(dd)) + 4        # desvio inventado, sem nenhum efeito
        fixa = F.n_inicial(len(dd)); fds = " + D_sem_pregao" if d72 else ""
        for esp in (("completa", "sem_episodios") if d72 else ("completa",)):
            dx = dd if esp == "completa" else dd[dd["D_episodio"] == 0]
            mod = smf.ols(f"y ~ D_macro + D_cripto{fds}" + (JANELAS if esp == "completa" else ""), data=dx).fit(cov_type="HAC", cov_kwds={"maxlags": fixa})
            X = np.asarray(mod.model.exog, float); y = np.asarray(mod.model.endog, float)
            beta, u, XtXi = F.ols(X, y); nomes = list(mod.params.index)
            rho1.append(dict(moeda=moeda, dias=rot, especificacao=esp, T=len(y), autocorrelacao_1=float(np.corrcoef(u[1:], u[:-1])[0, 1])))
            rr = ref[(ref.convencao == conv) & (ref.ativo == moeda) & (ref.especificacao == esp)].set_index("termo")
            cov7 = F.cov_hac(XtXi, X * u[:, None], fixa)
            for j, t in enumerate(nomes):
                ep0 = math.sqrt(cov7[j, j])
                if abs(ep0 / mod.bse[t] - 1) > 1e-8: parar(f"a conta própria não bate com o statsmodels em {t}.")
                conf += 1; dif += abs(beta[j] - rr.loc[t, "estimate"]) > .0015 or abs(ep0 - rr.loc[t, "ep_HAC"]) > .0015
                for item, ep, cr, larg in (calcula(X, u, j, XtXi, fixa) if t in NOMES else []):
                    if item == "7/6 fixas" and abs(ep / ep0 - 1) > 1e-8: parar("a conta por influência não bate com a matriz completa.")
                    z = beta[j] / ep
                    linhas.append(dict(moeda=moeda, dias=rot, especificacao=esp, termo=NOMES[t], metodo=item, coeficiente=beta[j], erro_padrao=ep,
                                       defasagens_ou_cossenos=larg, valor_critico=cr, estatistica=z, valor_p=valor_p(item, z, larg),
                                       situacao="não calculável" if math.isnan(z) else "diferente de zero" if abs(z) > cr else "não difere de zero"))
diz(f"\nB0: {conf - dif} de {conf} números iguais aos do script 117" + (" (no ensaio não bate: o desvio é inventado)" if ENSAIO else ""))
if EXEC and dif: parar("B0 não reproduziu o script 117; nada foi gravado.")
tab = pd.DataFrame(linhas); rho1 = pd.DataFrame(rho1)

# Alarme falso simulado do VIX (script 139): linha da semelhança igual ou imediatamente acima da medida (D1).
sim = pd.read_csv(SIM); sim = sim[sim.termo == "VIX"].groupby(["metodo", "rho"]).alarme_falso.mean()
DE_PARA = {"7/6 fixas": "NW fixo 7", "P1 automática": "NW automático", "S1 automática, n dobrado": "NW automático, n dobrado", "P2 EWC": "EWC", "S2 longa, crítico próprio": "NW 48, b fixo"}
r1 = rho1.set_index(["moeda", "dias", "especificacao"]).autocorrelacao_1


def alarme(l):
    if l.termo != "VIX": return ""
    acima = [g for g in sorted(sim.index.get_level_values("rho").unique()) if g >= r1[(l.moeda, l.dias, l.especificacao)]]
    return "fora da faixa simulada" if not acima else f"{100 * sim[(DE_PARA[l.metodo], acima[0])]:.1f}%"


tab["alarme_falso_simulado"] = [alarme(l) for l in tab.itertuples()]


# ---------------------------------------------------------------- 4. REGRA DE LEITURA (seção 6 do plano)
def achado(tabela, cel, item, so_positivo):
    """True/False: o coeficiente é diferente de zero (e positivo, se pedido)? None: não calculável."""
    m, dias, esp, termo = cel
    s = tabela[(tabela.moeda == m) & (tabela.dias == dias) & (tabela.especificacao == esp) & (tabela.termo == termo) & tabela.metodo.str.startswith(item)].iloc[0]
    if s.situacao == "não calculável": return None
    return bool(s.situacao == "diferente de zero" and (s.coeficiente > 0 or not so_positivo))


def leitura(tabela, cel, tipo):
    """tipo «positivo» (A1, A3, A5): muda se P1 OU P2 acharem efeito positivo.
       tipo «diferente» (A2, A4): muda se P1 OU P2 deixarem de achar diferença."""
    p1, p2, s1, s2 = (achado(tabela, cel, i, tipo == "positivo") for i in ("P1", "P2", "S1", "S2"))
    p = [x for x in (p1, p2) if x is not None]
    if tipo == "positivo":
        if any(p): return "MUDA"
        return "sensível ao método" if s1 or s2 else "continua"
    if not all(p): return "MUDA"
    return "sensível ao método" if s1 is False or s2 is False else "continua"


TD, SP, CO, SE = "todos os dias", "só pregão", "completa", "sem_episodios"
AF = [("A1", (m, dias, CO, t), "positivo") for dias in (TD, SP) for m in ("USDT", "USDC") for t in ("VIX", "bitcoin")]
AF += [("A2", ("USDT", TD, CO, "VIX"), "diferente")] + [("A3", (m, TD, CO, "dia sem pregão"), "positivo") for m in ("USDT", "USDC")]
AF += [("A4", ("USDT", TD, SE, "VIX"), "diferente")] + [("A5", ("USDT", TD, SE, t), "positivo") for t in ("bitcoin", "dia sem pregão")]

if ENSAIO:                                                # confere a própria regra com respostas conhecidas
    cel = ("USDT", TD, CO, "VIX"); alvo = (tab.moeda == "USDT") & (tab.dias == TD) & (tab.especificacao == CO) & (tab.termo == "VIX")
    for coef, quem, tipo, certo in ((1, "P1 P2", "positivo", "MUDA"), (1, "P1", "positivo", "MUDA"), (1, "P2", "positivo", "MUDA"), (1, "S2", "positivo", "sensível ao método"),
                                    (-1, "P1 P2 S1 S2", "positivo", "continua"), (1, "", "positivo", "continua"), (-1, "P1 P2 S1 S2", "diferente", "continua"),
                                    (-1, "P1 S1 S2", "diferente", "MUDA"), (-1, "P1 P2 S1", "diferente", "sensível ao método")):
        tt = tab.copy(); tt.loc[alvo, "coeficiente"] = coef
        tt.loc[alvo, "situacao"] = ["diferente de zero" if m[:2] in quem.split() else "não difere de zero" for m in tt.loc[alvo, "metodo"]]
        assert leitura(tt, cel, tipo) == certo, (coef, quem, tipo, certo)
    tt.loc[alvo & tab.metodo.str.startswith("P1"), "situacao"] = "não calculável"     # sem P1, P2 decide sozinho
    assert leitura(tt, cel, "diferente") == "sensível ao método" and leitura(tt.assign(coeficiente=1.0), cel, "positivo") == "MUDA"
    diz("Regra de leitura: 11 de 11 casos de resposta conhecida corretos.")

lei = pd.DataFrame([dict(afirmacao=a, celula=" | ".join(c), leitura=leitura(tab, c, t)) for a, c, t in AF])
novos = tab[tab.metodo.str[0].isin(["P", "S"]) & (tab.coeficiente < 0) & (tab.situacao == "diferente de zero")]
hoje = tab[(tab.metodo == "7/6 fixas") & (tab.situacao == "diferente de zero")]     # já eram significativos: não são novidade
novos = novos[[(l.moeda, l.dias, l.especificacao, l.termo) not in set(zip(hoje.moeda, hoje.dias, hoje.especificacao, hoje.termo)) for l in novos.itertuples()]]
if EXEC:
    for nome, t in (("erros_padrao", tab), ("autocorrelacao", rho1), ("leitura", lei)):
        a = OUT / f"140_{nome}_{TS}.csv"; t.assign(rotulo="[RESULTADO PRELIMINAR] sensibilidade posterior (categoria C)").to_csv(a, index=False, encoding="utf-8")
        diz(f"GERADO: {a.relative_to(RAIZ).as_posix()} SHA-256 {sha(a)}")
diz("\n=== ERROS-PADRÃO ===\n" + tab.round(4).to_string(index=False))
diz("\n=== D1: semelhança entre dias vizinhos (resíduo) ===\n" + rho1.round(3).to_string(index=False))
diz("\n=== LEITURA (regra escrita antes) ===\n" + lei.to_string(index=False))
diz("\n=== Outros coeficientes negativos e diferentes de zero ===\n" + ("nenhum" if novos.empty else novos.round(4).to_string(index=False)))
diz(f"FIM {datetime.now().isoformat(timespec='seconds')}")
