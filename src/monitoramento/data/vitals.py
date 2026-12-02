"""Sinais vitais reais: registros numéricos do MIMIC-III Waveform Matched Subset (1 amostra/min)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import wfdb

from monitoramento.data.download import Arquivo

# Sinais que precisam estar presentes para um minuto contar como "coberto".
SINAIS_COBERTURA = ("fc", "pas", "spo2")
# Ordem fixa das colunas de saída, independente da ordem no YAML.
ORDEM = ("fc", "pas", "pad", "pam", "spo2", "fr")


@dataclass(frozen=True)
class Candidato:
    dir: str
    registro: str
    dat: str

    def arquivos(self, url_base: str, destino: Path, licenca: str) -> list[Arquivo]:
        base = url_base.rstrip("/") + "/" + self.dir + "/"
        pasta = destino / self.dir
        return [
            Arquivo(nome=f"mimic3/{self.registro}.hea", url=base + self.registro + ".hea",
                    destino=pasta / (self.registro + ".hea"), licenca=licenca),
            Arquivo(nome=f"mimic3/{self.dat}", url=base + self.dat,
                    destino=pasta / self.dat, licenca=licenca),
        ]


def ler_registro(caminho_sem_extensao: Path, mapa_sinais: Mapping[str, str]) -> tuple[pd.DataFrame, time | None]:
    """Lê um registro numérico e devolve (tabela por minuto com os sinais mapeados, hora de início)."""
    reg = wfdb.rdrecord(str(caminho_sem_extensao))
    sinais = np.asarray(reg.p_signal, dtype=float)
    df = pd.DataFrame({"minuto": np.arange(reg.sig_len, dtype=int)})
    for i, nome in enumerate(reg.sig_name):
        if nome in mapa_sinais:
            df[mapa_sinais[nome]] = sinais[:, i]
    for coluna in mapa_sinais.values():
        if coluna not in df:
            df[coluna] = np.nan
    colunas = sorted(mapa_sinais.values(), key=lambda c: ORDEM.index(c) if c in ORDEM else len(ORDEM))
    return df[["minuto", *colunas]], reg.base_time


def cobertura(df: pd.DataFrame) -> float:
    """Fração de minutos com FC, PA sistólica e SpO2 presentes e positivos."""
    if df.empty:
        return 0.0
    presentes = np.ones(len(df), dtype=bool)
    for coluna in SINAIS_COBERTURA:
        presentes &= df[coluna].notna().to_numpy() & (df[coluna].fillna(0).to_numpy() > 0)
    return float(presentes.mean())


def inicio_internacao(data_referencia: date, hora_base: time | None) -> datetime:
    """Data fictícia + hora do dia original (truncada no minuto)."""
    hora = hora_base or time(0, 0)
    return datetime.combine(data_referencia, time(hora.hour, hora.minute))


def com_momento(df: pd.DataFrame, paciente_id: str, inicio: datetime) -> pd.DataFrame:
    saida = df.copy()
    saida.insert(0, "paciente_id", paciente_id)
    saida.insert(1, "momento", [inicio + timedelta(minutes=int(m)) for m in saida["minuto"]])
    return saida.drop(columns="minuto")
