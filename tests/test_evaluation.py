import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from monitoramento.evaluation import run
from monitoramento.evaluation.fusion import CASOS, avaliar_fusao
from monitoramento.evaluation.text import alinhar, avaliar_frases, avaliar_gravacoes, falas, placar
from monitoramento.evaluation.video import avaliar_videos
from monitoramento.fusion.sources import AUDIO
from monitoramento.stream.monitor import rotulos


def ler(nome):
    return yaml.safe_load(Path(f"configs/{nome}.yaml").read_text(encoding="utf-8"))


AUDIO_CFG, GABARITO = ler("audio"), ler("gravacoes")


@pytest.mark.parametrize(("ref", "hip", "erros"), [
    ("a b c", "a b c", []),
    ("a b c", "a x c", [("b", "x")]),
    ("a b c", "a c", [("b", "")]),
    ("a c", "a b c", [("", "b")]),
    ("", "a", [("", "a")]),
])
def test_alinhar(ref, hip, erros):
    assert alinhar(ref.split(), hip.split()) == erros


def test_falas_sem_rotulo_de_quem_fala():
    assert falas("Médico: Olá, tudo bem?\nPaciente: Falei com o médico: sim.") == "ola tudo bem falei com o medico sim".split()


def test_placar():
    r = placar([({"a", "b"}, {"a"}), (set(), {"c"}), (set(), set())])
    assert (r["encontrados"], r["indevidos"], r["precisao"], r["recall"]) == (1, 1, 0.5, 0.5)
    assert placar([(set(), set())])["recall"] is None


def test_gravacoes_reais_e_ausentes(tmp_path):
    r = avaliar_gravacoes(GABARITO, AUDIO, AUDIO_CFG["termos_criticos"], AUDIO_CFG["alteracoes"])
    assert r["faltam"] == [] and 0 < r["wer"] < 0.1 and r["termos"]["recall"] == 1
    vazio = avaliar_gravacoes(GABARITO, tmp_path, AUDIO_CFG["termos_criticos"], AUDIO_CFG["alteracoes"])
    assert vazio["gravacoes"] == [] and len(vazio["faltam"]) == 4 and vazio["wer"] is None


def test_frases_de_avaliacao_validas():
    conjuntos = ler("frases_avaliacao")
    textos = [f["texto"] for c in conjuntos.values() for f in c]
    assert len(textos) == len(set(textos))
    assert {t for c in conjuntos.values() for f in c for t in f["termos"]} <= set(AUDIO_CFG["termos_criticos"])
    r = avaliar_frases([{"grupo": "g", "texto": "Estou com febre.", "termos": ["febre", "tontura"]}], AUDIO_CFG["termos_criticos"])
    assert r["recall"] == 0.5 and r["erros"][0]["perdidos"] == ["tontura"] and r["grupos"]["g"]["certas"] == 0


def test_videos(tmp_path):
    for nome, desvios in (("marcha_correta", []), ("marcha_obstaculo", ["queda"])):
        (tmp_path / nome).mkdir()
        (tmp_path / nome / "relatorio.json").write_text(json.dumps(
            {"resumo": {"quadros_com_pose": 0.9}, "desvios": [{"tipo": d} for d in desvios]}), encoding="utf-8")
    r = avaliar_videos(GABARITO, tmp_path)
    assert r["certos"] == 1 and len(r["faltam"]) == 8 and r["indevidos"] == 1 and r["recall"] == 0
    texto = "\n".join(run.secao_video(r, rotulos()))
    assert "Avaliação incompleta" in texto and "obstáculo na área crítica | queda | não" in texto


def test_fusao_de_ponta_a_ponta():
    n, rng = 900, np.random.default_rng(3)
    df = pd.DataFrame({"paciente_id": "P1", "momento": pd.date_range("2026-11-02 16:00", periods=n, freq="min"),
                       "fc": rng.normal(80, 2, n), "pas": rng.normal(115, 3, n), "spo2": rng.normal(95, 0.4, n),
                       "fr": rng.normal(16, 1, n)})
    casos = avaliar_fusao(df, ler("medicamentos"), ler("anomalias"), ler("fusao"), por_paciente=3)["casos"]
    assert [c["caso"] for c in casos] == list(CASOS)
    for c in casos:
        assert c["repeticoes"] and c["taxa"] == 1, c
        assert c["criticos"] == (c["repeticoes"] if c["esperado"] == "critica" else 0)


def test_fusao_sem_gravacoes_nao_inventa_resultado(tmp_path):
    r = avaliar_fusao(pd.DataFrame(columns=["paciente_id", "momento"]), ler("medicamentos"), ler("anomalias"), ler("fusao"), tmp_path)
    assert all(c["repeticoes"] == 0 for c in r["casos"]) and "| — | 0 |" in "\n".join(run.secao_fusao(r))
