# -*- coding: utf-8 -*-
"""
SCRIPT: 119_FUNCOES_sensibilidade_hac.py  (biblioteca; não roda sozinho)
STATUS: funções da sensibilidade do erro padrão HAC da H1 (categoria C, posterior).
OBJETIVO: concentrar, num só lugar auditável, as contas do erro padrão HAC (Newey-West) usadas
          pelo teste com dados inventados (119_TESTE_...) e pelo script principal (119_ANALISE_...),
          para que os dois usem EXATAMENTE o mesmo código.
HIPÓTESE(S) ATENDIDA(S) (numeração oficial, 04. OBESIAN/MAPA_HIPOTESES_H1-H8.md):
  - H1: o pânico geral do mercado explica o tamanho do desvio? (a hipótese diz que não)
ENTRADAS / SAÍDAS: nenhuma (só funções).
DECISÕES METODOLÓGICAS (fonte = documentos/ESPECIFICACAO_SENSIBILIDADE_HAC_H1_v1_2026-11-22.md, §5):
  - Núcleo de Bartlett: peso 1 − j/(m+1) (Newey e West, 1994, p. 633).
  - Sem correção de graus de liberdade, como o statsmodels 0.15.0 faz por padrão em HAC
    (use_correction=False). Efeito: os EP batem com os do script 69 (conferido no teste S0).
  - Largura automática: m̂ = ⌊γ̂·T^(1/3)⌋, γ̂ = 1,1447·[(ŝ(1)/ŝ(0))²]^(1/3), com n inicial dado
    (Newey e West, 1994, eq. 2.2, p. 634; p. 635).
  - Pré-branqueamento VAR(1) sem constante; se algum |autovalor| > 0,97 → «não aplicável»
    (simplificação declarada em relação ao artigo, p. 642).
AMBIENTE: Python 3.13 · numpy 2.x.
HISTÓRICO:
  - 2026-11-22 — criado (minuta da especificação v1; ainda não executado com dados reais).
"""
import math

import numpy as np


def ols(X, y):
    """Mínimos quadrados ordinários. Devolve coeficientes, resíduos e (X'X)^-1."""
    XtX_inv = np.linalg.inv(X.T @ X)
    beta = XtX_inv @ (X.T @ y)
    return beta, y - X @ beta, XtX_inv


def s_bartlett(h, m):
    """Matriz S do HAC: Γ0 + Σ_{j=1..m} [1 − j/(m+1)]·(Γj + Γj'), com Γj = Σ_t h_t h_{t−j}'.
    h = matriz T × k com h_t = x_t · û_t. Linhas são tratadas como consecutivas (como o statsmodels)."""
    S = h.T @ h
    for j in range(1, int(m) + 1):
        G = h[j:].T @ h[:-j]
        S = S + (1.0 - j / (m + 1.0)) * (G + G.T)
    return S


def cov_hac(XtX_inv, h, m):
    """Matriz de covariância sanduíche: (X'X)^-1 S (X'X)^-1."""
    return XtX_inv @ s_bartlett(h, m) @ XtX_inv


def n_inicial(T, c=4.0):
    """n = ⌊c·(T/100)^(2/9)⌋ (Newey e West, 1994, eq. 2.2: c = 4 sem pré-branqueamento; c = 3 com)."""
    return int(math.floor(c * (T / 100.0) ** (2.0 / 9.0)))


def gamma_automatico(f, n):
    """γ̂ de Newey e West (1994, p. 635) para o núcleo de Bartlett, a partir da série escalar f_t.
    Devolve (γ̂, ŝ0, ŝ1). Se ŝ0 ≤ 0, devolve γ̂ = nan («não calculável»)."""
    T = len(f)
    sig = np.array([np.dot(f[j:], f[:T - j]) / T for j in range(n + 1)])
    s1 = 2.0 * sum(j * sig[j] for j in range(1, n + 1))
    s0 = sig[0] + 2.0 * sig[1:].sum()
    if s0 <= 0:
        return float("nan"), s0, s1
    return 1.1447 * ((s1 / s0) ** 2) ** (1.0 / 3.0), s0, s1


def m_automatico(f, n):
    """Largura automática m̂ = ⌊γ̂·T^(1/3)⌋. Devolve (m̂ ou None, γ̂)."""
    g, _, _ = gamma_automatico(f, n)
    if not np.isfinite(g):
        return None, g
    return int(math.floor(g * len(f) ** (1.0 / 3.0))), g


def cov_hac_preb(XtX_inv, h, w, c_n=3.0, lim_autovalor=0.97):
    """HAC com pré-branqueamento VAR(1) (Newey e West, 1994, p. 634–635).
    h_t = A h_{t−1} + e_t (MQO sem constante); S_e por Bartlett com m̂ calculado sobre w'e_t e
    n = ⌊3(T/100)^(2/9)⌋; S = (I−Â)^-1 S_e (I−Â)^-1'. Devolve (cov ou None, m̂, máx|autovalor|)."""
    H1, H0 = h[1:], h[:-1]
    At = np.linalg.lstsq(H0, H1, rcond=None)[0]       # H1 ≈ H0 · A'
    A = At.T
    autov = float(np.max(np.abs(np.linalg.eigvals(A))))
    if autov > lim_autovalor:
        return None, None, autov
    e = H1 - H0 @ At
    m, _ = m_automatico(e @ w, n_inicial(len(e), c_n))
    if m is None:
        return None, None, autov
    B = np.linalg.inv(np.eye(A.shape[0]) - A)
    S = B @ s_bartlett(e, m) @ B.T
    return XtX_inv @ S @ XtX_inv, m, autov


def p_normal(z):
    """Valor-p bilateral pela normal padrão."""
    return math.erfc(abs(z) / math.sqrt(2.0))
