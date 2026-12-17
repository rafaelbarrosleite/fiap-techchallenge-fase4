"""Medidas corporais por quadro a partir dos pontos do OpenPose."""

from __future__ import annotations

import numpy as np
import pandas as pd

from monitoramento.video.pose import IDX

COLUNAS = ["flexao_joelho_d", "flexao_joelho_e", "elevacao_braco_d", "elevacao_braco_e",
           "inclinacao_tronco", "altura_quadril", "pe_x", "pe_y"]


def angulo(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> float:
    """Ângulo em graus no vértice b, entre os segmentos b-a e b-c."""
    u, v = a - b, c - b
    n = np.linalg.norm(u) * np.linalg.norm(v)
    if not np.isfinite(n) or n < 1e-9:
        return float("nan")
    return float(np.degrees(np.arccos(np.clip(np.dot(u, v) / n, -1, 1))))


def _media(*pontos: np.ndarray) -> np.ndarray:
    """Média dos pontos visíveis (na vista lateral um dos lados pode faltar)."""
    validos = [p for p in pontos if not np.isnan(p).any()]
    return np.mean(validos, axis=0) if validos else np.full(2, np.nan)


def medir(kp: np.ndarray | None, confianca_minima: float = 0.15) -> dict[str, float]:
    """Medidas de um quadro; NaN quando os pontos necessários não foram vistos."""
    if kp is None:
        return dict.fromkeys(COLUNAS, float("nan"))
    xy = np.where(kp[:, 2:3] >= confianca_minima, kp[:, :2], np.nan)
    p = {nome: xy[i] for nome, i in IDX.items()}
    m = {}
    for lado in "de":
        m[f"flexao_joelho_{lado}"] = 180 - angulo(p[f"quadril_{lado}"], p[f"joelho_{lado}"], p[f"tornozelo_{lado}"])
        # Elevação: ângulo entre o braço e o eixo do tronco (0 = ao longo do corpo, 90 = na altura do ombro).
        # O eixo é descontado para que inclinar o tronco não conte como elevar o braço.
        m[f"elevacao_braco_{lado}"] = angulo(
            p[f"cotovelo_{lado}"], p[f"ombro_{lado}"],
            p[f"ombro_{lado}"] + _media(p["quadril_d"], p["quadril_e"]) - p["pescoco"])
    quadril = _media(p["quadril_d"], p["quadril_e"])
    tornozelo = _media(p["tornozelo_d"], p["tornozelo_e"])
    eixo = p["pescoco"] - quadril
    m["inclinacao_tronco"] = angulo(p["pescoco"], quadril, quadril + np.array([0.0, -1.0]))
    tronco = float(np.linalg.norm(eixo))
    m["altura_quadril"] = float((tornozelo[1] - quadril[1]) / tronco) if tronco > 1e-9 else float("nan")
    m["pe_x"], m["pe_y"] = map(float, tornozelo)
    return m


def tabela(poses: list[np.ndarray | None], tempos: np.ndarray, *, confianca_minima: float,
           suavizacao_s: float, lacuna_max_s: float) -> pd.DataFrame:
    """Série de medidas, com lacunas curtas interpoladas e ruído reduzido por mediana móvel."""
    df = pd.DataFrame([medir(kp, confianca_minima) for kp in poses], columns=COLUNAS, dtype=float)
    passo = float(np.median(np.diff(tempos))) if len(tempos) > 1 else 1.0
    n_lacuna, janela = round(lacuna_max_s / passo), max(1, round(suavizacao_s / passo)) | 1
    for c in COLUNAS:
        s = df[c]
        falta = s.isna()
        comprimento = falta.groupby((~falta).cumsum()).transform("sum")
        interpolada = s.interpolate(limit_area="inside")
        s = interpolada.where(~falta | (comprimento <= n_lacuna))
        df[c] = s.rolling(janela, center=True, min_periods=1).median().where(s.notna())
    df.insert(0, "tempo_s", tempos)
    # Na vista lateral só um joelho é confiável: usa o lado visto em mais quadros.
    lado = max("de", key=lambda l: df[f"flexao_joelho_{l}"].notna().sum())
    df["flexao_joelho"] = df[f"flexao_joelho_{lado}"]
    df["elevacao_braco"] = df[["elevacao_braco_d", "elevacao_braco_e"]].max(axis=1)
    return df
