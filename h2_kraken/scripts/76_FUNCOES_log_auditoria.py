# -*- coding: utf-8 -*-
"""
SCRIPT: 76_FUNCOES_log_auditoria.py
OBJETIVO: Guardar, num lugar so, as funcoes que montam o LOG DE EXECUCAO dos
  scripts 76 a 80 (sessao de 06/11/2026). Nao calcula nada da tese: so anota
  quem rodou, quando, com quais parametros, quais arquivos leu e quais gravou,
  com a "impressao digital" (SHA-256) de cada um.
HIPOTESE(S) ATENDIDA(S): nenhuma (modulo de apoio; nao produz resultado).
ENTRADAS (arquivos lidos): os arquivos que o script chamador registrar.
SAIDAS (arquivos gerados): scripts/logs/<numero>_<AAAAMMDD_HHMM>.log
DECISOES METODOLOGICAS (com a fonte de cada uma):
  1. O log traz data-hora em UTC e em hora local, versao do Python e das
     bibliotecas, lista de parametros e SHA-256 de TODA entrada e TODA saida
     (REGRA_AUDITORIA_SCRIPTS.md §3; pedido da autora de 06/11/2026, regra 3).
  2. Um log nunca sobrescreve outro: se ja existe log no mesmo minuto, o novo
     ganha o sufixo _2, _3... (mesma regra dos scripts 26 e 67).
FONTES EXTERNAS: nenhuma.
VARIAVEIS CRIADAS: nenhuma.
EQUACAO ESTIMADA: nenhuma.
DEPENDE DE: nada.
COMO EXECUTAR: nao se executa sozinho. E carregado pelos scripts 76-80 com
  importlib.util.spec_from_file_location (o nome comeca com digito, por isso
  nao da para usar "import" comum — ver CLAUDE.md).
TESTES E VALIDACOES: cada log gerado e a propria prova (confere-se o SHA-256
  de um arquivo com `certutil -hashfile <arquivo> SHA256` no Windows).
USADO EM: logs dos scripts 76, 77, 78, 79 e 80.
LIMITACOES DE REPRODUCAO: nenhuma.
AMBIENTE: Python 3.13 (so biblioteca padrao + leitura de versoes).
COMMIT DE REFERENCIA: nenhum (criado em 06/11/2026, sem commit).
HISTORICO:
  - 2026-11-06 — criado na sessao intensiva de madrugada (TIME_TESE), sob a
      autorizacao da autora de 06/11/2026. Numero 76 conferido livre.
"""
import hashlib
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
LOGS_DIR = RAIZ / "scripts" / "logs"


def sha256(caminho):
    """Impressao digital do arquivo: uma sequencia de 64 caracteres que muda
    se um unico byte do arquivo mudar. Serve para provar, depois, que o
    arquivo usado e exatamente o mesmo que esta no computador."""
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def rel(caminho):
    """Mostra o caminho a partir da raiz do repositorio (mais facil de ler)."""
    try:
        return Path(caminho).resolve().relative_to(RAIZ).as_posix()
    except ValueError:
        return Path(caminho).as_posix()


def versoes(*nomes):
    """Devolve 'pandas 3.0.3 · numpy 2.4.6 ...' para as bibliotecas pedidas."""
    out = []
    for n in nomes:
        try:
            mod = __import__(n)
            out.append(f"{n} {getattr(mod, '__version__', '?')}")
        except Exception:
            out.append(f"{n} (nao instalado)")
    return " · ".join(out)


class Log:
    """Caderno de anotacoes de UMA execucao. O script vai chamando
    .entrada(), .saida(), .linha() e .aviso(); no fim, .gravar() escreve o
    arquivo em scripts/logs/."""

    def __init__(self, numero, script_path, rotulo, parametros=None, bibliotecas=()):
        self.numero = str(numero)
        self.script_path = Path(script_path)
        self.rotulo = rotulo
        self.parametros = dict(parametros or {})
        self.bibliotecas = bibliotecas
        self.t0_utc = datetime.now(timezone.utc)
        self.t0_local = datetime.now()
        self._entradas, self._saidas, self._linhas, self._avisos = [], [], [], []
        self._vistos_in, self._vistos_out = set(), set()

    # -- registro de arquivos ------------------------------------------------
    def entrada(self, caminho, nota=""):
        """Anota um arquivo LIDO (com SHA-256). Repeticoes sao ignoradas."""
        p = Path(caminho)
        if str(p) in self._vistos_in:
            return p
        self._vistos_in.add(str(p))
        self._entradas.append((rel(p), sha256(p), p.stat().st_size, nota))
        return p

    def saida(self, caminho, nota=""):
        """Anota um arquivo GRAVADO (com SHA-256, calculado depois de gravar)."""
        p = Path(caminho)
        if str(p) in self._vistos_out:
            self._saidas = [s for s in self._saidas if s[0] != rel(p)]
        self._vistos_out.add(str(p))
        self._saidas.append((rel(p), sha256(p), p.stat().st_size, nota))
        return p

    # -- texto livre ---------------------------------------------------------
    def linha(self, texto=""):
        """Anota uma linha no corpo do log e mostra na tela."""
        self._linhas.append(str(texto))
        print(texto)

    def aviso(self, texto):
        self._avisos.append(str(texto))
        print(f"[AVISO] {texto}")

    # -- gravacao ------------------------------------------------------------
    def gravar(self):
        LOGS_DIR.mkdir(parents=True, exist_ok=True)
        base = f"{self.numero}_{self.t0_local.strftime('%Y%m%d_%H%M')}"
        destino, n = LOGS_DIR / f"{base}.log", 2
        while destino.exists():                      # nunca sobrescreve um log
            destino, n = LOGS_DIR / f"{base}_{n}.log", n + 1
        t1_utc = datetime.now(timezone.utc)
        L = [
            f"LOG DE EXECUCAO - {rel(self.script_path)}  {self.rotulo}",
            f"inicio_utc: {self.t0_utc.strftime('%Y-%m-%d %H:%M:%S')} UTC   "
            f"fim_utc: {t1_utc.strftime('%Y-%m-%d %H:%M:%S')} UTC   "
            f"(hora local do inicio: {self.t0_local.strftime('%Y-%m-%d %H:%M:%S')})",
            f"duracao_segundos: {(t1_utc - self.t0_utc).total_seconds():.0f}",
            f"python: {sys.version.split()[0]} ({platform.platform()})",
            f"bibliotecas: {versoes(*self.bibliotecas)}",
            f"script_sha256: {sha256(self.script_path)}",
            "",
            "PARAMETROS:",
        ]
        L += [f"  {k} = {v}" for k, v in self.parametros.items()] or ["  (nenhum)"]
        L += ["", f"ENTRADAS ({len(self._entradas)} arquivos; caminho | bytes | sha256):"]
        L += [f"  {c} | {b} | {h}" + (f" | {n_}" if n_ else "") for c, h, b, n_ in self._entradas] or ["  (nenhuma)"]
        L += ["", "CORPO (N por especificacao, contagens e resultados resumidos):"]
        L += [f"  {x}" for x in self._linhas]
        L += ["", f"SAIDAS ({len(self._saidas)} arquivos; caminho | bytes | sha256):"]
        L += [f"  {c} | {b} | {h}" + (f" | {n_}" if n_ else "") for c, h, b, n_ in self._saidas] or ["  (nenhuma)"]
        L += ["", "AVISOS:"] + ([f"  {a}" for a in self._avisos] or ["  nenhum"])
        destino.write_text("\n".join(L) + "\n", encoding="utf-8")
        print(f"\nLog: {rel(destino)}")
        return destino
