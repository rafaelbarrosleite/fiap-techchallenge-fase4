from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from monitoramento.data import synthetic
from monitoramento.data.synthetic import Paciente

CATALOGO = yaml.safe_load(Path("configs/medicamentos.yaml").read_text(encoding="utf-8"))
MEDS = CATALOGO["medicamentos"]
CLASSES = CATALOGO["classes"]


def pacientes(n: int = 12) -> list[Paciente]:
    base = datetime(2026, 11, 2)
    return [Paciente(f"P{i + 1:02d}", base + timedelta(hours=3 * i, minutes=7 * i), 1440 + 240 * i) for i in range(n)]


def gerar(semente: int = 42, fracao: float = 0.5):
    ps = pacientes()
    rng = np.random.default_rng(semente)
    alvo_p = synthetic.escolher_com_anomalia(ps, fracao, rng)
    presc = synthetic.gerar_prescricoes(ps, CATALOGO, rng, alvo_p)
    alvo_m = synthetic.escolher_com_anomalia(ps, fracao, rng)
    mov = synthetic.gerar_movimentacao(ps, 10, rng, alvo_m)
    return ps, presc, mov, alvo_p, alvo_m


@pytest.fixture(scope="module")
def dados():
    return gerar()


def replay(presc: pd.DataFrame):
    """Percorre o histórico de cada paciente devolvendo (evento, ativos antes, dose anterior do mesmo item)."""
    for _, grupo in presc.groupby("paciente_id"):
        ativos: dict[str, float] = {}
        ultima_acao: dict[str, tuple[str, float]] = {}
        for ev in grupo.itertuples(index=False):
            yield ev, dict(ativos), ultima_acao.get(ev.medicamento)
            if ev.acao == "suspender":
                ativos.pop(ev.medicamento, None)
            else:
                ativos[ev.medicamento] = ev.dose
            ultima_acao[ev.medicamento] = (ev.acao, ev.dose)


def test_deterministico():
    _, p1, m1, _, _ = gerar(7)
    _, p2, m2, _, _ = gerar(7)
    pd.testing.assert_frame_equal(p1, p2)
    pd.testing.assert_frame_equal(m1, m2)
    _, p3, _, _, _ = gerar(8)
    assert not p1.equals(p3)


def test_colunas_e_janela_da_internacao(dados):
    ps, presc, mov, _, _ = dados
    assert list(presc.columns) == synthetic.COLUNAS_PRESCRICAO
    assert list(mov.columns) == synthetic.COLUNAS_MOVIMENTO
    fim = {p.id: p.fim for p in ps}
    inicio = {p.id: p.inicio for p in ps}
    for df in (presc, mov):
        assert (df["momento"] >= df["paciente_id"].map(inicio)).all()
        assert (df["momento"] < df["paciente_id"].map(fim)).all()


def test_todo_paciente_comeca_com_esquema_base(dados):
    ps, presc, _, _, _ = dados
    for p in ps:
        admissao = presc[(presc["paciente_id"] == p.id) & (presc["momento"] == p.inicio)]
        assert (admissao["acao"] == "iniciar").all()
        classes = set(admissao["classe"])
        assert {"anticoagulante", "ibp", "analgesico_simples"} <= classes


def test_somente_pacientes_sorteados_tem_anomalias(dados):
    _, presc, mov, alvo_p, alvo_m = dados
    assert set(presc.loc[presc["anomalia"] != "", "paciente_id"]) <= alvo_p
    assert set(mov.loc[mov["anomalia"] != "", "paciente_id"]) <= alvo_m
    assert (presc["anomalia"] != "").sum() >= len(alvo_p) - 1
    assert set(presc["anomalia"]) - {""} <= set(synthetic.TIPOS_ANOMALIA_PRESCRICAO)


def test_eventos_normais_respeitam_o_protocolo(dados):
    """Sem rótulo: nada acima do limite, sem salto >= 2x, sem duplicidade, sem suspensão crítica abrupta."""
    _, presc, _, _, _ = dados
    for ev, ativos, anterior in replay(presc):
        if ev.anomalia:
            continue
        info = MEDS[ev.medicamento]
        assert ev.dose_diaria <= info["limite_diario"], ev
        if anterior and ev.acao == "ajustar" and anterior[1] > 0:
            assert ev.dose / anterior[1] < 2 or ev.dose <= info["dose"], ev
        if ev.acao == "iniciar" and CLASSES[info["classe"]]["duplicidade_risco"]:
            outros = [m for m in ativos if m != ev.medicamento and MEDS[m]["classe"] == info["classe"]]
            assert not outros, ev
        if ev.acao == "suspender" and info["suspensao_critica"]:
            assert anterior and anterior[0] == "ajustar" and anterior[1] < info["dose"], ev


def test_eventos_rotulados_tem_a_anomalia_que_dizem(dados):
    # Junta a amostra padrão com uma em que todos os pacientes recebem anomalias.
    presc = pd.concat([dados[1], gerar(43, fracao=1.0)[1].assign(paciente_id=lambda d: "X" + d["paciente_id"])])
    vistos = set()
    for ev, ativos, anterior in replay(presc):
        if not ev.anomalia:
            continue
        vistos.add(ev.anomalia)
        info = MEDS[ev.medicamento]
        if ev.anomalia == "salto_dose":
            assert anterior and ev.dose >= 2 * anterior[1]
        elif ev.anomalia == "dose_acima_limite":
            assert ev.dose_diaria > info["limite_diario"]
        elif ev.anomalia == "suspensao_abrupta":
            assert ev.acao == "suspender" and info["suspensao_critica"]
            assert anterior[0] != "ajustar" or anterior[1] >= info["dose"]
        elif ev.anomalia == "duplicidade_terapeutica":
            assert any(MEDS[m]["classe"] == info["classe"] for m in ativos if m != ev.medicamento)
    assert vistos == set(synthetic.TIPOS_ANOMALIA_PRESCRICAO)


def test_movimentacao_normal_a_noite_no_leito(dados):
    _, _, mov, _, _ = dados
    normal = mov[mov["anomalia"] == ""]
    noite = normal[normal["momento"].dt.hour.isin([23, 0, 1, 2, 3, 4, 5])]
    assert (noite["postura"] == "deitado").all()
    assert noite["no_leito"].all()
    assert noite["atividade"].max() < 0.1


def test_movimentacao_normal_muda_de_posicao_em_menos_de_4h(dados):
    _, _, mov, _, alvo_m = dados
    for pid, grupo in mov[~mov["paciente_id"].isin(alvo_m)].groupby("paciente_id"):
        momentos = grupo.loc[grupo["mudancas_posicao"] > 0, "momento"].tolist()
        marcos = [grupo["momento"].iloc[0], *momentos, grupo["momento"].iloc[-1]]
        maior = max(b - a for a, b in zip(marcos, marcos[1:]))
        assert maior < timedelta(hours=4), pid


def test_anomalias_de_movimentacao(dados):
    _, _, mov, _, _ = dados
    rot = mov[mov["anomalia"] != ""]
    assert set(rot["anomalia"]) <= set(synthetic.TIPOS_ANOMALIA_MOVIMENTO)
    for (pid, tipo), g in rot.groupby(["paciente_id", "anomalia"]):
        if tipo == "imobilidade_prolongada":
            assert len(g) * 10 >= 4 * 60
            assert (g["mudancas_posicao"] == 0).all() and (g["atividade"] < 0.05).all()
            assert g["momento"].dt.hour.between(9, 18).all()
        elif tipo == "agitacao_noturna":
            assert (g["mudancas_posicao"] >= 3).all() and (g["atividade"] > 0.5).all()
        else:
            assert (~g["no_leito"]).all() and (g["postura"] == "em_pe").all()
            assert g["momento"].dt.hour.isin([2, 3]).all()
