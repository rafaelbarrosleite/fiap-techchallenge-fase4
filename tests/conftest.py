from datetime import time
from pathlib import Path

import numpy as np
import pytest
import wfdb


def escrever_registro_numerico(pasta: Path, nome: str, minutos: int, falhas: float = 0.0,
                               hora: time = time(17, 47, 59), seed: int = 0) -> None:
    """Grava um registro no formato dos numéricos do MIMIC-III (1 amostra/min, fmt 16)."""
    rng = np.random.default_rng(seed)
    sinais = np.column_stack([
        rng.normal(85, 5, minutos),    # HR
        rng.normal(120, 8, minutos),   # ABPSys
        rng.normal(65, 5, minutos),    # ABPDias
        rng.normal(85, 5, minutos),    # ABPMean
        rng.normal(18, 2, minutos),    # RESP
        rng.normal(97, 1, minutos),    # SpO2
        rng.normal(84, 5, minutos),    # PULSE (não usado)
    ])
    if falhas:
        sinais[rng.random(minutos) < falhas, 0] = np.nan
    pasta.mkdir(parents=True, exist_ok=True)
    wfdb.wrsamp(nome, fs=1 / 60, units=["bpm", "mmHg", "mmHg", "mmHg", "pm", "%", "bpm"],
                sig_name=["HR", "ABPSys", "ABPDias", "ABPMean", "RESP", "SpO2", "PULSE"],
                p_signal=sinais, fmt=["16"] * 7, adc_gain=[10] * 7, baseline=[0] * 7,
                base_time=hora, write_dir=str(pasta))


@pytest.fixture
def registro_numerico():
    return escrever_registro_numerico
