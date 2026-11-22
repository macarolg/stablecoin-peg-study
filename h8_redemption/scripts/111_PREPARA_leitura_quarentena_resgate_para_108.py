# -*- coding: utf-8 -*-
"""
SCRIPT: 111_PREPARA_leitura_quarentena_resgate_para_108.py
OBJETIVO: ler a quarentena da Frente 2 (H8) e entregar ao script 108 EXATAMENTE os objetos que as funções
          dele esperam, sem mudar o 108: eventos (ts, valor, bruto, tipo, contraparte), oferta às 17:00 ET
          (em USDC), oferta no fim de cada dia UTC (em inteiros), lista CCTP, desvios da Kraken, VIX e bitcoin.
HIPÓTESE(S) ATENDIDA(S): H8 — acesso desigual ao resgate no primário (numeração de trabalho do
          04. OBESIAN/MAPA_HIPOTESES_H1-H8.md, ainda a validar com o orientador).
TRAVA DE CEGUEIRA: este é o ÚNICO código que transforma o hexadecimal em número. Ele se recusa a ler a
          quarentena REAL (dados/publicos/_QUARENTENA_RESGATE) a menos que receba `permitir_real=True`, o
          que só deve acontecer na análise única, DEPOIS de a autora anexar o manifesto SHA-256 ao OSF 9vaq4.
          Hoje ele só foi rodado com dados inventados (script 110_TESTE).
ENTRADAS (raiz Q = dados/publicos/_QUARENTENA_RESGATE/, ou uma pasta de teste):
  - Q/eventos/indice_{queima,emissao}.csv e Q/eventos/{queima,emissao}/*.json.gz   (script 110)
  - Q/oferta/retratos_*.jsonl                                                      (script 110)
  - Q/blocos/cabecalhos_*.csv  (só se algum registro vier sem blockTimestamp)        (script 110)
  - Q/kraken/indice_kraken.csv e Q/kraken/paginas/*.json.gz                         (script 113)
  - Q/vix/VIXCLS_*.csv ; Q/btc_bitfinex/indice_btc.csv e Q/btc_bitfinex/paginas/*.json.gz (script 113)
  - documentos/2026-11-19_PLANO_COLETA_DEX_QUARENTENA/LISTA_CCTP_ETHEREUM_CIRCLE_20261120.csv (script 109)
  - scripts/108_ANALISE_h8_resgate_reabertura_T2.py (funções decodifica_todos e desvio_de_velas; importlib)
SAÍDAS: nenhum arquivo. Devolve objetos em memória (função `entrada_108`).
DECISÕES METODOLÓGICAS (com a fonte de cada uma):
  - Decodificação dos registros = função `decodifica_todos` do 108 (mesma regra; nada duplicado). Carimbo de
    tempo = `blockTimestamp` do próprio registro (ou o cabeçalho do bloco, se faltar).
  - Oferta: totalSupply em unidades do contrato (inteiro exato, 10^-6 USDC). Para a variável B e para ln S, o
    108 divide queimas em USDC (bruto/10^6) pela oferta: por isso a série «17ET» é entregue em USDC
    (inteiro/10^6), com índice = carimbo do bloco (UTC), que é < 17:00 ET; `s.loc[:17:00 ET]` pega o retrato
    certo. A série «fimdiaUTC» vai em INTEIROS (sanidade exata, item f), índice = dia UTC (meia-noite).
  - Registros duplicados (mesma transação e posição no bloco) contam uma vez; a contagem de duplicados é
    devolvida para o log da análise.
  - Kraken: negócios → velas de 1 minuto no formato do script 29 (time em ms UTC, close = último preço do
    minuto, volume = soma), só minutos com negócio; depois `desvio_de_velas` do 108 (registro §2).
  - Bitcoin: velas de 1 minuto da Bitfinex; série = fechamento por minuto (índice UTC), como pede
    `controles_d` do 108. VIX: série diária VIXCLS; «.» (dia sem valor no FRED) é descartado.
FONTES EXTERNAS: nenhuma (só arquivos locais).
VARIÁVEIS CRIADAS: nenhuma nova; só muda de formato (hex → inteiro → USDC).
DEPENDE DE: scripts 109, 110 e 113 (coleta) e 112 (manifesto, que tem de vir antes da abertura).
COMO EXECUTAR: não se executa sozinho; é importado pela análise (108) e pelo teste 110_TESTE.
TESTES E VALIDAÇÕES: scripts/110_TESTE_dados_inventados_coleta_cega_ponta_a_ponta.py (confere, com dados
  inventados, que os valores lidos são idênticos aos gerados e que a trava recusa a quarentena real).
USADO EM: análise única do T2′ (script 108), depois do manifesto no OSF.
LIMITAÇÕES DE REPRODUÇÃO: nenhuma além das da coleta.
AMBIENTE: Python 3.13 · pandas 3.0.3 · numpy 2.4.6 (requirements.txt)
HISTÓRICO:
  - 2026-11-20 — criado (Fase 1 da Frente 2, trabalho noturno autorizado pela autora).
"""
import csv
import gzip
import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
Q_REAL = (RAIZ / "dados" / "publicos" / "_QUARENTENA_RESGATE").resolve()
LISTA_CCTP = RAIZ / "documentos" / "2026-11-19_PLANO_COLETA_DEX_QUARENTENA" / "LISTA_CCTP_ETHEREUM_CIRCLE_20261120.csv"
_spec = importlib.util.spec_from_file_location("m108", RAIZ / "scripts" / "108_ANALISE_h8_resgate_reabertura_T2.py")
m108 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m108)


class AberturaProibida(Exception):
    """A quarentena real só pode ser aberta na análise única, depois do manifesto no OSF."""


def _confere_trava(q, permitir_real):
    q = Path(q).resolve()
    if (q == Q_REAL or Q_REAL in q.parents) and not permitir_real:
        raise AberturaProibida("quarentena REAL: leitura recusada (só na análise única, depois do manifesto no OSF)")
    return q


def _ns(ts):
    return pd.Timestamp(ts).as_unit("ns")


# ------------------------------------------------------------------ eventos
def le_eventos(q, permitir_real=False):
    """Todos os registros de emissão e queima → DataFrame do 108 (ts, valor, bruto, tipo, contraparte).
    Devolve (eventos, informações de contagem)."""
    q = _confere_trava(q, permitir_real)
    cab = {}
    for p in (q / "blocos").glob("cabecalhos_*.csv"):
        with open(p, encoding="utf-8") as f:
            for lin in csv.reader(f, delimiter=";"):
                if lin and lin[0].isdigit():
                    cab[int(lin[0])] = int(lin[1])
    logs, ts_bloco, vistos, dup = [], {}, set(), 0
    for tipo in ("emissao", "queima"):
        with open(q / "eventos" / f"indice_{tipo}.csv", encoding="utf-8") as f:
            idx = list(csv.DictReader(f, delimiter=";"))
        for r in idx:
            for lg in json.loads(gzip.decompress((q / "eventos" / tipo / r["arquivo"]).read_bytes()))["result"]:
                chave = (lg["transactionHash"].lower(), int(lg["logIndex"], 16))
                if chave in vistos:
                    dup += 1
                    continue
                vistos.add(chave)
                n = int(lg["blockNumber"], 16)
                t = int(lg["blockTimestamp"], 16) if lg.get("blockTimestamp") else cab[n]
                ts_bloco[n] = _ns(pd.Timestamp(t, unit="s", tz="UTC"))
                logs.append({"topics": lg["topics"], "data": lg["data"], "blockNumber": n})
    ev = m108.decodifica_todos(logs, ts_bloco)
    ev["ts"] = pd.DatetimeIndex(ev["ts"]).as_unit("ns")
    ev = ev.sort_values("ts", kind="stable").reset_index(drop=True)
    return ev, {"registros": len(logs), "duplicados_ignorados": dup}


# ------------------------------------------------------------------ oferta
def _le_retratos(q):
    linhas = []
    for p in sorted((q / "oferta").glob("retratos_*.jsonl")):
        with open(p, encoding="utf-8") as f:
            linhas += [json.loads(l) for l in f if l.strip()]
    return linhas


def le_oferta(q, permitir_real=False):
    """(oferta 17ET em USDC com índice = carimbo do bloco, oferta fim de dia UTC em inteiros com índice = dia)."""
    q = _confere_trava(q, permitir_real)
    r17, rdia = {}, {}
    for j in _le_retratos(q):
        bruto = int(j["totalSupply_hex_cru"], 16)          # inteiro exato, unidade do contrato
        if j["tipo"] == "17ET":
            r17[_ns(pd.Timestamp(j["ts_bloco"], unit="s", tz="UTC"))] = bruto / 1e6   # em USDC
        else:
            rdia[_ns(pd.Timestamp(j["dia"], tz="UTC"))] = bruto
    s17 = pd.Series(r17, dtype=float).sort_index()
    sdia = pd.Series(rdia, dtype=object).sort_index()
    return s17, sdia


def le_excluidos(caminho=LISTA_CCTP):
    with open(caminho, encoding="utf-8") as f:
        return sorted({r["endereco_minusculo"] for r in csv.DictReader(f, delimiter=";")})


# ------------------------------------------------------------------ Kraken, VIX, bitcoin
def velas_kraken(q, permitir_real=False):
    """Negócios crus da Kraken → velas de 1 minuto (time, close, volume), só minutos com negócio."""
    q = _confere_trava(q, permitir_real)
    p_idx = q / "kraken" / "indice_kraken.csv"
    if not p_idx.exists():
        return None
    with open(p_idx, encoding="utf-8") as f:
        idx = list(csv.DictReader(f, delimiter=";"))
    neg = {}
    for r in idx:
        j = json.loads(gzip.decompress((q / "kraken" / "paginas" / r["arquivo"]).read_bytes()))
        for chave, lista in j["result"].items():
            if chave == "last":
                continue
            for t in lista:              # [preço, volume, tempo, lado, tipo, diversos, id do negócio]
                # o mesmo negócio pode vir em duas páginas (sobra do mês seguinte): conta uma vez, pelo id;
                # se a API não trouxer id, a chave é o próprio registro cru (tempo, preço, volume, lado)
                chave_neg = int(t[6]) if len(t) > 6 else (t[2], t[0], t[1], t[3])
                neg[chave_neg] = (float(t[2]), float(t[0]), float(t[1]))
    if not neg:
        return None
    d = pd.DataFrame(list(neg.values()), columns=["t", "preco", "vol"])
    d["time"] = pd.to_datetime(d["t"], unit="s", utc=True).dt.floor("min")
    d = d.sort_values(["t"], kind="stable")
    v = d.groupby("time").agg(close=("preco", "last"), volume=("vol", "sum")).reset_index()
    v["time"] = v["time"].dt.as_unit("ms")
    return v


def le_btc(q, permitir_real=False):
    q = _confere_trava(q, permitir_real)
    p_idx = q / "btc_bitfinex" / "indice_btc.csv"
    if not p_idx.exists():
        return None
    with open(p_idx, encoding="utf-8") as f:
        idx = list(csv.DictReader(f, delimiter=";"))
    s = {}
    for r in idx:
        for c in json.loads(gzip.decompress((q / "btc_bitfinex" / "paginas" / r["arquivo"]).read_bytes())):
            s[int(c[0])] = float(c[2])      # [MTS, OPEN, CLOSE, HIGH, LOW, VOLUME] da Bitfinex
    ser = pd.Series(s).sort_index()
    ser.index = pd.to_datetime(ser.index, unit="ms", utc=True).as_unit("ns")
    return ser


def le_vix(q, permitir_real=False):
    q = _confere_trava(q, permitir_real)
    arqs = sorted((q / "vix").glob("VIXCLS_*.csv"))
    if not arqs:
        return None
    d = pd.read_csv(arqs[-1], na_values=["."])
    col_data = [c for c in d.columns if c.lower() in ("observation_date", "date")][0]
    s = pd.Series(d["VIXCLS"].to_numpy(dtype=float), index=pd.to_datetime(d[col_data])).dropna()
    return s


def entrada_108(q, dev_bitfinex, permitir_real=False):
    """Tudo o que `m108.bateria_T2` e `m108.sanidade_oferta` recebem, num dicionário."""
    ev, info = le_eventos(q, permitir_real)
    s17, sdia = le_oferta(q, permitir_real)
    vk = velas_kraken(q, permitir_real)
    return {"eventos": ev, "supply": s17, "supply_bruto_diario": sdia, "excluidos": le_excluidos(),
            "dev": dev_bitfinex, "dev_kraken": None if vk is None else m108.desvio_de_velas(vk),
            "vix": le_vix(q, permitir_real), "btc": le_btc(q, permitir_real), "info": info}
