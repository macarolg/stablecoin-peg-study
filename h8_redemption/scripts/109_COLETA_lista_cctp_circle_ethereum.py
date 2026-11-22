# -*- coding: utf-8 -*-
"""
SCRIPT: 109_COLETA_lista_cctp_circle_ethereum.py
OBJETIVO: gravar, ANTES do primeiro download de eventos do USDC, a lista de contratos da ponte nativa
          da Circle (CCTP, «Cross-Chain Transfer Protocol») na Ethereum, lida SÓ na documentação oficial
          da Circle (developers.circle.com). Essas queimas saem da variável B do teste T2′ (Frente 2, H8).
HIPÓTESE(S) ATENDIDA(S): H8 — acesso desigual ao resgate no primário (numeração de trabalho do
          04. OBESIAN/MAPA_HIPOTESES_H1-H8.md, ainda a validar com o orientador). Este script só coleta metadado.
ENTRADAS: nenhuma local. Lê duas páginas públicas (ver FONTES EXTERNAS).
SAÍDAS:
  - documentos/2026-11-19_PLANO_COLETA_DEX_QUARENTENA/LISTA_CCTP_ETHEREUM_CIRCLE_<AAAAMMDD>.csv
      colunas: versao_cctp; contrato; endereco; endereco_minusculo; url_fonte; acesso_utc; sha256_pagina
      (vai ao GitHub: só endereços públicos de contratos e a impressão digital das páginas)
  - dados/publicos/cctp_circle_docs/<nome>_<AAAAMMDD_HHMMSS>.html  (cópia crua das páginas; prova)
  - scripts/logs/109_<AAAAMMDD_HHMM>.log
DECISÕES METODOLÓGICAS (com a fonte de cada uma):
  - Fonte única = documentação oficial da Circle (texto registrado no OSF 9vaq4, §2: «A lista de
    contratos é a publicada pela Circle na documentação oficial da CCTP (developers.circle.com), lida só
    como metadado e gravada no repositório antes do primeiro download de eventos»).
  - Entram as DUAS versões da ponte: V1 (página «cctp/v1/evm-smart-contracts», que a Circle mantém como
    legado) e V2 (página «cctp/references/contract-addresses»), porque o período do teste (12/2021 a
    07/2026) cobre as duas. Entra a linha «Ethereum» (domínio 0) de cada tabela da seção «Mainnet» de cada
    página; tabelas de testnet ficam fora.
  - Entram todos os contratos listados (TokenMessenger, MessageTransmitter, TokenMinter, Message e suas
    versões V2 e «WithFees»). Na queima da CCTP o endereço que queima é o TokenMinter; listar todos não
    muda nada para os outros endereços e evita escolher «à mão» (convenção desta pesquisa, §6 do registro).
  - Nunca sobrescreve: se a lista do dia já existe, o script para.
FONTES EXTERNAS: https://developers.circle.com/cctp/v1/evm-smart-contracts e
  https://developers.circle.com/cctp/references/contract-addresses (páginas públicas, sem chave; uso de
  metadado público). Nenhum dado de mercado.
VARIÁVEIS CRIADAS: nenhuma numérica (só lista de endereços).
EQUAÇÃO ESTIMADA: nenhuma.
DEPENDE DE: nada.
COMO EXECUTAR: python -X utf8 .\\scripts\\109_COLETA_lista_cctp_circle_ethereum.py
TESTES E VALIDAÇÕES: o script para se alguma das duas páginas não tiver a linha «Ethereum» com um endereço
  de 40 dígitos hexadecimais em cada tabela da seção Mainnet, ou se achar menos de 3 contratos por página.
USADO EM: scripts 111 (leitura da quarentena) e 108 (lista `excluidos` da variável B).
LIMITAÇÕES DE REPRODUÇÃO: a página da Circle pode mudar; a cópia crua com SHA-256 fica em dados/ (fora do Git).
AMBIENTE: Python 3.13 · requests 2.34.2 (requirements.txt)
HISTÓRICO:
  - 2026-11-20 — criado (Frente 2, trabalho noturno autorizado pela autora; Fase 1 antes da coleta).
"""
import csv
import hashlib
import html
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parents[1]
PASTA_DOC = RAIZ / "documentos" / "2026-11-19_PLANO_COLETA_DEX_QUARENTENA"
PASTA_COPIA = RAIZ / "dados" / "publicos" / "cctp_circle_docs"
PAGINAS = [("V1", "cctp_v1_evm_smart_contracts", "https://developers.circle.com/cctp/v1/evm-smart-contracts"),
           ("V2", "cctp_references_contract_addresses", "https://developers.circle.com/cctp/references/contract-addresses")]
CABECALHO_HTTP = {"User-Agent": "Mozilla/5.0 (pesquisa academica; leitura de documentacao publica)"}


def texto_plano(pagina_html):
    """Tira scripts e marcações HTML e deixa as células separadas por «|». Assim cada tabela vira
    «Título|Chain|Domain|Address|Ethereum|0|0x...|Avalanche|1|0x...»."""
    t = re.sub(r"<script.*?</script>", "", pagina_html, flags=re.S)
    t = re.sub(r"<style.*?</style>", "", t, flags=re.S)
    t = re.sub(r"<[^>]+>", "|", t)
    t = html.unescape(t)
    return re.sub(r"\|+", "|", re.sub(r"\s*\|\s*", "|", t))


def extrai_ethereum(texto):
    """Só a seção «Mainnet contract addresses» (até «Testnet contract addresses»). Em cada tabela, o título
    é a célula logo antes de «Chain|Domain|Address» (ou «Blockchain|Domain|Address»); a linha Ethereum é
    «Ethereum|0|0x<40 hex>»."""
    # O título «Mainnet contract addresses» aparece primeiro no índice lateral da página (sem tabelas);
    # por isso o script percorre todas as ocorrências e usa a primeira que tem tabelas.
    for ini in [m.start() for m in re.finditer("Mainnet contract addresses", texto)]:
        fim = texto.find("Testnet contract addresses", ini + 1)
        sec = texto[ini:fim if fim > 0 else None]
        achados = []
        for m in re.finditer(r"\|([^|]{2,60})\|(?:Chain|Blockchain)\|Domain\|Address\|Ethereum\|0\|(0x[0-9a-fA-F]{40})\|", sec):
            titulo = m.group(1).replace(": Mainnet", "").strip()
            achados.append((titulo, m.group(2)))
        if achados:
            return achados
    return []


def main():
    agora = datetime.now(timezone.utc)
    carimbo = agora.astimezone().strftime("%Y%m%d_%H%M")
    saida = PASTA_DOC / f"LISTA_CCTP_ETHEREUM_CIRCLE_{agora.astimezone():%Y%m%d}.csv"
    log = [f"SCRIPT 109 — lista CCTP (Ethereum) pela documentação oficial da Circle",
           f"execução: {agora.astimezone().isoformat(timespec='seconds')} (acesso UTC {agora:%Y-%m-%dT%H:%M:%SZ})"]
    if saida.exists():
        log.append(f"PARADA: {saida.name} já existe; nada foi gravado (nunca sobrescrever).")
        _grava_log(log, carimbo)
        return 2
    PASTA_COPIA.mkdir(parents=True, exist_ok=True)
    linhas = []
    for versao, nome, url in PAGINAS:
        r = requests.get(url, headers=CABECALHO_HTTP, timeout=60)
        r.raise_for_status()
        bruto = r.content
        sha = hashlib.sha256(bruto).hexdigest()
        copia = PASTA_COPIA / f"{nome}_{agora:%Y%m%d_%H%M%S}.html"
        copia.write_bytes(bruto)
        achados = extrai_ethereum(texto_plano(r.text))
        log.append(f"página {versao}: {url} — HTTP {r.status_code}, {len(bruto)} bytes, SHA-256 {sha}; "
                   f"cópia em {copia.relative_to(RAIZ).as_posix()}; {len(achados)} contratos na linha Ethereum")
        if len(achados) < 3:
            log.append("PARADA: menos de 3 contratos encontrados; a página pode ter mudado de formato.")
            _grava_log(log, carimbo)
            return 3
        for titulo, end in achados:
            linhas.append({"versao_cctp": versao, "contrato": titulo, "endereco": end, "endereco_minusculo": end.lower(),
                           "url_fonte": url, "acesso_utc": f"{agora:%Y-%m-%dT%H:%M:%SZ}", "sha256_pagina": sha})
            log.append(f"  {versao} {titulo}: {end}")
    with open(saida, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0].keys()), delimiter=";")
        w.writeheader()
        w.writerows(linhas)
    log += [f"gerado: {saida.relative_to(RAIZ).as_posix()} — {len(linhas)} contratos "
            f"({len({l['endereco_minusculo'] for l in linhas})} endereços distintos)",
            f"SHA-256 da lista: {hashlib.sha256(saida.read_bytes()).hexdigest()}",
            "nenhum evento do USDC foi baixado por este script.", "fim sem erros."]
    _grava_log(log, carimbo)
    return 0


def _grava_log(linhas, carimbo):
    p = RAIZ / "scripts" / "logs" / f"109_{carimbo}.log"
    p.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print("\n".join(linhas))
    print(f"log: {p.relative_to(RAIZ).as_posix()}")


if __name__ == "__main__":
    sys.exit(main())
