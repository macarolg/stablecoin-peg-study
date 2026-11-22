# -*- coding: utf-8 -*-
"""
SCRIPT: 110_COLETA_usdc_queima_emissao_cega.py
OBJETIVO: coletar, SEM OLHAR, os dados da blockchain que o teste T2′ (Frente 2, H8) vai usar: os registros
          crus de emissão e queima do USDC na Ethereum, os dois retratos diários da oferta (totalSupply) e o
          carimbo de tempo dos blocos. Grava tudo em hexadecimal, sem decodificar, numa quarentena própria.
HIPÓTESE(S) ATENDIDA(S): H8 — acesso desigual ao resgate no primário (numeração de trabalho do
          04. OBESIAN/MAPA_HIPOTESES_H1-H8.md, ainda a validar com o orientador). Este script só coleta.
ESPECIFICAÇÃO (fonte de TODAS as decisões): registro OSF osf.io/9vaq4, texto em
  documentos/2026-11-19_PLANO_COLETA_DEX_QUARENTENA/12_OSF_FRENTE2_RESGATE_TEXTO_PARA_REGISTRO_PT.md (§2 e §5).
ENTRADAS:
  - scripts/108_ANALISE_h8_resgate_reabertura_T2.py (só as funções de calendário; carregado por importlib,
    sem edição e sem rodar a análise)
  - RPC públicos (ver FONTES EXTERNAS)
SAÍDAS (raiz Q = dados/publicos/_QUARENTENA_RESGATE/; nada fora dela, salvo o log):
  - Q/eventos/<tipo>/<blocoini>_<blocofim>.json.gz   resposta CRUA do eth_getLogs, byte a byte (gzip)
  - Q/eventos/indice_<tipo>.csv                     uma linha por arquivo: blocos, contagens, SHA-256
  - Q/eventos/estado_eventos.json                    blocos inicial e final do período (sem valores)
  - Q/oferta/retratos_<tipo>_<anos>.jsonl            um retrato por linha: alvo, bloco, carimbos, totalSupply
                                                     em HEXADECIMAL cru (nunca convertido em número aqui)
  - Q/blocos/cabecalhos_<papel>.csv                 número do bloco;carimbo de tempo (cache da busca)
  - Q/conferencia/conferencia_<carimbo>.csv         conferência com a 2ª fonte: SÓ contagens e iguais/diferentes
  - scripts/logs/110_<etapa>_<AAAAMMDD_HHMM>.log      só contagens, blocos, lacunas e hashes
  tipo de evento: «emissao» (Transfer com origem = endereço zero) e «queima» (Transfer com destino = zero).
  tipo de retrato: «17ET» (último bloco antes das 17:00 de Nova York de cada dia útil do Fed) e «fimdiaUTC»
  (último bloco de cada dia UTC).
DECISÕES METODOLÓGICAS (com a fonte de cada uma):
  - Contrato USDC 0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48; evento Transfer (tópico keccak padrão ERC-20);
    filtro pelo endereço zero no tópico 1 (emissão) ou 2 (queima) (registro §2).
  - Período dos eventos: blocos com carimbo em [01/12/2021 00:00 UTC; 01/08/2026 00:00 UTC), isto é, os dias
    UTC de 01/12/2021 a 31/07/2026 inclusive (registro §1: «de 01/12/2021 a 31/07/2026»). Assim o item (f)
    (sanidade) usa dias UTC completos.
  - Retratos da oferta (registro §2): «17ET» para cada dia útil do Fed de 30/11/2021 (dia útil anterior a
    01/12/2021, denominador do primeiro dia) a 31/07/2026; «fimdiaUTC» para cada dia UTC de 30/11/2021 a
    31/07/2026 (o 30/11 dá a oferta de partida da sanidade). «Último bloco antes de T» = maior número de bloco
    com carimbo < T; o totalSupply lido NESSE bloco é a oferta depois dele, isto é, vigente em T.
  - Calendário do Fed = funções do script 108 (mesma fonte da análise; nada duplicado).
  - Cegueira (registro §2, «Quarentena»): o campo `data` (onde está o valor) e o resultado do totalSupply NUNCA
    são convertidos em número, impressos, resumidos ou plotados. O script confere só estrutura (endereço,
    tópicos, número do bloco, presença do carimbo de tempo) e conta registros.
  - Provedores (registro §2): primário gateway.tenderly.co/public/mainnet (aceita até 20.000 registros por
    consulta e devolve `blockTimestamp` em cada registro); reserva eth.drpc.org (no plano grátis, só 100
    blocos por consulta de registros: usada para cabeçalhos, eth_call e para a conferência por amostra).
  - Consulta adaptativa: começa com 20.000 blocos; se o provedor recusar por excesso de registros, divide o
    intervalo; se vier com poucos registros, dobra o intervalo (máximo 200.000 blocos). Não muda dado nenhum,
    só o tamanho das consultas.
  - Retomável: o índice CSV é a memória do que já foi feito; arquivo sem linha no índice (queda no meio) vai
    para `_orfaos/` e o intervalo é baixado de novo. Novas tentativas com pausa crescente (2 a 60 s).
  - Conferência em duas fontes (registro §2: «contagens conferidas»): amostra FIXADA PELA SEMENTE 20261120 de
    150 janelas de 100 blocos; em cada janela, os registros da reserva (drpc) são comparados aos da coleta
    pela identidade (transação, posição no bloco e SHA-256 de tópicos+data) — sem decodificar. Também confere
    o carimbo de tempo de 200 blocos com eventos e o totalSupply cru de 40 retratos (igualdade de texto).
    Terceira fonte: as mesmas 60 primeiras janelas do sorteio no Blockscout (API pública compatível com a do
    Etherscan, sem chave), também registro a registro (etapa `conferencia_blockscout`).
FONTES EXTERNAS: RPC públicos sem chave (Tenderly gateway; dRPC), dados públicos da blockchain Ethereum.
VARIÁVEIS CRIADAS: nenhuma (só arquivos crus e contagens).
EQUAÇÃO ESTIMADA: nenhuma.
DEPENDE DE: script 109 (lista CCTP gravada antes; este script não a usa, mas ela precisa existir antes).
COMO EXECUTAR (da raiz; cada etapa é retomável):
  python -X utf8 .\\scripts\\110_COLETA_usdc_queima_emissao_cega.py eventos --parar-as 08:30
  python -X utf8 .\\scripts\\110_COLETA_usdc_queima_emissao_cega.py oferta --anos 2021,2022 --parar-as 08:30
  python -X utf8 .\\scripts\\110_COLETA_usdc_queima_emissao_cega.py conferencia
  python -X utf8 .\\scripts\\110_COLETA_usdc_queima_emissao_cega.py conferencia_blockscout
  python -X utf8 .\\scripts\\110_COLETA_usdc_queima_emissao_cega.py situacao
TESTES E VALIDAÇÕES: scripts/110_TESTE_dados_inventados_coleta_cega_ponta_a_ponta.py (RPC simulado →
  quarentena → manifesto → leitura → script 108); log em scripts/logs/110_TESTE_*.log.
USADO EM: script 111 (leitura) → script 108 (análise única, só depois do manifesto anexado ao OSF).
LIMITAÇÕES DE REPRODUÇÃO: RPC público pode mudar limites; o conteúdo da blockchain é imutável (blocos
  finalizados), então nova coleta deve dar os mesmos bytes de registros (a ordem do JSON pode variar).
AMBIENTE: Python 3.13 · requests 2.34.2 · pandas 3.0.3 (requirements.txt)
HISTÓRICO:
  - 2026-11-20 — criado (Fase 1 da Frente 2, trabalho noturno autorizado pela autora).
  - 2026-11-20 — acrescentada a etapa `conferencia_blockscout` (o texto registrado cita Blockscout ou Etherscan
    para conferir contagens) e o sorteio das janelas virou a função `janelas_conferencia` (mesmo sorteio, mesma
    semente). Testado com dados inventados antes do uso real; nenhuma outra etapa mudou.
  - 2026-11-20 — o Blockscout sem chave aceita só 10 chamadas por vez (x-ratelimit-limit: 10; HTTP 429): a
    etapa passou a rodar em fatias (--pular, --quantas), numa ordem embaralhada por semente fixa, e grava o que
    comparou se for barrada. Testado de novo com dados inventados antes do uso real.
  - 2026-11-20 — o filtro por tópico da API do Blockscout devolveu vazio para o USDC (rodada de 05:02: 0 registros
    onde a coleta tem 126; falha da ferramenta, não divergência); a etapa passou a pedir endereço + Transfer e a
    separar emissão/queima pelos tópicos localmente. Testado de novo com dados inventados antes do uso real.
"""
import argparse
import bisect
import csv
import gzip
import hashlib
import importlib.util
import json
import random
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

RAIZ = Path(__file__).resolve().parents[1]
Q_REL = Path("dados") / "publicos" / "_QUARENTENA_RESGATE"
_spec = importlib.util.spec_from_file_location("m108", RAIZ / "scripts" / "108_ANALISE_h8_resgate_reabertura_T2.py")
m108 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m108)

USDC = "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"
TOPICO_TRANSFER = m108.TOPICO_TRANSFER
ZERO32 = "0x" + "0" * 64
SELETOR_TOTALSUPPLY = "0x18160ddd"          # totalSupply() — padrão ERC-20
INI_EVENTOS = pd.Timestamp("2021-12-01", tz="UTC")
FIM_EVENTOS = pd.Timestamp("2026-08-01", tz="UTC")          # exclusivo
DIA_RETRATO_INI, DIA_RETRATO_FIM = pd.Timestamp("2021-11-30"), pd.Timestamp("2026-07-31")
BLOCO_PISO = 13_000_000          # bloco de agosto de 2021: com certeza antes de 30/11/2021
PROVEDORES = {"tenderly": "https://gateway.tenderly.co/public/mainnet", "drpc": "https://eth.drpc.org"}
SPAN_INICIAL, SPAN_MAX, SPAN_MIN = 20_000, 200_000, 1
SEMENTE_CONFERENCIA = 20261120
TIPOS = {"emissao": [TOPICO_TRANSFER, ZERO32], "queima": [TOPICO_TRANSFER, None, ZERO32]}


class ErroRPC(Exception):
    """Erro devolvido pelo provedor (não é falha de rede): por exemplo, «mais de 20.000 resultados»."""
    def __init__(self, codigo, mensagem, dado=None):
        super().__init__(f"{codigo}: {mensagem} {dado or ''}")
        self.codigo, self.mensagem, self.dado = codigo, mensagem, dado


class Parada(Exception):
    """Parada controlada (horário-limite ou falha persistente); o estado fica salvo para retomar."""


# ============================================================ 1. CLIENTE RPC (rede real)
class ClienteRPC:
    """Fala com um provedor por JSON-RPC (o protocolo dos nós Ethereum). Devolve o resultado E os bytes crus
    da resposta (para gravar exatamente o que veio). Tenta de novo, com pausa crescente, em falha de rede,
    limite de taxa (HTTP 429 ou código −32005) e erro de servidor. Erro de conteúdo (ex.: excesso de
    registros) sobe na hora como ErroRPC, para o chamador dividir o intervalo."""
    PAUSAS = (2, 4, 8, 16, 32, 60)

    def __init__(self, nome, url):
        self.nome, self.url, self.sessao, self.n = nome, url, requests.Session(), 0

    def chama(self, metodo, params):
        corpo = {"jsonrpc": "2.0", "id": 1, "method": metodo, "params": params}
        ultimo = None
        for pausa in (0, *self.PAUSAS):
            if pausa:
                time.sleep(pausa)
            try:
                self.n += 1
                r = self.sessao.post(self.url, json=corpo, timeout=120,
                                     headers={"User-Agent": "pesquisa-academica/1.0"})
                if r.status_code == 429 or r.status_code >= 500:
                    ultimo = f"HTTP {r.status_code}"
                    continue
                j = r.json()
                if "error" in j:
                    e = j["error"]
                    if e.get("code") in (-32005, 429) or "rate" in str(e.get("message", "")).lower():
                        ultimo = f"limite de taxa {e.get('code')}"
                        continue
                    raise ErroRPC(e.get("code"), e.get("message"), e.get("data"))
                return j["result"], r.content
            except ErroRPC:
                raise
            except (requests.RequestException, ValueError, KeyError) as ex:
                ultimo = type(ex).__name__
        raise Parada(f"{self.nome}: falha persistente em {metodo} ({ultimo})")


def com_reserva(clientes, metodo, params):
    """Tenta cada provedor na ordem dada; usado para cabeçalhos e eth_call (que os dois aceitam)."""
    erro = None
    for c in clientes:
        try:
            return c.chama(metodo, params)
        except (Parada, ErroRPC) as e:
            erro = e
    raise Parada(f"todos os provedores falharam em {metodo}: {erro}")


# ============================================================ 2. BUSCA DE BLOCO POR HORÁRIO
class Blocos:
    """Acha o «último bloco antes de T» lendo só cabeçalhos (número e carimbo de tempo; nenhum valor).
    Guarda um cache em CSV para não repetir chamadas e para a busca ficar retomável."""

    def __init__(self, clientes, arquivo_cache):
        self.clientes, self.arq = clientes, Path(arquivo_cache)
        self.ts_de = {}
        if self.arq.exists():
            with open(self.arq, encoding="utf-8") as f:
                for lin in csv.reader(f, delimiter=";"):
                    if lin and lin[0].isdigit():
                        self.ts_de[int(lin[0])] = int(lin[1])
        self.ordem = sorted(self.ts_de)
        self.arq.parent.mkdir(parents=True, exist_ok=True)
        novo = not self.arq.exists()
        self.f = open(self.arq, "a", newline="", encoding="utf-8")
        if novo:
            self.f.write("bloco;timestamp_unix\n")

    def ts(self, n):
        if n not in self.ts_de:
            res, _ = com_reserva(self.clientes, "eth_getBlockByNumber", [hex(n), False])
            if res is None:
                raise Parada(f"bloco {n} não existe no provedor")
            self.ts_de[n] = int(res["timestamp"], 16)
            bisect.insort(self.ordem, n)
            self.f.write(f"{n};{self.ts_de[n]}\n")
            self.f.flush()
        return self.ts_de[n]

    def finalizado(self):
        res, _ = com_reserva(self.clientes, "eth_getBlockByNumber", ["finalized", False])
        n = int(res["number"], 16)
        self.ts_de.setdefault(n, int(res["timestamp"], 16))
        if n not in self.ordem:
            bisect.insort(self.ordem, n)
        return n

    def antes_de(self, T):
        """Maior bloco com carimbo < T (T em segundos Unix). Busca por interpolação: estima o bloco pela
        velocidade média entre dois blocos conhecidos, confere o cabeçalho e aperta o intervalo; depois do
        «Merge» (09/2022) cada bloco leva ≥ 12 s, então «pular (T − t)/12 blocos à frente» já passa de T."""
        lo = hi = None
        i = bisect.bisect_left(self.ordem, 0)
        for n in self.ordem:                       # vizinhos conhecidos (cache)
            if self.ts_de[n] < T:
                lo = n
            elif hi is None:
                hi = n
                break
        if lo is None:
            lo = BLOCO_PISO
            if self.ts(lo) >= T:
                raise Parada("alvo anterior ao bloco-piso")
        if hi is None:
            hi = self.finalizado()
            if self.ts(hi) < T:
                raise Parada("alvo depois do último bloco finalizado")
        passos = 0
        while hi - lo > 1:
            passos += 1
            if passos > 60:
                raise Parada("busca de bloco não convergiu")
            tl, th = self.ts(lo), self.ts(hi)
            if passos % 4 == 0:                    # salvaguarda: bissecção pura de vez em quando
                g = (lo + hi) // 2
            else:
                g = lo + int((T - tl) * (hi - lo) / max(th - tl, 1))
            g = min(max(g, lo + 1), hi - 1)
            tg = self.ts(g)
            if tg < T:
                lo = g
                g2 = g + (T - tg) // 12 + 1        # salto que, depois do Merge, já passa de T
                if g2 < hi:
                    if self.ts(g2) >= T:
                        hi = g2
                    else:
                        lo = g2
            else:
                hi = g
                g2 = g - (tg - T) // 12 - 1
                if g2 > lo:
                    if self.ts(g2) < T:
                        lo = g2
                    else:
                        hi = g2
        return lo

    def fecha(self):
        self.f.close()


# ============================================================ 3. UTILIDADES DE ARQUIVO
def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_arquivo(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def grava_atomico(caminho, conteudo_bytes):
    """Grava num arquivo temporário e renomeia: se o computador cair no meio, não fica arquivo pela metade."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    tmp = caminho.with_suffix(caminho.suffix + ".tmp")
    tmp.write_bytes(conteudo_bytes)
    tmp.replace(caminho)


def agora_utc():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def passou_da_hora(parar_as):
    """`parar_as` = 'HH:MM' no horário local do computador (Brasília). None = sem limite."""
    if not parar_as:
        return False
    h, m = map(int, parar_as.split(":"))
    agora = datetime.now()
    return (agora.hour, agora.minute) >= (h, m)


class Log:
    """Log da REGRA §3: só contagens, blocos, lacunas e hashes. Nunca recebe valores."""
    def __init__(self, raiz_log, nome):
        self.p = raiz_log / f"{nome}_{datetime.now():%Y%m%d_%H%M}.log"
        self.p.parent.mkdir(parents=True, exist_ok=True)
        self.linhas = []

    def __call__(self, txt):
        lin = f"[{datetime.now():%H:%M:%S}] {txt}"
        self.linhas.append(lin)
        print(lin, flush=True)
        with open(self.p, "a", encoding="utf-8") as f:
            f.write(lin + "\n")


# ============================================================ 4. ETAPA EVENTOS
CAMPOS_INDICE = ["tipo", "bloco_ini", "bloco_fim", "n_logs", "n_blocos_distintos", "n_sem_timestamp", "n_removed",
                 "n_estrutura_errada", "arquivo", "bytes_gz", "sha256_gz", "provedor", "hora_utc"]


def le_indice(q, tipo):
    p = q / "eventos" / f"indice_{tipo}.csv"
    if not p.exists():
        return []
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter=";"))


def confere_estrutura(logs, tipo, a, b):
    """Confere SÓ a estrutura de cada registro (sem tocar no campo `data`, onde está o valor): contrato
    certo, tópico Transfer, endereço zero na posição do tipo, bloco dentro do intervalo pedido."""
    erradas = sem_ts = removidos = 0
    blocos = set()
    for lg in logs:
        t = [x.lower() for x in lg["topics"]]
        n = int(lg["blockNumber"], 16)
        ok = (lg["address"].lower() == USDC.lower() and len(t) == 3 and t[0] == TOPICO_TRANSFER and a <= n <= b
              and ((tipo == "emissao" and t[1] == ZERO32) or (tipo == "queima" and t[2] == ZERO32)))
        erradas += not ok
        sem_ts += "blockTimestamp" not in lg
        removidos += bool(lg.get("removed", False))
        blocos.add(n)
    return erradas, sem_ts, removidos, len(blocos)


def baixa_intervalo(cliente, tipo, a, b):
    """Um eth_getLogs no provedor primário. Devolve (lista de registros, bytes crus) ou ErroRPC."""
    filtro = {"address": USDC, "topics": TIPOS[tipo], "fromBlock": hex(a), "toBlock": hex(b)}
    res, cru = cliente.chama("eth_getLogs", [filtro])
    return res, cru


def executa_eventos(q, clientes, log, ini=INI_EVENTOS, fim=FIM_EVENTOS, parar_as=None, tipos=("queima", "emissao")):
    """Baixa, por intervalos de blocos, os registros de emissão e de queima do período. Retomável."""
    blocos = Blocos(clientes, q / "blocos" / "cabecalhos_eventos.csv")
    est_p = q / "eventos" / "estado_eventos.json"
    if est_p.exists():
        est = json.loads(est_p.read_text(encoding="utf-8"))
    else:
        b_ini = blocos.antes_de(int(ini.timestamp())) + 1
        b_fim = blocos.antes_de(int(fim.timestamp()))
        fin = blocos.finalizado()
        if b_fim >= fin:
            raise Parada("o fim do período ainda não está finalizado na rede")
        est = {"inicio_utc": ini.isoformat(), "fim_exclusivo_utc": fim.isoformat(), "bloco_ini": b_ini,
               "bloco_fim": b_fim, "ts_bloco_ini": blocos.ts(b_ini), "ts_bloco_antes_ini": blocos.ts(b_ini - 1),
               "ts_bloco_fim": blocos.ts(b_fim), "ts_bloco_depois_fim": blocos.ts(b_fim + 1),
               "bloco_finalizado_na_coleta": fin, "fixado_em_utc": agora_utc()}
        grava_atomico(est_p, json.dumps(est, indent=1).encode("utf-8"))
    blocos.fecha()
    B0, B1 = est["bloco_ini"], est["bloco_fim"]
    log(f"período: blocos {B0} a {B1} (carimbos {est['ts_bloco_ini']} a {est['ts_bloco_fim']}; "
        f"bloco anterior {est['ts_bloco_antes_ini']}, seguinte {est['ts_bloco_depois_fim']})")
    primario = clientes[0]
    for tipo in tipos:
        pasta = q / "eventos" / tipo
        pasta.mkdir(parents=True, exist_ok=True)
        idx = le_indice(q, tipo)
        feitos = {r["arquivo"] for r in idx}
        orfaos = [p for p in pasta.glob("*.json.gz") if p.name not in feitos]
        for p in orfaos:                     # arquivo sem linha no índice = queda no meio: guarda à parte
            (q / "_orfaos").mkdir(exist_ok=True)
            shutil.move(str(p), str(q / "_orfaos" / f"{tipo}_{p.name}"))
        if orfaos:
            log(f"{tipo}: {len(orfaos)} arquivo(s) sem índice movidos para _orfaos/ (serão baixados de novo)")
        a = max([int(r["bloco_fim"]) for r in idx], default=B0 - 1) + 1
        span = SPAN_INICIAL
        p_idx = q / "eventos" / f"indice_{tipo}.csv"
        novo = not p_idx.exists()
        with open(p_idx, "a", newline="", encoding="utf-8") as fidx:
            w = csv.DictWriter(fidx, fieldnames=CAMPOS_INDICE, delimiter=";")
            if novo:
                w.writeheader()
            n_tot, n_arq = 0, 0
            while a <= B1:
                if passou_da_hora(parar_as):
                    log(f"{tipo}: horário-limite {parar_as}; parado no bloco {a} (retomar com o mesmo comando)")
                    raise Parada("horário-limite")
                b = min(a + span - 1, B1)
                try:
                    logs, cru = baixa_intervalo(primario, tipo, a, b)
                except ErroRPC as e:
                    # excesso de registros: divide o intervalo (não muda dado nenhum)
                    span = max(SPAN_MIN, (b - a + 1) // 2)
                    if b == a:
                        raise Parada(f"um só bloco com registros demais ({a}): {e}")
                    continue
                err, sem_ts, rem, nb = confere_estrutura(logs, tipo, a, b)
                gz = gzip.compress(cru, mtime=0)
                nome = f"{a:09d}_{b:09d}.json.gz"
                grava_atomico(pasta / nome, gz)
                w.writerow({"tipo": tipo, "bloco_ini": a, "bloco_fim": b, "n_logs": len(logs), "n_blocos_distintos": nb,
                            "n_sem_timestamp": sem_ts, "n_removed": rem, "n_estrutura_errada": err, "arquivo": nome,
                            "bytes_gz": len(gz), "sha256_gz": sha256_bytes(gz), "provedor": primario.nome,
                            "hora_utc": agora_utc()})
                fidx.flush()
                if err or rem:
                    log(f"AVISO {tipo} {a}-{b}: {err} registros com estrutura inesperada, {rem} marcados como removidos")
                n_tot += len(logs)
                n_arq += 1
                if n_arq % 25 == 0:
                    log(f"{tipo}: {n_arq} arquivos nesta rodada, {n_tot} registros; próximo bloco {b + 1} "
                        f"({100 * (b + 1 - B0) / (B1 - B0 + 1):.1f}% do período)")
                a = b + 1
                if len(logs) < 5_000:
                    span = min(SPAN_MAX, span * 2)
                elif len(logs) > 15_000:
                    span = max(SPAN_MIN, span // 2)
        log(f"{tipo}: concluído nesta rodada — {n_arq} arquivos, {n_tot} registros")
    return resumo_eventos(q, log)


def resumo_eventos(q, log):
    """Cobertura (lacunas e sobreposições de blocos) e totais por tipo, a partir só dos índices."""
    est_p = q / "eventos" / "estado_eventos.json"
    est = json.loads(est_p.read_text(encoding="utf-8")) if est_p.exists() else None
    out = {}
    for tipo in TIPOS:
        idx = sorted(le_indice(q, tipo), key=lambda r: int(r["bloco_ini"]))
        lac, sobre, esperado = [], [], est["bloco_ini"] if est else None
        for r in idx:
            i, f = int(r["bloco_ini"]), int(r["bloco_fim"])
            if esperado is not None and i > esperado:
                lac.append((esperado, i - 1))
            if esperado is not None and i < esperado:
                sobre.append((i, esperado - 1))
            esperado = f + 1
        completo = bool(est) and esperado == est["bloco_fim"] + 1 and not lac
        tot = sum(int(r["n_logs"]) for r in idx)
        sem_ts = sum(int(r["n_sem_timestamp"]) for r in idx)
        err = sum(int(r["n_estrutura_errada"]) + int(r["n_removed"]) for r in idx)
        p_idx = q / "eventos" / f"indice_{tipo}.csv"
        h = sha256_arquivo(p_idx) if p_idx.exists() else "-"
        log(f"RESUMO {tipo}: {len(idx)} arquivos; {tot} registros; último bloco coberto {esperado - 1 if esperado else '-'}; "
            f"lacunas {lac or 'nenhuma'}; sobreposições {sobre or 'nenhuma'}; sem carimbo {sem_ts}; "
            f"estrutura/removidos {err}; completo={completo}; SHA-256 do índice {h}")
        out[tipo] = {"arquivos": len(idx), "registros": tot, "completo": completo, "lacunas": lac, "sem_ts": sem_ts,
                     "erros": err}
    return out


# ============================================================ 5. ETAPA OFERTA (retratos do totalSupply)
def alvos_retrato(anos=None, ini=DIA_RETRATO_INI, fim=DIA_RETRATO_FIM):
    """Lista (tipo, dia, alvo em segundos Unix). «17ET»: 17:00 de Nova York de cada dia útil do Fed
    (calendário do script 108); «fimdiaUTC»: 00:00 UTC do dia seguinte (o último bloco antes disso é o
    último bloco do dia UTC)."""
    out = []
    for d in m108.dias_uteis_fed(ini, fim):
        if anos is None or d.year in anos:
            out.append(("17ET", d.date().isoformat(), int(m108._ny(d, m108.HORA_FECHA).timestamp())))
    for d in pd.date_range(ini, fim, freq="D"):
        if anos is None or d.year in anos:
            out.append(("fimdiaUTC", d.date().isoformat(), int((d + pd.Timedelta(days=1)).tz_localize("UTC").timestamp())))
    return sorted(out, key=lambda x: x[2])


def arquivo_retratos(q, tipo, anos):
    rot = "todos" if anos is None else "-".join(str(a) for a in sorted(anos))
    return q / "oferta" / f"retratos_{tipo}_{rot}.jsonl"


def retratos_feitos(q):
    """Conjunto de (tipo, dia) já gravados em QUALQUER arquivo de retratos (lê só tipo e dia de cada linha)."""
    feitos = set()
    for p in (q / "oferta").glob("retratos_*.jsonl"):
        with open(p, encoding="utf-8") as f:
            for lin in f:
                if lin.strip():
                    j = json.loads(lin)
                    feitos.add((j["tipo"], j["dia"]))
    return feitos


def executa_oferta(q, clientes, log, anos=None, parar_as=None, ini=DIA_RETRATO_INI, fim=DIA_RETRATO_FIM):
    """Para cada alvo: acha o último bloco antes do alvo e lê o totalSupply NESSE bloco (eth_call em nó de
    arquivo). Grava o hexadecimal cru, sem converter. Retomável (pula o que já está gravado)."""
    rot = "todos" if anos is None else "-".join(str(a) for a in sorted(anos))
    blocos = Blocos(clientes, q / "blocos" / f"cabecalhos_oferta_{rot}.csv")
    feitos = retratos_feitos(q)
    alvos = [x for x in alvos_retrato(anos, ini, fim) if (x[0], x[1]) not in feitos]
    log(f"oferta {rot}: {len(alvos)} retratos a buscar ({len(feitos)} já gravados no total)")
    (q / "oferta").mkdir(parents=True, exist_ok=True)
    arqs = {t: open(arquivo_retratos(q, t, anos), "a", encoding="utf-8") for t in ("17ET", "fimdiaUTC")}
    feitos_agora = 0
    try:
        for tipo, dia, T in alvos:
            if passou_da_hora(parar_as):
                log(f"oferta {rot}: horário-limite {parar_as}; {feitos_agora} retratos nesta rodada (retomável)")
                raise Parada("horário-limite")
            b = blocos.antes_de(T)
            tb, ts_seg = blocos.ts(b), blocos.ts(b + 1)
            if not (tb < T <= ts_seg):
                raise Parada(f"busca de bloco inconsistente no alvo {tipo} {dia}")
            res, _ = com_reserva(clientes, "eth_call", [{"to": USDC, "data": SELETOR_TOTALSUPPLY}, hex(b)])
            lin = {"tipo": tipo, "dia": dia, "alvo_unix": T, "bloco": b, "ts_bloco": tb, "ts_bloco_seguinte": ts_seg,
                   "totalSupply_hex_cru": res, "hora_utc": agora_utc()}
            arqs[tipo].write(json.dumps(lin) + "\n")
            arqs[tipo].flush()
            feitos_agora += 1
            if feitos_agora % 100 == 0:
                log(f"oferta {rot}: {feitos_agora} retratos nesta rodada (último: {tipo} {dia}, bloco {b})")
    finally:
        for f in arqs.values():
            f.close()
        blocos.fecha()
    log(f"oferta {rot}: concluído — {feitos_agora} retratos nesta rodada")
    return feitos_agora


def resumo_oferta(q, log):
    """Contagem de retratos por tipo, faltantes e duplicados (sem ler valores)."""
    esperados = {(t, d) for t, d, _ in alvos_retrato()}
    vistos, dup = {}, 0
    for p in sorted((q / "oferta").glob("retratos_*.jsonl")):
        with open(p, encoding="utf-8") as f:
            for lin in f:
                if lin.strip():
                    j = json.loads(lin)
                    k = (j["tipo"], j["dia"])
                    dup += k in vistos
                    vistos[k] = j["bloco"]
    for t in ("17ET", "fimdiaUTC"):
        esp = {k for k in esperados if k[0] == t}
        tem = {k for k in vistos if k[0] == t}
        falta = sorted(d for _, d in esp - tem)
        log(f"RESUMO oferta {t}: esperados {len(esp)}; gravados {len(tem & esp)}; faltam {len(falta)}"
            + (f" (primeiro {falta[0]}, último {falta[-1]})" if falta else "") + f"; duplicados {dup}")
    return {"esperados": len(esperados), "gravados": len(set(vistos) & esperados), "duplicados": dup}


# ============================================================ 6. ETAPA CONFERÊNCIA (segunda fonte)
def _id_registro(lg):
    """Identidade de um registro sem decodificar: transação, posição no bloco e SHA-256 do texto cru de
    tópicos e data."""
    cru = (",".join(x.lower() for x in lg["topics"]) + "|" + lg["data"].lower()).encode()
    return (lg["transactionHash"].lower(), int(lg["logIndex"], 16), int(lg["blockNumber"], 16), sha256_bytes(cru))


def registros_guardados(q, tipo, a, b):
    """Registros da coleta (primário) com bloco em [a, b], lidos dos arquivos crus pelo índice."""
    out = []
    for r in le_indice(q, tipo):
        if int(r["bloco_fim"]) < a or int(r["bloco_ini"]) > b:
            continue
        logs = json.loads(gzip.decompress((q / "eventos" / tipo / r["arquivo"]).read_bytes()))["result"]
        out += [lg for lg in logs if a <= int(lg["blockNumber"], 16) <= b]
    return out


def logs_reserva(cliente, tipo, a, b):
    """Registros da segunda fonte em [a, b]; se ela recusar por excesso, divide a janela ao meio."""
    try:
        res, _ = cliente.chama("eth_getLogs", [{"address": USDC, "topics": TIPOS[tipo], "fromBlock": hex(a), "toBlock": hex(b)}])
        return res
    except ErroRPC:
        if a == b:
            raise
        m = (a + b) // 2
        return logs_reserva(cliente, tipo, a, m) + logs_reserva(cliente, tipo, m + 1, b)


def janelas_conferencia(q, rng, n_janelas, largura):
    """Sorteio das janelas de conferência (semente fixa). Metade das janelas é sorteada no período inteiro
    (confere que não faltou nada onde a coleta achou pouco); a outra metade é centrada num bloco sorteado entre
    os que TÊM registro na coleta (para a conferência não ficar vazia). Usa só números de bloco, nunca valores."""
    est = json.loads((q / "eventos" / "estado_eventos.json").read_text(encoding="utf-8"))
    B0, B1 = est["bloco_ini"], est["bloco_fim"]
    janelas = [rng.randrange(B0, B1 - largura + 2) for _ in range(n_janelas - n_janelas // 2)]
    linhas_idx = [(t, r) for t in TIPOS for r in le_indice(q, t) if int(r["n_logs"]) > 0]
    for _ in range(n_janelas // 2):
        if not linhas_idx:
            break
        t, r = rng.choice(linhas_idx)
        nums = [int(x["blockNumber"], 16) for x in json.loads(gzip.decompress((q / "eventos" / t / r["arquivo"]).read_bytes()))["result"]]
        janelas.append(min(max(rng.choice(nums) - largura // 2, B0), B1 - largura + 1))
    return sorted(janelas)


def executa_conferencia(q, cliente_reserva, log, n_janelas=150, n_blocos_ts=200, n_retratos=40, largura=100):
    """Compara a coleta com a segunda fonte numa amostra fixada pela semente. Só contagens e iguais/diferentes."""
    rng = random.Random(SEMENTE_CONFERENCIA)
    janelas = janelas_conferencia(q, rng, n_janelas, largura)
    linhas, tot = [], {"jan": 0, "iguais": 0, "n_prim": 0, "n_res": 0}
    blocos_com_evento = set()
    for a in janelas:
        b = a + largura - 1
        for tipo in TIPOS:
            res = logs_reserva(cliente_reserva, tipo, a, b)
            prim = registros_guardados(q, tipo, a, b)
            ip, ir = {_id_registro(x) for x in prim}, {_id_registro(x) for x in res}
            igual = ip == ir and len(prim) == len(res)
            linhas.append({"bloco_ini": a, "bloco_fim": b, "tipo": tipo, "n_primario": len(prim), "n_reserva": len(res),
                           "identicos": igual})
            tot["jan"] += 1
            tot["iguais"] += igual
            tot["n_prim"] += len(prim)
            tot["n_res"] += len(res)
            blocos_com_evento |= {(int(x["blockNumber"], 16), x.get("blockTimestamp")) for x in prim}
    # carimbo de tempo: blockTimestamp do registro × cabeçalho do bloco na reserva
    amostra_b = sorted(blocos_com_evento)
    if len(amostra_b) < n_blocos_ts:            # completa com blocos de arquivos quaisquer do índice
        for tipo in TIPOS:
            for r in le_indice(q, tipo)[:: max(1, len(le_indice(q, tipo)) // 50)]:
                logs = json.loads(gzip.decompress((q / "eventos" / tipo / r["arquivo"]).read_bytes()))["result"]
                amostra_b += [(int(x["blockNumber"], 16), x.get("blockTimestamp")) for x in logs[:5]]
    amostra_b = rng.sample(sorted(set(amostra_b)), min(n_blocos_ts, len(set(amostra_b))))
    ts_ok = 0
    for n, bts in amostra_b:
        res, _ = cliente_reserva.chama("eth_getBlockByNumber", [hex(n), False])
        ts_ok += bts is not None and int(res["timestamp"], 16) == int(bts, 16)
    # retratos: o totalSupply cru do primário × o da reserva, como TEXTO (igual/diferente)
    retr = []
    for p in sorted((q / "oferta").glob("retratos_*.jsonl")):
        with open(p, encoding="utf-8") as f:
            retr += [json.loads(l) for l in f if l.strip()]
    amostra_r = rng.sample(retr, min(n_retratos, len(retr))) if retr else []
    r_ok = 0
    for j in amostra_r:
        res, _ = cliente_reserva.chama("eth_call", [{"to": USDC, "data": SELETOR_TOTALSUPPLY}, hex(j["bloco"])])
        r_ok += res.lower() == j["totalSupply_hex_cru"].lower()
    saida = q / "conferencia" / f"conferencia_{datetime.now():%Y%m%d_%H%M}.csv"
    saida.parent.mkdir(parents=True, exist_ok=True)
    with open(saida, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0].keys()), delimiter=";")
        w.writeheader()
        w.writerows(linhas)
        f.write(f"# carimbos de tempo conferidos: {ts_ok} iguais em {len(amostra_b)} blocos\n")
        f.write(f"# retratos de oferta conferidos (texto cru igual): {r_ok} em {len(amostra_r)}\n")
    log(f"CONFERÊNCIA ({cliente_reserva.nome}, semente {SEMENTE_CONFERENCIA}): {tot['iguais']} de {tot['jan']} "
        f"janela×tipo idênticas; registros primário {tot['n_prim']} × reserva {tot['n_res']}; "
        f"carimbos de tempo iguais {ts_ok}/{len(amostra_b)}; retratos iguais {r_ok}/{len(amostra_r)}; "
        f"arquivo {saida.relative_to(q).as_posix()} (SHA-256 {sha256_arquivo(saida)})")
    return {"janelas": tot["jan"], "iguais": tot["iguais"], "ts_ok": ts_ok, "ts_n": len(amostra_b),
            "r_ok": r_ok, "r_n": len(amostra_r), "n_prim": tot["n_prim"], "n_res": tot["n_res"]}


URL_BLOCKSCOUT = "https://eth.blockscout.com/api"
TOPICO_POS = {"emissao": ("topic1", "topic0_1_opr"), "queima": ("topic2", "topic0_2_opr")}


def http_get_real(url, params):
    r = requests.get(url, params=params, timeout=120, headers={"User-Agent": "pesquisa-academica/1.0"})
    return r.status_code, r.content


class LimiteBlockscout(Exception):
    """O Blockscout sem chave aceita só 10 chamadas por janela de tempo (cabeçalho x-ratelimit-limit: 10)."""


def logs_blockscout(http_get, a, b, pausa=2.0):
    """TODOS os registros Transfer do USDC em [a, b] no Blockscout (API pública compatível com o Etherscan).
    O filtro por tópico 1/2 dessa API devolveu vazio para o USDC na rodada de 05:02 (126 registros na coleta ×
    0 no Blockscout em janelas com eventos); por isso a API recebe só endereço + tópico Transfer, e emissão e
    queima são separadas aqui pelos TÓPICOS (endereço zero), sem tocar no campo `data`. Máximo de 1.000 por
    chamada: com 1.000 ou mais, divide a janela. HTTP 429 (limite) → LimiteBlockscout, sem insistir."""
    params = {"module": "logs", "action": "getLogs", "fromBlock": a, "toBlock": b, "address": USDC, "topic0": TOPICO_TRANSFER}
    for espera in (0, 10, 30):
        if espera:
            time.sleep(espera)
        st, cru = http_get(URL_BLOCKSCOUT, params)
        if st == 429:
            raise LimiteBlockscout(f"limite de chamadas na janela {a}-{b}")
        if st == 200:
            j = json.loads(cru)
            if j.get("status") == "1" or j.get("message", "").startswith("No logs"):
                break
    else:
        raise Parada(f"blockscout: falha persistente na janela {a}-{b}")
    time.sleep(pausa)
    res = j.get("result") or []
    if len(res) >= 1000 and a < b:
        m = (a + b) // 2
        return logs_blockscout(http_get, a, m, pausa) + logs_blockscout(http_get, m + 1, b, pausa)
    for x in res:
        x["topics"] = [t for t in x["topics"] if t]
    return res


def separa_tipo(logs, tipo):
    """Emissão = tópico 1 é o endereço zero; queima = tópico 2 é o endereço zero (só tópicos, nunca valores)."""
    k = 1 if tipo == "emissao" else 2
    return [x for x in logs if len(x["topics"]) == 3 and x["topics"][k].lower() == ZERO32]


def executa_conferencia_blockscout(q, log, http_get=http_get_real, n_janelas=60, largura=100, pausa=2.0, pular=0, quantas=None):
    """Terceira fonte (registro §2: «contagens conferidas no Blockscout ou no Etherscan»): janelas do MESMO
    sorteio da conferência (mesma semente), em ordem embaralhada por uma segunda semente fixa (20261121), para
    que rodadas pequenas cubram o período inteiro. `pular`/`quantas` escolhem a fatia desta rodada (o
    Blockscout sem chave aceita só 10 chamadas por hora). Compara registro a registro, sem
    decodificar; se o limite barrar no meio, grava o que já foi comparado e para."""
    janelas = janelas_conferencia(q, random.Random(SEMENTE_CONFERENCIA), n_janelas, largura)
    janelas = random.Random(SEMENTE_CONFERENCIA + 1).sample(janelas, len(janelas))
    fatia = janelas[pular:pular + quantas] if quantas else janelas[pular:]
    linhas, tot = [], {"jan": 0, "iguais": 0, "n_prim": 0, "n_bs": 0, "barrada": ""}
    try:
        for a in fatia:
            b = a + largura - 1
            todos = logs_blockscout(http_get, a, b, pausa)
            for tipo in TIPOS:
                bs = separa_tipo(todos, tipo)
                prim = registros_guardados(q, tipo, a, b)
                igual = {_id_registro(x) for x in prim} == {_id_registro(x) for x in bs} and len(prim) == len(bs)
                linhas.append({"bloco_ini": a, "bloco_fim": b, "tipo": tipo, "n_primario": len(prim), "n_blockscout": len(bs),
                               "identicos": igual})
                tot["jan"] += 1
                tot["iguais"] += igual
                tot["n_prim"] += len(prim)
                tot["n_bs"] += len(bs)
    except LimiteBlockscout as e:
        tot["barrada"] = str(e)
        log(f"Blockscout: {e}; grava o que já foi comparado")
    if linhas:
        saida = q / "conferencia" / f"conferencia_blockscout_{datetime.now():%Y%m%d_%H%M}.csv"
        saida.parent.mkdir(parents=True, exist_ok=True)
        with open(saida, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(linhas[0].keys()), delimiter=";")
            w.writeheader()
            w.writerows(linhas)
        log(f"CONFERÊNCIA (Blockscout, sementes {SEMENTE_CONFERENCIA}/{SEMENTE_CONFERENCIA + 1}, fatia {pular}–"
            f"{pular + len(fatia) - 1}): {tot['iguais']} de {tot['jan']} janela×tipo idênticas; registros primário "
            f"{tot['n_prim']} × Blockscout {tot['n_bs']}; arquivo {saida.relative_to(q).as_posix()} (SHA-256 {sha256_arquivo(saida)})")
    else:
        log("Blockscout: nenhuma janela comparada nesta rodada (limite de chamadas)")
    return tot


# ============================================================ 7. EXECUÇÃO
def clientes_reais(ordem=("tenderly", "drpc")):
    return [ClienteRPC(n, PROVEDORES[n]) for n in ordem]


def main(argv=None):
    ap = argparse.ArgumentParser(description="Coleta cega da Frente 2 (H8)")
    ap.add_argument("etapa", choices=["eventos", "oferta", "conferencia", "conferencia_blockscout", "situacao"])
    ap.add_argument("--anos", default=None, help="só na etapa oferta: ex. 2021,2022")
    ap.add_argument("--primario", default="tenderly", choices=list(PROVEDORES), help="etapa oferta: provedor preferido")
    ap.add_argument("--parar-as", default=None, help="HH:MM, horário local; não começa intervalo novo depois disso")
    ap.add_argument("--pular", type=int, default=0, help="etapa conferencia_blockscout: janelas já feitas em rodadas anteriores")
    ap.add_argument("--quantas", type=int, default=None, help="etapa conferencia_blockscout: janelas nesta rodada")
    a = ap.parse_args(argv)
    q = RAIZ / Q_REL
    q.mkdir(parents=True, exist_ok=True)
    rot = a.etapa + (f"_{a.anos.replace(',', '-')}" if a.anos and a.etapa == "oferta" else "")
    log = Log(RAIZ / "scripts" / "logs", f"110_{rot}")
    log(f"SCRIPT 110 — etapa {a.etapa}; quarentena {Q_REL.as_posix()}; cegueira: nenhum valor é decodificado")
    try:
        if a.etapa == "eventos":
            executa_eventos(q, clientes_reais(), log, parar_as=a.parar_as)
        elif a.etapa == "oferta":
            anos = None if not a.anos else {int(x) for x in a.anos.split(",")}
            outro = "drpc" if a.primario == "tenderly" else "tenderly"
            executa_oferta(q, clientes_reais((a.primario, outro)), log, anos=anos, parar_as=a.parar_as)
            resumo_oferta(q, log)
        elif a.etapa == "conferencia":
            executa_conferencia(q, ClienteRPC("drpc", PROVEDORES["drpc"]), log)
        elif a.etapa == "conferencia_blockscout":
            executa_conferencia_blockscout(q, log, pular=a.pular, quantas=a.quantas)
        else:
            resumo_eventos(q, log)
            resumo_oferta(q, log)
    except Parada as e:
        log(f"PARADA CONTROLADA: {e}")
        return 3
    log(f"fim; log em {log.p.relative_to(RAIZ).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
