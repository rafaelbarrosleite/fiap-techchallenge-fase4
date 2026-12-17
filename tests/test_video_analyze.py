import json
from pathlib import Path

import cv2
import numpy as np
import pytest
import yaml
from esqueletos import ALT, LARG, clipe

from monitoramento.video import analyze
from monitoramento.video.capture import ler_quadros

CFG = yaml.safe_load(Path("configs/video.yaml").read_text(encoding="utf-8"))


class Roteiro:
    """Faz o papel das redes: devolve, quadro a quadro, a pose e os objetos simulados."""

    def __init__(self, nome):
        _, _, self.poses, self.objetos = clipe(nome)
        self.i = self.j = 0

    def estimar(self, _):
        self.i += 1
        return self.poses[self.i - 1][None]

    def detectar(self, _):
        self.j += 1
        return self.objetos[self.j - 1]


@pytest.fixture
def video(tmp_path):
    def criar(nome, segundos=20, fps=30):
        caminho = tmp_path / f"{nome}.mp4"
        w = cv2.VideoWriter(str(caminho), cv2.VideoWriter_fourcc(*"mp4v"), fps, (LARG, ALT))
        fundo = np.full((ALT, LARG, 3), 90, np.uint8)
        for _ in range(segundos * fps):
            w.write(fundo)
        w.release()
        return caminho
    return criar


def test_amostragem(video):
    tempos = [t for t, _ in ler_quadros(video("x", segundos=2), 10)]
    assert len(tempos) == 20
    assert np.allclose(np.diff(tempos), 0.1, atol=0.04)


def test_fluxo_completo_e_cache(video, tmp_path):
    v = video("marcha_queda_simulada")
    chamadas = []

    def modelos():
        chamadas.append(1)
        r = Roteiro(v.stem)
        return r, r

    args = dict(saida=tmp_path / "saida", cache=tmp_path / "cache", modelos=modelos)
    rel = analyze.analisar(v, CFG, "marcha", **args)
    assert [d["tipo"] for d in rel["desvios"]] == ["queda"]

    pasta = tmp_path / "saida" / v.stem
    assert json.loads((pasta / "relatorio.json").read_text()) == json.loads(json.dumps(rel))
    texto = (pasta / "relatorio.md").read_text()
    assert "Queda" in texto and rel["desvios"][0]["quadro"] in texto
    for nome in ("medidas.csv", "medidas.png", rel["desvios"][0]["quadro"]):
        assert (pasta / nome).stat().st_size > 0
    cap = cv2.VideoCapture(str(pasta / "anotado.mp4"))
    assert cap.get(cv2.CAP_PROP_FRAME_COUNT) == 200
    assert cap.get(cv2.CAP_PROP_FRAME_WIDTH) == 960

    # Segunda análise com outro limite: reaproveita as redes e muda só as regras.
    cfg = json.loads(json.dumps(CFG))
    cfg["queda"]["duracao_min_s"] = 60
    assert analyze.analisar(v, cfg, "marcha", **args)["desvios"] == []
    assert len(chamadas) == 1
    cfg["pose"]["altura_entrada"] = 368  # muda a entrada da rede: o cache não serve mais
    analyze.analisar(v, cfg, "marcha", **args)
    assert len(chamadas) == 2


def test_exercicio_pelo_nome_do_arquivo():
    for c in yaml.safe_load(Path("configs/gravacoes.yaml").read_text())["video"]["clipes"]:
        assert analyze.exercicio_do_arquivo(Path(c["arquivo"]), CFG) == c["exercicio"]
    assert analyze.exercicio_do_arquivo(Path("outro.mp4"), CFG) is None


def test_video_inexistente(tmp_path):
    with pytest.raises(SystemExit, match="não existe"):
        analyze.analisar(tmp_path / "nada.mp4", CFG, "marcha")
