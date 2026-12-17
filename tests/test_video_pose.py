from pathlib import Path

import cv2
import numpy as np
import pytest
import yaml
from esqueletos import frontal

from monitoramento.video import pose
from monitoramento.video.pose import CANAIS_PAF, IDX, LIGACOES, PONTOS

CFG = yaml.safe_load(Path("configs/video.yaml").read_text(encoding="utf-8"))


def mapas_falsos(pessoas, larg=1280, alt=720, h=32, w=57):
    """Saída da rede que o OpenPose daria para esses esqueletos (gaussianas e PAFs ideais)."""
    s = np.zeros((57, h, w), dtype=np.float32)
    ys, xs = np.mgrid[0:h, 0:w] + 0.5
    esc = np.array([w / larg, h / alt])
    for kp in pessoas:
        p = kp[:, :2] * esc
        for i in range(len(PONTOS)):
            if kp[i, 2] > 0:
                s[i] = np.maximum(s[i], np.exp(-((xs - p[i, 0]) ** 2 + (ys - p[i, 1]) ** 2) / 2))
        for (a, b), (cx, cy) in zip(LIGACOES, CANAIS_PAF):
            if kp[a, 2] and kp[b, 2]:
                d = p[b] - p[a]
                n = np.hypot(*d) + 1e-9
                u = d / n
                dx, dy = xs - p[a, 0], ys - p[a, 1]
                ao_longo = dx * u[0] + dy * u[1]
                perto = (np.abs(dx * u[1] - dy * u[0]) <= 1) & (ao_longo >= -1) & (ao_longo <= n + 1)
                s[cx][perto], s[cy][perto] = u
    return s


def test_decodifica_duas_pessoas_sem_misturar():
    a, b = frontal(x=350), frontal(70, 70, x=900)
    pessoas = pose.decodificar(mapas_falsos([a, b]), 1280, 720)
    assert len(pessoas) == 2
    for real in (a, b):
        achada = min(pessoas, key=lambda p: abs(pose.centro(p)[0] - pose.centro(real)[0]))
        vistos = real[:, 2] > 0
        assert np.nanmax(np.abs(achada[vistos, :2] - real[vistos, :2])) < 20


def test_sem_pessoas():
    assert pose.decodificar(np.zeros((57, 32, 57), np.float32), 1280, 720).shape == (0, 18, 3)


def test_paciente_e_seguido_e_nao_trocado():
    paciente, outro = frontal(x=400), frontal(x=900)
    outro[:, :2] = (outro[:, :2] - [900, 640]) * 1.3 + [900, 640]  # maior que o paciente
    assert pose.escolher_paciente(np.stack([paciente, outro]), None) is not None
    seguido = pose.escolher_paciente(np.stack([paciente, outro]), frontal(x=390))
    assert pose.centro(seguido)[0] == pytest.approx(pose.centro(paciente)[0])
    assert pose.escolher_paciente(np.stack([outro]), frontal(x=200)) is None
    assert pose.escolher_paciente(np.empty((0, 18, 3)), None) is None


PESOS = [Path(v) for v in CFG["modelos"].values()]


@pytest.mark.skipif(not all(p.exists() for p in PESOS), reason="pesos não baixados (uv run prepare-data)")
def test_modelos_reais_em_foto():
    import ultralytics

    from monitoramento.video.analyze import criar_modelos

    foto = cv2.imread(str(Path(ultralytics.__file__).parent / "assets/bus.jpg"))
    estimador, detector = criar_modelos(CFG)
    pessoas = estimador.estimar(foto)
    assert len(pessoas) >= 2
    for p in pessoas[:2]:  # em pé: nariz acima do quadril, que fica acima do tornozelo
        assert p[IDX["nariz"], 1] < p[IDX["quadril_d"], 1] < p[IDX["tornozelo_d"], 1]
    assert sum(d.classe == "person" for d in detector.detectar(foto)) >= 2
