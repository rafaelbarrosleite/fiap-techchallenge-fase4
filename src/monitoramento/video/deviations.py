"""Repetições e desvios do exercício: regras sobre as medidas (OpenPose) e os objetos (YOLOv8)."""

from __future__ import annotations

from dataclasses import asdict, dataclass

import cv2
import numpy as np
import pandas as pd
from scipy.signal import find_peaks

from monitoramento.video.objects import Deteccao

TIPOS = ("amplitude_reduzida", "inclinacao_tronco", "assimetria", "obstaculo_area_critica", "queda", "fora_da_area")


@dataclass(frozen=True)
class Desvio:
    tipo: str
    gravidade: str
    inicio_s: float
    fim_s: float
    valor: float
    limite: float
    descricao: str

    def como_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class Repeticao:
    numero: int
    inicio: int  # índices na tabela de medidas
    topo: int
    fim: int
    amplitude: float


def contar_repeticoes(sinal: np.ndarray, proeminencia: float) -> list[Repeticao]:
    """Cada repetição é um pico do sinal seguido de retorno.

    Uma posição já flexionada no começo do clipe conta (sentado -> levanta); no fim, não
    (a última descida termina sentada, sem levantar).
    """
    s = pd.Series(sinal, dtype=float).interpolate(limit_direction="both").to_numpy()
    if len(s) < 3 or np.isnan(s).any():
        return []
    estendido = np.concatenate([[s.min()], s, [s.min()]])
    picos, _ = find_peaks(estendido, prominence=proeminencia)
    picos = picos - 1
    reps = []
    for k, topo in enumerate(picos):
        ant, prox = picos[k - 1] if k else 0, picos[k + 1] if k + 1 < len(picos) else len(s) - 1
        ini = ant + int(np.argmin(s[ant:topo + 1]))
        fim = topo + int(np.argmin(s[topo:prox + 1]))
        if s[topo] - s[topo:].min() < proeminencia:
            continue
        reps.append(Repeticao(len(reps) + 1, ini, int(topo), fim, float(s[topo])))
    return reps


def intervalos(mascara: np.ndarray, tempos: np.ndarray, duracao_min: float, folga: float = 0.3):
    """Trechos (i, j) em que a condição dura pelo menos `duracao_min`, unindo interrupções até `folga`."""
    idx = np.flatnonzero(mascara)
    if len(idx) == 0:
        return []
    passo = float(np.median(np.diff(tempos))) if len(tempos) > 1 else 0.0
    cortes = np.flatnonzero(np.diff(tempos[idx]) > folga + passo + 1e-6)
    trechos = zip(idx[np.r_[0, cortes + 1]], idx[np.r_[cortes, len(idx) - 1]], strict=True)
    return [(int(i), int(j)) for i, j in trechos if tempos[j] - tempos[i] + passo >= duracao_min - 1e-6]


def na_zona(ponto: tuple[float, float], zona_px: np.ndarray) -> bool:
    return cv2.pointPolygonTest(zona_px.astype(np.float32), (float(ponto[0]), float(ponto[1])), False) >= 0


def zona_em_pixels(zona: list, largura: int, altura: int) -> np.ndarray:
    return np.array(zona, dtype=float) * [largura, altura]


def caixa_do_paciente(objetos: list[Deteccao], pe: tuple[float, float] | None) -> Deteccao | None:
    """A pessoa detectada pelo YOLO mais próxima do paciente seguido; sem pose, a maior."""
    pessoas = [o for o in objetos if o.classe == "person"]
    if not pessoas:
        return None
    if pe is None or np.isnan(pe).any():
        return max(pessoas, key=lambda o: (o.caixa[2] - o.caixa[0]) * (o.caixa[3] - o.caixa[1]))
    return min(pessoas, key=lambda o: np.hypot(o.base[0] - pe[0], o.base[1] - pe[1]))


def limites(cfg: dict, exercicio: str, referencia: dict | None) -> dict:
    """Limites do exercício; com uma execução de referência, passam a ser relativos a ela."""
    lim = dict(cfg["exercicios"][exercicio])
    if referencia:
        if referencia["exercicio"] != exercicio:
            raise ValueError(f"A referência é de {referencia['exercicio']!r}, não de {exercicio!r}.")
        r, mg = referencia["resumo"], cfg["margens_referencia"]
        for chave, medida, sinal in (("amplitude_min", "amplitude_mediana", -1),
                                     ("inclinacao_tronco_max", "inclinacao_maxima", 1),
                                     ("assimetria_max", "assimetria_mediana", 1)):
            if chave in lim and r.get(medida) is not None:
                lim[chave] = round(r[medida] + sinal * mg[chave], 1)
    return lim


def assimetrias(df: pd.DataFrame, reps: list[Repeticao]) -> list[float]:
    """Diferença entre a elevação máxima dos dois braços em cada repetição."""
    d, e = df["elevacao_braco_d"], df["elevacao_braco_e"]
    return [abs(float(d[r.inicio:r.fim + 1].max() - e[r.inicio:r.fim + 1].max())) for r in reps]


def _num(v: float, casas: int = 1) -> float | None:
    return round(float(v), casas) if np.isfinite(v) else None


def resumir(df: pd.DataFrame, exercicio: str, reps: list[Repeticao]) -> dict:
    """Medidas do clipe, usadas no relatório e como referência para outros clipes."""
    r = {"duracao_s": _num(df["tempo_s"].iloc[-1] - df["tempo_s"].iloc[0]),
         "quadros_analisados": len(df),
         "quadros_com_pose": _num(df["inclinacao_tronco"].notna().mean(), 3),
         "inclinacao_maxima": _num(df["inclinacao_tronco"].quantile(0.98))}
    if reps or exercicio != "marcha":
        r["repeticoes"] = len(reps)
        r["amplitude_mediana"] = _num(np.median([x.amplitude for x in reps])) if reps else None
        ciclos = np.diff(df["tempo_s"].to_numpy()[[x.topo for x in reps]]) if len(reps) > 1 else []
        r["ritmo_s"] = _num(np.median(ciclos)) if len(ciclos) else None
    if exercicio == "elevacao_bracos":
        a = [x for x in assimetrias(df, reps) if np.isfinite(x)]
        r["assimetria_mediana"] = _num(np.median(a)) if a else None
    return r


def detectar(df: pd.DataFrame, objetos: list[list[Deteccao]], exercicio: str, cfg: dict, tamanho: tuple[int, int],
             referencia: dict | None = None) -> tuple[list[Desvio], list[Repeticao]]:
    """Aplica as regras do exercício. `tamanho` é (largura, altura) do quadro."""
    if exercicio not in cfg["exercicios"]:
        raise ValueError(f"Exercício desconhecido: {exercicio!r}. Use um de {sorted(cfg['exercicios'])}.")
    lim, t = limites(cfg, exercicio, referencia), df["tempo_s"].to_numpy()
    desvios: list[Desvio] = []

    def registrar(tipo: str, i: int, j: int, valor: float, limite: float, descricao: str) -> None:
        desvios.append(Desvio(tipo, cfg["gravidade"][tipo], round(float(t[i]), 2), round(float(t[j]), 2),
                              round(float(valor), 2), round(float(limite), 2), descricao))

    pes = df[["pe_x", "pe_y"]].to_numpy()
    paciente = [caixa_do_paciente(o, p) for o, p in zip(objetos, pes, strict=True)]

    # Queda: pelo esqueleto ou, se a pose falhar com a pessoa deitada, pela caixa do YOLO.
    q = cfg["queda"]
    proporcao = np.array([c.proporcao if c else np.nan for c in paciente])
    incl = df["inclinacao_tronco"].to_numpy()
    deitado = ((incl > q["inclinacao_min"]) & (df["altura_quadril"].to_numpy() < q["altura_quadril_max"])
               | (proporcao > q["proporcao_caixa_min"]))
    caido = np.zeros(len(df), dtype=bool)
    for i, j in intervalos(deitado, t, q["duracao_min_s"], folga=0.5):
        caido[i:j + 1] = True
        maximo = np.nanmax(incl[i:j + 1]) if np.isfinite(incl[i:j + 1]).any() else np.nan
        pela_pose = np.isfinite(maximo) and maximo > q["inclinacao_min"]
        registrar("queda", i, j, maximo if pela_pose else np.nanmax(proporcao[i:j + 1]),
                  q["inclinacao_min"] if pela_pose else q["proporcao_caixa_min"],
                  f"Paciente deitado no chão por {t[j] - t[i]:.1f} s")

    reps: list[Repeticao] = []
    if "sinal" in lim:
        reps = contar_repeticoes(df[lim["sinal"]].to_numpy(), lim["proeminencia_min"])
        for r in reps:
            if r.amplitude < lim["amplitude_min"]:
                registrar("amplitude_reduzida", r.inicio, r.fim, r.amplitude, lim["amplitude_min"],
                          f"Repetição {r.numero}: amplitude de {r.amplitude:.0f}°, abaixo de {lim['amplitude_min']:.0f}°")
        if "assimetria_max" in lim:
            for r, dif in zip(reps, assimetrias(df, reps), strict=True):
                if dif > lim["assimetria_max"]:
                    registrar("assimetria", r.inicio, r.fim, dif, lim["assimetria_max"],
                              f"Repetição {r.numero}: diferença de {dif:.0f}° entre os braços")

    if "inclinacao_tronco_max" in lim:
        for i, j in intervalos((incl > lim["inclinacao_tronco_max"]) & ~caido, t, lim["duracao_min_s"]):
            v = np.nanmax(incl[i:j + 1])
            registrar("inclinacao_tronco", i, j, v, lim["inclinacao_tronco_max"],
                      f"Tronco inclinado até {v:.0f}° (limite {lim['inclinacao_tronco_max']:.0f}°)")

    if "zona" in lim:
        zona = zona_em_pixels(lim["zona"], *tamanho)
        # Posição no chão: tornozelos do OpenPose; sem eles, a base da caixa do YOLO.
        chao = [tuple(p) if np.isfinite(p).all() else (c.base if c else None) for p, c in zip(pes, paciente, strict=True)]
        fora = np.array([p is not None and not na_zona(p, zona) for p in chao]) & ~caido
        for i, j in intervalos(fora, t, lim["fora_da_area_min_s"]):
            registrar("fora_da_area", i, j, t[j] - t[i], lim["fora_da_area_min_s"],
                      f"Paciente fora da área de caminhada por {t[j] - t[i]:.1f} s")
        obstaculos = set(cfg["objetos"]["obstaculos"])
        for classe in sorted(obstaculos):
            presente = np.array([any(o.classe == classe and na_zona(o.base, zona) for o in os_) for os_ in objetos])
            for i, j in intervalos(presente, t, lim["obstaculo_min_s"], folga=1.5):
                registrar("obstaculo_area_critica", i, j, t[j] - t[i], lim["obstaculo_min_s"],
                          f"Objeto na área de caminhada ({classe}) por {t[j] - t[i]:.1f} s")

    return sorted(desvios, key=lambda d: (d.inicio_s, d.tipo)), reps
