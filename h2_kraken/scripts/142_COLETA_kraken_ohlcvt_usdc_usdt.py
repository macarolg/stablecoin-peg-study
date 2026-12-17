# -*- coding: utf-8 -*-
"""
SCRIPT: 142_COLETA_kraken_ohlcvt_usdc_usdt.py
OBJETIVO: baixar do arquivo histórico público da Kraken só dois arquivos (preços de um minuto de
  USDC/USD e USDT/USD), provar que chegaram íntegros e cortar o período. NÃO calcula nem mostra preço.
HIPÓTESE(S) ATENDIDA(S): H2 (numeração oficial do MAPA_HIPOTESES_H1-H8.md), por meio do script 143.
ENTRADAS:
  - https://assets.kraken.com/marketing/institutions/Kraken_OHLCVT_Full.zip.part00 a part04
    (lidos por trecho; o ZIP é um arquivo só, cortado em cinco partes).
  - a especificação e o estado do Git (scripts/142_FUNCOES_travas_kraken.py).
SAÍDAS (dados/publicos/kraken_ohlcvt_2021_2026/, fora do Git):
  - USDCUSD_1.csv.deflate e USDTUSD_1.csv.deflate (bytes originais, sem alteração)
  - USDCUSD_1.parquet e USDTUSD_1.parquet (colunas time, close, trades; já no período do plano)
  - MANIFESTO_142.json (CRC32, SHA-256, tamanhos, horário, código do OSF e commit)
  - scripts/logs/142_<AAAAMMDD_HHMM>.log
DECISÕES METODOLÓGICAS (fonte: especificação v3, seções 3 e 8):
  - Só dois arquivos (cerca de 89 MB), em vez dos 9,5 GB.
  - Prova de integridade: CRC32 do índice da Kraken + tamanho; SHA-256 próprio para o futuro.
  - Corte do período pelo carimbo de tempo, ANTES de qualquer conta: 01/01/2021 a 31/07/2026 UTC.
    O corte tem um minuto de folga nas pontas, por causa da conferência do carimbo no script 143.
  - Minuto sem negócio não existe no arquivo e não é inventado aqui.
FONTES EXTERNAS: Kraken, «Downloadable historical OHLCVT data» (lida em 16/12/2026). A página não traz
  licença; por isso os preços não são republicados.
DEPENDE DE: 142_FUNCOES_travas_kraken.py, 76_FUNCOES_log_auditoria.py.
COMO EXECUTAR (da raiz):
  python -X utf8 scripts/142_COLETA_kraken_ohlcvt_usdc_usdt.py --indice          (só nomes e tamanhos)
  python -X utf8 scripts/142_COLETA_kraken_ohlcvt_usdc_usdt.py --baixar --osf <código>
TESTES E VALIDAÇÕES: scripts/143_TESTE_dados_inventados_kraken.py (arquivo ZIP inventado e cortado).
USADO EM: Seção 4.2 e Tabela A.1, por meio do script 143.
LIMITAÇÕES DE REPRODUÇÃO: a Kraken pode trocar o arquivo; o manifesto prova qual foi usado.
AMBIENTE: Python 3.13, pandas 3.0.3, requests 2.34.2.
HISTÓRICO:
  - 2026-12-16 — criado, antes de qualquer download.
"""
import argparse
import importlib.util
import io
import json
import struct
import sys
import zlib
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).resolve().parent


def carrega(nome):
    """Carrega outro script como biblioteca (o nome começa com número, então «import» não serve)."""
    s = importlib.util.spec_from_file_location("m" + nome[:3] + str(abs(hash(nome))), AQUI / nome)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


TR = carrega("142_FUNCOES_travas_kraken.py")
BASE_URL = "https://assets.kraken.com/marketing/institutions/Kraken_OHLCVT_Full.zip.part{:02d}"
N_PARTES = 5
ALVOS = ["USDCUSD_1.csv", "USDTUSD_1.csv"]
INICIO, FIM = pd.Timestamp("2021-01-01"), pd.Timestamp("2026-08-01")      # FIM exclusivo


class FonteWeb:
    """Lê trechos das cinco partes como se fossem um arquivo só."""

    def __init__(self):
        import requests
        self.s = requests.Session()
        self.s.headers["User-Agent"] = "pesquisa-academica/1.0"
        self.tam = []
        for i in range(N_PARTES):
            r = self.s.head(BASE_URL.format(i), timeout=60)
            r.raise_for_status()
            self.tam.append(int(r.headers["Content-Length"]))
        self.total = sum(self.tam)

    def trecho(self, ini, n):
        """Devolve n bytes a partir de ini (posição no arquivo inteiro), juntando partes se preciso."""
        out, base = bytearray(), 0
        for i, t in enumerate(self.tam):
            a, b = max(ini, base), min(ini + n, base + t)
            if a < b:
                r = self.s.get(BASE_URL.format(i), headers={"Range": f"bytes={a - base}-{b - base - 1}"}, timeout=600)
                if r.status_code != 206 or len(r.content) != b - a:
                    raise TR.Parada(f"Leitura parcial falhou na parte {i:02d} (status {r.status_code}).")
                out += r.content
            base += t
        return bytes(out)


def le_indice(fonte):
    """Lê só o índice do ZIP (fim do arquivo): nomes, tamanhos, CRC32 e posição de cada CSV."""
    cauda_n = min(70000, fonte.total)
    cauda = fonte.trecho(fonte.total - cauda_n, cauda_n)
    p = cauda.rfind(b"PK\x05\x06")
    if p < 0:
        raise TR.Parada("Índice do ZIP não encontrado.")
    _, _, _, _, n_arq, tam_ind, pos_ind, _ = struct.unpack("<IHHHHIIH", cauda[p:p + 22])
    z = cauda.rfind(b"PK\x06\x06")             # versão de 64 bits do índice, usada em arquivos grandes
    if z >= 0:
        v = struct.unpack("<IQHHIIQQQQ", cauda[z:z + 56])
        n_arq, tam_ind, pos_ind = v[7], v[8], v[9]
    d, q, itens = fonte.trecho(pos_ind, tam_ind), 0, {}
    while q < len(d) and d[q:q + 4] == b"PK\x01\x02":
        c = struct.unpack("<IHHHHHHIIIHHHHHII", d[q:q + 46])
        metodo, crc, comp, desc, nl, el, cl, pos = c[4], c[7], c[8], c[9], c[10], c[11], c[12], c[16]
        nome, extra = d[q + 46:q + 46 + nl].decode(), d[q + 46 + nl:q + 46 + nl + el]
        e = 0
        while e + 4 <= len(extra):             # números que não cabem em 32 bits ficam no campo extra
            h, s = struct.unpack("<HH", extra[e:e + 4])
            if h == 1:
                k = e + 4
                if desc == 0xFFFFFFFF: desc = struct.unpack("<Q", extra[k:k + 8])[0]; k += 8
                if comp == 0xFFFFFFFF: comp = struct.unpack("<Q", extra[k:k + 8])[0]; k += 8
                if pos == 0xFFFFFFFF: pos = struct.unpack("<Q", extra[k:k + 8])[0]
            e += 4 + s
        itens[nome] = {"metodo": metodo, "crc32": crc, "comprimido": comp, "tamanho": desc, "posicao": pos}
        q += 46 + nl + el + cl
    if len(itens) != n_arq:
        raise TR.Parada(f"Índice incompleto: {len(itens)} de {n_arq} arquivos.")
    return itens


def baixa(fonte, nome, info):
    """Traz os bytes comprimidos de UM arquivo, abre e confere tamanho e CRC32 (trava 1)."""
    cab = fonte.trecho(info["posicao"], 30)
    if cab[:4] != b"PK\x03\x04" or info["metodo"] != 8:
        raise TR.Parada(f"{nome}: cabeçalho ou compressão inesperados.")
    nl, el = struct.unpack("<HH", cab[26:30])
    bruto = fonte.trecho(info["posicao"] + 30 + nl + el, info["comprimido"])
    texto = zlib.decompress(bruto, -15)
    if len(texto) != info["tamanho"] or zlib.crc32(texto) != info["crc32"]:
        raise TR.Parada(f"TRAVA 1 FALHOU: {nome} chegou diferente do índice da Kraken.")
    return bruto, texto


def corta_periodo(texto):
    """CSV sem cabeçalho -> tabela com carimbo (UTC), fechamento e número de negócios, no período.
    Efeito nos números: nenhum preço muda; só saem linhas fora de 01/01/2021 a 31/07/2026."""
    d = pd.read_csv(io.BytesIO(texto), header=None, usecols=[0, 4, 6], names=["ts", "o", "h", "l", "close", "v", "trades"])
    d["time"] = pd.to_datetime(d["ts"], unit="s")
    folga = pd.Timedelta(minutes=1)
    d = d[(d["time"] >= INICIO - folga) & (d["time"] < FIM + folga)]
    if d["time"].duplicated().any() or not d["time"].is_monotonic_increasing:
        raise TR.Parada("Carimbos repetidos ou fora de ordem no arquivo da Kraken.")
    if (d["trades"] <= 0).any():
        raise TR.Parada("Há vela sem negócio: o plano supõe que elas não existem no arquivo.")
    return d[["time", "close", "trades"]].reset_index(drop=True)


def main(args=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--indice", action="store_true", help="só nomes e tamanhos; não lê preço")
    ap.add_argument("--baixar", action="store_true")
    ap.add_argument("--osf", default="")
    ap.add_argument("--motivo", default="", help="obrigatório se algum programa mudou depois do registro")
    a = ap.parse_args(args)
    if a.indice == a.baixar:
        ap.error("escolha --indice ou --baixar")
    Log = carrega("76_FUNCOES_log_auditoria.py").Log
    log = Log("142", __file__, "(índice)" if a.indice else "(download)", vars(a), ("pandas", "requests"))
    try:
        aut = TR.confere_autorizacao(a.osf, a.motivo) if a.baixar else None
        if a.baixar and (TR.PASTA / "MANIFESTO_142.json").exists():
            raise TR.Parada("Os arquivos já foram baixados. O script não sobrescreve.")
        fonte = FonteWeb()
        itens = le_indice(fonte)
        log.linha(f"Arquivo da Kraken: {fonte.total} bytes em {N_PARTES} partes; {len(itens)} CSV no índice.")
        faltam = [n for n in ALVOS if n not in itens]
        if faltam:
            raise TR.Parada(f"Par ausente no arquivo da Kraken: {faltam}")
        for n in ALVOS:
            i = itens[n]
            log.linha(f"  {n}: {i['comprimido']} bytes comprimidos; {i['tamanho']} abertos; CRC32 {i['crc32']:08x}")
        if a.indice:
            log.linha("MODO ÍNDICE: nenhum preço foi lido.")
            return 0
        TR.PASTA.mkdir(parents=True, exist_ok=True)
        man = {"autorizacao": aut, "baixado_em_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "partes_bytes": fonte.tam, "arquivos": {}}
        for n in ALVOS:
            bruto, texto = baixa(fonte, n, itens[n])
            p1, p2 = TR.PASTA / f"{n}.deflate", TR.PASTA / n.replace(".csv", ".parquet")
            p1.write_bytes(bruto)
            d = corta_periodo(texto)
            d.to_parquet(p2, index=False)
            log.saida(p1), log.saida(p2)
            man["arquivos"][n] = {**itens[n], "sha256_deflate": TR.sha256(p1), "sha256_parquet": TR.sha256(p2),
                                  "minutos_no_periodo": len(d), "primeiro": str(d["time"].iloc[0]), "ultimo": str(d["time"].iloc[-1])}
            log.linha(f"  {n}: íntegro; {len(d)} minutos no período, de {d['time'].iloc[0]} a {d['time'].iloc[-1]} (sem mostrar preço)")
        pm = TR.PASTA / "MANIFESTO_142.json"
        pm.write_text(json.dumps(man, ensure_ascii=False, indent=2), encoding="utf-8")
        log.saida(pm)
        log.linha("COLETA CONCLUÍDA. Próximo passo: script 143 --travas.")
        return 0
    except TR.Parada as e:
        log.aviso(f"PARADA: {e}")
        return 2
    finally:
        log.gravar()


if __name__ == "__main__":
    sys.exit(main())
