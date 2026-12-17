from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import pytest
import yaml

from monitoramento.anomaly import detect, evaluate, movement, prescriptions
from monitoramento.data.synthetic import Paciente

CFG = yaml.safe_load(Path("configs/anomalias.yaml").read_text(encoding="utf-8"))
CAT = yaml.safe_load(Path("configs/medicamentos.yaml").read_text(encoding="utf-8"))
T0 = datetime(2026, 11, 2, 10)
PACIENTES = [Paciente(f"P{i}", T0, 60 * 60) for i in range(5)]


def prescrever(*linhas):
    """Cada linha: (dia, medicamento, ação, dose)."""
    df = pd.DataFrame([{"paciente_id": "P1", "momento": T0 + timedelta(days=d), "medicamento": m, "acao": a, "dose": dose,
                        "unidade": "mg", "intervalo_h": CAT["medicamentos"][m]["intervalo_h"],
                        "dose_diaria": dose * 24 / CAT["medicamentos"][m]["intervalo_h"]} for d, m, a, dose in linhas])
    return [e.tipo for e in prescriptions.analisar(df, CAT, CFG["prescricoes"])]


@pytest.mark.parametrize(("linhas", "esperado"), [
    ([(0, "furosemida", "iniciar", 40), (1, "furosemida", "ajustar", 60)], []),
    ([(0, "furosemida", "iniciar", 40), (1, "furosemida", "ajustar", 120)], ["salto_dose"]),
    ([(0, "losartana", "iniciar", 500), (1, "losartana", "manter", 500)], ["dose_acima_limite"]),  # avisa uma vez
    ([(0, "enoxaparina", "iniciar", 40), (1, "enoxaparina", "ajustar", 120)], ["salto_dose", "dose_acima_limite"]),
    ([(0, "metoprolol", "iniciar", 50), (1, "metoprolol", "suspender", 0)], ["suspensao_abrupta"]),
    ([(0, "metoprolol", "iniciar", 50), (1, "metoprolol", "ajustar", 25), (2, "metoprolol", "suspender", 0)], []),
    ([(0, "ceftriaxona", "iniciar", 1000), (1, "ceftriaxona", "suspender", 0)], []),
    ([(0, "omeprazol", "iniciar", 40), (1, "pantoprazol", "iniciar", 40)], ["duplicidade_terapeutica"]),
    ([(0, "omeprazol", "iniciar", 40), (1, "pantoprazol", "iniciar", 40), (1, "omeprazol", "suspender", 0)], []),  # troca
    ([(0, "dipirona", "iniciar", 1000), (1, "paracetamol", "iniciar", 750)], []),
])
def test_regras_de_prescricao(linhas, esperado):
    assert prescrever(*linhas) == esperado


def mover(inicio, n, **mudanca):
    base = {"paciente_id": "P1", "no_leito": True, "atividade": 0.2, "mudancas_posicao": 0, **mudanca}
    df = pd.DataFrame([{**base, "momento": inicio + timedelta(minutes=10 * i)} for i in range(n)])
    return movement.analisar(df, CFG["movimentacao"])


def test_regras_de_movimentacao():
    dia, noite = datetime(2026, 11, 2, 9), datetime(2026, 11, 3, 0)
    assert mover(dia, 30) == [] and mover(dia, 11, atividade=0.01) == []
    e, = mover(dia, 13, atividade=0.01)
    assert e.tipo == "imobilidade_prolongada" and e.detectado_em == dia + timedelta(minutes=120)
    assert mover(noite, 18, atividade=0.02) == []  # 3 h dormindo na mesma posição: esperado
    assert [e.tipo for e in mover(noite, 22, atividade=0.02)] == ["imobilidade_prolongada"]
    assert [e.tipo for e in mover(noite, 4, atividade=0.7, mudancas_posicao=4)] == ["agitacao_noturna"]
    e, = mover(noite, 2, no_leito=False, atividade=0.4)
    assert (e.tipo, e.gravidade, e.fim) == ("saida_leito_noturna", "alta", noite + timedelta(minutes=20))
    assert mover(dia, 3, no_leito=False, atividade=0.6) == []  # fisioterapia


def test_avaliacao_em_internacoes_novas():
    p = evaluate.avaliar_prescricoes(PACIENTES, CAT, CFG["prescricoes"], 0.6, rodadas=15)
    m = evaluate.avaliar_movimentacao(PACIENTES, 10, CFG["movimentacao"], 0.6, rodadas=15)
    for r in (p, m):
        assert r["total"]["anomalias"] > 30 and r["total"]["recall"] >= 0.95 and r["total"]["precisao"] >= 0.95


def test_gabarito_nao_chega_aos_detectores(monkeypatch, tmp_path):
    (tmp_path / "data/processed").mkdir(parents=True)
    (tmp_path / "data/synthetic").mkdir(parents=True)
    pd.DataFrame({"momento": [T0]}).to_csv(tmp_path / detect.SINAIS, index=False)
    for n in ("prescricoes", "movimentacao"):
        pd.DataFrame({"momento": [T0], "anomalia": ["x"]}).to_csv(tmp_path / f"data/synthetic/{n}.csv", index=False)
    assert all("anomalia" not in df for df in detect.carregar(tmp_path))


def test_rotulos_cobrem_todos_os_tipos():
    tipos = {c[k] for c in CFG["sinais_vitais"]["sinais"].values() for k in ("abaixo", "acima") if k in c}
    tipos |= set(CFG["prescricoes"]["gravidade"]) | set(CFG["movimentacao"]["gravidade"]) | set(evaluate.CENARIOS)
    assert tipos <= set(detect.ROTULOS)
