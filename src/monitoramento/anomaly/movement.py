"""Padrões incomuns de movimentação na internação: imobilidade, agitação noturna e saída do leito à noite."""

from __future__ import annotations

import numpy as np
import pandas as pd

from monitoramento.fusion.events import Evento

ORIGEM = "movimentacao"


def _seguidos(m: np.ndarray) -> np.ndarray:
    """Quantas amostras seguidas, até cada ponto, satisfazem a condição."""
    acum = np.cumsum(m)
    return acum - np.maximum.accumulate(np.where(m, 0, acum))


def analisar(df: pd.DataFrame, cfg: dict) -> list[Evento]:
    ini_noite, fim_noite = cfg["noite"]
    im, ag = cfg["imobilidade"], cfg["agitacao"]
    eventos: list[Evento] = []
    for paciente, g in df.groupby("paciente_id"):
        g = g.sort_values("momento")
        t, passo = g["momento"], g["momento"].diff().median()
        minutos = passo.total_seconds() / 60
        noite = ((t.dt.hour >= ini_noite) | (t.dt.hour < fim_noite)).to_numpy()
        ativ, leito = g["atividade"].to_numpy(), g["no_leito"].to_numpy(dtype=bool)
        sem_troca = leito & (g["mudancas_posicao"].to_numpy() == 0)

        def registrar(tipo, cond, minimo, texto, t=t, passo=passo, minutos=minutos, paciente=paciente):
            n = _seguidos(cond)
            precisa = int(np.ceil(minimo / minutos))
            fins = np.flatnonzero(cond & ~np.r_[cond[1:], False])
            for b in fins[n[fins] >= precisa]:
                a = b - n[b] + 1
                # A amostra das 10h00 resume o intervalo até 10h10: só então o sistema pode avisar.
                eventos.append(Evento(paciente, ORIGEM, tipo, cfg["gravidade"][tipo], t.iloc[a].to_pydatetime(),
                                      (t.iloc[b] + passo).to_pydatetime(),
                                      (t.iloc[a + precisa - 1] + passo).to_pydatetime(),
                                      texto.format(n[b] * minutos), "regra",
                                      texto.format(precisa * minutos)))

        # De dia o paciente se mexe: exige atividade quase nula. À noite ele dorme: conta só a troca de posição.
        registrar("imobilidade_prolongada", sem_troca & ~noite & (ativ < im["atividade_max"]), im["dia_min"],
                  "Sem movimento nem mudança de posição por {:.0f} min durante o dia")
        registrar("imobilidade_prolongada", sem_troca & noite, im["noite_min"],
                  "Sem mudança de posição por {:.0f} min durante a noite")
        registrar("agitacao_noturna", leito & noite & (ativ >= ag["atividade_min"]), ag["duracao_min"],
                  "Movimentação intensa no leito por {:.0f} min durante a noite")
        registrar("saida_leito_noturna", ~leito & noite, cfg["saida_leito_min"], "Fora do leito por {:.0f} min à noite")
    return sorted(eventos, key=lambda e: (e.paciente_id, e.inicio))
