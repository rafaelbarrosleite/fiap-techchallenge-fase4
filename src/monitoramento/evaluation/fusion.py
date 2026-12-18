"""Casos de ponta a ponta: sinais reais alterados e gravações reais passam pelos detectores, pela fusão e pelos alertas.

Cada caso se repete em vários momentos calmos dos pacientes. Os controles têm uma fonte só, ou uma consulta sem queixas,
e não podem gerar alerta crítico.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from monitoramento.anomaly import movement, prescriptions, vitals
from monitoramento.anomaly.evaluate import CENARIOS, DURACAO, janelas_livres, injetar
from monitoramento.fusion.alerts import PRIORIDADES, Monitor
from monitoramento.fusion.events import Evento
from monitoramento.fusion.sources import eventos_gravados
from monitoramento.stream.replay import reproduzir

CONSULTA = 15  # minutos depois do início da alteração
DOSE = -120
# prioridade: a mais alta que o caso deve gerar; None = nenhum alerta.
CASOS = {
    "Falta de ar na voz e na fala + saturação em queda":
        {"sinal": "spo2_baixa", "audio": "consulta_b_dispneia", "prioridade": "critica", "motivo": "insuficiencia_respiratoria"},
    "Queixa de falta de ar com voz normal + saturação em queda":
        {"sinal": "spo2_baixa", "audio": "consulta_b_normal", "prioridade": "critica", "motivo": "insuficiencia_respiratoria"},
    "Queixa de dor no peito + frequência cardíaca alta":
        {"sinal": "fc_alta", "audio": "consulta_b_normal", "prioridade": "critica", "motivo": "dor_no_peito_com_alteracao"},
    "Dose acima do limite + pressão em queda":
        {"sinal": "pas_baixa", "dose": True, "prioridade": "critica", "motivo": "efeito_de_medicacao"},
    "Saída do leito à noite + pressão em queda":
        {"sinal": "pas_baixa", "leito": True, "prioridade": "critica", "motivo": "queda_com_causa_provavel"},
    "Controle: saturação em queda, consulta sem queixas":
        {"sinal": "spo2_baixa", "audio": "consulta_a_normal", "prioridade": "alta", "motivo": "spo2_baixa"},
    "Controle: consulta com queixas, sinais estáveis":
        {"audio": "consulta_b_normal", "prioridade": "alta", "motivo": "falta_de_ar"},
    "Controle: dose acima do limite, sinais estáveis":
        {"dose": True, "prioridade": "alta", "motivo": "dose_acima_limite"},
    "Controle: consulta sem queixas, sinais estáveis":
        {"audio": "consulta_a_normal", "prioridade": None, "motivo": None},
}


def _dose(p: str, t: datetime, catalogo: dict, cfg: dict) -> list[Evento]:
    m = catalogo["medicamentos"]["losartana"]
    df = pd.DataFrame([{"paciente_id": p, "momento": t, "medicamento": "losartana", "acao": "iniciar",
                        "dose": m["dose"] * 10, "unidade": m["unidade"], "intervalo_h": m["intervalo_h"],
                        "dose_diaria": m["dose"] * 10 * 24 / m["intervalo_h"]}])
    return prescriptions.analisar(df, catalogo, cfg)


def _saida_do_leito(p: str, t: datetime, cfg: dict) -> list[Evento]:
    df = pd.DataFrame([{"paciente_id": p, "momento": t + timedelta(minutes=10 * k), "no_leito": k not in (1, 2),
                        "atividade": 0.4 if k in (1, 2) else 0.05, "mudancas_posicao": 1} for k in range(4)])
    return movement.analisar(df, cfg)


def avaliar_fusao(sinais: pd.DataFrame, catalogo: dict, cfg_anomalias: dict, cfg_fusao: dict, raiz: Path = Path("."),
                  por_paciente: int = 15, semente: int = 11) -> dict:
    cfg, rng = cfg_anomalias["sinais_vitais"], np.random.default_rng(semente)
    contexto, (n0, n1) = cfg["linha_base_min"] + cfg["suavizacao_min"], cfg_anomalias["movimentacao"]["noite"]
    janelas = []
    for p, g in sinais.groupby("paciente_id"):
        limpo = vitals.limpar(g, cfg)
        livres = janelas_livres(limpo, vitals.detectar(p, *vitals.medidas(limpo, cfg), cfg), cfg, por_paciente, rng)
        janelas += [(p, limpo, i) for i in livres]

    saida = []
    for nome, caso in CASOS.items():
        usados, certos, criticos, atrasos = 0, 0, 0, []
        faltou = False
        for p, limpo, i in janelas:
            ini = limpo.index[i].to_pydatetime()
            # À noite de ponta a ponta, senão a saída do leito não é anomalia.
            if caso.get("leito") and not all(h >= n0 or h < n1 for h in (ini.hour, (ini + timedelta(hours=1)).hour)):
                continue
            x = injetar(limpo, i, CENARIOS[caso["sinal"]], cfg) if "sinal" in caso else limpo
            eventos = [e for e in vitals.detectar(p, *vitals.medidas(x.iloc[i - contexto:i + DURACAO], cfg), cfg)
                       if e.detectado_em >= ini]
            if "audio" in caso:
                gravados, faltam = eventos_gravados(
                    [{"paciente": p, "momento": (ini + timedelta(minutes=CONSULTA)).isoformat(), "audio": caso["audio"]}], raiz)
                if faltam:
                    faltou = True
                    break
                eventos += gravados
            if caso.get("dose"):
                eventos += _dose(p, ini + timedelta(minutes=DOSE), catalogo, cfg_anomalias["prescricoes"])
            if caso.get("leito"):
                eventos += _saida_do_leito(p, ini, cfg_anomalias["movimentacao"])
            m = Monitor(cfg_fusao, {})
            for _ in reproduzir(eventos, m, ini + timedelta(minutes=DOSE), ini + timedelta(minutes=DURACAO + 20)):
                pass
            usados += 1
            maior = max((a.prioridade for a in m.alertas), key=PRIORIDADES.index, default=None)
            criticos += maior == "critica"
            alvo = next((a for a in m.alertas if a.prioridade == caso["prioridade"] and caso["motivo"] in a.motivos), None)
            if maior == caso["prioridade"] and (alvo or caso["prioridade"] is None):
                certos += 1
                if alvo and "sinal" in caso:
                    atrasos.append((alvo.momento - ini).total_seconds() / 60)
        if faltou or not usados:
            saida.append({"caso": nome, "repeticoes": 0})
            continue
        saida.append({"caso": nome, "esperado": caso["prioridade"], "repeticoes": usados, "certos": certos,
                      "taxa": round(certos / usados, 3), "criticos": criticos,
                      "minutos_ate_alerta": float(np.median(atrasos)) if atrasos else None})
    return {"casos": saida}
