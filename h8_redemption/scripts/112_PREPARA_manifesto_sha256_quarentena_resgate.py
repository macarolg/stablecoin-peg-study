# -*- coding: utf-8 -*-
"""
SCRIPT: 112_PREPARA_manifesto_sha256_quarentena_resgate.py
OBJETIVO: gerar o MANIFESTO SHA-256 da quarentena da Frente 2 (H8): a lista de TODOS os arquivos de
          dados/publicos/_QUARENTENA_RESGATE/, com tamanho e «impressão digital» (SHA-256) de cada um. O
          registro OSF 9vaq4 promete anexar esse manifesto ANTES de qualquer análise; ele prova depois que
          nenhum arquivo mudou entre a coleta e a abertura.
HIPÓTESE(S) ATENDIDA(S): nenhuma diretamente; integridade da coleta da H8 (numeração de trabalho do
          04. OBESIAN/MAPA_HIPOTESES_H1-H8.md). Não produz resultado.
CEGUEIRA: cada arquivo é lido SÓ como sequência de bytes para calcular o hash; nada é interpretado
          (nem json, nem csv, nem parquet); nenhum conteúdo vai para a tela ou para o log.
ENTRADAS: dados/publicos/_QUARENTENA_RESGATE/ (todos os arquivos, inclusive subpastas)
SAÍDAS:
  - documentos/2026-11-19_PLANO_COLETA_DEX_QUARENTENA/MANIFESTO_SHA256_QUARENTENA_RESGATE_<AAAAMMDD_HHMM>.csv
      colunas: caminho_relativo; tamanho_bytes; sha256; modificado_utc   (vai ao GitHub e ao OSF)
  - scripts/logs/112_<AAAAMMDD_HHMM>.log   (com o SHA-256 do próprio manifesto)
DECISÕES METODOLÓGICAS (com a fonte de cada uma):
  - Mesmo procedimento do script 88 (manifesto da quarentena Binance), sem alterar o 88: todos os arquivos,
    blocos de 1 MB, hashlib.sha256, nunca sobrescrever (registro 9vaq4, §2, «Quarentena»).
  - O manifesto fica em documentos/ porque dados/ está fora do Git (.gitignore) e o manifesto precisa ir ao
    GitHub e ao OSF. Ele não contém nenhum valor de queima, emissão, oferta ou preço.
  - O carimbo inclui hora e minuto: pode haver manifesto parcial (coleta não terminada) e final; o que vale
    para o OSF é o gerado depois da coleta completa (a autora escolhe, olhando o relatório).
  - Opção --raiz-teste: mesmo código sobre uma pasta de dados inventados (teste antes do uso real).
FONTES EXTERNAS: nenhuma.
VARIÁVEIS CRIADAS: nenhuma.
DEPENDE DE: scripts 110 e 113 (coleta).
COMO EXECUTAR: python -X utf8 .\\scripts\\112_PREPARA_manifesto_sha256_quarentena_resgate.py
  teste: python -X utf8 .\\scripts\\112_PREPARA_manifesto_sha256_quarentena_resgate.py --raiz-teste <pasta>
TESTES E VALIDAÇÕES: scripts/110_TESTE_dados_inventados_coleta_cega_ponta_a_ponta.py (gera manifesto de uma
  quarentena inventada e confere linhas e hashes).
USADO EM: atualização do registro OSF 9vaq4 (pela autora); análise única (que confere o manifesto antes).
LIMITAÇÕES DE REPRODUÇÃO: nenhuma (só biblioteca padrão).
AMBIENTE: Python 3.13; só biblioteca padrão.
HISTÓRICO:
  - 2026-11-20 — criado (Fase 1 da Frente 2, trabalho noturno autorizado pela autora).
"""
import argparse
import csv
import hashlib
import sys
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
Q_REL = Path("dados") / "publicos" / "_QUARENTENA_RESGATE"
PASTA_SAIDA = Path("documentos") / "2026-11-19_PLANO_COLETA_DEX_QUARENTENA"


def sha256_do_arquivo(caminho):
    """SHA-256 lendo o arquivo como bytes, em blocos de 1 MB. Não interpreta o conteúdo."""
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1024 * 1024), b""):
            h.update(bloco)
    return h.hexdigest()


def gera_manifesto(raiz_dados, raiz_saida, raiz_log):
    agora = datetime.now(timezone.utc).astimezone()
    carimbo = agora.strftime("%Y%m%d_%H%M")
    pasta_saida = raiz_saida / PASTA_SAIDA
    pasta_saida.mkdir(parents=True, exist_ok=True)
    saida = pasta_saida / f"MANIFESTO_SHA256_QUARENTENA_RESGATE_{carimbo}.csv"
    raiz_log.mkdir(parents=True, exist_ok=True)
    log_p = raiz_log / f"112_{carimbo}.log"
    log = [f"SCRIPT 112 — manifesto SHA-256 da quarentena da Frente 2 (H8)",
           f"execução: {agora.isoformat(timespec='seconds')}",
           "cegueira: arquivos lidos só como bytes; nenhum conteúdo exibido."]
    if saida.exists():
        log.append(f"PARADA: {saida.name} já existe; nada foi gravado (nunca sobrescrever).")
        log_p.write_text("\n".join(log) + "\n", encoding="utf-8")
        print("\n".join(log))
        return None
    pasta = raiz_dados / Q_REL
    arquivos = sorted(p for p in pasta.rglob("*") if p.is_file()) if pasta.is_dir() else []
    if not arquivos:
        log.append(f"PARADA: nenhum arquivo em {Q_REL.as_posix()}; nada foi gravado.")
        log_p.write_text("\n".join(log) + "\n", encoding="utf-8")
        print("\n".join(log))
        return None
    regs, total = [], 0
    for arq in arquivos:
        st = arq.stat()
        total += st.st_size
        regs.append({"caminho_relativo": arq.relative_to(pasta).as_posix(), "tamanho_bytes": st.st_size,
                     "sha256": sha256_do_arquivo(arq),
                     "modificado_utc": datetime.fromtimestamp(st.st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})
    with open(saida, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(regs[0].keys()), delimiter=";")
        w.writeheader()
        w.writerows(regs)
    por_pasta = {}
    for r in regs:
        top = r["caminho_relativo"].split("/")[0]
        por_pasta[top] = por_pasta.get(top, 0) + 1
    h = sha256_do_arquivo(saida)
    log += [f"lido: {Q_REL.as_posix()} — {len(regs)} arquivos, {total} bytes; por subpasta: {por_pasta}",
            f"gerado: {saida.relative_to(raiz_saida).as_posix()} — {len(regs)} linhas",
            f"SHA-256 do próprio manifesto: {h}", "fim sem erros."]
    log_p.write_text("\n".join(log) + "\n", encoding="utf-8")
    print("\n".join(log))
    return saida, h, len(regs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raiz-teste", default=None, help="pasta com dados inventados, usada no lugar da raiz")
    a = ap.parse_args()
    if a.raiz_teste:
        r = Path(a.raiz_teste).resolve()
        res = gera_manifesto(r, r, r / "scripts" / "logs")
    else:
        res = gera_manifesto(RAIZ, RAIZ, RAIZ / "scripts" / "logs")
    return 0 if res else 2


if __name__ == "__main__":
    sys.exit(main())
