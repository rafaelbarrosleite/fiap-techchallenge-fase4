from pathlib import Path

import pytest
import vozes
import yaml

from monitoramento.audio.acoustics import medir
from monitoramento.audio.voice_changes import detectar

CFG = yaml.safe_load(Path("configs/audio.yaml").read_text(encoding="utf-8"))
PALAVRAS = 50


@pytest.fixture(scope="module")
def medidas(tmp_path_factory):
    pasta = tmp_path_factory.mktemp("vozes")
    return {f.__name__: medir(f(pasta / f"{f.__name__}.wav"), PALAVRAS, CFG["voz"])
            for f in (vozes.normal, vozes.cansada, vozes.ofegante)}


def test_medidas_conhecidas(medidas):
    n, o = medidas["normal"], medidas["ofegante"]
    assert len(n.pausas) == 7 and not n.respiracoes
    assert n.medidas["pausa_media_s"] == pytest.approx(0.45, abs=0.08)
    assert n.medidas["tom_mediano_hz"] == pytest.approx(120, rel=0.05)
    assert len(o.pausas) == len(o.respiracoes) == 17
    assert medidas["cansada"].medidas["nivel_db"] == pytest.approx(n.medidas["nivel_db"] - 6, abs=0.5)


def test_consoante_surda_nao_e_respiracao(tmp_path):
    partes = [p for _ in range(4) for p in (vozes.fala(1), vozes.chiado(0.15, ganho=0.05))] + [vozes.fala(1)]
    v = medir(vozes.gravar(tmp_path / "s.wav", partes), 10, CFG["voz"])
    assert not v.respiracoes and not v.pausas


def test_alteracoes_contra_a_voz_normal(medidas):
    ref = medidas["normal"].medidas

    def tipos(nome):
        return {a.tipo for a in detectar(medidas[nome].medidas, CFG["alteracoes"], ref)}

    assert tipos("normal") == set()
    assert tipos("cansada") == {"fadiga_vocal"}
    assert "dificuldade_respiratoria" in tipos("ofegante")


def test_sem_referencia_nao_usa_nivel_nem_medida_ausente():
    base = dict(taxa_fala=150, pausa_media_s=0.5, proporcao_pausas=0.2, palavras_por_grupo=8, pausas_por_min=15,
                respiracoes_por_min=2, nivel_db=-60, duracao_s=40)
    assert detectar(base, CFG["alteracoes"]) == []
    assert detectar({**base, "taxa_fala": None, "pausa_media_s": 1.0}, CFG["alteracoes"]) == []
    a, = detectar({**base, "taxa_fala": 90, "pausa_media_s": 1.0}, CFG["alteracoes"])
    assert a.tipo == "fadiga_vocal" and "90,0 palavras/min" in a.descricao


def test_audio_sem_fala(tmp_path):
    with pytest.raises(ValueError, match="fala|voz"):
        medir(vozes.gravar(tmp_path / "vazio.wav", [vozes.silencio(3)]), 0, CFG["voz"])


def test_silaba_rouca_nao_e_respiracao(tmp_path):
    """Som longo sem tom, mas tão forte quanto a voz, é fala (fim de frase rouco)."""
    partes = [p for _ in range(4) for p in (vozes.fala(1), vozes.chiado(0.5, ganho=0.25), vozes.silencio(0.5))]
    v = medir(vozes.gravar(tmp_path / "r.wav", [*partes, vozes.fala(1)]), 10, CFG["voz"])
    assert not v.respiracoes and len(v.pausas) == 4


def test_falta_de_ar_exige_respiracao_audivel():
    normal = dict(taxa_fala=140, pausa_media_s=0.7, proporcao_pausas=0.2, palavras_por_grupo=7, pausas_por_min=17,
                  respiracoes_por_min=2, nivel_db=-15, variacao_tom_st=6, duracao_s=40)
    pausada = {**normal, "taxa_fala": 115, "proporcao_pausas": 0.34, "palavras_por_grupo": 4, "pausas_por_min": 28}
    assert [a.tipo for a in detectar(pausada, CFG["alteracoes"], normal)] == ["fadiga_vocal"]
    tipos = {a.tipo for a in detectar({**pausada, "respiracoes_por_min": 18}, CFG["alteracoes"], normal)}
    assert tipos == {"fadiga_vocal", "dificuldade_respiratoria"}
