"""Medidas da voz feitas localmente: pausas, respirações audíveis, tom, nível e ritmo."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import librosa
import numpy as np

TAXA = 16000
PASSO = 160  # 10 ms
JANELA = 1024
DT = PASSO / TAXA


@dataclass
class Voz:
    medidas: dict[str, float | None]
    pausas: list[tuple[float, float]] = field(default_factory=list)
    respiracoes: list[tuple[float, float]] = field(default_factory=list)
    tempos: np.ndarray | None = None
    db: np.ndarray | None = None
    f0: np.ndarray | None = None


def _blocos(m: np.ndarray) -> list[tuple[int, int]]:
    """Trechos seguidos de True como (início, fim exclusivo)."""
    d = np.flatnonzero(np.diff(np.r_[False, m, False].astype(int)))
    return list(zip(d[::2].tolist(), d[1::2].tolist(), strict=True))


def _sem_curtos(m: np.ndarray, minimo: int, valor: bool) -> np.ndarray:
    """Remove trechos com `valor` menores que `minimo` quadros."""
    m = m.copy()
    for a, b in _blocos(m == valor):
        if b - a < minimo:
            m[a:b] = not valor
    return m


def medir(wav: Path, n_palavras: int, cfg: dict) -> Voz:
    """Mede a voz de um WAV mono de 16 kHz. `n_palavras` vem da transcrição."""
    y, _ = librosa.load(wav, sr=TAXA, mono=True)
    if len(y) < TAXA:
        raise ValueError("áudio com menos de 1 segundo")
    f0, _, _ = librosa.pyin(y, fmin=cfg["f0_min_hz"], fmax=cfg["f0_max_hz"], sr=TAXA,
                               frame_length=JANELA, hop_length=PASSO)
    rms = librosa.feature.rms(y=y, frame_length=JANELA // 2, hop_length=PASSO)[0]
    n = min(len(f0), len(rms))
    f0, db = f0[:n], 20 * np.log10(np.maximum(rms[:n], 1e-5))
    piso, topo = np.percentile(db, 5), np.percentile(db, 95)
    if topo - piso < 10:
        raise ValueError("não há fala distinguível do ruído de fundo")

    vozeado = _sem_curtos(~np.isnan(f0) & (db > max(topo - 30, piso + 6)), 4, True)
    if not vozeado.any():
        raise ValueError("nenhuma voz encontrada no áudio")
    ativo = db > max(topo - 45, piso + 8)
    # Som sem voz: curto é consoante; longo é respiração, se for mais fraco e mais agudo que a voz.
    # Longo mas forte ou grave é sílaba rouca ou sussurrada, comum no fim das frases: também é fala.
    centro = librosa.feature.spectral_centroid(y=y, sr=TAXA, n_fft=JANELA // 2, hop_length=PASSO)[0][:n]
    nivel_voz = np.median(db[vozeado])

    def respira(a: int, b: int) -> bool:
        return (np.percentile(db[a:b], 90) <= nivel_voz + cfg["respiracao_nivel_max_db"]
                and np.median(centro[a:b]) >= cfg["respiracao_centro_min_hz"])

    surdo = _sem_curtos(ativo & ~vozeado, 3, True)
    fala, resp = vozeado.copy(), []
    for a, b in _blocos(surdo):
        if (b - a) * DT < cfg["respiracao_min_s"] or not respira(a, b):
            fala[a:b] = True
        elif (b - a) * DT <= cfg["respiracao_max_s"]:
            resp.append((a, b))
    fala = _sem_curtos(_sem_curtos(fala, round(cfg["pausa_min_s"] / DT), False), 5, True)
    if not fala.any():
        raise ValueError("nenhuma fala contínua encontrada no áudio")
    ini, fim = np.flatnonzero(fala)[[0, -1]]
    resp = [(a, b) for a, b in resp if ini < a and b < fim]
    # A pausa inclui a respiração; pausas no começo e no fim da gravação não contam.
    pausas = [(a, b) for a, b in _blocos(~fala) if a > ini and b < fim]

    total, falando = (fim - ini + 1) * DT, float(fala.sum() * DT)
    minutos = total / 60
    dur = [(b - a) * DT for a, b in pausas]
    tom = 12 * np.log2(f0[vozeado] / np.median(f0[vozeado]))
    medidas = {
        "duracao_s": round(n * DT, 1),
        "taxa_fala": n_palavras / minutos if n_palavras else None,
        "taxa_articulacao": n_palavras / (falando / 60) if n_palavras else None,
        "palavras_por_grupo": n_palavras / (len(pausas) + 1) if n_palavras else None,
        "pausas_por_min": len(pausas) / minutos,
        "pausa_media_s": float(np.mean(dur)) if dur else 0.0,
        "proporcao_pausas": sum(dur) / total,
        "respiracoes_por_min": len(resp) / minutos,
        "nivel_db": float(np.mean(db[vozeado])),
        "tom_mediano_hz": float(np.median(f0[vozeado])),
        # Intervalo entre percentis: resiste a erros de oitava do estimador de tom.
        "variacao_tom_st": float(np.subtract(*np.percentile(tom, [90, 10]))),
    }
    seg = lambda xs: [(round(a * DT, 2), round(b * DT, 2)) for a, b in xs]  # noqa: E731
    return Voz({k: None if v is None else round(float(v), 2) for k, v in medidas.items()}, seg(pausas), seg(resp),
               np.arange(n) * DT, db, np.where(vozeado, f0, np.nan))
