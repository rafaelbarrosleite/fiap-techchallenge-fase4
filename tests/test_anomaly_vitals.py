from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from monitoramento.anomaly import evaluate, vitals

CFG = yaml.safe_load(Path("configs/anomalias.yaml").read_text(encoding="utf-8"))["sinais_vitais"]


def paciente(pid="P1", minutos=900, seed=0):
    rng = np.random.default_rng(seed)
    return pd.DataFrame({"paciente_id": pid, "momento": pd.date_range("2026-11-02 08:00", periods=minutos, freq="min"),
                         "fc": rng.normal(80, 2, minutos), "pas": rng.normal(125, 4, minutos),
                         "pad": 70.0, "pam": 90.0, "spo2": rng.normal(97, 0.4, minutos), "fr": rng.normal(16, 1, minutos)})


def eventos(df, **kw):
    limpo = vitals.limpar(df, CFG)
    return vitals.detectar("P1", *vitals.medidas(limpo, CFG), CFG, **kw) + vitals.sem_sinal("P1", limpo, CFG)


def test_paciente_estavel_sem_alertas():
    assert eventos(paciente()) == []


@pytest.mark.parametrize(("sinal", "valor", "tipo", "gravidade", "metodo"), [
    ("spo2", 85, "spo2_baixa", "alta", "limite+desvio"),
    ("fc", 110, "fc_alta", "media", "desvio"),  # dentro do limite, mas longe do habitual do paciente
    ("pas", 80, "pas_baixa", "alta", "limite+desvio"),
    ("fr", 5, "fr_baixa", "alta", "limite+desvio"),
])
def test_alteracao_sustentada(sinal, valor, tipo, gravidade, metodo):
    df = paciente()
    df.loc[600:629, sinal] = valor
    e, = eventos(df)
    assert (e.tipo, e.gravidade, e.metodo) == (tipo, gravidade, metodo)
    assert str(valor) in e.descricao and "mediana anterior" in e.descricao
    t0 = df["momento"][600]
    assert t0 <= e.inicio <= e.detectado_em <= e.fim and (e.detectado_em - t0).total_seconds() <= 300


def test_artefatos_nao_alertam():
    df = paciente()
    df.loc[600:601, "spo2"] = 70  # 2 minutos: sensor mexido
    df.loc[700:710, "pas"] = 0  # sem leitura, gravada como zero
    df.loc[750:770, "pas"] = 320
    assert eventos(df) == []


def test_sem_sinal():
    df = paciente()
    df.loc[600:650, "spo2"] = 0
    e, = eventos(df)
    assert e.tipo == "sem_sinal" and "51 min" in e.descricao and e.detectado_em == datetime(2026, 11, 2, 18, 29)


def test_so_usa_o_passado():
    """Cortar o futuro não muda o que já tinha sido detectado."""
    df = paciente()
    df.loc[600:640, "fc"] = 140
    inteiro, = eventos(df)
    cortado, = eventos(df.iloc[:610])
    assert inteiro.detectado_em == cortado.detectado_em and inteiro.inicio == cortado.inicio


def test_isolation_forest_so_complementa():
    modelo = vitals.treinar([vitals.medidas(vitals.limpar(paciente(seed=s), CFG), CFG)[1] for s in (1, 2, 3)], CFG)
    df = paciente()
    df.loc[600:640, ["fc", "pas", "spo2", "fr"]] = [92, 106, 94.5, 22]  # nenhum sinal chega sozinho ao alerta
    assert eventos(df) == []
    assert "combinacao_incomum" in {e.tipo for e in eventos(df, modelo=modelo)}
    df.loc[600:640, "spo2"] = 80  # com causa conhecida, não repete o alerta
    assert {e.tipo for e in eventos(df, modelo=modelo) if e.inicio >= df["momento"][590]} == {"spo2_baixa"}


def test_avaliacao_com_injecoes():
    df = pd.concat([paciente("P1", seed=1), paciente("P2", seed=2), paciente("P3", seed=3)])
    r = evaluate.avaliar_sinais(df, CFG, por_paciente=2)
    assert r["injecoes_por_cenario"] == 6
    assert r["recall"]["spo2_baixa"]["todos"] == 1 and r["recall"]["fc_alta"]["só limites"] == 0
    assert 0 < r["atraso_mediano_min"]["spo2_baixa"] < 15
