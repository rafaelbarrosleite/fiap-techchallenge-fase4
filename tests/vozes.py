"""Voz artificial com pausas e respirações conhecidas, para testar as medidas sem gravações."""

import numpy as np
import soundfile as sf

TAXA = 16000


def silencio(s):
    return np.zeros(int(s * TAXA))


def fala(s, f0=120.0, ganho=0.2):
    """Som vozeado: harmônicos de um tom que oscila, como a entonação."""
    t = np.arange(int(s * TAXA)) / TAXA
    fase = 2 * np.pi * np.cumsum(f0 * (1 + 0.08 * np.sin(2 * np.pi * 0.7 * t))) / TAXA
    return ganho * sum(np.sin(k * fase) / k for k in range(1, 12)) / 1.5


def chiado(s, ganho=0.015, seed=0):
    n = int(s * TAXA)
    return np.random.default_rng(seed).normal(size=n) * np.hanning(n) * ganho


def gravar(caminho, partes, ganho=1.0):
    y = np.concatenate([silencio(0.5), *partes, silencio(0.5)]) * ganho
    sf.write(caminho, y + np.random.default_rng(9).normal(size=len(y)) * 3e-4, TAXA, subtype="PCM_16")
    return caminho


def normal(caminho):
    return gravar(caminho, [p for _ in range(8) for p in (fala(2.4), silencio(0.45))])


def cansada(caminho):
    return gravar(caminho, [p for _ in range(8) for p in (fala(3.0), silencio(1.3))], ganho=0.5)


def ofegante(caminho):
    return gravar(caminho, [p for _ in range(18) for p in (fala(1.1), silencio(0.1), chiado(0.6), silencio(0.1))])
