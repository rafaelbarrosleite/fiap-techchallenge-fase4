"""Formato único dos eventos de todas as fontes (sinais, prescrições, movimento, vídeo e áudio)."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime

GRAVIDADES = ("baixa", "media", "alta")


@dataclass(frozen=True)
class Evento:
    paciente_id: str
    origem: str  # sinais_vitais, prescricao, movimentacao, video ou audio
    tipo: str
    gravidade: str
    inicio: datetime
    fim: datetime
    detectado_em: datetime  # quando o sistema teria dados para avisar; nunca antes de `inicio`
    descricao: str
    metodo: str = ""

    def como_dict(self) -> dict:
        return {k: v.isoformat(sep=" ") if isinstance(v, datetime) else v for k, v in asdict(self).items()}
