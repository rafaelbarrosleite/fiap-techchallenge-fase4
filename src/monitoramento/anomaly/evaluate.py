"""Avaliação com gabarito: anomalias injetadas em sinais reais e novas internações sintéticas."""

from __future__ import annotations

import numpy as np
import pandas as pd

from monitoramento.anomaly import movement, prescriptions, vitals
from monitoramento.data import synthetic
from monitoramento.fusion.events import Evento

# Cada cenário altera os sinais por DURACAO minutos, com subida gradual. fator multiplica; soma adiciona.
CENARIOS = {
    "fc_alta": {"fc": ("fator", 1.4)},
    "fc_baixa": {"fc": ("fator", 0.6)},
    "pas_baixa": {"pas": ("fator", 0.7)},
    "spo2_baixa": {"spo2": ("soma", -8)},
    "fr_alta": {"fr": ("fator", 1.6)},
    "piora_discreta": {"fc": ("fator", 1.15), "pas": ("fator", 0.88), "spo2": ("soma", -2), "fr": ("fator", 1.25)},
}
METODOS = {"só limites": ("limite",), "só desvio do paciente": ("desvio",), "só Isolation Forest": ("isolation_forest",),
           "todos": ("limite", "desvio", "isolation_forest")}
DURACAO, RAMPA = 40, 10


def injetar(limpo: pd.DataFrame, i: int, cenario: dict, cfg: dict) -> pd.DataFrame:
    x = limpo.copy()
    peso = np.minimum(1, np.arange(1, DURACAO + 1) / RAMPA)
    for s, (modo, v) in cenario.items():
        col = x.columns.get_loc(s)
        orig = x.iloc[i:i + DURACAO, col].to_numpy()
        novo = orig * (1 + (v - 1) * peso) if modo == "fator" else orig + v * peso
        x.iloc[i:i + DURACAO, col] = np.clip(novo, *cfg["sinais"][s]["plausivel"])
    return x


def _janelas_livres(limpo: pd.DataFrame, eventos: list[Evento], cfg: dict, n: int, rng) -> list[int]:
    """Posições com histórico completo, sinal bom e nenhum alerta natural por perto."""
    contexto = cfg["linha_base_min"] + cfg["suavizacao_min"]
    ocupado = np.zeros(len(limpo), dtype=bool)
    for e in eventos:
        a, b = limpo.index.get_indexer([e.inicio, e.fim])
        ocupado[max(0, a - 30):b + 31] = True
    bom = limpo.notna().all(axis=1).to_numpy()
    cand = [i for i in range(contexto, len(limpo) - DURACAO)
            if not ocupado[i:i + DURACAO].any() and bom[i:i + DURACAO].mean() > 0.9]
    return sorted(rng.choice(cand, size=min(n, len(cand)), replace=False).tolist()) if cand else []


def avaliar_sinais(df: pd.DataFrame, cfg: dict, por_paciente: int = 15, semente: int = 7) -> dict:
    rng = np.random.default_rng(semente)
    limpos = {p: vitals.limpar(g, cfg) for p, g in df.groupby("paciente_id")}
    med = {p: vitals.medidas(x, cfg) for p, x in limpos.items()}
    linhas, naturais, contexto = [], [], cfg["linha_base_min"] + cfg["suavizacao_min"]
    for p, limpo in limpos.items():
        modelo = vitals.treinar([z for q, (_, z) in med.items() if q != p], cfg)
        for nome, metodos in METODOS.items():
            naturais.append({"metodo": nome, "eventos": len(vitals.detectar(p, *med[p], cfg, modelo, metodos)),
                             "dias": len(limpo) / 1440})
        livres = _janelas_livres(limpo, vitals.detectar(p, *med[p], cfg, modelo), cfg, por_paciente, rng)
        for cenario, mudanca in CENARIOS.items():
            for i in livres:
                trecho = injetar(limpo, i, mudanca, cfg).iloc[i - contexto:i + DURACAO]
                suave, z = vitals.medidas(trecho, cfg)
                ini = limpo.index[i]
                for nome, metodos in METODOS.items():
                    # O Isolation Forest sozinho não diz qual sinal mudou: qualquer evento dele na janela conta.
                    certos = [e for e in vitals.detectar(p, suave, z, cfg, modelo, metodos) if e.detectado_em >= ini
                              and (cenario == "piora_discreta" or e.tipo in (cenario, "combinacao_incomum"))]
                    atraso = min(((e.detectado_em - ini).total_seconds() / 60 for e in certos), default=np.nan)
                    linhas.append({"cenario": cenario, "metodo": nome, "atraso": atraso})
    r, nat = pd.DataFrame(linhas), pd.DataFrame(naturais).groupby("metodo").sum()
    return {"injecoes_por_cenario": int(len(r) / len(CENARIOS) / len(METODOS)),
            "recall": {c: {m: round(float(g["atraso"].notna().mean()), 3) for m, g in gc.groupby("metodo", sort=False)}
                       for c, gc in r.groupby("cenario", sort=False)},
            "atraso_mediano_min": {c: (float(a.median()) if (a := g["atraso"]).notna().any() else None)
                                   for c, g in r[r["metodo"] == "todos"].groupby("cenario", sort=False)},
            "eventos_por_paciente_dia": (nat["eventos"] / nat["dias"]).round(1).to_dict()}


def _placar(vp: int, fp: int, fn: int) -> dict:
    return {"anomalias": vp + fn, "encontradas": vp, "alarmes_falsos": fp,
            "precisao": round(vp / (vp + fp), 3) if vp + fp else None, "recall": round(vp / (vp + fn), 3) if vp + fn else None}


def avaliar_prescricoes(pacientes, catalogo: dict, cfg: dict, fracao: float, rodadas: int = 100) -> dict:
    """Compara por linha da prescrição e tipo. Uma linha pode ter dois problemas (o triplo da dose e acima do limite)."""
    tipos = synthetic.TIPOS_ANOMALIA_PRESCRICAO
    vp, fn, fp = dict.fromkeys(tipos, 0), dict.fromkeys(tipos, 0), 0
    for k in range(rodadas):
        rng = np.random.default_rng([1000, k])
        df = synthetic.gerar_prescricoes(pacientes, catalogo, rng, synthetic.escolher_com_anomalia(pacientes, fracao, rng))
        achados = {(e.paciente_id, e.inicio, e.descricao.split()[0].rstrip(":"), e.tipo)
                   for e in prescriptions.analisar(df.drop(columns="anomalia"), catalogo, cfg)}
        linhas = {(r.paciente_id, r.momento.to_pydatetime(), r.medicamento): r.anomalia
                  for r in df[df["anomalia"] != ""].itertuples()}
        for linha, tipo in linhas.items():
            (vp if (*linha, tipo) in achados else fn)[tipo] += 1
        fp += len({a[:3] for a in achados} - set(linhas))
    total = _placar(sum(vp.values()), fp, sum(fn.values()))
    return {"internacoes": rodadas * len(pacientes), "total": total,
            "recall_por_tipo": {t: round(vp[t] / (vp[t] + fn[t]), 3) if vp[t] + fn[t] else None for t in tipos}}


def avaliar_movimentacao(pacientes, passo_min: int, cfg: dict, fracao: float, rodadas: int = 100) -> dict:
    tipos = synthetic.TIPOS_ANOMALIA_MOVIMENTO
    vp, fn, fp = dict.fromkeys(tipos, 0), dict.fromkeys(tipos, 0), 0
    atrasos: dict[str, list[float]] = {t: [] for t in tipos}
    for k in range(rodadas):
        rng = np.random.default_rng([2000, k])
        df = synthetic.gerar_movimentacao(pacientes, passo_min, rng, synthetic.escolher_com_anomalia(pacientes, fracao, rng))
        eventos = movement.analisar(df.drop(columns="anomalia"), cfg)
        usados = set()
        bloco = (df["anomalia"] != df["anomalia"].shift()).cumsum()
        for (p, tipo, _), g in df[df["anomalia"] != ""].groupby(["paciente_id", "anomalia", bloco]):
            a, b = g["momento"].iloc[0], g["momento"].iloc[-1] + pd.Timedelta(minutes=passo_min)
            certos = [i for i, e in enumerate(eventos) if e.paciente_id == p and e.tipo == tipo and e.inicio < b and e.fim > a]
            usados.update(certos)
            (vp if certos else fn)[tipo] += 1
            if certos:
                atrasos[tipo].append((eventos[certos[0]].detectado_em - a).total_seconds() / 60)
        fp += len(eventos) - len(usados)
    return {"internacoes": rodadas * len(pacientes), "total": _placar(sum(vp.values()), fp, sum(fn.values())),
            "recall_por_tipo": {t: round(vp[t] / (vp[t] + fn[t]), 3) if vp[t] + fn[t] else None for t in tipos},
            "atraso_mediano_min": {t: float(np.median(a)) if a else None for t, a in atrasos.items()}}
