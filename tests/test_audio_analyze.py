import json
import shutil
import subprocess
from pathlib import Path

import pytest
import vozes
import yaml

from monitoramento.audio import analyze
from monitoramento.cloud.base import Palavra, Texto, Trecho
from monitoramento.config import load_settings

CFG = yaml.safe_load(Path("configs/audio.yaml").read_text(encoding="utf-8"))
SETTINGS = load_settings({})


@pytest.fixture
def pasta(tmp_path):
    vozes.normal(tmp_path / "consulta_b_normal.wav")
    vozes.ofegante(tmp_path / "consulta_b_dispneia.wav")
    return tmp_path


def rodar(audio, pasta, **kw):
    return analyze.analisar(audio, CFG, SETTINGS, saida=pasta / "saida", wavs=pasta / "wavs", **kw)


def test_fluxo_simulado(pasta):
    audio = pasta / "consulta_b_dispneia.wav"
    ref = analyze.referencia_do_protocolo(audio)
    assert ref.name == "consulta_b_normal.wav" and analyze.referencia_do_protocolo(ref) is None
    rel = rodar(audio, pasta, referencia=ref)
    tipos = {a["tipo"] for a in rel["achados"]}
    assert {"dificuldade_respiratoria", "falta_de_ar", "dor_no_peito", "sentimento_negativo"} <= tipos
    saida = pasta / "saida/consulta_b_dispneia/fake"
    md = (saida / "relatorio.md").read_text(encoding="utf-8")
    assert "Modo simulado" in md and "consulta_b_normal.wav" in md
    assert json.loads((saida / "relatorio.json").read_text(encoding="utf-8"))["provider"] == "fake"
    assert (saida / "voz.png").stat().st_size > 5000


class Nuvem:
    nome = "azure"

    def transcrever(self, wav):
        return [Trecho("Estou com tontura.", 1, 4, 0.95,
                       [Palavra("estou", 1, 2), Palavra("com", 2, 3), Palavra("tontura", 3, 4)])]

    def analisar_texto(self, texto):
        return Texto("neutral", {"positive": 0.1, "neutral": 0.8, "negative": 0.1})


def test_resposta_da_azure_e_reaproveitada(pasta):
    audio, chamadas = pasta / "consulta_b_normal.wav", []

    def criar(*_):
        chamadas.append(1)
        return Nuvem()

    rel = rodar(audio, pasta, provider="azure", criar=criar)
    assert rodar(audio, pasta, provider="azure", criar=criar) == rel and len(chamadas) == 1
    assert [(a["tipo"], a["inicio_s"]) for a in rel["achados"] if a["origem"] == "texto"] == [("tontura", 3)]
    assert "Modo simulado" not in (pasta / "saida/consulta_b_normal/azure/relatorio.md").read_text(encoding="utf-8")
    rodar(audio, pasta, provider="azure", criar=criar, refazer=True)
    assert len(chamadas) == 2
    vozes.cansada(audio)  # outro áudio com o mesmo nome: a resposta salva não serve
    rodar(audio, pasta, provider="azure", criar=criar)
    assert len(chamadas) == 3


def test_simulado_exige_texto_conhecido(tmp_path):
    audio = vozes.normal(tmp_path / "outro.wav")
    with pytest.raises(RuntimeError, match="não reconhece fala"):
        rodar(audio, tmp_path)
    audio.with_suffix(".txt").write_text("Paciente: Senti tontura.", encoding="utf-8")
    assert "tontura" in {a["tipo"] for a in rodar(audio, tmp_path)["achados"]}


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg não instalado")
def test_converte_outros_formatos(tmp_path):
    wav = vozes.normal(tmp_path / "a.wav")
    assert analyze.converter(wav, tmp_path / "w") == wav
    subprocess.run(["ffmpeg", "-v", "error", "-i", wav, "-ar", "44100", "-ac", "2", tmp_path / "b.m4a"], check=True)
    assert analyze._formato_azure(analyze.converter(tmp_path / "b.m4a", tmp_path / "w"))
    ruim = tmp_path / "c.mp3"
    ruim.write_bytes(b"nada")
    with pytest.raises(ValueError, match="ffmpeg"):
        analyze.converter(ruim, tmp_path / "w")


def test_termos_e_limites_do_config():
    from monitoramento.audio.voice_changes import ROTULOS

    for a in CFG["alteracoes"].values():
        assert a["gravidade"] in {"baixa", "media", "alta"}
        for grupo in ("relativos", "absolutos"):
            assert set(a[grupo]) <= set(ROTULOS) and len(a[grupo]) >= a["minimo"]
            assert a.get("obrigatorio") in {None, *a[grupo]}
    for t in CFG["termos_criticos"].values():
        assert t["gravidade"] in {"baixa", "media", "alta"} and t["variantes"]


@pytest.mark.parametrize(("negativo", "esperado"), [(0.75, True), (0.13, False)])
def test_sentimento_misto_vale_pela_pontuacao(pasta, negativo, esperado):
    class Mista(Nuvem):
        def analisar_texto(self, texto):
            return Texto("mixed", {"positive": 1 - negativo, "neutral": 0.0, "negative": negativo})

    rel = rodar(pasta / "consulta_b_normal.wav", pasta, provider="azure", criar=lambda *_: Mista())
    assert ("sentimento_negativo" in {a["tipo"] for a in rel["achados"]}) is esperado
