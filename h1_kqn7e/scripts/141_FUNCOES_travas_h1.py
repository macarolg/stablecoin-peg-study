# -*- coding: utf-8 -*-
"""
SCRIPT: 141_FUNCOES_travas_h1.py
OBJETIVO: prender os scripts 140 e 141 à versão exata que foi registrada no OSF.
HIPÓTESE(S) ATENDIDA(S): H1 (numeração oficial do MAPA_HIPOTESES_H1-H8.md), só como apoio.
ENTRADAS: 05_CONGELAMENTO_H1.json e o estado do Git.
SAÍDAS: 05_CONGELAMENTO_H1.json, só quando chamado com --congelar (depois da aprovação da autora).
DECISÕES METODOLÓGICAS: plano v5 da H1, seção 10.
DEPENDE DE: 142_FUNCOES_travas_kraken.py (as mesmas funções, com outra lista de arquivos).
COMO EXECUTAR: só para congelar: python -X utf8 scripts/141_FUNCOES_travas_h1.py --congelar
TESTES E VALIDAÇÕES: modo --ensaio do script 141.
AMBIENTE: Python 3.13 (só biblioteca padrão).
HISTÓRICO:
  - 2026-12-16 — só o endereço do plano mudou (pasta «H1-posterior com estresse contínuo OSF Kqn7e»); nenhuma conta mudou.
  - 2026-12-16 — planos presos ao arquivo registrado no OSF (kqn7e).
  - 2026-12-16 — criado depois da revisão crítica: um novo commit, sozinho, abriria as travas antigas.
"""
import importlib.util
import json
import sys
from pathlib import Path

_s = importlib.util.spec_from_file_location("travas142", Path(__file__).resolve().parent / "142_FUNCOES_travas_kraken.py")
T = importlib.util.module_from_spec(_s)
_s.loader.exec_module(T)
# Pasta em que a autora guardou os dois planos registrados.
PASTA_H1 = "documentos/H1-posterior com estresse contínuo OSF Kqn7e/"
T.CONGELADO = T.PLANO / "05_CONGELAMENTO_H1.json"
T.ARQUIVOS_DO_PLANO = [
    PASTA_H1 + "ESPECIFICACAO_H1_v5_2026-12-16.md", PASTA_H1 + "ESPECIFICACAO_SENSIBILIDADE_HAC_H1_v4_2026-12-16.md",
    "scripts/141_ANALISE_h1_estresse_continuo_e_diagnosticos.py", "scripts/140_ANALISE_h1_margem_de_erro_tres_metodos.py",
    "scripts/141_FUNCOES_travas_h1.py", "scripts/142_FUNCOES_travas_kraken.py",
    "scripts/139_TESTE_erro_padrao_h1_calendario_real_desvio_inventado.py", "scripts/119_FUNCOES_sensibilidade_hac.py",
    "scripts/69_ANALISE_lote1_h1_D67_D72.py"]

# Impressão digital dos dois planos anexados ao registro kqn7e (lida na página pública do OSF em 16/12/2026).
REGISTRADO = {PASTA_H1 + "ESPECIFICACAO_H1_v5_2026-12-16.md": "a4d06959bd055bc83b4a3729796a985d61f82f36914fe2bfc2b4a6909900dbac",
              PASTA_H1 + "ESPECIFICACAO_SENSIBILIDADE_HAC_H1_v4_2026-12-16.md": "f9cbe511d35f3468dbc541b61c7c0764e644840e6c7e5e6c3c85c5721f0cdd77"}


def confere_registrado():
    """Os planos do computador têm de ser, byte a byte, os que estão no OSF. Não há motivo que dispense."""
    for p, h in REGISTRADO.items():
        if T.sha256(T.RAIZ / p) != h:
            raise T.Parada(f"{p} é diferente do arquivo registrado no OSF (kqn7e).")


def opcao(nome):
    """Lê o texto que vem depois de uma opção na linha de comando (vazio se não houver)."""
    return sys.argv[sys.argv.index(nome) + 1] if nome in sys.argv and sys.argv.index(nome) + 1 < len(sys.argv) else ""


def libera(trava, ja_tem_resultado, parar):
    """Confere tudo e grava a trava de execução única. Erro no meio: só refaz com motivo escrito."""
    try:
        confere_registrado()
        aut = T.confere_autorizacao(opcao("--osf"), opcao("--motivo"))
    except T.Parada as e:
        parar(str(e))
    if ja_tem_resultado:
        parar("já existe resultado gravado; o plano prevê uma execução só.")
    motivo = opcao("--apos-erro")
    if trava.exists() and len(motivo) < 20:
        parar("a execução anterior parou no meio. Guarde o log, registre a correção no DATALOG e no OSF e escreva o motivo em --apos-erro.")
    trava.parent.mkdir(parents=True, exist_ok=True)
    with open(trava, "a", encoding="utf-8") as f:
        f.write(json.dumps({**aut, "apos_erro": motivo}, ensure_ascii=False) + "\n")
    return aut


if __name__ == "__main__":
    if sys.argv[1:] != ["--congelar"]:
        sys.exit("Use --congelar, só depois da aprovação final da autora.")
    try:
        confere_registrado()
        print(json.dumps(T.congela(), ensure_ascii=False, indent=2))
    except T.Parada as e:
        sys.exit(f"PARADA: {e}")
