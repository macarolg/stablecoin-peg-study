# -*- coding: utf-8 -*-
"""
SCRIPT: 110_TESTE_dados_inventados_coleta_cega_ponta_a_ponta.py
OBJETIVO: provar, SÓ com dados inventados, que a cadeia inteira da coleta cega da Frente 2 (H8) funciona antes
          do primeiro download real, como promete o registro OSF 9vaq4 (§5, «Código e execução»):
          coletor (110) com RPC simulado → quarentena → manifesto (112) → leitura (111) → script 108
          (`bateria_T2`, `le_T2`, `sanidade_oferta`), e os coletores da Kraken, do VIX e do bitcoin (113) com
          HTTP simulado. Nenhum dado real é lido; nenhuma rede é acessada.
HIPÓTESE(S) ATENDIDA(S): nenhuma (teste de código). Serve à H8 (scripts 108 a 113).
ENTRADAS: código dos scripts 108, 110, 111, 112, 113 e a lista CCTP gravada pelo 109 (só endereços).
SAÍDAS: pasta temporária de teste (apagada no fim); scripts/logs/110_TESTE_dados_inventados_<AAAAMMDD_HHMM>.log
DECISÕES METODOLÓGICAS: nenhuma nova. A «blockchain inventada» tem blocos a cada 12 s (com um bloco perdido a
  cada 50), emissões e queimas com valores conhecidos, queimas da ponte CCTP, uma rajada de 1.200 emissões
  num só trecho (para forçar a divisão de intervalos) e um provedor reserva que só aceita 100 blocos por
  consulta (como o dRPC grátis). As queimas da manhã seguem um efeito VERDADEIRO conhecido (Δβ > 0), para ver
  se, no fim da cadeia, o 108 devolve «compatível».
AMBIENTE: Python 3.13 · pandas 3.0.3 · numpy 2.4.6 · statsmodels 0.15.0.
COMO EXECUTAR: python -X utf8 .\\scripts\\110_TESTE_dados_inventados_coleta_cega_ponta_a_ponta.py
HISTÓRICO:
  - 2026-11-20 — criado (Fase 1 da Frente 2, trabalho noturno autorizado pela autora).
"""
import bisect
import contextlib
import csv
import gzip
import hashlib
import importlib.util
import io
import json
import shutil
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]


def carrega(nome, arq):
    s = importlib.util.spec_from_file_location(nome, RAIZ / "scripts" / arq)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


m108 = carrega("m108", "108_ANALISE_h8_resgate_reabertura_T2.py")
m110 = carrega("m110", "110_COLETA_usdc_queima_emissao_cega.py")
m111 = carrega("m111", "111_PREPARA_leitura_quarentena_resgate_para_108.py")
m112 = carrega("m112", "112_PREPARA_manifesto_sha256_quarentena_resgate.py")
m113 = carrega("m113", "113_COLETA_kraken_vix_btc_controles_h8.py")
U = lambda s: pd.Timestamp(s, tz="UTC")
T = pd.Timestamp
RESULT = []


def chk(nome, cond, detalhe=""):
    RESULT.append((nome, bool(cond)))
    print(f"[{'PASSOU' if cond else 'FALHOU'}] {nome}" + (f"  ({detalhe})" if detalhe else ""))


def pad(addr):
    return "0x" + "0" * 24 + addr[2:].lower()


# ============================================================ 1. BLOCKCHAIN INVENTADA
class Cadeia:
    """Blocos a cada 12 s a partir do bloco N0 (com um bloco «perdido» a cada 50, isto é, 24 s); antes de N0,
    13 s por bloco (imita a época anterior ao Merge). Eventos e oferta conhecidos."""
    N0 = 18_000_000

    def __init__(self, t0, ini_ev, fim_ev, seed=5):
        self.t0 = int(t0.timestamp())
        rng = np.random.default_rng(seed)
        self.S0 = 30_000_000_000 * 10**6 + 987_654_321          # oferta inicial (unidades do contrato)
        self.cctp_minter = m111.le_excluidos()[0]
        ev = []                                                 # (bloco, tipo, contraparte, bruto)
        self.verdade_D = {}
        dias = m108.tabela_dias(ini_ev.tz_localize(None), (fim_ev - pd.Timedelta(days=1)).tz_localize(None))
        self.dias = dias
        for d, r in dias.iterrows():
            D = abs(rng.normal(0, 3))
            self.verdade_D[d] = D
            Bp = 0.02 + 0.01 * D + 0.01 * D * r["R"] + rng.normal(0, 0.003)        # % da oferta
            v = int(max(Bp, 0.001) / 100 * 3e16)
            ev.append((self.bloco_em(m108._ny(d, 10)), "queima", "0x" + "a1" * 20, v))
            ev.append((self.bloco_em(m108._ny(d, 11)), "queima", self.cctp_minter, int(5e12)))   # ponte: fora de B
            ev.append((self.bloco_em(m108._ny(d, 11) + pd.Timedelta(minutes=3)), "emissao", "0x" + "c3" * 20, int(5e12)))
            ev.append((self.bloco_em(m108._ny(d, 18)), "queima", "0x" + "b2" * 20, int(rng.integers(1, 10**12))))
            ev.append((self.bloco_em(m108._ny(d, 15)), "emissao", "0x" + "d4" * 20, v + int(rng.integers(0, 10**9))))
        # fins de semana: queimas e emissões soltas
        for dia in pd.date_range(ini_ev, fim_ev, freq="D", inclusive="left"):
            if dia.dayofweek >= 5:
                ev.append((self.bloco_em(dia + pd.Timedelta(hours=12)), "queima", "0x" + "e5" * 20, int(rng.integers(1, 10**12))))
        # rajada: 1.200 emissões em 60 blocos seguidos (força a divisão de intervalos com limite de 500)
        b_raj = self.bloco_em(U("2024-03-06 15:00"))
        for i in range(1200):
            ev.append((b_raj + i // 20, "emissao", "0x" + "f6" * 20, 1 + i))
        ev.sort(key=lambda x: x[0])
        self.eventos = ev
        self.blocos_ev = [e[0] for e in ev]
        # oferta acumulada depois de cada evento
        acum, S = [], self.S0
        for b, tipo, _, v in ev:
            S += v if tipo == "emissao" else -v
            acum.append(S)
        self.acum = acum
        self.finalizado = self.bloco_em(fim_ev + pd.Timedelta(days=30))
        self.logs_por_indice = [self._log(i, e) for i, e in enumerate(ev)]

    def ts(self, n):
        k = n - self.N0
        return self.t0 + 12 * k + 12 * (k // 50) if k >= 0 else self.t0 + 13 * k

    def bloco_em(self, t):
        """Primeiro bloco com carimbo ≥ t (força bruta por busca binária na fórmula)."""
        T_ = int(pd.Timestamp(t).timestamp())
        lo, hi = 1, self.N0 + 10**8
        while lo < hi:
            mid = (lo + hi) // 2
            if self.ts(mid) >= T_:
                hi = mid
            else:
                lo = mid + 1
        return lo

    def ultimo_antes(self, T_):
        return self.bloco_em(pd.Timestamp(T_, unit="s", tz="UTC")) - 1

    def oferta(self, n):
        i = bisect.bisect_right(self.blocos_ev, n)
        return self.S0 if i == 0 else self.acum[i - 1]

    def _log(self, i, e):
        b, tipo, contra, v = e
        topics = [m108.TOPICO_TRANSFER, pad(contra), m110.ZERO32] if tipo == "queima" else [m108.TOPICO_TRANSFER, m110.ZERO32, pad(contra)]
        return {"address": m110.USDC.lower(), "topics": topics, "data": "0x" + format(v, "064x"),
                "blockNumber": hex(b), "blockHash": "0x" + format(b, "064x"), "blockTimestamp": hex(self.ts(b)),
                "logIndex": hex(i % 7), "transactionHash": "0x" + format(i, "064x"), "transactionIndex": "0x0",
                "removed": False}

    def get_logs(self, filtro):
        a, b = int(filtro["fromBlock"], 16), int(filtro["toBlock"], 16)
        tp = filtro["topics"]
        tipo = "emissao" if tp[1] == m110.ZERO32 else "queima"
        i0, i1 = bisect.bisect_left(self.blocos_ev, a), bisect.bisect_right(self.blocos_ev, b)
        return [self.logs_por_indice[i] for i in range(i0, i1) if self.eventos[i][1] == tipo]


class ClienteSimulado:
    """Mesma interface do ClienteRPC do script 110: chama(método, parâmetros) → (resultado, bytes crus)."""

    def __init__(self, cadeia, nome, limite=500, max_span=None, cair_depois=None, falha_cabecalho_cada=0, omitir=None):
        self.c, self.nome, self.limite, self.max_span = cadeia, nome, limite, max_span
        self.cair_depois, self.falha_cab, self.omitir, self.n, self.n_logs = cair_depois, falha_cabecalho_cada, omitir, 0, 0

    def chama(self, metodo, params):
        self.n += 1
        if metodo == "eth_getLogs":
            self.n_logs += 1
            if self.cair_depois is not None and self.n_logs > self.cair_depois:
                raise m110.Parada("queda simulada da conexão")
            f = params[0]
            a, b = int(f["fromBlock"], 16), int(f["toBlock"], 16)
            if self.max_span and b - a + 1 > self.max_span:
                raise m110.ErroRPC(35, "ranges over 100 blocks are not supported on free plan")
            res = self.c.get_logs(f)
            if self.omitir:
                res = [x for x in res if int(x["blockNumber"], 16) % 2 == 1]     # some com metade dos registros
            if len(res) > self.limite:
                raise m110.ErroRPC(-32602, "invalid params", "Query returned more than 20000 results.")
        elif metodo == "eth_getBlockByNumber":
            if self.falha_cab and self.n % self.falha_cab == 0:
                raise m110.Parada("falha simulada de cabeçalho")
            n = self.c.finalizado if params[0] == "finalized" else int(params[0], 16)
            res = {"number": hex(n), "timestamp": hex(self.c.ts(n))}
        elif metodo == "eth_call":
            res = "0x" + format(self.c.oferta(int(params[1], 16)), "064x")
        else:
            raise m110.ErroRPC(-32601, "método não simulado")
        cru = json.dumps({"jsonrpc": "2.0", "id": 1, "result": res}).encode()
        return res, cru


# ============================================================ 2. HTTP INVENTADO (Kraken, Bitfinex, FRED)
class HttpSimulado:
    def __init__(self, ini, fim, seed=9):
        rng = np.random.default_rng(seed)
        idx = pd.date_range(ini, fim, freq="5min", inclusive="left").as_unit("ns")    # asi8 em nanossegundos
        self.k_t = (idx.asi8 // 10**9).astype(float) + 7.25            # negócio 7,25 s depois do minuto
        self.k_p = 1 + rng.normal(0, 2, len(idx)) / 1e4
        self.btc_ms = idx.asi8 // 10**6
        self.btc_c = np.exp(10 + np.cumsum(rng.normal(0, 0.002, len(idx))))
        self.vix_d = pd.date_range(ini.tz_localize(None) - pd.Timedelta(days=40), fim.tz_localize(None), freq="B")
        self.vix_v = rng.normal(18, 3, len(self.vix_d))
        self.n429 = 0

    def __call__(self, url, params):
        if url == m113.URL_KRAKEN:
            if self.n429 == 0:                                  # o primeiro pedido leva «rate limit»
                self.n429 += 1
                return 200, json.dumps({"error": ["EAPI:Rate limit exceeded"]}).encode()
            since = int(params["since"]) / 1e9
            i = int(np.searchsorted(self.k_t, since, side="right"))
            sel = range(i, min(i + 1000, len(self.k_t)))
            lista = [[f"{self.k_p[j]:.6f}", "100.00000000", self.k_t[j], "b", "l", "", int(j + 1)] for j in sel]
            last = int(self.k_t[sel[-1]] * 1e9) if len(sel) else int(params["since"])
            return 200, json.dumps({"error": [], "result": {"USDCUSD": lista, "last": str(last)}}).encode()
        if url == m113.URL_BTC:
            s, e = int(params["start"]), int(params["end"])
            i0, i1 = np.searchsorted(self.btc_ms, s), np.searchsorted(self.btc_ms, e, side="right")
            sel = range(i0, min(i1, i0 + int(params["limit"])))
            return 200, json.dumps([[int(self.btc_ms[j]), 1.0, float(self.btc_c[j]), 1.0, 1.0, 2.0] for j in sel]).encode()
        if url == m113.URL_VIX:
            linhas = ["observation_date,VIXCLS"] + [f"{d:%Y-%m-%d},{v:.2f}" if k % 37 else f"{d:%Y-%m-%d},."
                                                     for k, (d, v) in enumerate(zip(self.vix_d, self.vix_v))]
            return 200, ("\n".join(linhas) + "\n").encode()
        return 404, b""


class LogMudo:
    def __init__(self):
        self.linhas = []

    def __call__(self, t):
        self.linhas.append(t)


# ============================================================ 3. TESTES
def principal():
    tmp = Path(tempfile.mkdtemp(prefix="teste110_"))
    try:
        rodar(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def rodar(tmp):
    INI, FIM = U("2024-01-01"), U("2024-08-01")
    cad = Cadeia(U("2023-09-01"), INI, FIM)
    q = tmp / "dados" / "publicos" / "_QUARENTENA_RESGATE"
    q.mkdir(parents=True)
    log = LogMudo()
    print(f"cadeia inventada: {len(cad.eventos)} eventos; bloco finalizado {cad.finalizado}")

    # --- 3.1 busca de bloco por horário
    blocos = m110.Blocos([ClienteSimulado(cad, "s1")], tmp / "cab_teste.csv")
    alvos = [U("2024-01-02 22:00"), U("2024-03-10 06:59:59"), U("2024-07-31 21:00")]
    certos = all(blocos.antes_de(int(t.timestamp())) == cad.ultimo_antes(int(t.timestamp())) for t in alvos)
    chk("busca «último bloco antes de T» acerta 3 alvos (inverno, troca de horário, verão)", certos)
    alvo_exato = cad.ts(cad.bloco_em(U("2024-05-05 12:00")))            # T igual ao carimbo de um bloco
    chk("bloco com carimbo IGUAL ao alvo não conta como «antes»", blocos.antes_de(alvo_exato) == cad.bloco_em(U("2024-05-05 12:00")) - 1)
    blocos.fecha()

    # --- 3.2 eventos: queda no meio, arquivo órfão, retomada
    prim_cai = ClienteSimulado(cad, "tenderly-sim", limite=500, cair_depois=6)
    try:
        m110.executa_eventos(q, [prim_cai, ClienteSimulado(cad, "drpc-sim", max_span=100)], log, ini=INI, fim=FIM)
        chk("queda simulada interrompe a coleta", False)
    except m110.Parada:
        chk("queda simulada interrompe a coleta com parada controlada (estado salvo)", True)
    (q / "eventos" / "queima").mkdir(parents=True, exist_ok=True)
    (q / "eventos" / "queima" / "999999999_999999999.json.gz").write_bytes(b"lixo de queda")
    prim = ClienteSimulado(cad, "tenderly-sim", limite=500, falha_cabecalho_cada=5)
    res = m110.executa_eventos(q, [prim, ClienteSimulado(cad, "drpc-sim", max_span=100)], log, ini=INI, fim=FIM)
    verd = {t: sum(1 for e in cad.eventos if e[1] == t) for t in ("queima", "emissao")}
    chk("retomada: queimas completas, sem lacuna", res["queima"]["completo"] and res["queima"]["registros"] == verd["queima"],
        f"coletado={res['queima']['registros']}; verdade={verd['queima']}")
    chk("retomada: emissões completas (inclui a rajada de 1.200), sem lacuna",
        res["emissao"]["completo"] and res["emissao"]["registros"] == verd["emissao"],
        f"coletado={res['emissao']['registros']}; verdade={verd['emissao']}")
    chk("arquivo órfão da queda foi para _orfaos/ (não entra na leitura)", (q / "_orfaos" / "queima_999999999_999999999.json.gz").exists())
    idx_e = m110.le_indice(q, "emissao")
    chk("excesso de registros (limite 500) fez o coletor dividir o intervalo", max(int(r["n_logs"]) for r in idx_e) <= 500
        and any(int(r["bloco_fim"]) - int(r["bloco_ini"]) < 1000 for r in idx_e))
    est = json.loads((q / "eventos" / "estado_eventos.json").read_text())
    chk("período: primeiro bloco ≥ 01/01 00:00 UTC e último < 01/08 00:00 UTC (fronteiras exatas)",
        est["ts_bloco_antes_ini"] < INI.timestamp() <= est["ts_bloco_ini"] and est["ts_bloco_fim"] < FIM.timestamp() <= est["ts_bloco_depois_fim"])
    arq0 = q / "eventos" / "queima" / idx_e[0]["arquivo"].replace("emissao", "queima")
    i0 = m110.le_indice(q, "queima")[0]
    gz = (q / "eventos" / "queima" / i0["arquivo"]).read_bytes()
    chk("arquivo gravado = bytes crus da resposta (gzip) e SHA-256 do índice confere", hashlib.sha256(gz).hexdigest() == i0["sha256_gz"]
        and json.loads(gzip.decompress(gz))["result"] == cad.get_logs({"fromBlock": hex(int(i0["bloco_ini"])), "toBlock": hex(int(i0["bloco_fim"])),
                                                                         "topics": m110.TIPOS["queima"]}))

    # --- 3.3 oferta (retratos), com o provedor primário falhando cabeçalhos de vez em quando
    dias_ini, dias_fim = T("2023-12-29"), T("2024-07-31")
    m110.executa_oferta(q, [ClienteSimulado(cad, "p", falha_cabecalho_cada=7), ClienteSimulado(cad, "r")], log,
                        anos={2023, 2024}, ini=dias_ini, fim=dias_fim)
    retr = [json.loads(l) for p in (q / "oferta").glob("*.jsonl") for l in open(p, encoding="utf-8") if l.strip()]
    alvos_r = m110.alvos_retrato({2023, 2024}, dias_ini, dias_fim)
    ok_bloco = all(r["bloco"] == cad.ultimo_antes(r["alvo_unix"]) for r in retr)
    ok_val = all(int(r["totalSupply_hex_cru"], 16) == cad.oferta(r["bloco"]) for r in retr)
    chk("retratos: um por alvo (17ET e fim de dia UTC), sem duplicata", len(retr) == len(alvos_r) == len({(r['tipo'], r['dia']) for r in retr}),
        f"{len(retr)} retratos; {len(alvos_r)} alvos")
    chk("retratos: bloco = último antes do alvo, em todos", ok_bloco)
    chk("retratos: totalSupply cru = oferta verdadeira depois do bloco (inteiro exato)", ok_val)
    n_antes = len(retr)
    m110.executa_oferta(q, [ClienteSimulado(cad, "p")], log, anos={2023, 2024}, ini=dias_ini, fim=dias_fim)
    retr2 = [l for p in (q / "oferta").glob("*.jsonl") for l in open(p, encoding="utf-8") if l.strip()]
    chk("oferta é retomável: rodar de novo não duplica nada", len(retr2) == n_antes)

    # --- 3.4 conferência com a segunda fonte (100 blocos por consulta)
    conf = m110.executa_conferencia(q, ClienteSimulado(cad, "drpc-sim", max_span=100), log, n_janelas=40, n_blocos_ts=50, n_retratos=20)
    chk("conferência: todas as janelas idênticas entre as duas fontes; carimbos e retratos iguais",
        conf["iguais"] == conf["janelas"] and conf["ts_ok"] == conf["ts_n"] and conf["r_ok"] == conf["r_n"], str(conf))
    chk("conferência não ficou vazia (metade das janelas centrada em blocos com registro)", conf["n_prim"] > 0 and conf["n_prim"] == conf["n_res"],
        f"registros conferidos={conf['n_prim']}")
    conf_ruim = m110.executa_conferencia(q, ClienteSimulado(cad, "drpc-sim", max_span=100, omitir=True), log, n_janelas=40,
                                         n_blocos_ts=5, n_retratos=2)
    chk("conferência detecta diferença: se a 2ª fonte omite registros, as janelas afetadas saem «não idênticas»",
        conf_ruim["iguais"] < conf_ruim["janelas"] and conf_ruim["n_res"] < conf_ruim["n_prim"], str(conf_ruim))

    # --- 3.4b terceira fonte: Blockscout simulado (formato compatível com o Etherscan; tópicos nulos; 1.000 por chamada)
    def blockscout_sim(omitir=False):
        def get(url, params):
            assert url == m110.URL_BLOCKSCOUT
            assert "topic1" not in params and "topic2" not in params          # só endereço + Transfer
            f = {"fromBlock": hex(params["fromBlock"]), "toBlock": hex(params["toBlock"])}
            res = sorted(cad.get_logs({**f, "topics": m110.TIPOS["emissao"]}) + cad.get_logs({**f, "topics": m110.TIPOS["queima"]}),
                         key=lambda x: int(x["blockNumber"], 16))
            # transferência comum (nem emissão nem queima) que a separação local tem de descartar
            res = res + [{**res[0], "topics": [m110.TOPICO_TRANSFER, pad("0x" + "77" * 20), pad("0x" + "88" * 20)],
                          "transactionHash": "0x" + "99" * 32}] if res else res
            if omitir:
                res = [x for x in res if int(x["blockNumber"], 16) % 2 == 1]
            if not res:
                return 200, json.dumps({"status": "0", "message": "No logs found", "result": []}).encode()
            out = [{"address": x["address"], "topics": x["topics"] + [None], "data": x["data"], "blockNumber": x["blockNumber"],
                    "timeStamp": x["blockTimestamp"], "logIndex": x["logIndex"], "transactionHash": x["transactionHash"],
                    "transactionIndex": "0x0", "gasPrice": "0x1", "gasUsed": "0x1"} for x in res[:1000]]
            return 200, json.dumps({"status": "1", "message": "OK", "result": out}).encode()
        return get
    bs = m110.executa_conferencia_blockscout(q, log, http_get=blockscout_sim(), n_janelas=40, pausa=0)
    chk("Blockscout (3ª fonte): mesmas janelas, todas idênticas registro a registro (inclui a rajada > 1.000)",
        bs["iguais"] == bs["jan"] and bs["n_prim"] == bs["n_bs"] and bs["n_prim"] > 0, str(bs))
    bs_ruim = m110.executa_conferencia_blockscout(q, log, http_get=blockscout_sim(omitir=True), n_janelas=40, pausa=0)
    chk("Blockscout: registro faltando na 3ª fonte é detectado", bs_ruim["iguais"] < bs_ruim["jan"], str(bs_ruim))
    contador = {"n": 0}
    def bs_limitado(url, params):
        contador["n"] += 1
        if contador["n"] > 10:
            return 429, b'{"message":"Too many requests","result":null,"status":"0"}'
        return blockscout_sim()(url, params)
    bs_lim = m110.executa_conferencia_blockscout(q, log, http_get=bs_limitado, n_janelas=40, pausa=0, pular=3, quantas=14)
    chk("Blockscout com limite de 10 chamadas: compara as janelas que couberam, para sem erro e registra a barreira",
        bs_lim["jan"] == 20 and bs_lim["iguais"] == 20 and "limite" in bs_lim["barrada"], str(bs_lim))

    # --- 3.5 Kraken, VIX e bitcoin com HTTP inventado
    http = HttpSimulado(U("2023-11-25"), FIM)
    m113.coleta_vix(q, log, http_get=http)
    m113.coleta_btc(q, log, http_get=http, pausa=0, ini=U("2023-12-01"), fim=FIM, esperas=())
    m113.coleta_kraken(q, log, http_get=http, pausa=0, ini=U("2023-12-01"), fim=FIM, esperas=(0.01,))
    vk = m111.velas_kraken(tmp / "dados" / "publicos" / "_QUARENTENA_RESGATE")
    n_k = int(np.sum(http.k_t >= U("2023-12-01").timestamp()))
    chk("Kraken: negócios de todas as páginas viram 1 vela por minuto com negócio (sem duplicar a sobra entre meses)",
        vk is not None and len(vk) > 0 and len(vk) == n_k, f"velas={0 if vk is None else len(vk)}; esperado={n_k}")
    pos = np.searchsorted(http.k_t, U("2023-12-01").timestamp())
    chk("Kraken: fechamento da vela = preço do negócio; formato do script 29 (time em ms UTC)",
        vk is not None and abs(vk["close"].iloc[0] - float(f"{http.k_p[pos]:.6f}")) < 1e-12 and str(vk["time"].dt.unit) == "ms")
    btc = m111.le_btc(q)
    chk("bitcoin: uma vela por minuto inventado, sem perda entre páginas de 10.000",
        btc is not None and len(btc) > 0 and len(btc) == int(np.sum(http.btc_ms >= U("2023-12-01").value // 10**6)), f"n={0 if btc is None else len(btc)}")
    vix = m111.le_vix(q)
    chk("VIX: dias com «.» saem; o resto entra como número", vix is not None and len(vix) == len(http.vix_d) - len(range(0, len(http.vix_d), 37)))

    # --- 3.6 manifesto
    r_man = m112.gera_manifesto(tmp, tmp, tmp / "scripts" / "logs")
    arqs = sorted(p for p in q.rglob("*") if p.is_file())
    with open(r_man[0], encoding="utf-8") as f:
        man = list(csv.DictReader(f, delimiter=";"))
    chk("manifesto: uma linha por arquivo da quarentena, hashes conferem",
        len(man) == len(arqs) and all(hashlib.sha256((q / r["caminho_relativo"]).read_bytes()).hexdigest() == r["sha256"] for r in man),
        f"{len(man)} linhas; {len(arqs)} arquivos")
    chk("manifesto nunca sobrescreve (2ª chamada no mesmo minuto para)", m112.gera_manifesto(tmp, tmp, tmp / "scripts" / "logs") is None)

    # --- 3.7 leitura → formato do 108
    dev_bitfinex = pd.Series(np.random.default_rng(3).normal(0, 1, 1), index=[U("2023-01-01")])   # substituído abaixo
    idx = pd.date_range(U("2023-11-01"), FIM, freq="5min", inclusive="left")
    rng = np.random.default_rng(11)
    dev = pd.Series(rng.normal(0, 1, len(idx)), index=idx.as_unit("ns"))
    for d, r in cad.dias.iterrows():
        sel = (dev.index >= m108._ny(d - pd.Timedelta(days=1), 17)) & (dev.index < r["abre_utc"])
        dev[sel] = -cad.verdade_D[d] + rng.normal(0, 1, sel.sum())
    E = m111.entrada_108(q, dev)
    ev = E["eventos"]
    chk("leitura: colunas exatamente as que o 108 usa (ts, valor, bruto, tipo, contraparte)",
        list(ev.columns) == ["ts", "valor", "bruto", "tipo", "contraparte"], str(list(ev.columns)))
    chk("leitura: todos os eventos, valores inteiros idênticos aos inventados",
        len(ev) == len(cad.eventos) and sorted(ev["bruto"].tolist()) == sorted(e[3] for e in cad.eventos))
    chk("leitura: carimbo = blockTimestamp do registro (UTC, ns)", str(ev["ts"].dt.tz) == "UTC" and ev["ts"].dt.unit == "ns"
        and ev["ts"].iloc[0] == pd.Timestamp(cad.ts(cad.eventos[0][0]), unit="s", tz="UTC"))
    chk("lista CCTP: 9 endereços em minúsculas; o TokenMinter V1 está nela", len(E["excluidos"]) == 9
        and "0xc4922d64a24675e16e1586e3e3aa56c06fabe907" in E["excluidos"])
    ok_s, frac = m108.sanidade_oferta(ev, E["supply_bruto_diario"])
    chk("sanidade (item f) com a leitura: 100% dos dias batem em inteiros", ok_s and frac == 1.0, f"fração={frac}")
    dias = m108.tabela_dias(T("2024-01-02"), T("2024-07-31"))
    B = m108.queima_manha(ev, dias, E["supply"], E["excluidos"])
    Bv = []
    for d, r in dias.iterrows():
        s = sum(v for b, t, c, v in cad.eventos if t == "queima" and c != cad.cctp_minter
                and r["abre_utc"].timestamp() <= cad.ts(b) < r["fim_manha_utc"].timestamp())
        s17 = cad.oferta(cad.ultimo_antes(int(r["fecha_ant_utc"].timestamp())))
        Bv.append(100 * (s / 1e6) / (s17 / 1e6))
    chk("B do 108 com a leitura = B verdadeiro (sem a ponte CCTP), todos os dias", np.allclose(B.to_numpy(), np.array(Bv), rtol=1e-12, atol=0),
        f"maior diferença={np.nanmax(np.abs(B.to_numpy() - np.array(Bv))):.2e}")
    B_sem_exc = m108.queima_manha(ev, dias, E["supply"], [])
    chk("sem a lista CCTP o B ficaria maior (a exclusão funciona)", (B_sem_exc > B).all())
    r0, itens, det = m108.bateria_T2(dias, ev, E["supply"], E["dev"], E["excluidos"], dev_kraken=E["dev_kraken"], vix=E["vix"], btc=E["btc"])
    cod, rot = m108.le_T2(r0, sanidade_ok=ok_s)
    final = m108.regra_bateria(cod, {**itens, "f": "ok" if ok_s else "falha"})
    chk("ponta a ponta: efeito verdadeiro Δβ > 0 → T2′ «compatível»", cod == "compativel",
        f"n={r0['n']}; reaberturas={r0['n_reab']}; IC90 Δβ=({r0['dbeta_ic90'][0]:.4f}, {r0['dbeta_ic90'][1]:.4f})")
    chk("ponta a ponta: itens (d) e (e) avaliados com VIX, bitcoin e Kraken lidos da quarentena", itens["d"] in ("ok", "contrario")
        and itens["e"] in ("ok", "contrario"), f"itens={itens}; final={final}")

    # --- 3.8 cegueira
    try:
        m111.le_eventos(m111.Q_REAL)
        chk("trava: a leitura recusa a quarentena REAL", False)
    except m111.AberturaProibida:
        chk("trava: a leitura recusa a quarentena REAL sem permissão explícita", True)
    texto_log = "\n".join(log.linhas)
    valores = [str(e[3]) for e in cad.eventos[:200] if e[3] > 10**6] + [str(cad.oferta(cad.finalizado))]
    chk("log do coletor não contém nenhum valor de queima, emissão ou oferta", not any(v in texto_log for v in valores))
    fonte = (RAIZ / "scripts" / "110_COLETA_usdc_queima_emissao_cega.py").read_text(encoding="utf-8")
    chk("código do coletor nunca converte o campo data nem o totalSupply em número",
        'int(lg["data"]' not in fonte and "int(res, 16)" not in fonte and 'int(j["totalSupply' not in fonte)
    sha12 = hashlib.sha256(m108.ESPEC.read_bytes()).hexdigest()
    chk("texto registrado (arquivo 12) intacto: SHA-256 = o travado no 108", sha12 == m108.ESPEC_SHA)
    try:
        m108.main()
        chk("108 continua travado", False)
    except m108.Parada:
        chk("108 continua travado (main para antes de ler dados)", True)


if __name__ == "__main__":
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        print(f"110_TESTE_dados_inventados_coleta_cega_ponta_a_ponta — execução {datetime.now():%Y-%m-%d %H:%M}")
        print("Nenhum dado real lido; nenhuma rede acessada (RPC e HTTP simulados).\n")
        principal()
        n_ok = sum(ok for _, ok in RESULT)
        print(f"\nRESUMO: {n_ok}/{len(RESULT)} testes passaram.")
    texto = buf.getvalue()
    print(texto)
    lp = RAIZ / "scripts" / "logs" / f"110_TESTE_dados_inventados_{datetime.now():%Y%m%d_%H%M}.log"
    lp.write_text(texto, encoding="utf-8")
    print(f"log: {lp.relative_to(RAIZ)}")
    sys.exit(0 if n_ok == len(RESULT) else 1)
