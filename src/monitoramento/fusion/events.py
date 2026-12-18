"""Formato único dos eventos de todas as fontes (sinais, prescrições, movimento, vídeo e áudio)."""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace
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
    # Como o evento era conhecido ao ser detectado, para a simulação em tempo real não mostrar o futuro.
    descricao_inicial: str = ""
    agravado_em: datetime | None = None  # quando passou de média para alta, se começou como média

    def visto_em(self, t: datetime) -> Evento:
        """O evento com o que se sabia em `t`: sem o fim, a gravidade e os valores que só vieram depois."""
        if t >= self.fim:
            return self
        agravou = self.agravado_em is None or t >= self.agravado_em
        return replace(self, fim=t, gravidade=self.gravidade if agravou else "media",
                       descricao=self.descricao_inicial or self.descricao)

    def como_dict(self) -> dict:
        return {k: v.isoformat(sep=" ") if isinstance(v, datetime) else v for k, v in asdict(self).items()}
