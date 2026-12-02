from datetime import date, datetime, time

import numpy as np
import pandas as pd

from monitoramento.data import vitals

MAPA = {"HR": "fc", "ABPSys": "pas", "ABPDias": "pad", "ABPMean": "pam", "SpO2": "spo2", "RESP": "fr"}


def test_le_registro_e_mapeia_sinais(tmp_path, registro_numerico):
    registro_numerico(tmp_path, "rec01n", 120)
    df, hora = vitals.ler_registro(tmp_path / "rec01n", MAPA)
    assert list(df.columns) == ["minuto", "fc", "pas", "pad", "pam", "spo2", "fr"]
    assert len(df) == 120
    assert df["fc"].between(60, 110).all()
    assert hora.hour == 17 and hora.minute == 47


def test_sinal_ausente_vira_coluna_vazia(tmp_path, registro_numerico):
    registro_numerico(tmp_path, "rec02n", 30)
    df, _ = vitals.ler_registro(tmp_path / "rec02n", {**MAPA, "NBPSys": "pas_nao_invasiva"})
    assert df["pas_nao_invasiva"].isna().all()


def test_cobertura_conta_falhas_e_zeros():
    df = pd.DataFrame({"fc": [80, np.nan, 0, 90], "pas": [120] * 4, "spo2": [97] * 4})
    assert vitals.cobertura(df) == 0.5
    assert vitals.cobertura(df.iloc[0:0]) == 0.0


def test_cobertura_do_registro_com_falhas(tmp_path, registro_numerico):
    registro_numerico(tmp_path, "rec03n", 1000, falhas=0.5)
    df, _ = vitals.ler_registro(tmp_path / "rec03n", MAPA)
    assert 0.4 < vitals.cobertura(df) < 0.6


def test_inicio_usa_data_ficticia_e_hora_original():
    assert vitals.inicio_internacao(date(2026, 11, 2), time(17, 47, 59, 486000)) == datetime(2026, 11, 2, 17, 47)
    assert vitals.inicio_internacao(date(2026, 11, 2), None) == datetime(2026, 11, 2, 0, 0)


def test_com_momento_cria_linha_do_tempo():
    df = pd.DataFrame({"minuto": [0, 1, 61], "fc": [80, 81, 82]})
    saida = vitals.com_momento(df, "P01", datetime(2026, 11, 2, 23, 30))
    assert list(saida.columns) == ["paciente_id", "momento", "fc"]
    assert saida["momento"].iloc[-1] == datetime(2026, 11, 3, 0, 31)
