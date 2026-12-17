# -*- coding: utf-8 -*-
"""
SCRIPT: 143_ANALISE_h2_kraken_semanas_comparacao.py
STATUS: análise DESCRITIVA e POSTERIOR; execução única; trancada até o registro no OSF.
OBJETIVO: dizer quanto oscilou, nas semanas comuns da Kraken (2021 a 2026), a diferença entre USDC e
  USDT, e onde fica a semana do SVB nessa história.
HIPÓTESE(S) ATENDIDA(S): H2, especificidade ao emissor (numeração oficial do MAPA_HIPOTESES_H1-H8.md).
ENTRADAS (caminho relativo à raiz; só leitura):
  - dados/publicos/kraken_ohlcvt_2021_2026/{USDCUSD,USDTUSD}_1.parquet e MANIFESTO_142.json (script 142)
  - dados/publicos/intraday_eventos/kraken_{USDCUSD,USDTUSD}_{FTX,SVB,TARIFAS,OUSD}.parquet (script 26)
  - dados/publicos/_QUARENTENA_COLETA_2026-11/KRAKEN_BASE_28D/velas_analisaveis/*.parquet (script 83; base já
    aberta com autorização em 09/11/2026; só a pasta manteve o nome)
  - dados/brutos_bloomberg/base_regressao_completa.parquet (só a coluna VIX)
  - dados/publicos/estresse_cripto/estresse_cripto_diario.parquet (só dvol_fech; script 59)
  - outputs/tabelas/H2_BLOCOS_2026-11/106_blocos_20261119_172814.csv (semanas da Bitfinex já calculadas)
SAÍDAS (outputs/tabelas/H2_KRAKEN_SEMANAS_2026-12/; nada é sobrescrito):
  - 143_travas_<ts>.json · 143_principal_<ts>.csv · 143_bateria_<ts>.csv · 143_blocos_<ts>.csv
  - 143_INICIADO.txt e 143_CONCLUIDO.txt (provam a execução única)
  - scripts/logs/143_<AAAAMMDD_HHMM>.log
DECISÕES METODOLÓGICAS (fonte: especificação v3, seção indicada):
  - Medida, blocos, base e exclusões (§4): as funções do script 106, carregadas sem cópia e sem mudança.
  - Frases para cada resultado (§5) e bateria fechada (§6) escritas antes do download.
  - Travas (§8): carimbo de tempo, reprodução do T do SVB, degrau de preço e contagem de semanas.
  - Erro no meio (§8.8): há saída para consertar e refazer, sempre com motivo e rótulo no log.
VARIÁVEIS CRIADAS: d (bps) = (preço − 1) × 10.000; AD (bps) = d − mediana da base de 28 dias;
  ΔAD (bps) = AD do USDC − AD do USDT; T (bps) = média de ΔAD no bloco de 8 dias;
  posição = (k + 1)/(N + 1), fração entre 0 e 1 (não é valor-p).
EQUAÇÃO ESTIMADA: só na verificação «e»: T = a + bM·fM + bD·fD + u, nas semanas comuns (fM e fD = fração
  dos 8 dias com VIX alto e com DVOL alto). Nenhum erro-padrão é usado.
DEPENDE DE: scripts 142 (coleta), 106 (funções; NÃO é reexecutado), 76_FUNCOES (log).
COMO EXECUTAR (da raiz, nesta ordem):
  python -X utf8 scripts/143_TESTE_dados_inventados_kraken.py
  python -X utf8 scripts/143_ANALISE_h2_kraken_semanas_comparacao.py --travas   --osf <código>
  python -X utf8 scripts/143_ANALISE_h2_kraken_semanas_comparacao.py --executar --osf <código>
TESTES E VALIDAÇÕES: scripts/143_TESTE_dados_inventados_kraken.py.
USADO EM: Seção 4.2, Tabela A.1 e Limitações, qualquer que seja o resultado.
LIMITAÇÕES DE REPRODUÇÃO: a verificação «e» usa o VIX da base Bloomberg, que não pode ser publicada.
AMBIENTE: Python 3.13, pandas 3.0.3, numpy 2.4.6.
HISTÓRICO:
  - 2026-12-16 — criado, antes de qualquer download.
  - 2026-12-16 — revisão crítica: conferência do carimbo só no intervalo exato de cada base antiga; teste «a»
    confere a semana do SVB; trava que falha gera a frase 5; rótulo da saída conforme o que já foi visto;
    cruzamento com a Bitfinex para se sair vazio; teste «i» declarado descritivo.
"""
import argparse
import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent


def carrega(nome):
    """Carrega outro script como biblioteca (o nome começa com número, então «import» não serve)."""
    s = importlib.util.spec_from_file_location("m" + nome[:3] + str(abs(hash(nome))), AQUI / nome)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


TR = carrega("142_FUNCOES_travas_kraken.py")
F = carrega("106_ANALISE_h2_diferenca_usdc_usdt_blocos.py")       # só as funções; o 106 não roda de novo
SAIDA = RAIZ / "outputs" / "tabelas" / "H2_KRAKEN_SEMANAS_2026-12"

# ---------------------------------------------------------------- parâmetros fixados (especificação v3)
T_SVB_CONHECIDO, TOL_T = -161.746875, 1.0        # §8.3: valor já visto no script 106, robustez 6
MIN_IGUAIS, MIN_PRESENCA = 0.999, 0.99           # §8.2
PISO, PISO_AJ = 40, 30                           # §6
CORTE_EUROPA = pd.Timestamp("2025-04-02")        # §6-j: cai dentro da zona excluída das Tarifas
EVENTOS = ["FTX", "SVB", "TARIFAS", "OUSD"]


# ================================================================ 1. POSIÇÃO E FRASES (§5)
def posicao(valores, v_svb, lado="baixo"):
    """Conta quantas semanas comuns são tão ou mais extremas que a do SVB.
    lado: «baixo» = tão negativas; «alto» = tão positivas; «modulo» = tão grandes sem olhar o sinal."""
    x = np.asarray(valores, dtype=float)
    if np.isnan(x).any() or np.isnan(v_svb):
        raise TR.Parada("Semana válida sem valor: erro de programa.")
    k = int({"baixo": x <= v_svb, "alto": x >= v_svb, "modulo": np.abs(x) >= abs(v_svb)}[lado].sum())
    return k, len(x), (k + 1) / (len(x) + 1)


def frase(k, N, pos, datas="", motivo=""):
    """Escolhe UMA das cinco frases escritas antes de ver o resultado."""
    if motivo or N < PISO:
        return 5, f"A comparação na Kraken não pôde ser avaliada ({motivo or f'só {N} semanas válidas'})."
    if k == 0 and pos <= 0.05:
        return 1, f"Na Kraken, nenhuma das {N} semanas comuns teve diferença tão negativa."
    if pos <= 0.05:
        return 2, f"Na Kraken, {k} das {N} semanas comuns tiveram diferença igual ou mais negativa ({datas})."
    if pos <= 0.20:
        return 3, "Na Kraken, a semana do SVB não se destaca com clareza; a raridade depende da corretora."
    return 4, "Na Kraken, a semana do SVB não foi rara; a raridade é própria da Bitfinex."


# ================================================================ 2. TRAVAS (§8)
def trava_carimbo(novo, ref):
    """Compara o arquivo novo com os minutos que a pesquisa já tinha montado, negócio a negócio.
    Só duas convenções: o carimbo marca o início do minuto (0) ou o fim (−1 minuto).
    Passa a que tiver, ao mesmo tempo, 99,9% de fechamentos iguais e 99% dos mesmos minutos."""
    res = []
    for desl in (0, -1):
        n = novo.assign(time=novo["time"] + pd.Timedelta(minutes=desl))
        lim = np.zeros(len(n), dtype=bool)
        for a, z in ref["blocos"]:                 # só o intervalo exato de cada base antiga (pontas incluídas)
            lim |= ((n["time"] >= a) & (n["time"] <= z)).to_numpy()
        m = n[lim].merge(ref["dados"], on="time", how="outer", suffixes=("_n", "_r"), indicator=True)
        c = m[m["_merge"] == "both"]
        iguais = float((np.abs(c["close_n"] - c["close_r"]) < 1e-9).mean()) if len(c) else 0.0
        res.append({"deslocamento_min": desl, "minutos_comuns": len(c), "so_no_arquivo": int((m["_merge"] == "left_only").sum()),
                    "so_na_pesquisa": int((m["_merge"] == "right_only").sum()), "iguais": iguais,
                    "presenca": len(c) / max(len(m), 1)})
    boas = [r for r in res if r["iguais"] >= MIN_IGUAIS and r["presenca"] >= MIN_PRESENCA]
    if len(boas) != 1:
        raise TR.Parada(f"TRAVA DO CARIMBO: {len(boas)} convenções passaram (esperado: 1). Detalhe: {res}")
    return boas[0]["deslocamento_min"], res


def degrau_por_ano(m):
    """Menor diferença entre dois preços distintos, por ano, em bps (o «degrau» de preço da corretora)."""
    out = {}
    for ano, g in m.groupby(m["time"].dt.year):
        u = np.unique(np.round(g["close"].to_numpy(), 8))
        out[int(ano)] = round(float(np.diff(u).min() * 1e4), 3) if len(u) > 1 else None
    return out


def contagem_sem_preco(H):
    """Conta semanas válidas por ano trocando todo preço por zero: usa só a presença de negócio."""
    Z = H.copy()
    for c in ("dU", "dT"):
        Z[c] = Z[c].where(Z[c].isna(), 0.0)
    t = F.tabela_blocos(Z, F.GRADE0, F.FOLGA_PRIM, "contagem")
    v = t[t["status"] == "valido"]
    return {int(a): int(n) for a, n in v.groupby(v["inicio"].dt.year).size().items()}, len(v)


# ================================================================ 3. CÁLCULO (§4 a §6)
def semanas(H, grade0=None, folga=None):
    t = F.tabela_blocos(H, grade0 or F.GRADE0, F.FOLGA_PRIM if folga is None else folga, "kraken")
    return t, t[t["status"] == "valido"].reset_index(drop=True)


def calcula(H, flags=None, bitfinex=None):
    """Resultado principal + bateria fechada de «a» a «j». Devolve tabelas; não imprime nada."""
    tab, com = semanas(H)
    svb = F.estat_bloco(H, F.SVB_INI, F.FOLGA_PRIM)
    if not svb["valido"]:
        return {"principal": {"frase_n": 5, "frase": frase(0, 0, 1, motivo="semana do SVB sem cobertura")[1]}, "bateria": [], "blocos": tab}
    T = svb["T_media"]
    k, N, pos = posicao(com["T_media"], T)
    datas = ", ".join(com.loc[com["T_media"] <= T, "inicio"].dt.strftime("%d/%m/%Y"))
    nf, fr = frase(k, N, pos, datas)
    x = com["T_media"]
    prin = {"T_SVB_bps": T, "N": N, "k": k, "posicao": pos, "minimo": x.min(), "mediana": x.median(), "maximo": x.max(),
            "desvio_padrao": x.std(), "maior_em_modulo": x.abs().max(), "frase_n": nf, "frase": fr}
    bat = []

    def anota(letra, nome, valores, v, lado="baixo", piso=PISO, nota=""):
        """Uma linha da bateria. Abaixo do piso de semanas, o resultado é «não avaliável»."""
        if len(valores) < piso:
            bat.append({"teste": letra, "nome": nome, "valor_SVB": v, "N": len(valores), "k": None, "posicao": None, "situacao": "não avaliável", "nota": nota})
            return
        kk, nn, pp = posicao(valores, v, lado)
        bat.append({"teste": letra, "nome": nome, "valor_SVB": v, "N": nn, "k": kk, "posicao": pp,
                    "situacao": "extrema" if pp <= 0.05 else "ENFRAQUECE", "nota": nota})

    # a) outra base: 28 dias que terminam no 6º dia antes do bloco
    _, c5 = semanas(H, folga=F.FOLGA_VAR)
    s5 = F.estat_bloco(H, F.SVB_INI, F.FOLGA_VAR)
    if s5["valido"]:
        anota("a", "base com folga de 5 dias", c5["T_media"], s5["T_media"])
    else:
        bat.append({"teste": "a", "nome": "base com folga de 5 dias", "valor_SVB": None, "N": len(c5), "k": None, "posicao": None, "situacao": "não avaliável", "nota": "semana do SVB sem cobertura"})
    # b) outra grade: os blocos começam de 0 a 7 dias depois; vale o pior dos oito
    for j in range(8):
        _, cj = semanas(H, grade0=F.GRADE0 + j * F.D1)
        anota("b", f"grade deslocada {j} dia(s)", cj["T_media"], T)
    # c) e i) as mesmas semanas na Bitfinex
    if bitfinex is not None:
        com["inicio"] = com["inicio"].astype("datetime64[ns]")      # mesma resolução de data nos dois lados
        par = com.merge(bitfinex.assign(inicio=bitfinex["inicio"].astype("datetime64[ns]")), on="inicio", how="inner", suffixes=("", "_bfx"))
        if par.empty:
            raise TR.Parada("O cruzamento com a Bitfinex saiu vazio: erro de data, não resultado.")
        anota("c", "só semanas válidas nas duas corretoras", par["T_media"], T)
        r = float(np.corrcoef(par["T_media"], par["T_media_bfx"])[0, 1]) if len(par) > 2 else np.nan
        rs = float(par["T_media"].rank().corr(par["T_media_bfx"].rank())) if len(par) > 2 else np.nan
        bat.append({"teste": "i", "nome": "correlação Kraken × Bitfinex nas semanas comuns", "valor_SVB": None, "N": len(par), "k": None,
                    "posicao": None, "situacao": "descritivo", "nota": f"linear {r:.2f}; por ordem {rs:.2f}"})
    # d) mediana no lugar da média
    anota("d", "mediana de ΔAD", com["T_mediana"], svb["T_mediana"])
    # e) estresse comum: o que sobra depois de descontar VIX e DVOL
    if flags is not None:
        for vs, nm in ((("fM", "fD"), "resíduo após VIX e DVOL"), (("fM",), "resíduo após VIX")):
            R = F.rodar(H, F.GRADE0, vars_cand=vs, flags=flags)
            if "aj" in R:
                anota("e", nm, R["aj"]["residuos_placebos"], R["aj"]["r_SVB"], piso=PISO_AJ, nota=f"coeficientes {R['aj']['coef']}; fora: {R['aj']['vars_fora'] or 'nenhuma'}")
    # f) preço velho: só horas com negócio das duas moedas nos 15 minutos finais
    Hv = F.aplica_preco_velho(H)
    _, cv = semanas(Hv)
    sv = F.estat_bloco(Hv, F.SVB_INI, F.FOLGA_PRIM)
    if sv["valido"]:
        anota("f", "sem preço velho", cv["T_media"], sv["T_media"])
    else:
        bat.append({"teste": "f", "nome": "sem preço velho", "valor_SVB": None, "N": len(cv), "k": None, "posicao": None, "situacao": "não avaliável", "nota": "semana do SVB sem cobertura"})
    # g) dois sentidos e h) uma moeda por vez
    anota("g", "módulo de T", com["T_media"], T, lado="modulo")
    anota("h", "USDC sozinho (para baixo)", com["ADU_media"], svb["ADU_media"])
    anota("h", "USDT sozinho (para cima)", com["ADT_media"], svb["ADT_media"], lado="alto")
    # j) antes e depois de o USDT sair para clientes europeus
    for nm, sel in (("antes de 02/04/2025", com["inicio"] < CORTE_EUROPA), ("depois de 02/04/2025", com["inicio"] >= CORTE_EUROPA)):
        anota("j", nm, com.loc[sel, "T_media"], T)
    return {"principal": prin, "bateria": bat, "blocos": tab}


# ================================================================ 4. LEITURA DOS DADOS REAIS
def le_referencia(par, log):
    """Minutos da Kraken que a pesquisa já tinha (scripts 26 e 83): as duas pontas da conferência."""
    ev = RAIZ / "dados" / "publicos" / "intraday_eventos"
    q = RAIZ / "dados" / "publicos" / "_QUARENTENA_COLETA_2026-11" / "KRAKEN_BASE_28D" / "velas_analisaveis"
    quadros, blocos = [], []
    for e in EVENTOS:
        achados = sorted(q.glob(f"kraken_{par}_{e}_*_exec20261109_065233.parquet"))
        if len(achados) != 1:
            raise TR.Parada(f"Esperava um arquivo da base de 28 dias para {par} {e}; achei {len(achados)}.")
        for p in (ev / f"kraken_{par}_{e}.parquet", achados[0]):
            log.entrada(p)
            d = pd.read_parquet(p, columns=["time", "close"])
            d["time"] = pd.to_datetime(d["time"], utc=True).dt.tz_localize(None)
            quadros.append(d)
            blocos.append((d["time"].min(), d["time"].max()))
    dados = pd.concat(quadros).drop_duplicates(["time", "close"]).sort_values("time")
    if dados["time"].duplicated().any():
        raise TR.Parada(f"{par}: as duas bases antigas da Kraken discordam entre si.")
    dados["time"] = dados["time"].astype("datetime64[ns]")
    return {"dados": dados.reset_index(drop=True), "blocos": blocos}


def prepara(log):
    """Lê o arquivo novo e passa as travas. Devolve a tabela por hora e o relatório das travas."""
    man_p = TR.PASTA / "MANIFESTO_142.json"
    if not man_p.exists():
        raise TR.Parada("Falta baixar os dados (script 142).")
    man, rel, mins = json.loads(man_p.read_text(encoding="utf-8")), {}, {}
    log.entrada(man_p)
    for par in ("USDCUSD", "USDTUSD"):
        p = TR.PASTA / f"{par}_1.parquet"
        if TR.sha256(p) != man["arquivos"][f"{par}_1.csv"]["sha256_parquet"]:
            raise TR.Parada(f"{par}: o arquivo mudou depois da coleta.")
        log.entrada(p)
        d = pd.read_parquet(p)
        d["time"] = d["time"].astype("datetime64[ns]")
        desl, det = trava_carimbo(d[["time", "close"]], le_referencia(par, log))
        d["time"] = d["time"] + pd.Timedelta(minutes=desl)
        d = d[(d["time"] >= F.T0_DADOS) & (d["time"] < F.FIM_DADOS)]
        mins[par], rel[par] = d, {"deslocamento": desl, "conferencia": det, "degrau_bps_por_ano": degrau_por_ano(d)}
    if rel["USDCUSD"]["deslocamento"] != rel["USDTUSD"]["deslocamento"]:
        raise TR.Parada("TRAVA DO CARIMBO: as duas moedas pedem convenções diferentes.")
    H = F.monta_H(mins["USDCUSD"], mins["USDTUSD"])
    T = F.estat_bloco(H, F.SVB_INI, F.FOLGA_PRIM)["T_media"]
    rel["T_SVB_reproduzido_bps"], rel["T_SVB_ok"] = T, bool(abs(T - T_SVB_CONHECIDO) <= TOL_T)
    rel["semanas_por_ano"], rel["semanas_validas"] = contagem_sem_preco(H)
    log.linha("TRAVAS (nenhuma mostra o T das semanas comuns):")
    log.linha(json.dumps(rel, ensure_ascii=False, indent=2))
    if not rel["T_SVB_ok"]:
        raise TR.Parada(f"TRAVA 3 FALHOU: T do SVB = {T:.2f}, esperado {T_SVB_CONHECIDO:.2f} ± {TOL_T}. Leitura: não avaliável.")
    return H, rel


def main(args=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--travas", action="store_true")
    ap.add_argument("--executar", action="store_true")
    ap.add_argument("--osf", default="")
    ap.add_argument("--apos-erro", default="", help="motivo escrito, se a execução anterior parou no meio")
    ap.add_argument("--correcao-posterior", default="", help="motivo escrito, se algum resultado já foi gravado; a saída é marcada como POSTERIOR")
    ap.add_argument("--motivo", default="", help="obrigatório se algum programa mudou depois do registro no OSF")
    a = ap.parse_args(args)
    if a.travas == a.executar:
        ap.error("escolha --travas ou --executar")
    log = carrega("76_FUNCOES_log_auditoria.py").Log("143", __file__, "(travas)" if a.travas else "(EXECUÇÃO)", vars(a), ("pandas", "numpy"))
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    try:
        aut = TR.confere_autorizacao(a.osf, a.motivo)
        log.linha(f"Autorização: {aut}")
        SAIDA.mkdir(parents=True, exist_ok=True)
        ini, fim = SAIDA / "143_INICIADO.txt", SAIDA / "143_CONCLUIDO.txt"
        rotulo = ""
        ja_visto = fim.exists() or any(SAIDA.glob("143_*principal_*.csv"))      # algum resultado já foi gravado?
        if a.executar and ja_visto:
            if len(a.correcao_posterior) < 20:
                raise TR.Parada("JÁ EXECUTADO. Só se refaz como correção posterior, com motivo escrito (20 letras ou mais).")
            rotulo = "POSTERIOR_"
        elif a.executar and ini.exists() and len(a.apos_erro) < 20:
            raise TR.Parada("A execução anterior parou no meio. Para refazer, escreva o motivo em --apos-erro (20 letras ou mais).")
        if aut["mudou_desde_o_registro"] and not rotulo:
            rotulo = "CODIGO_ALTERADO_"                  # mudou antes de ver resultado: aparece no nome do arquivo
        try:
            H, rel = prepara(log)
        except TR.Parada as e:                           # trava que falha também tem frase pronta (§5)
            fr = frase(0, 0, 1, motivo=str(e).split(".")[0])[1]
            log.linha(f"FRASE PARA O TEXTO: {fr}")
            if a.executar:
                pf = SAIDA / f"143_{rotulo}principal_{ts}.csv"
                pd.DataFrame([{"frase_n": 5, "frase": fr}]).to_csv(pf, index=False)
                log.saida(pf)
            raise
        pj = SAIDA / f"143_travas_{ts}.json"
        pj.write_text(json.dumps({"autorizacao": aut, **rel}, ensure_ascii=False, indent=2), encoding="utf-8")
        log.saida(pj)
        if a.travas:
            log.linha("TRAVAS PASSARAM. Nenhuma semana comum foi calculada.")
            return 0
        with open(ini, "a", encoding="utf-8") as f:
            f.write(f"{ts} | osf {aut['osf']} | commit {aut['commit']} | após erro: {a.apos_erro} | correção: {a.correcao_posterior}\n")
        bl = F.ler_parquet(RAIZ / "dados" / "brutos_bloomberg" / "base_regressao_completa.parquet", columns=["VIX"])
        dv = F.ler_parquet(RAIZ / "dados" / "publicos" / "estresse_cripto" / "estresse_cripto_diario.parquet", columns=["dvol_fech"])
        flags, _ = F.flags_estresse(bl["VIX"], dv)
        pb = RAIZ / "outputs" / "tabelas" / "H2_BLOCOS_2026-11" / "106_blocos_20261119_172814.csv"
        log.entrada(pb)
        b = pd.read_csv(pb, parse_dates=["inicio"])
        b = b[(b["variante"] == "folga1") & (b["status"] == "valido")][["inicio", "T_media"]]
        if len(b) != 214:
            raise TR.Parada(f"Esperava 214 semanas da Bitfinex; achei {len(b)}.")
        R = calcula(H, flags, b)
        for nome, df in (("principal", pd.DataFrame([R["principal"]])), ("bateria", pd.DataFrame(R["bateria"])), ("blocos", R["blocos"])):
            p = SAIDA / f"143_{rotulo}{nome}_{ts}.csv"
            df.to_csv(p, index=False)
            log.saida(p)
        log.linha("\nRESULTADO PRINCIPAL [DESCRITIVO, POSTERIOR; a posição não é valor-p; N efetivo = 1]")
        log.linha(pd.Series(R["principal"]).to_string())
        log.linha("\nBATERIA (toda relatada)")
        log.linha(pd.DataFrame(R["bateria"]).to_string(index=False))
        with open(fim, "a", encoding="utf-8") as f:
            f.write(f"{ts} | osf {aut['osf']} | commit {aut['commit']} | {rotulo or 'execução única'}\n")
        return 0
    except TR.Parada as e:
        log.aviso(f"PARADA: {e}")
        return 2
    except Exception as e:                       # erro inesperado também fica no log
        log.aviso(f"ERRO: {type(e).__name__}: {e}")
        raise
    finally:
        log.gravar()


if __name__ == "__main__":
    sys.exit(main())
