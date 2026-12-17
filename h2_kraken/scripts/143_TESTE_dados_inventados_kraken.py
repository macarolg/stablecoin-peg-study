# -*- coding: utf-8 -*-
"""
SCRIPT: 143_TESTE_dados_inventados_kraken.py
OBJETIVO: provar, SÓ com dados inventados, que a coleta (142) e a análise (143) fazem o que o plano diz:
  acertam a conta, mudam a frase quando o resultado muda e param quando algo está errado.
HIPÓTESE(S) ATENDIDA(S): H2 (numeração oficial), só como apoio. NENHUM número daqui é resultado.
ENTRADAS: números sorteados com semente fixa. Da base real, só as DATAS das semanas da Bitfinex já calculadas
  (106_blocos_20261119_172814.csv), para provar que o cruzamento de datas funciona.
SAÍDAS: scripts/logs/143T_<AAAAMMDD_HHMM>.log e outputs/tabelas/H2_KRAKEN_SEMANAS_2026-12/143T_simulacao_<ts>.csv
DECISÕES METODOLÓGICAS: especificação v3, seção 8.6.
DEPENDE DE: scripts 142 (coleta e travas), 143 (análise), 106 (funções), 76_FUNCOES (log).
COMO EXECUTAR (da raiz): python -X utf8 scripts/143_TESTE_dados_inventados_kraken.py
TESTES E VALIDAÇÕES: a conta do 143 é refeita por um caminho independente (função conta_independente).
USADO EM: não entra na dissertação, salvo como declaração de que o código foi testado.
AMBIENTE: Python 3.13, pandas 3.0.3, numpy 2.4.6.
HISTÓRICO:
  - 2026-12-16 — criado, antes de qualquer download.
  - 2026-12-16 — ampliado depois da revisão crítica: pontas parciais, bases sobrepostas, preço parado,
    passagem de minuto para hora, arquivo real das semanas da Bitfinex e o programa inteiro do começo ao fim.
"""
import importlib.util
import concurrent.futures as cf
import io
import json
import sys
import tempfile
import types
import zipfile
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location("a143", AQUI / "143_ANALISE_h2_kraken_semanas_comparacao.py")
A = importlib.util.module_from_spec(s); s.loader.exec_module(A)
F, TR = A.F, A.TR
C = A.carrega("142_COLETA_kraken_ohlcvt_usdc_usdt.py")
LOG = None                                   # criado em main(): cada processo da simulação recarrega este arquivo
IDX = pd.date_range(F.T0_DADOS, F.FIM_DADOS - F.H1, freq="h")
RES = []


def confere(nome, ok, detalhe=""):
    RES.append(bool(ok))
    LOG.linha(f"[{'OK   ' if ok else 'FALHA'}] {nome}" + (f" — {detalhe}" if detalhe else ""))


def para(f, trecho):
    """O programa tem de parar, e com a mensagem certa."""
    try:
        f()
    except TR.Parada as e:
        return trecho in str(e), str(e)[:90]
    return False, "não parou"


def inventa(rng, efeito=0.0, cob_u=0.95, degrau_u=1.0, memoria=0.97, escala=3.0, extra=None):
    """Preços por hora inventados: USDC e USDT perto de 1, com memória de uma hora para a outra,
    degrau de preço e horas sem negócio. «efeito» em bps entra só no USDC, na semana do SVB."""
    n = len(IDX)

    def ar(esc):
        e = rng.standard_normal(n) * esc * np.sqrt(1 - memoria ** 2)
        y = np.empty(n); y[0] = e[0]
        for i in range(1, n):
            y[i] = memoria * y[i - 1] + e[i]
        return y
    u, t = ar(escala), ar(escala)
    u[(IDX >= F.SVB_INI) & (IDX < F.SVB_INI + 8 * F.D1)] += efeito
    for ini, ef in (extra or {}).items():
        u[(IDX >= ini) & (IDX < ini + 8 * F.D1)] += ef
    u = np.round(u / degrau_u) * degrau_u
    t = np.round(t / 0.1) * 0.1
    H = pd.DataFrame({"dU": u, "dT": t, "mU": rng.integers(0, 60, n).astype(float), "mT": rng.integers(30, 60, n).astype(float)}, index=IDX)
    fora = rng.random(n) > cob_u
    H.loc[fora, ["dU", "mU"]] = np.nan
    return H


CENARIOS = [("sem efeito", {}), ("efeito de −5 bps", {"efeito": -5}), ("efeito de −20 bps", {"efeito": -20}), ("efeito de −160 bps", {"efeito": -160}),
            ("sem efeito, USDC em 60% das horas", {"cob_u": .6}), ("sem efeito, USDC parado (degrau de 1 bps, oscila 0,3)", {"escala": .3})]


def uma_historia(args):
    """Uma história inventada: devolve a frase escolhida e a posição do SVB."""
    i, kw = args
    Hi = inventa(np.random.default_rng(10_000 + i), **kw)
    com = A.semanas(Hi)[1]
    k, N, pos = A.posicao(com["T_media"], F.estat_bloco(Hi, F.SVB_INI, F.FOLGA_PRIM)["T_media"])
    return A.frase(k, N, pos)[0], pos


class LogMudo:
    """Substitui o log durante o teste do programa inteiro, para não misturar com logs verdadeiros."""
    def __init__(self, *a, **k): self.txt = []
    def linha(self, t=""): self.txt.append(str(t))
    def aviso(self, t): self.txt.append("AVISO " + str(t))
    def entrada(self, p, nota=""): return p
    def saida(self, p, nota=""): return p
    def gravar(self): pass


def testa_programa_inteiro(bf_real):
    """Roda main() do 143 do começo ao fim, numa pasta temporária e com preços inventados por minuto."""
    r = np.random.default_rng(77)
    grade = pd.date_range("2021-01-01", "2026-08-01", freq="7min", inclusive="left")
    hora = ((grade - grade[0]) // pd.Timedelta(hours=1)).to_numpy()
    base = inventa(r, efeito=-160, cob_u=1.0)
    quadro = {}
    for par, c in (("USDCUSD", "dU"), ("USDTUSD", "dT")):
        tem = r.random(len(grade)) < .6
        quadro[par] = pd.DataFrame({"time": grade[tem], "close": np.round(1 + base[c].to_numpy()[hora[tem]] / 1e4, 5), "trades": 1})
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp); man = {"arquivos": {}}
        for par, d in quadro.items():
            p = tmp / f"{par}_1.parquet"; d.to_parquet(p, index=False)
            man["arquivos"][f"{par}_1.csv"] = {"sha256_parquet": TR.sha256(p)}
        (tmp / "MANIFESTO_142.json").write_text(json.dumps(man), encoding="utf-8")
        logs = []

        def novo_log(*a, **k):
            logs.append(LogMudo()); return logs[-1]
        antes = (A.TR.PASTA, A.SAIDA, A.le_referencia, A.carrega, A.TR.confere_autorizacao, F.ler_parquet, A.T_SVB_CONHECIDO)
        mudou = []
        try:
            A.TR.PASTA, A.SAIDA = tmp, tmp / "saida"
            A.carrega = lambda n: types.SimpleNamespace(Log=novo_log)
            A.TR.confere_autorizacao = lambda osf, motivo="": {"osf": osf, "commit": "teste", "mudou_desde_o_registro": list(mudou), "motivo": motivo}

            def ref(par, log):                       # «base antiga» inventada, com começo e fim no meio do dia
                d = quadro[par][["time", "close"]]
                a, z = pd.Timestamp("2023-02-08 05:21"), pd.Timestamp("2023-03-19 17:43")
                d = d[(d["time"] >= a) & (d["time"] <= z)].astype({"time": "datetime64[ns]"}).reset_index(drop=True)
                return {"dados": d, "blocos": [(d["time"].min(), d["time"].max())]}
            A.le_referencia = ref
            dias = pd.date_range("2022-08-08", "2026-07-02")
            F.ler_parquet = lambda p, columns=None: pd.DataFrame({columns[0]: 20 + 5 * r.standard_normal(len(dias))}, index=dias)
            H = F.monta_H(quadro["USDCUSD"], quadro["USDTUSD"])
            A.T_SVB_CONHECIDO = F.estat_bloco(H, F.SVB_INI, 1)["T_media"]
            # minuto -> hora: o preço da hora é o do último minuto com negócio
            x = quadro["USDCUSD"]; h = pd.Timestamp("2022-05-05 13:00"); g = x[(x["time"] >= h) & (x["time"] < h + F.H1)]
            confere("minuto para hora: vale o último negócio da hora", abs(H.loc[h, "dU"] - (g["close"].iloc[-1] - 1) * 1e4) < 1e-9)
            confere("travas passam e não mostram semanas comuns", A.main(["--travas", "--osf", "teste"]) == 0 and not list(A.SAIDA.glob("*principal*")) and "minimo" not in "".join(logs[-1].txt))
            guarda, A.T_SVB_CONHECIDO = A.T_SVB_CONHECIDO, -100.0
            ok = A.main(["--executar", "--osf", "teste"]) == 2
            f5 = list(A.SAIDA.glob("143_principal_*.csv"))
            confere("T do SVB não reproduzido: para e grava a frase «não pôde ser avaliada»", ok and len(f5) == 1 and "não pôde ser avaliada" in pd.read_csv(f5[0]).loc[0, "frase"])
            A.T_SVB_CONHECIDO = guarda; [p.unlink() for p in f5]
            c0, A.calcula = A.calcula, lambda *a, **k: 1 / 0
            try:
                A.main(["--executar", "--osf", "teste"]); ok = False
            except ZeroDivisionError:
                ok = True
            A.calcula = c0
            confere("erro no meio: refazer sem motivo é recusado", ok and A.main(["--executar", "--osf", "teste"]) == 2)
            mudou.append("scripts/143")
            confere("refazer com motivo funciona e o nome avisa que o código mudou",
                    A.main(["--executar", "--osf", "teste", "--apos-erro", "erro de divisão por zero no cálculo", "--motivo", "conserto da divisão por zero"]) == 0
                    and len(list(A.SAIDA.glob("143_CODIGO_ALTERADO_principal_*.csv"))) == 1)
            pr = pd.read_csv(next(A.SAIDA.glob("143_CODIGO_ALTERADO_principal_*.csv"))).iloc[0]
            bt = pd.read_csv(next(A.SAIDA.glob("143_CODIGO_ALTERADO_bateria_*.csv")))
            confere("resultado do programa inteiro é o esperado", pr["frase_n"] == 1 and pr["N"] > 200, f"N={pr['N']}, {len(bt)} linhas na bateria")
            confere("cruzamento com as datas reais da Bitfinex", int(bt.loc[bt["teste"] == "c", "N"].iloc[0]) > 200, f"{int(bt.loc[bt['teste'] == 'c', 'N'].iloc[0])} semanas em comum")
            confere("segunda execução é recusada", A.main(["--executar", "--osf", "teste"]) == 2)
            confere("correção com motivo sai como POSTERIOR", A.main(["--executar", "--osf", "teste", "--correcao-posterior", "conferência do rótulo posterior"]) == 0
                    and len(list(A.SAIDA.glob("143_POSTERIOR_principal_*.csv"))) == 1)
        finally:
            A.TR.PASTA, A.SAIDA, A.le_referencia, A.carrega, A.TR.confere_autorizacao, F.ler_parquet, A.T_SVB_CONHECIDO = antes


def conta_independente(H, S):
    """A mesma conta do plano, escrita de outro jeito e sem usar as funções do 106."""
    base = H[(H.index >= S - pd.Timedelta(days=29)) & (H.index < S - pd.Timedelta(days=1))]
    jan = H[(H.index >= S) & (H.index < S + pd.Timedelta(days=8))]
    jan = jan[jan["dU"].notna() & jan["dT"].notna()]
    return float(np.mean([(x - np.nanmedian(base["dU"])) - (y - np.nanmedian(base["dT"])) for x, y in zip(jan["dU"], jan["dT"])]))


def main():
    global LOG
    LOG = A.carrega("76_FUNCOES_log_auditoria.py").Log("143T", __file__, "(DADOS INVENTADOS)", {}, ("pandas", "numpy"))
    rng = np.random.default_rng(20261216)
    LOG.linha("=== 1. A conta ===")
    H = inventa(rng, efeito=-160)
    R = A.calcula(H)
    b = R["blocos"]; v = b[b["status"] == "valido"]
    am = v.sample(25, random_state=1)
    dif = max(abs(conta_independente(H, x.inicio) - x.T_media) for x in am.itertuples())
    confere("25 semanas e o SVB iguais à conta independente", dif < 1e-9 and abs(conta_independente(H, F.SVB_INI) - R["principal"]["T_SVB_bps"]) < 1e-9, f"maior diferença {dif:.1e}")
    confere("nenhuma semana comum encosta nos episódios", all(not F.toca(x, x + 8 * F.D1, a - 28 * F.D1, z + 29 * F.D1) for x in v["inicio"] for a, z in F.EPISODIOS.values()))
    confere("semanas sem sobreposição", v["inicio"].sort_values().diff().dropna().min() >= pd.Timedelta(days=8))

    LOG.linha("\n=== 2. A frase muda quando o resultado muda ===")
    confere("SVB muito negativo -> frase 1", R["principal"]["frase_n"] == 1, R["principal"]["frase"])
    ini = list(v["inicio"])
    for qtd, esperado in ((3, 2), (25, 3), (80, 4)):
        Hx = inventa(np.random.default_rng(5), efeito=-160, extra={x: -400 for x in ini[::2][:qtd]})
        p = A.calcula(Hx)["principal"]
        confere(f"{qtd} semanas inventadas piores que o SVB -> frase {esperado}", p["frase_n"] == esperado, f"k={p['k']}, posição={p['posicao']:.3f}")
    ralo = inventa(np.random.default_rng(6), efeito=-160, cob_u=0.30)
    confere("USDC muito ralo -> não avaliável", A.calcula(ralo)["principal"]["frase_n"] == 5, A.calcula(ralo)["principal"]["frase"])
    confere("fronteiras de 5% e 20%", [A.frase(k, 199, (k + 1) / 200)[0] for k in (0, 9, 10, 39, 40)] == [1, 2, 3, 3, 4])

    LOG.linha("\n=== 3. A bateria ===")
    fl = pd.DataFrame({"macro": (rng.random(1500) < .06).astype(int), "dvol": (rng.random(1500) < .07).astype(int)}, index=pd.date_range("2022-08-08", periods=1500))
    bf = v[["inicio", "T_media"]].assign(T_media=lambda d: d["T_media"] + rng.normal(0, .1, len(d)))
    bt = pd.DataFrame(A.calcula(H, fl, bf)["bateria"])
    confere("todas as letras de a até j aparecem", sorted(bt["teste"].unique()) == list("abcdefghij"), f"{len(bt)} linhas")
    confere("grade: oito linhas", (bt["teste"] == "b").sum() == 8)
    sb = bt.set_index("nome")
    confere("queda só no USDC: USDC extremo, USDT não", sb.loc["USDC sozinho (para baixo)", "situacao"] == "extrema" and sb.loc["USDT sozinho (para cima)", "situacao"] == "ENFRAQUECE")
    confere("correlação de série quase igual é alta", "linear 1.00" in sb.loc["correlação Kraken × Bitfinex nas semanas comuns", "nota"])
    H0 = inventa(np.random.default_rng(8), efeito=0)
    b0 = pd.DataFrame(A.calcula(H0, fl, bf)["bateria"])
    confere("sem efeito, a bateria acusa enfraquecimento", (b0["situacao"] == "ENFRAQUECE").sum() >= 8, f"{(b0['situacao'] == 'ENFRAQUECE').sum()} linhas")

    LOG.linha("\n=== 4. As travas ===")
    tm = pd.date_range("2023-02-08", "2023-03-20", freq="min", inclusive="left")
    tm = tm[rng.random(len(tm)) < .7]
    ref = {"dados": pd.DataFrame({"time": tm.astype("datetime64[ns]"), "close": np.round(1 + rng.normal(0, 2e-4, len(tm)), 4)}), "blocos": [(tm[0], tm[-1])]}
    igual = ref["dados"].copy()
    fim = igual.assign(time=igual["time"] + pd.Timedelta(minutes=1))
    confere("carimbo no início do minuto", A.trava_carimbo(igual, ref)[0] == 0)
    confere("carimbo no fim do minuto é corrigido", A.trava_carimbo(fim, ref)[0] == -1)
    for nome, d in (("três minutos de atraso", igual.assign(time=igual["time"] + pd.Timedelta(minutes=3))),
                    ("1% dos preços diferentes", igual.assign(close=igual["close"] + np.where(rng.random(len(igual)) < .01, 1e-4, 0))),
                    ("5% dos minutos faltando", igual.sample(frac=.95, random_state=2).sort_values("time"))):
        ok, det = para(lambda d=d: A.trava_carimbo(d, ref), "TRAVA DO CARIMBO")
        confere(f"para com {nome}", ok, det)
    # bases antigas que se sobrepõem e começam no meio do dia; o arquivo novo é mais longo
    longo = pd.DataFrame({"time": pd.date_range("2023-02-01", "2023-03-31", freq="min", inclusive="left").astype("datetime64[ns]")})
    longo["close"] = np.round(1 + rng.normal(0, 2e-4, len(longo)), 4)
    r1, r2 = longo[longo["time"].between("2023-02-08 05:21", "2023-03-07 11:00")], longo[longo["time"].between("2023-03-06 14:07", "2023-03-19 17:43")]
    dois = {"dados": pd.concat([r1, r2]).drop_duplicates().sort_values("time").reset_index(drop=True), "blocos": [(r1["time"].min(), r1["time"].max()), (r2["time"].min(), r2["time"].max())]}
    confere("bases sobrepostas e pontas no meio do dia", A.trava_carimbo(longo, dois)[0] == 0)
    parado = longo.assign(close=1.0)
    ok, det = para(lambda: A.trava_carimbo(parado, {"dados": parado.iloc[5000:20000].reset_index(drop=True), "blocos": [(parado["time"].iloc[5000], parado["time"].iloc[19999])]}), "2 convenções passaram")
    confere("preço parado e minuto a minuto: não escolhe no escuro, para", ok, det)
    g = A.degrau_por_ano(pd.DataFrame({"time": pd.to_datetime(["2021-05-01", "2021-05-02", "2024-01-01", "2024-01-02"]), "close": [1.0, 1.0001, 1.0, 1.00001]}))
    confere("degrau de preço por ano", g == {2021: 1.0, 2024: 0.1}, str(g))
    Hc = H.copy(); Hc["dU"] *= 7
    confere("a contagem de semanas não depende do preço", A.contagem_sem_preco(H) == A.contagem_sem_preco(Hc), str(A.contagem_sem_preco(H)))
    confere("a contagem bate com as semanas válidas", A.contagem_sem_preco(H)[1] == len(v))
    ok, det = para(lambda: TR.confere_autorizacao(""), "PLANO AINDA NÃO CONGELADO" if not TR.CONGELADO.exists() else "FALTA O REGISTRO")
    confere("sem autorização não roda", ok, det)
    cg = {"sha256": {a: TR.sha256(TR.RAIZ / a) for a in TR.ARQUIVOS_DO_PLANO}}
    confere("congelamento: nada mudou", TR.compara_congelado(cg) == [])
    cg["sha256"][TR.ARQUIVOS_DO_PLANO[3]] = "0" * 64
    confere("congelamento: acusa o arquivo mudado", TR.compara_congelado(cg) == [TR.ARQUIVOS_DO_PLANO[3]])

    LOG.linha("\n=== 5. A coleta, com um arquivo ZIP inventado e cortado em cinco ===")

    def csv(n, seed):
        r = np.random.default_rng(seed)
        t = np.arange(n) * 60 + int(pd.Timestamp("2020-12-31 23:00").timestamp())
        p = np.round(1 + r.normal(0, 1e-4, n), 4)
        return pd.DataFrame({"t": t, "o": p, "h": p, "l": p, "c": p, "v": 1.5, "n": 2}).to_csv(index=False, header=False).encode()
    orig = {"XBTUSD_1.csv": csv(500, 1), "USDCUSD_1.csv": csv(4000, 2), "USDTUSD_1.csv": csv(5000, 3)}
    mem = io.BytesIO()
    with zipfile.ZipFile(mem, "w", zipfile.ZIP_DEFLATED) as z:
        for k, x in orig.items():
            z.writestr(k, x)
    blob = mem.getvalue()

    class FonteFalsa:
        """Mesma conta de trechos da FonteWeb, sobre bytes na memória."""
        def __init__(self, b):
            self.b, self.total = b, len(b)
        def trecho(self, i, n):
            return self.b[i:i + n]
    it = C.le_indice(FonteFalsa(blob))
    confere("índice: nomes e tamanhos", set(it) == set(orig) and all(it[k]["tamanho"] == len(orig[k]) for k in orig))
    confere("arquivo volta idêntico", all(C.baixa(FonteFalsa(blob), n, it[n])[1] == orig[n] for n in C.ALVOS))
    ruim = bytearray(blob); ruim[it["USDCUSD_1.csv"]["posicao"] + 400] ^= 1
    try:
        C.baixa(FonteFalsa(bytes(ruim)), "USDCUSD_1.csv", it["USDCUSD_1.csv"]); ok = False
    except Exception as e:                      # ou a descompressão quebra, ou o CRC32 acusa
        ok = True
    confere("um byte trocado é recusado", ok)
    d = C.corta_periodo(orig["USDCUSD_1.csv"])
    confere("corte do período", d["time"].min() == pd.Timestamp("2020-12-31 23:59") and len(d) == 4000 - 59)

    class Resp:
        def __init__(self, c): self.content, self.status_code = c, 206
    w = C.FonteWeb.__new__(C.FonteWeb)
    q = len(blob) // 5 + 1
    pedacos = [blob[i:i + q] for i in range(0, len(blob), q)]
    w.tam, w.total = [len(x) for x in pedacos], len(blob)

    class Sessao:
        def get(self, url, headers, timeout):
            i = int(url[-2:]); a, z = map(int, headers["Range"][6:].split("-"))
            return Resp(pedacos[i][a:z + 1])
    w.s = Sessao()
    confere("trecho que atravessa duas partes", w.trecho(q - 50, 200) == blob[q - 50:q + 150] and w.trecho(0, len(blob)) == blob)

    LOG.linha("\n=== 6. O programa inteiro, do começo ao fim, numa pasta temporária ===")
    testa_programa_inteiro(None)

    LOG.linha("\n=== 7. Simulação: 300 histórias inventadas por cenário ===")
    sim = []
    with cf.ProcessPoolExecutor() as ex:
        for nome, kw in CENARIOS:
            res = list(ex.map(uma_historia, [(i, kw) for i in range(300)], chunksize=10))
            fr = np.bincount([x[0] for x in res], minlength=6)
            sim.append({"cenario": nome, **{f"frase_{j}_%": round(float(100 * fr[j] / 300), 1) for j in range(1, 6)}, "posicao_mediana": round(float(np.median([x[1] for x in res])), 3)})
            LOG.linha(str(sim[-1]))
    s0 = sim[0]
    confere("sem efeito, a semana sai «rara» em cerca de 5% das vezes", 1.5 <= s0["frase_1_%"] + s0["frase_2_%"] <= 9, f"{s0['frase_1_%'] + s0['frase_2_%']:.1f}%")
    confere("efeito de −160 bps é sempre visto", sim[3]["frase_1_%"] == 100)
    A.SAIDA.mkdir(parents=True, exist_ok=True)
    ps = A.SAIDA / f"143T_simulacao_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    pd.DataFrame(sim).to_csv(ps, index=False)
    LOG.saida(ps)
    LOG.linha(f"\nTOTAL: {sum(RES)} de {len(RES)} conferências passaram. DADOS INVENTADOS: nada aqui é resultado.")
    LOG.gravar()
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
