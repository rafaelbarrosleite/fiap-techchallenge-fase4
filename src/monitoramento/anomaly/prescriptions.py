"""Mudanças inesperadas no tratamento: salto de dose, dose acima do limite, suspensão abrupta e duplicidade."""

from __future__ import annotations

import pandas as pd

from monitoramento.fusion.events import Evento

ORIGEM = "prescricao"
# Última dose ainda acima desta fração da inicial: não houve desmame.
FRACAO_DESMAME = 0.6


def _n(v: float) -> str:
    return f"{v:g}".replace(".", ",")


def analisar(df: pd.DataFrame, catalogo: dict, cfg: dict) -> list[Evento]:
    """Percorre o histórico na ordem em que foi escrito; cada linha é julgada só com o que veio antes."""
    meds, classes = catalogo["medicamentos"], catalogo["classes"]
    eventos: list[Evento] = []
    ordem = df.assign(_fim=df["acao"] != "suspender").sort_values(["paciente_id", "momento", "_fim"], kind="stable")
    for paciente, g in ordem.groupby("paciente_id"):
        ativos: dict[str, tuple[float, float]] = {}  # medicamento -> (dose diária inicial, dose diária atual)
        for r in g.itertuples():
            med, info, dia = r.medicamento, meds[r.medicamento], float(r.dose_diaria)
            un = f"{r.unidade}/dia"

            def registrar(tipo: str, texto: str, r=r, paciente=paciente) -> None:
                t = r.momento.to_pydatetime()
                eventos.append(Evento(paciente, ORIGEM, tipo, cfg["gravidade"][tipo], t, t, t, texto, "regra"))

            anterior = ativos.get(med)
            if r.acao == "suspender":
                if anterior and info["suspensao_critica"] and anterior[1] > FRACAO_DESMAME * anterior[0]:
                    registrar("suspensao_abrupta", f"{med} suspenso de uma vez, sem redução gradual "
                                                   f"(estava em {_n(anterior[1])} {un})")
                ativos.pop(med, None)
                continue
            if anterior and dia >= cfg["salto_dose_razao"] * anterior[1]:
                registrar("salto_dose", f"{med}: de {_n(anterior[1])} para {_n(dia)} {un} "
                                        f"({_n(round(dia / anterior[1], 1))} vezes)")
            # Repetir ("manter") uma dose já avisada não gera alerta novo.
            if dia > info["limite_diario"] and not (anterior and anterior[1] == dia):
                registrar("dose_acima_limite", f"{med}: {_n(dia)} {un}, acima do limite de {_n(info['limite_diario'])}")
            if not anterior and classes[info["classe"]]["duplicidade_risco"]:
                outros = sorted(m for m in ativos if meds[m]["classe"] == info["classe"])
                if outros:
                    registrar("duplicidade_terapeutica", f"{med} iniciado com {', '.join(outros)} em uso "
                                                         f"(mesma classe: {info['classe']})")
            ativos[med] = (anterior[0] if anterior else dia, dia)
    return eventos
