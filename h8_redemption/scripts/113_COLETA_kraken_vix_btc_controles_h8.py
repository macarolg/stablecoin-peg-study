# -*- coding: utf-8 -*-
"""
SCRIPT: 113_COLETA_kraken_vix_btc_controles_h8.py
OBJETIVO: coletar as três séries auxiliares que o registro OSF 9vaq4 (Frente 2, H8) promete para a bateria
          do teste T2′: (e) negócios de USDC/USD na Kraken (para minutos de preço de outra corretora);
          (d) VIX diário (FRED, série VIXCLS); (d) bitcoin em dólar, velas de 1 minuto da Bitfinex.
HIPÓTESE(S) ATENDIDA(S): H8 — acesso desigual ao resgate no primário (numeração de trabalho do
          04. OBESIAN/MAPA_HIPOTESES_H1-H8.md, ainda a validar com o orientador). Este script só coleta.
ESPECIFICAÇÃO: documentos/2026-11-19_PLANO_COLETA_DEX_QUARENTENA/12_OSF_FRENTE2_RESGATE_TEXTO_PARA_REGISTRO_PT.md,
  §2 («Kraken (bateria e): minutos a coletar pela API pública; se não houver histórico de minutos para o
  período, o item (e) é não avaliável»; «Controles do item (d): VIX (série VIXCLS do FRED) e preço do bitcoin
  em dólar (API pública da Bitfinex), a coletar»).
ENTRADAS: nenhuma local; APIs públicas (ver FONTES EXTERNAS).
SAÍDAS (raiz Q = dados/publicos/_QUARENTENA_RESGATE/):
  - Q/kraken/paginas/<AAAAMM>_<NNNNN>.json.gz   resposta CRUA de cada chamada (gzip)
  - Q/kraken/indice_kraken.csv                  mês, página, since pedido, last devolvido, nº de negócios,
                                                 primeiro e último carimbo de tempo, SHA-256
  - Q/kraken/meses_concluidos.csv               meses terminados
  - Q/btc_bitfinex/paginas/<AAAAMM>_<NNNNN>.json.gz ; Q/btc_bitfinex/indice_btc.csv ; meses_concluidos.csv
  - Q/vix/VIXCLS_<AAAAMMDD_HHMMSS>.csv          arquivo CSV cru do FRED
  - scripts/logs/113_<fonte>_<AAAAMMDD_HHMM>.log  (só contagens, períodos e hashes; nenhum preço)
DECISÕES METODOLÓGICAS (com a fonte de cada uma):
  - Kraken: o endpoint de velas (OHLC) devolve só as 720 velas mais recentes, então NÃO há histórico de minutos
    pronto; o endpoint público de negócios (Trades) tem o histórico completo, e as velas de 1 minuto são
    montadas a partir dele na leitura (script 111), como já se fez nos scripts 26 e 83 (que coletaram negócios
    de USDC/USD da Kraken em 2022, 2023 e 2025 — prova, por metadado do próprio repositório, de que o histórico
    existe). Par USDCUSD. Período 01/11/2021 a 31/07/2026 (a base de 28 dias do primeiro dia começa em
    02/11/2021; registro §3). Pausa de 1,1 s entre chamadas (limite público da Kraken); em «rate limit» espera
    15, 30, 60, 120 e 240 s.
  - Bitfinex: candles trade:1m:tBTCUSD/hist, 10.000 por chamada, ordem crescente; pausa de 2,1 s (limite de
    30 chamadas por minuto). Mesmo período. Velas só existem em minutos com negócio.
  - VIX: um arquivo CSV do FRED (fredgraph.csv?id=VIXCLS), de 01/10/2021 a 31/07/2026; «.» = dia sem valor.
  - Retomável por mês; arquivos nunca sobrescritos; nenhum preço é impresso, resumido ou plotado aqui.
FONTES EXTERNAS: api.kraken.com/0/public/Trades (pública, sem chave); api-pub.bitfinex.com/v2/candles (pública);
  fred.stlouisfed.org (série VIXCLS, domínio público do Cboe via FRED). Uso acadêmico.
VARIÁVEIS CRIADAS: nenhuma (só arquivos crus).
EQUAÇÃO ESTIMADA: nenhuma.
DEPENDE DE: nada.
COMO EXECUTAR:
  python -X utf8 .\\scripts\\113_COLETA_kraken_vix_btc_controles_h8.py vix
  python -X utf8 .\\scripts\\113_COLETA_kraken_vix_btc_controles_h8.py btc --parar-as 08:30
  python -X utf8 .\\scripts\\113_COLETA_kraken_vix_btc_controles_h8.py kraken --parar-as 08:30
TESTES E VALIDAÇÕES: scripts/110_TESTE_dados_inventados_coleta_cega_ponta_a_ponta.py (HTTP simulado).
USADO EM: script 111 (leitura) → script 108, itens (d) e (e) da bateria.
LIMITAÇÕES DE REPRODUÇÃO: APIs públicas podem mudar; os arquivos crus ficam com SHA-256 no manifesto (112).
AMBIENTE: Python 3.13 · requests 2.34.2 · pandas 3.0.3 (requirements.txt)
HISTÓRICO:
  - 2026-11-20 — criado (Fase 1 da Frente 2, trabalho noturno autorizado pela autora).
  - 2026-11-20 — opção --pausa (a Kraken tem muito mais negócios do que o previsto; com a resposta da API levando
    cerca de 1,2 s, uma pausa de 0,2 s mantém o ritmo abaixo de 1 chamada por segundo). Nada mais mudou.
"""
import argparse
import csv
import gzip
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

RAIZ = Path(__file__).resolve().parents[1]
Q_REL = Path("dados") / "publicos" / "_QUARENTENA_RESGATE"
INI, FIM = pd.Timestamp("2021-11-01", tz="UTC"), pd.Timestamp("2026-08-01", tz="UTC")   # fim exclusivo
URL_KRAKEN = "https://api.kraken.com/0/public/Trades"
PAR_KRAKEN = "USDCUSD"
URL_BTC = "https://api-pub.bitfinex.com/v2/candles/trade:1m:tBTCUSD/hist"
URL_VIX = "https://fred.stlouisfed.org/graph/fredgraph.csv"
PAUSA_KRAKEN, PAUSA_BTC = 1.1, 2.1
ESPERAS = (15, 30, 60, 120, 240)


class Parada(Exception):
    pass


def http_get_real(url, params):
    r = requests.get(url, params=params, timeout=120, headers={"User-Agent": "pesquisa-academica/1.0"})
    return r.status_code, r.content


def sha(b):
    return hashlib.sha256(b).hexdigest()


def passou_da_hora(parar_as):
    if not parar_as:
        return False
    h, m = map(int, parar_as.split(":"))
    n = datetime.now()
    return (n.hour, n.minute) >= (h, m)


def meses(ini=INI, fim=FIM):
    return list(pd.date_range(ini, fim, freq="MS", inclusive="left"))


class Log:
    def __init__(self, raiz_log, nome):
        self.p = raiz_log / f"{nome}_{datetime.now():%Y%m%d_%H%M}.log"
        self.p.parent.mkdir(parents=True, exist_ok=True)

    def __call__(self, txt):
        lin = f"[{datetime.now():%H:%M:%S}] {txt}"
        print(lin, flush=True)
        with open(self.p, "a", encoding="utf-8") as f:
            f.write(lin + "\n")


def _grava(p, b):
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_bytes(b)
    tmp.replace(p)


def _indice(p, campos):
    p.parent.mkdir(parents=True, exist_ok=True)
    novo = not p.exists()
    f = open(p, "a", newline="", encoding="utf-8")
    w = csv.DictWriter(f, fieldnames=campos, delimiter=";")
    if novo:
        w.writeheader()
    return f, w


def _le_csv(p):
    if not p.exists():
        return []
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter=";"))


# ============================================================ KRAKEN (negócios)
CAMPOS_K = ["mes", "pagina", "since_pedido", "last_devolvido", "n_negocios", "t_min_unix", "t_max_unix",
            "arquivo", "bytes_gz", "sha256_gz", "hora_utc"]


def coleta_kraken(q, log, http_get=http_get_real, pausa=PAUSA_KRAKEN, parar_as=None, ini=INI, fim=FIM, esperas=ESPERAS):
    """Para cada mês: pagina os negócios a partir do 1º dia do mês até passar do fim do mês. A paginação usa o
    campo `last` (nanossegundos) que a própria Kraken devolve. Só o carimbo de tempo é lido (para saber onde
    parar); preço e volume ficam crus no arquivo."""
    base = q / "kraken"
    feitos = {r["mes"] for r in _le_csv(base / "meses_concluidos.csv")}
    idx_ant = _le_csv(base / "indice_kraken.csv")
    fi, wi = _indice(base / "indice_kraken.csv", CAMPOS_K)
    fm, wm = _indice(base / "meses_concluidos.csv", ["mes", "paginas", "negocios", "hora_utc"])
    try:
        for m in meses(ini, fim):
            rot = f"{m:%Y%m}"
            if rot in feitos:
                continue
            m_fim = min(m + pd.offsets.MonthBegin(1), fim)
            anteriores = [r for r in idx_ant if r["mes"] == rot]
            pag = len(anteriores)
            since = int(anteriores[-1]["last_devolvido"]) if anteriores else int(m.timestamp() * 1e9)
            n_neg = sum(int(r["n_negocios"]) for r in anteriores)
            while True:
                if passou_da_hora(parar_as):
                    log(f"kraken: horário-limite; parado em {rot}, página {pag} (retomável)")
                    raise Parada("horário-limite")
                for espera in (0, *esperas):
                    if espera:
                        time.sleep(espera)
                    st, cru = http_get(URL_KRAKEN, {"pair": PAR_KRAKEN, "since": str(since), "count": 1000})
                    j = json.loads(cru) if st == 200 else {"error": [f"HTTP {st}"]}
                    if not j.get("error"):
                        break
                    if not any(("Rate" in e or "Too many" in e or "HTTP" in e) for e in j["error"]):
                        raise Parada(f"kraken: erro da API {j['error']}")
                else:
                    raise Parada("kraken: limite de taxa persistente")
                res = j["result"]
                lista = [v for k, v in res.items() if k != "last"][0]
                last = int(res["last"])
                tempos = [float(t[2]) for t in lista]
                gz = gzip.compress(cru, mtime=0)
                nome = f"{rot}_{pag:05d}.json.gz"
                _grava(base / "paginas" / nome, gz)
                wi.writerow({"mes": rot, "pagina": pag, "since_pedido": since, "last_devolvido": last,
                             "n_negocios": len(lista), "t_min_unix": min(tempos) if tempos else "",
                             "t_max_unix": max(tempos) if tempos else "", "arquivo": nome, "bytes_gz": len(gz),
                             "sha256_gz": sha(gz), "hora_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})
                fi.flush()
                pag += 1
                n_neg += len(lista)
                if pag % 200 == 0:
                    log(f"kraken {rot}: {pag} páginas, {n_neg} negócios até agora")
                time.sleep(pausa)
                if not lista or last <= since or max(tempos) >= m_fim.timestamp():
                    break
                since = last
            wm.writerow({"mes": rot, "paginas": pag, "negocios": n_neg,
                         "hora_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})
            fm.flush()
            log(f"kraken {rot}: concluído — {pag} páginas, {n_neg} negócios (contagem bruta, inclui sobra do mês seguinte)")
    finally:
        fi.close()
        fm.close()


# ============================================================ BITFINEX (bitcoin, velas de 1 minuto)
CAMPOS_B = ["mes", "pagina", "start_ms", "end_ms", "n_velas", "mts_min", "mts_max", "arquivo", "bytes_gz", "sha256_gz", "hora_utc"]


def coleta_btc(q, log, http_get=http_get_real, pausa=PAUSA_BTC, parar_as=None, ini=INI, fim=FIM, esperas=ESPERAS):
    base = q / "btc_bitfinex"
    feitos = {r["mes"] for r in _le_csv(base / "meses_concluidos.csv")}
    fi, wi = _indice(base / "indice_btc.csv", CAMPOS_B)
    fm, wm = _indice(base / "meses_concluidos.csv", ["mes", "paginas", "velas", "hora_utc"])
    try:
        for m in meses(ini, fim):
            rot = f"{m:%Y%m}"
            if rot in feitos:
                continue
            for p in (base / "paginas").glob(f"{rot}_*.json.gz"):     # mês incompleto: refaz do zero
                p.unlink()
            start, end = int(m.timestamp() * 1000), int(min(m + pd.offsets.MonthBegin(1), fim).timestamp() * 1000) - 1
            pag, n = 0, 0
            while True:
                if passou_da_hora(parar_as):
                    log(f"btc: horário-limite; parado em {rot} (o mês será refeito)")
                    raise Parada("horário-limite")
                for espera in (0, *esperas):
                    if espera:
                        time.sleep(espera)
                    st, cru = http_get(URL_BTC, {"start": start, "end": end, "limit": 10000, "sort": 1})
                    if st == 200:
                        break
                else:
                    raise Parada("btc: falha persistente")
                velas = json.loads(cru)
                gz = gzip.compress(cru, mtime=0)
                nome = f"{rot}_{pag:05d}.json.gz"
                _grava(base / "paginas" / nome, gz)
                mts = [int(c[0]) for c in velas]
                wi.writerow({"mes": rot, "pagina": pag, "start_ms": start, "end_ms": end, "n_velas": len(velas),
                             "mts_min": min(mts) if mts else "", "mts_max": max(mts) if mts else "", "arquivo": nome,
                             "bytes_gz": len(gz), "sha256_gz": sha(gz),
                             "hora_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})
                fi.flush()
                pag += 1
                n += len(velas)
                time.sleep(pausa)
                if len(velas) < 10000:
                    break
                start = max(mts) + 1
            wm.writerow({"mes": rot, "paginas": pag, "velas": n,
                         "hora_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})
            fm.flush()
            log(f"btc {rot}: {pag} páginas, {n} velas")
    finally:
        fi.close()
        fm.close()


# ============================================================ FRED (VIX)
def coleta_vix(q, log, http_get=http_get_real):
    st, cru = http_get(URL_VIX, {"id": "VIXCLS", "cosd": "2021-10-01", "coed": "2026-07-31"})
    if st != 200:
        raise Parada(f"vix: HTTP {st}")
    p = q / "vix" / f"VIXCLS_{datetime.now(timezone.utc):%Y%m%d_%H%M%S}.csv"
    _grava(p, cru)
    n_linhas = cru.count(b"\n")
    log(f"vix: {p.relative_to(q).as_posix()} — {len(cru)} bytes, {n_linhas} linhas, SHA-256 {sha(cru)}")
    return p


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("fonte", choices=["kraken", "btc", "vix"])
    ap.add_argument("--parar-as", default=None)
    ap.add_argument("--pausa", type=float, default=None, help="segundos entre chamadas (padrão: 1,1 Kraken; 2,1 Bitfinex)")
    a = ap.parse_args(argv)
    q = RAIZ / Q_REL
    log = Log(RAIZ / "scripts" / "logs", f"113_{a.fonte}")
    log(f"SCRIPT 113 — fonte {a.fonte}; quarentena {Q_REL.as_posix()}; nenhum preço é exibido")
    try:
        if a.fonte == "kraken":
            coleta_kraken(q, log, parar_as=a.parar_as, pausa=PAUSA_KRAKEN if a.pausa is None else a.pausa)
        elif a.fonte == "btc":
            coleta_btc(q, log, parar_as=a.parar_as)
        else:
            coleta_vix(q, log)
    except Parada as e:
        log(f"PARADA CONTROLADA: {e}")
        return 3
    log("fim sem erros.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
