# -*- coding: utf-8 -*-
"""
SCRIPT: 138_TESTE_alternativas_erro_padrao_h1_dados_inventados.py
STATUS: teste com DADOS INVENTADOS. NÃO lê nenhuma base da tese.
OBJETIVO: comparar, ANTES de rodar com os dados reais, maneiras de calcular a margem de erro
          (erro-padrão) da regressão diária. Como os dados são inventados, sabemos a resposta certa
          e vemos qual método erra menos.
HIPÓTESE(S) ATENDIDA(S) (numeração oficial, 04. OBESIAN/MAPA_HIPOTESES_H1-H8.md):
  - H1: o estresse geral do mercado explica o tamanho do desvio? (aqui só se testa a ferramenta)
ENTRADAS: scripts/119_FUNCOES_sensibilidade_hac.py (as contas de Newey-West). Nenhum dado.
SAÍDAS:
  - outputs/tabelas/SENSIBILIDADE_HAC_H1_2026-11/138_comparacao_metodos_<ts>.csv
  - scripts/logs/138_<AAAAMMDD_HHMM>.log
DECISÕES METODOLÓGICAS (fonte: documentos/ESPECIFICACAO_SENSIBILIDADE_HAC_H1_v3_2026-12-15.md):
  - Tamanho e desenho imitam a regressão da H1 pelo que o texto já informa: T = 1.423 dias; sinal raro
    tipo VIX (cerca de 8% dos dias, em sequências, com a sexta repetida no fim de semana); sinal raro
    tipo bitcoin (5% dos dias, sem persistência); dia sem pregão (2 de cada 7 dias).
  - A semelhança entre dias vizinhos (rho) NÃO foi vista nos dados reais; por isso se testa uma grade:
    0; 0,3; 0,6; 0,9. Caudas: normal e t de Student com 3 graus de liberdade (extremos frequentes).
  - Erro que cresce nos dias marcados (heterocedasticidade): desvio-padrão 2 vezes maior nesses dias,
    num dos cenários, porque o HAC existe também para isso.
  - Métodos: NW fixo 7; NW fixo 14; NW automático (1994); automático com pré-branqueamento; EWC com
    t de Student (Lazarus e outros, 2018: B = 0,4*T^(2/3) termos de cosseno, t com B graus);
    NW com S = 1,3*T^(1/2) e valor crítico «b fixo» simulado aqui (mesmo artigo); permutação por
    deslocamento circular do indicador em múltiplos de 7 dias (todos os 202 deslocamentos).
  - A permutação não se aplica ao dia sem pregão: deslocado 7 dias, ele volta a ser ele mesmo.
  - O que se mede: (1) ALARME FALSO = % de vezes em que o método aponta efeito onde não há (o certo é
    5%); (2) PODER = % de vezes em que encontra um efeito que existe.
AMBIENTE: Python 3.13; numpy; pandas; scipy (versões no log).
HISTÓRICO:
  - 2026-12-16: criado, a pedido da autora, para avaliar alternativas antes de registrar o plano.
  - 2026-12-16: acrescentados o «b fixo» e a permutação, sugeridos pela pesquisa de alternativas. A
    1ª execução (log 138_20261216_0004) fica guardada, sem esses dois métodos.
USO (da raiz): python -X utf8 scripts/138_TESTE_alternativas_erro_padrao_h1_dados_inventados.py
"""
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
spec = importlib.util.spec_from_file_location("f119", FUNC)
F = importlib.util.module_from_spec(spec); spec.loader.exec_module(F)
OUT = RAIZ / "outputs" / "tabelas" / "SENSIBILIDADE_HAC_H1_2026-11"
TS = datetime.now().strftime("%Y%m%d_%H%M%S")
LOG = open(RAIZ / "scripts" / "logs" / f"138_{TS[:13]}.log", "w", encoding="utf-8")


def diz(t=""):
    """Escreve na tela e no log (o log prova que o script foi executado)."""
    print(t); LOG.write(str(t) + "\n"); LOG.flush()


T, R = 1423, 2000                       # dias e repetições; com 2.000, a margem do alarme falso é de ±1 ponto
rng = np.random.default_rng(20261216)   # semente fixa: quem rodar de novo obtém os mesmos números
SEM = np.isin(np.arange(T) % 7, (5, 6)).astype(float)     # sábado e domingo
B = int(0.4 * T ** (2 / 3))                                # número de cossenos do EWC
COS = np.sqrt(2 / T) * np.cos(np.pi * np.outer(np.arange(1, B + 1), np.arange(T) + .5) / T)
T_EWC = stats.t.ppf(.975, B)
M_LLSW = int(1.3 * math.sqrt(T)) - 1                       # S = 49; em Bartlett 1-j/S, isso são 48 defasagens
DESL = 7 * np.arange(1, T // 7)                            # deslocamentos de 7, 14, ... dias


def critico_b_fixo(n_sim=20000, n=T):
    """Valor crítico de 5% (bilateral) quando a largura é uma fração fixa da amostra: simula a estatística t
    da média de ruído puro com a mesma largura e toma o percentil 95 do seu módulo."""
    g = np.random.default_rng(1); t2 = np.empty(n_sim); S_ = M_LLSW + 1
    for i in range(n_sim):
        x = g.normal(size=n); v = x - x.mean()
        c = np.concatenate([[0], np.cumsum(v)]); c = np.concatenate([np.zeros(S_), c, np.full(S_, c[-1])])
        somas = c[S_:] - c[:-S_]                           # somas móveis de S dias: equivalem ao peso de Bartlett
        t2[i] = abs(x.mean()) * n / math.sqrt(np.sum(somas ** 2) / S_)
    return float(np.quantile(t2, .95))


def p_permutacao(X, y, j):
    """Desloca só o indicador j no tempo (círculo) e compara o coeficiente verdadeiro com os deslocados."""
    Q, _ = np.linalg.qr(np.delete(X, j, axis=1)); r = y - Q @ (Q.T @ y); fx = np.conj(np.fft.rfft(X[:, j]))
    cc = lambda a: np.fft.irfft(np.fft.rfft(a) * fx, T)    # produto de a com cada versão deslocada de x
    num = cc(r); den = X[:, j].sum() - sum(cc(Q[:, k]) ** 2 for k in range(Q.shape[1]))
    b = np.abs(num / den); return (1 + np.sum(b[DESL] >= b[0] - 1e-12)) / (len(DESL) + 1)



def persistente(rho, n, e):
    """Série em que cada dia guarda uma fração rho do dia anterior (variância 1)."""
    e = e.copy(); e[0] /= math.sqrt(1 - rho ** 2) if rho else 1
    return signal.lfilter([math.sqrt(1 - rho ** 2)], [1, -rho], e)


def sinais():
    """Inventa os três indicadores: VIX alto, queda do bitcoin e dia sem pregão."""
    z = persistente(.9, T, rng.normal(size=T))
    for k in range(T):                                     # regra D72: o fim de semana repete a sexta
        if SEM[k]: z[k] = z[k - 1]
    vix = (z >= np.quantile(z, .92)).astype(float)
    btc = (rng.random(T) < .05).astype(float)
    return np.column_stack([np.ones(T), vix, btc, SEM])


def metodos(XtXi, h, b, j, X, y):
    """Devolve, para o coeficiente j, se cada método aponta «diferente de zero» a 5%."""
    w = np.zeros(h.shape[1]); w[j] = 1; r = {}
    ep = lambda m: math.sqrt(F.cov_hac(XtXi, h, m)[j, j])
    r["NW fixo 7"] = abs(b[j]) > 1.959964 * ep(7)
    r["NW fixo 14"] = abs(b[j]) > 1.959964 * ep(14)
    m, _ = F.m_automatico(h @ w, F.n_inicial(T))
    if j == 3 and m is not None: m = max(m, 7)             # piso do plano v3 para o dia sem pregão
    r["NW automático"] = np.nan if m is None else abs(b[j]) > 1.959964 * ep(m)
    cov, mp, _ = F.cov_hac_preb(XtXi, h, w)
    r["automático pré-branqueado"] = np.nan if cov is None else abs(b[j]) > 1.959964 * math.sqrt(cov[j, j])
    proj = COS @ (h @ XtXi[:, j])                           # EWC: média dos quadrados dos cossenos
    r["EWC (2018)"] = abs(b[j]) > T_EWC * math.sqrt(T * np.mean(proj ** 2))
    r["NW 48, b fixo (2018)"] = abs(b[j]) > CB * ep(M_LLSW)
    r["permutação 7 em 7"] = np.nan if j == 3 else p_permutacao(X, y, j) <= .05
    return r, (np.nan if m is None else m)


CB = critico_b_fixo()


diz(f"SCRIPT 138 | inicio {datetime.now().isoformat(timespec='seconds')} | Python {platform.python_version()} | numpy {np.__version__}")
for p in (Path(__file__), FUNC): diz(f"SHA-256 {p.name}: {hashlib.sha256(p.read_bytes()).hexdigest()}")
diz(f"DADOS: só inventados. T = {T}, repetições = {R}, cossenos do EWC = {B}, valor crítico t = {T_EWC:.3f}; b fixo com {M_LLSW} defasagens = {CB:.3f}\n")


TERMOS = {1: "VIX", 2: "bitcoin", 3: "dia sem pregão"}
linhas = []
for cauda in ("normal", "pesada"):
    for hetero in (False, True):
        for rho in (0, .3, .6, .9):
            cont = {(j, e): [] for j in TERMOS for e in ("nulo", "efeito")}; larg = {j: [] for j in TERMOS}; dp = {j: [] for j in TERMOS}
            for _ in range(R):
                X = sinais(); XtXi = np.linalg.inv(X.T @ X)
                e = rng.normal(size=T) if cauda == "normal" else rng.standard_t(3, size=T) / math.sqrt(3)
                u = persistente(rho, T, e)
                if hetero: u = u * np.where(X[:, 1] + X[:, 2] > 0, 2.0, 1.0)
                for efeito in ("nulo", "efeito"):
                    # efeito de 0,4 desvio-padrão em todos os termos: ordem de grandeza do -1,59 (EP residual de cerca de 4 bps)
                    y = u + (X[:, 1:] @ np.full(3, .4) if efeito == "efeito" else 0)
                    b = XtXi @ (X.T @ y); h = X * (y - X @ b)[:, None]
                    for j in TERMOS:
                        r, m = metodos(XtXi, h, b, j, X, y); cont[j, efeito].append(r)
                        if efeito == "nulo": larg[j].append(m); dp[j].append(b[j])
            for j, nome in TERMOS.items():
                a = pd.DataFrame(cont[j, "nulo"]).astype(float); p = pd.DataFrame(cont[j, "efeito"]).astype(float)
                for met in a.columns:
                    linhas.append(dict(cauda=cauda, erro_maior_nos_dias_marcados=hetero, rho=rho, termo=nome, metodo=met,
                                       alarme_falso=a[met].mean(), poder=p[met].mean(), nao_aplicavel=a[met].isna().mean(),
                                       largura_mediana_auto=np.nanmedian(larg[j])))
            diz(f"pronto: cauda {cauda}, erro maior nos dias marcados {hetero}, rho {rho}")
tab = pd.DataFrame(linhas)
arq = OUT / f"138_comparacao_metodos_{TS}.csv"; tab.to_csv(arq, index=False, encoding="utf-8")

diz("\n=== ALARME FALSO, em % (o certo é 5); média dos 4 cenários de cauda e de erro ===")
diz((tab.pivot_table(index=["termo", "rho"], columns="metodo", values="alarme_falso") * 100).round(1).to_string())
diz("\n=== PIOR CASO do alarme falso, em % ===")
diz((tab.pivot_table(index="termo", columns="metodo", values="alarme_falso", aggfunc="max") * 100).round(1).to_string())
diz("\n=== PODER, em % ===")
diz((tab.pivot_table(index=["termo", "rho"], columns="metodo", values="poder") * 100).round(1).to_string())
diz("\n=== LARGURA AUTOMÁTICA mediana ===")
diz(tab.pivot_table(index="rho", columns="termo", values="largura_mediana_auto").round(1).to_string())
diz("\n=== % não aplicável (pré-branqueado; a permutação nunca se aplica ao dia sem pregão) ===")
diz((tab[tab.metodo == "automático pré-branqueado"].pivot_table(index="rho", columns="termo", values="nao_aplicavel") * 100).round(1).to_string())
diz(f"\nGERADO: {arq.relative_to(RAIZ)} SHA-256 {hashlib.sha256(arq.read_bytes()).hexdigest()}")
diz(f"FIM {datetime.now().isoformat(timespec='seconds')}")
