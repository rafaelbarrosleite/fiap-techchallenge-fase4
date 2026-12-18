"""Anomalias nos sinais vitais: limites clínicos, desvio do próprio paciente e Isolation Forest."""

from __future__ import annotations

from datetime import datetime

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from monitoramento.fusion.events import Evento

ORIGEM = "sinais_vitais"


def _valor(v: float, sinal: dict) -> str:
    n = f"{round(v, 1):g}".replace(".", ",")  # com uma casa: 89,8 não aparece como "90 (limite 90)"
    return n + ("%" if sinal["unidade"] == "%" else f" {sinal['unidade']}")


def limpar(df: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Uma linha por minuto, com valores implausíveis (sensor solto, artefato) como ausentes."""
    g = df.set_index("momento").sort_index()
    g = g[~g.index.duplicated()].asfreq("min")
    return pd.DataFrame({s: g[s].where(g[s].between(*c["plausivel"])) for s, c in cfg["sinais"].items()})


def medidas(limpo: pd.DataFrame, cfg: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Sinais suavizados e z-score robusto contra as horas anteriores do mesmo paciente."""
    j = cfg["suavizacao_min"]
    suave = limpo.rolling(j, min_periods=j // 2 + 1).median().where(limpo.notna())
    base = suave.shift(1).rolling(cfg["linha_base_min"], min_periods=cfg["linha_base_validos_min"])
    piso = pd.Series({s: c["dispersao_min"] for s, c in cfg["sinais"].items()})
    dispersao = ((base.quantile(0.75) - base.quantile(0.25)) / 1.349).clip(lower=piso, axis=1)
    return suave, (suave - base.median()) / dispersao


def _trechos(mascara: np.ndarray, persistencia: int, unir: int) -> list[tuple[int, int, int]]:
    """(início, fim, detecção) dos trechos com pelo menos `persistencia` minutos seguidos, unindo os próximos."""
    d = np.flatnonzero(np.diff(np.r_[False, mascara, False].astype(int)))
    saida: list[tuple[int, int, int]] = []
    for a, b in zip(d[::2].tolist(), d[1::2].tolist(), strict=True):
        if b - a < persistencia:
            continue
        if saida and a - saida[-1][1] <= unir:
            saida[-1] = (saida[-1][0], b - 1, saida[-1][2])
        else:
            saida.append((a, b - 1, a + persistencia - 1))
    return saida


def treinar(zs: list[pd.DataFrame], cfg: dict) -> IsolationForest:
    c = cfg["isolation_forest"]
    x = pd.concat(zs).dropna().to_numpy()
    return IsolationForest(n_estimators=c["arvores"], contamination=c["contaminacao"], random_state=c["semente"]).fit(x)


def detectar(paciente: str, suave: pd.DataFrame, z: pd.DataFrame, cfg: dict, modelo: IsolationForest | None = None,
             metodos: tuple[str, ...] = ("limite", "desvio", "isolation_forest")) -> list[Evento]:
    t: list[datetime] = list(suave.index.to_pydatetime())
    pers, unir = cfg["persistencia_min"], cfg["unir_min"]
    eventos: list[Evento] = []
    ocupado = np.zeros(len(t), dtype=bool)

    for s, c in cfg["sinais"].items():
        v, zv = suave[s].to_numpy(), z[s].to_numpy()
        for lado, chave, sinal in (("abaixo", "limite_min", -1), ("acima", "limite_max", 1)):
            if lado not in c:
                continue
            lim = (v < c[chave]) if sinal < 0 else (v > c[chave])
            lim &= "limite" in metodos
            desvio = (sinal * zv >= cfg["z_min"]) & ("desvio" in metodos)
            for a, b, det in _trechos(lim | desvio, pers, unir):
                pior = float(np.nanmin(v[a:b + 1]) if sinal < 0 else np.nanmax(v[a:b + 1]))
                # Um minuto isolado além do limite não basta para gravidade alta.
                clinicos = _trechos(lim[a:b + 1], pers, 0)
                usados = [n for n, m in (("limite", clinicos), ("desvio", desvio[a:b + 1].any())) if m]
                antes = v[max(0, a - cfg["linha_base_min"]):a]
                habitual = f"mediana anterior {np.nanmedian(antes):.0f}" if np.isfinite(antes).any() else "sem histórico"
                alta_em = a + clinicos[0][2] if clinicos else None

                def texto(valor: float, clinico: bool, verbo: str, c=c, chave=chave, habitual=habitual) -> str:
                    return f"{c['nome']} {verbo} {_valor(valor, c)} ({f'limite {c[chave]}; ' if clinico else ''}{habitual})"

                eventos.append(Evento(
                    paciente, ORIGEM, c[lado], "alta" if clinicos else "media", t[a], t[b], t[det],
                    texto(pior, bool(clinicos), "chegou a"), "+".join(usados),
                    descricao_inicial=texto(v[det], bool(clinicos) and alta_em <= det, "em"),
                    agravado_em=t[alta_em] if clinicos and alta_em > det else None))
                ocupado[max(0, a - unir):b + unir + 1] = True

    if modelo is not None and "isolation_forest" in metodos:
        ok = z.notna().all(axis=1).to_numpy()
        fora = np.zeros(len(t), dtype=bool)
        if ok.any():
            fora[ok] = modelo.predict(z[ok].to_numpy()) == -1
        for a, b, det in _trechos(fora, pers, unir):
            if ocupado[a:b + 1].any():
                continue  # já há evento com causa conhecida neste período
            pico = z.iloc[a:b + 1].abs().max().sort_values(ascending=False).index[:2]
            nomes = " e ".join(f"{cfg['sinais'][s]['nome'].lower()} "
                               f"{_valor(suave[s].iloc[a:b + 1].median(), cfg['sinais'][s])}" for s in pico)
            eventos.append(Evento(paciente, ORIGEM, "combinacao_incomum", "baixa", t[a], t[b], t[det],
                                  f"Combinação incomum de sinais: {nomes}", "isolation_forest"))
    return sorted(eventos, key=lambda e: e.inicio)


def sem_sinal(paciente: str, limpo: pd.DataFrame, cfg: dict) -> list[Evento]:
    """Sensor sem leitura válida: não é piora do paciente, mas o monitoramento está cego."""
    t = list(limpo.index.to_pydatetime())
    return [Evento(paciente, ORIGEM, "sem_sinal", "baixa", t[a], t[b], t[det],
                   f"{c['nome']} sem leitura válida por {b - a + 1} min", "cobertura",
                   f"{c['nome']} sem leitura válida há {cfg['sem_sinal_min']} min")
            for s, c in cfg["sinais"].items()
            for a, b, det in _trechos(limpo[s].isna().to_numpy(), cfg["sem_sinal_min"], 0)]


def analisar(df: pd.DataFrame, cfg: dict) -> list[Evento]:
    """Todos os pacientes. O Isolation Forest de cada um é treinado só com os outros."""
    limpos = {p: limpar(g, cfg) for p, g in df.groupby("paciente_id")}
    m = {p: medidas(x, cfg) for p, x in limpos.items()}
    eventos = []
    for p, (suave, z) in m.items():
        outros = [mz for q, (_, mz) in m.items() if q != p]
        eventos += detectar(p, suave, z, cfg, treinar(outros, cfg) if outros else None) + sem_sinal(p, limpos[p], cfg)
    return eventos
