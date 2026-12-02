"""Dados sintéticos da internação: histórico de prescrições e série de movimentação no leito.

Os geradores são determinísticos dada a semente. Uma parte dos pacientes recebe anomalias
injetadas; a coluna `anomalia` guarda o tipo e serve só para avaliar os detectores (M4),
que nunca devem lê-la.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, time, timedelta

import numpy as np
import pandas as pd

TIPOS_ANOMALIA_PRESCRICAO = ("salto_dose", "dose_acima_limite", "suspensao_abrupta", "duplicidade_terapeutica")
TIPOS_ANOMALIA_MOVIMENTO = ("imobilidade_prolongada", "agitacao_noturna", "saida_leito_noturna")

COLUNAS_PRESCRICAO = [
    "paciente_id", "momento", "medicamento", "classe", "acao", "dose", "unidade",
    "via", "intervalo_h", "dose_diaria", "anomalia",
]
COLUNAS_MOVIMENTO = [
    "paciente_id", "momento", "postura", "no_leito", "atividade", "mudancas_posicao", "anomalia",
]

HORA_REVISAO = time(10, 0)


@dataclass(frozen=True)
class Paciente:
    id: str
    inicio: datetime
    minutos: int

    @property
    def fim(self) -> datetime:
        return self.inicio + timedelta(minutes=self.minutos)


def escolher_com_anomalia(pacientes: list[Paciente], fracao: float, rng: np.random.Generator) -> set[str]:
    n = round(len(pacientes) * fracao)
    ids = [p.id for p in pacientes]
    return set(rng.choice(ids, size=n, replace=False).tolist()) if n else set()


# ---------------------------------------------------------------------------
# Prescrições
# ---------------------------------------------------------------------------

def _revisoes(p: Paciente) -> list[datetime]:
    """Revisões diárias às 10h, a partir da primeira que esteja a 6 h ou mais da admissão."""
    t = datetime.combine(p.inicio.date(), HORA_REVISAO)
    while t < p.inicio + timedelta(hours=6):
        t += timedelta(days=1)
    saida = []
    while t < p.fim:
        saida.append(t)
        t += timedelta(days=1)
    return saida


class _Prontuario:
    def __init__(self, paciente: Paciente, catalogo: Mapping):
        self.p = paciente
        self.meds = catalogo["medicamentos"]
        self.ativos: dict[str, float] = {}  # medicamento -> dose atual
        self.eventos: list[dict] = []

    def registrar(self, momento: datetime, med: str, acao: str, dose: float, anomalia: str = "") -> None:
        info = self.meds[med]
        intervalo = info["intervalo_h"]
        dose_reg = 0.0 if acao == "suspender" else float(dose)
        self.eventos.append({
            "paciente_id": self.p.id, "momento": momento, "medicamento": med, "classe": info["classe"],
            "acao": acao, "dose": dose_reg, "unidade": info["unidade"], "via": info["via"],
            "intervalo_h": intervalo, "dose_diaria": dose_reg * 24 / intervalo, "anomalia": anomalia,
        })
        if acao == "suspender":
            self.ativos.pop(med, None)
        else:
            self.ativos[med] = float(dose)

    def dose_padrao(self, med: str) -> float:
        return float(self.meds[med]["dose"])


def _anomalias_prescricao(p: Paciente, catalogo: Mapping, rng: np.random.Generator) -> list[str]:
    criticos = [m for m, i in catalogo["medicamentos"].items() if i["suspensao_critica"]]
    n = int(rng.integers(1, 3))
    tipos = list(rng.choice(TIPOS_ANOMALIA_PRESCRICAO, size=n, replace=False))
    # Suspensão abrupta precisa de um medicamento crítico ativo: garantido no esquema base.
    return tipos if criticos else [t for t in tipos if t != "suspensao_abrupta"]


def gerar_prescricoes(
    pacientes: list[Paciente], catalogo: Mapping, rng: np.random.Generator, com_anomalia: set[str]
) -> pd.DataFrame:
    meds = catalogo["medicamentos"]
    esquema = catalogo["esquema_base"]
    criticos = [m for m, i in meds.items() if i["suspensao_critica"]]
    eventos: list[dict] = []

    for p in pacientes:
        pr = _Prontuario(p, catalogo)
        tipos = _anomalias_prescricao(p, catalogo, rng) if p.id in com_anomalia else []

        base = [str(rng.choice(grupo)) for grupo in esquema["fixos"]]
        lo, hi = esquema["n_opcionais"]
        n_opc = int(rng.integers(lo, hi + 1))
        base += [str(m) for m in rng.choice(esquema["opcionais"], size=n_opc, replace=False)]
        if "suspensao_abrupta" in tipos and not any(m in base for m in criticos):
            base.append(str(rng.choice(criticos)))
        for med in base:
            pr.registrar(p.inicio, med, "iniciar", pr.dose_padrao(med))

        revisoes = _revisoes(p)
        # Cada anomalia ocupa uma revisão distinta; a última fica livre para as correções,
        # a menos que a internação só tenha uma revisão.
        livres = list(range(max(len(revisoes) - 1, min(len(revisoes), 1))))
        rng.shuffle(livres)
        agenda: dict[int, str] = {}
        for tipo in tipos:
            if livres:
                agenda[livres.pop()] = tipo
        correcoes: dict[int, list[tuple[str, str, float]]] = {}

        def antes_do_fim(momento: datetime, t: datetime) -> datetime:
            return momento if momento < p.fim else t

        for k, t in enumerate(revisoes):
            tocados: set[str] = set()
            # Correções da revisão anterior (eventos normais, sem rótulo).
            for med, acao, dose in correcoes.pop(k, []):
                if med in pr.ativos and med not in tocados:
                    pr.registrar(t, med, acao, dose)
                    tocados.add(med)

            tipo = agenda.get(k)
            alvo_anomalia = None
            if tipo == "salto_dose":
                elegiveis = sorted(m for m in pr.ativos if m not in tocados)
                alvo_anomalia = str(rng.choice(elegiveis))
                pr.registrar(t, alvo_anomalia, "ajustar", pr.ativos[alvo_anomalia] * 3, tipo)
                correcoes.setdefault(k + 1, []).append((alvo_anomalia, "ajustar", pr.dose_padrao(alvo_anomalia)))
            elif tipo == "dose_acima_limite":
                novos = [m for m in esquema["opcionais"] if m not in pr.ativos and m not in criticos]
                alvo_anomalia = str(rng.choice(novos))
                hora = antes_do_fim(t + timedelta(hours=int(rng.integers(2, 8))), t)
                pr.registrar(hora, alvo_anomalia, "iniciar", pr.dose_padrao(alvo_anomalia) * 10, tipo)
                correcoes.setdefault(k + 1, []).append((alvo_anomalia, "ajustar", pr.dose_padrao(alvo_anomalia)))
            elif tipo == "suspensao_abrupta":
                ativos_criticos = [m for m in pr.ativos if m in criticos and m not in tocados]
                if ativos_criticos:
                    alvo_anomalia = str(rng.choice(ativos_criticos))
                    pr.registrar(t, alvo_anomalia, "suspender", 0, tipo)
            elif tipo == "duplicidade_terapeutica":
                for primeiro, segundo in catalogo["pares_duplicidade"]:
                    if primeiro in pr.ativos and segundo not in pr.ativos:
                        break
                else:
                    primeiro, segundo = catalogo["pares_duplicidade"][-1]
                    if primeiro not in pr.ativos:
                        pr.registrar(t - timedelta(hours=4), primeiro, "iniciar", pr.dose_padrao(primeiro))
                hora = antes_do_fim(t + timedelta(hours=int(rng.integers(1, 6))), t)
                alvo_anomalia = segundo
                pr.registrar(hora, segundo, "iniciar", pr.dose_padrao(segundo), tipo)
                correcoes.setdefault(k + 1, []).append((segundo, "suspender", 0))

            # Evolução normal da prescrição do dia.
            for med in sorted(pr.ativos):
                if med == alvo_anomalia or med in tocados:
                    continue
                info = meds[med]
                sorteio = rng.random()
                if info["suspensao_critica"] and sorteio < 0.08 and pr.ativos[med] >= info["dose"]:
                    # Desmame: metade da dose hoje; suspensão só na revisão seguinte.
                    pr.registrar(t, med, "ajustar", pr.ativos[med] / 2)
                    correcoes.setdefault(k + 1, []).append((med, "suspender", 0))
                elif not info["suspensao_critica"] and info["classe"] in ("antibiotico", "antiemetico") and sorteio < 0.12:
                    pr.registrar(t, med, "suspender", 0)
                elif sorteio < 0.10:
                    nova = pr.ativos[med] * 1.5
                    if nova * 24 / info["intervalo_h"] <= info["limite_diario"]:
                        pr.registrar(t, med, "ajustar", nova)
                    else:
                        pr.registrar(t, med, "manter", pr.ativos[med])
                else:
                    pr.registrar(t, med, "manter", pr.ativos[med])

            # Dor nova: tramadol iniciado à tarde, sem duplicidade.
            sem_opioide = not any(meds[m]["classe"] == "opioide" for m in pr.ativos)
            if sem_opioide and tipo != "duplicidade_terapeutica" and rng.random() < 0.15:
                pr.registrar(t + timedelta(hours=5), "tramadol", "iniciar", pr.dose_padrao("tramadol"))

        eventos.extend(e for e in pr.eventos if e["momento"] < p.fim)

    df = pd.DataFrame(eventos, columns=COLUNAS_PRESCRICAO)
    return df.sort_values(["paciente_id", "momento", "medicamento"], kind="stable").reset_index(drop=True)


# ---------------------------------------------------------------------------
# Movimentação na internação
# ---------------------------------------------------------------------------

def _noite(h: int) -> bool:
    return h >= 22 or h < 6


def _janela_anomalia(
    tipo: str, inicio: datetime, fim: datetime, passo: int, rng: np.random.Generator
) -> tuple[datetime, datetime] | None:
    """Escolhe uma janela inteira dentro da internação para a anomalia."""
    dias = []
    d = datetime.combine(inicio.date(), time(0, 0))
    while d < fim:
        dias.append(d)
        d += timedelta(days=1)
    rng.shuffle(dias)
    for dia in dias:
        if tipo == "imobilidade_prolongada":
            ini, dur = dia + timedelta(hours=int(rng.choice([9, 13]))), timedelta(hours=5)
        elif tipo == "agitacao_noturna":
            ini, dur = dia + timedelta(hours=int(rng.choice([1, 2, 3]))), timedelta(minutes=90)
        else:
            ini = dia + timedelta(hours=2, minutes=int(rng.integers(0, 6)) * passo)
            dur = timedelta(minutes=int(rng.choice([20, 30, 40])))
        if ini >= inicio and ini + dur <= fim:
            return ini, ini + dur
    return None


def gerar_movimentacao(
    pacientes: list[Paciente], passo_min: int, rng: np.random.Generator, com_anomalia: set[str]
) -> pd.DataFrame:
    linhas: list[dict] = []
    for p in pacientes:
        janelas: list[tuple[str, datetime, datetime]] = []
        if p.id in com_anomalia:
            n = int(rng.integers(1, 3))
            for tipo in rng.choice(TIPOS_ANOMALIA_MOVIMENTO, size=n, replace=False):
                for _ in range(10):
                    j = _janela_anomalia(str(tipo), p.inicio, p.fim, passo_min, rng)
                    folga = timedelta(hours=1)
                    if j and all(j[1] + folga <= a or b + folga <= j[0] for _, a, b in janelas):
                        janelas.append((str(tipo), *j))
                        break

        postura = "deitado"
        proxima_troca = p.inicio + timedelta(minutes=int(rng.integers(30, 120)))
        t = p.inicio
        while t < p.fim:
            h = t.hour
            anomalia = next((tp for tp, a, b in janelas if a <= t < b), "")
            mudancas = 0
            no_leito = True

            if anomalia == "imobilidade_prolongada":
                nova, atividade = "deitado", rng.uniform(0.0, 0.02)
                proxima_troca = t + timedelta(minutes=passo_min)
            elif anomalia == "agitacao_noturna":
                nova = "sentado" if postura == "deitado" else "deitado"
                atividade = rng.uniform(0.6, 0.9)
                mudancas = int(rng.integers(3, 7))
            elif anomalia == "saida_leito_noturna":
                nova, atividade, no_leito = "em_pe", rng.uniform(0.3, 0.5), False
            elif _noite(h):
                nova = "deitado"
                if t >= proxima_troca:
                    # Reposicionamento pela enfermagem a cada 2 a 3 horas.
                    nova = "deitado"
                    mudancas = 1
                    proxima_troca = t + timedelta(minutes=int(rng.integers(120, 181)))
                atividade = rng.uniform(0.0, 0.08)
            elif (h == 10 and t.minute >= 30) or (h == 15 and t.minute >= 30):
                # Sessões de fisioterapia: fora do leito, em pé.
                nova, atividade, no_leito = "em_pe", rng.uniform(0.5, 0.75), False
            elif h in (8, 12, 18) and t.minute < 40:
                nova, atividade = "sentado", rng.uniform(0.15, 0.3)
            else:
                nova = postura if postura != "em_pe" else "sentado"
                if t >= proxima_troca:
                    nova = "sentado" if postura == "deitado" else "deitado"
                    proxima_troca = t + timedelta(minutes=int(rng.integers(30, 91)))
                atividade = rng.uniform(0.1, 0.3)

            if nova != postura and anomalia != "agitacao_noturna":
                mudancas = max(mudancas, 1)
            if mudancas and anomalia != "imobilidade_prolongada" and not _noite(h):
                proxima_troca = max(proxima_troca, t + timedelta(minutes=30))
            postura = nova

            linhas.append({
                "paciente_id": p.id, "momento": t, "postura": postura, "no_leito": no_leito,
                "atividade": round(float(atividade), 3), "mudancas_posicao": mudancas, "anomalia": anomalia,
            })
            t += timedelta(minutes=passo_min)

    return pd.DataFrame(linhas, columns=COLUNAS_MOVIMENTO)
