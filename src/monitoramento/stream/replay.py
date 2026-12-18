"""Reproduz a internação minuto a minuto, entregando ao monitor só o que já seria conhecido."""

from __future__ import annotations

import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import datetime, timedelta

from monitoramento.fusion.alerts import Alerta, Monitor
from monitoramento.fusion.events import Evento

MINUTO = timedelta(minutes=1)


@dataclass
class Instante:
    momento: datetime
    novos: list[Evento]  # como eram conhecidos neste minuto
    alertas: list[Alerta]


def reproduzir(eventos: list[Evento], monitor: Monitor, inicio: datetime, fim: datetime, *, velocidade: float = 0,
               esperar_desde: datetime | None = None, dormir: Callable[[float], None] = time.sleep) -> Iterator[Instante]:
    """Um `Instante` por minuto simulado. `velocidade` em vezes o tempo real; 0 roda sem esperar.

    Antes de `esperar_desde` roda sem pausa, só para formar o histórico.
    """
    fila = sorted(eventos, key=lambda e: e.detectado_em)
    i, t = 0, inicio
    while t <= fim:
        novos = []
        while i < len(fila) and fila[i].detectado_em <= t:
            monitor.receber(fila[i])
            novos.append(fila[i].visto_em(t))
            i += 1
        yield Instante(t, novos, monitor.avancar(t))
        if velocidade and (esperar_desde is None or t >= esperar_desde):
            dormir(60 / velocidade)
        t += MINUTO
