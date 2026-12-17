# -*- coding: utf-8 -*-
"""
SCRIPT: 142_FUNCOES_travas_kraken.py
OBJETIVO: guardar num lugar só as travas que impedem baixar ou analisar a Kraken antes da hora.
HIPÓTESE(S) ATENDIDA(S): H2 (numeração oficial do MAPA_HIPOTESES_H1-H8.md), só como apoio.
ENTRADAS: 04_CONGELAMENTO_KRAKEN.json (impressão digital do plano e dos programas) e o estado do Git.
SAÍDAS: 04_CONGELAMENTO_KRAKEN.json, só quando chamado com --congelar (depois da aprovação da autora).
DECISÕES METODOLÓGICAS: especificação, seção 8 (travas) e seção 11 (ordem de governança).
DEPENDE DE: nada. Carregado pelos scripts 142 (coleta) e 143 (análise) com importlib.
COMO EXECUTAR: só para congelar, depois da aprovação: python -X utf8 scripts/142_FUNCOES_travas_kraken.py --congelar
TESTES E VALIDAÇÕES: scripts/143_TESTE_dados_inventados_kraken.py.
AMBIENTE: Python 3.13 (só biblioteca padrão).
HISTÓRICO:
  - 2026-12-16 — criado, antes de qualquer download.
  - 2026-12-16 — revisão crítica: o plano e os seis programas passam a ser congelados num arquivo único, o
    mesmo que vai para o OSF; código mudado depois só roda com motivo escrito e saída rotulada.
"""
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
PLANO = RAIZ / "documentos" / "2026-12-16_PLANO_FINAL_BANCA"
CONGELADO = PLANO / "04_CONGELAMENTO_KRAKEN.json"
PASTA = RAIZ / "dados" / "publicos" / "kraken_ohlcvt_2021_2026"
ARQUIVOS_DO_PLANO = [
    "documentos/2026-12-16_PLANO_FINAL_BANCA/02_ESPECIFICACAO_H2_KRAKEN_PLACEBOS_v3_2026-12-16.md",
    "scripts/142_FUNCOES_travas_kraken.py", "scripts/142_COLETA_kraken_ohlcvt_usdc_usdt.py",
    "scripts/143_ANALISE_h2_kraken_semanas_comparacao.py", "scripts/143_TESTE_dados_inventados_kraken.py",
    "scripts/106_ANALISE_h2_diferenca_usdc_usdt_blocos.py", "scripts/76_FUNCOES_log_auditoria.py"]


class Parada(Exception):
    """Parada controlada: o programa encerra e diz por quê."""


def sha256(caminho):
    """Impressão digital do arquivo: muda se um único byte mudar."""
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def congela():
    """Grava a impressão digital do plano e dos programas. Só uma vez: não sobrescreve."""
    if CONGELADO.exists():
        raise Parada("Já congelado.")
    d = {"congelado_em_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
         "sha256": {a: sha256(RAIZ / a) for a in ARQUIVOS_DO_PLANO}}
    CONGELADO.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    return d


def compara_congelado(congelado):
    """Lista os arquivos que mudaram desde o congelamento."""
    return [a for a in ARQUIVOS_DO_PLANO if congelado["sha256"].get(a) != sha256(RAIZ / a)]


def confere_autorizacao(osf, motivo=""):
    """Portões, na ordem: congelado; registro no OSF; tudo no Git; nada mudou (ou há motivo escrito)."""
    if not CONGELADO.exists():
        raise Parada("PLANO AINDA NÃO CONGELADO: falta a aprovação final da autora.")
    if not osf or not re.fullmatch(r"[a-z0-9]{5}", osf.strip().lower()):
        raise Parada("FALTA O REGISTRO NO OSF: informe o código de 5 letras ou números (--osf abc12).")
    lista = ARQUIVOS_DO_PLANO + [CONGELADO.relative_to(RAIZ).as_posix()]
    for arq in lista:      # cada arquivo precisa estar no Git e sem mudança pendente
        if subprocess.run(["git", "ls-files", "--error-unmatch", arq], cwd=RAIZ, capture_output=True).returncode != 0:
            raise Parada(f"ARQUIVO FORA DO GIT: {arq}")
    r = subprocess.run(["git", "status", "--porcelain", "--"] + lista, cwd=RAIZ, capture_output=True, text=True)
    if r.stdout.strip():
        raise Parada("ARQUIVO MUDADO DEPOIS DO COMMIT:\n" + r.stdout)
    mudou = compara_congelado(json.loads(CONGELADO.read_text(encoding="utf-8")))
    if mudou and len(motivo) < 20:
        raise Parada(f"DIFERENTE DO QUE FOI REGISTRADO NO OSF: {mudou}. Só roda com motivo escrito (20 letras ou mais).")
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=RAIZ, capture_output=True, text=True).stdout.strip()
    return {"osf": osf.strip().lower(), "commit": commit, "congelamento_sha256": sha256(CONGELADO),
            "mudou_desde_o_registro": mudou, "motivo": motivo}


if __name__ == "__main__":
    if sys.argv[1:] != ["--congelar"]:
        sys.exit("Use --congelar, só depois da aprovação final da autora.")
    try:
        print(json.dumps(congela(), ensure_ascii=False, indent=2))
    except Parada as e:
        sys.exit(f"PARADA: {e}")
