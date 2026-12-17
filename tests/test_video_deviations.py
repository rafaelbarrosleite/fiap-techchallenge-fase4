from pathlib import Path

import numpy as np
import pytest
import yaml
from esqueletos import ALT, LARG, clipe, deitado, frontal, lateral

from monitoramento.video import deviations, metrics
from monitoramento.video.objects import Deteccao

CFG = yaml.safe_load(Path("configs/video.yaml").read_text(encoding="utf-8"))
CLIPES = yaml.safe_load(Path("configs/gravacoes.yaml").read_text(encoding="utf-8"))["video"]["clipes"]


def rodar(nome, referencia=None, editar=None, **kw):
    exercicio, t, poses, objetos = clipe(nome, **kw)
    if editar:
        editar(poses, objetos)
    df = metrics.tabela(poses, t, confianca_minima=0.15, suavizacao_s=0.5, lacuna_max_s=0.5)
    desvios, reps = deviations.detectar(df, objetos, exercicio, CFG, (LARG, ALT), referencia)
    return exercicio, df, desvios, reps


def test_angulo():
    assert metrics.angulo(np.array([0, 1.0]), np.zeros(2), np.array([1.0, 0])) == pytest.approx(90)
    assert np.isnan(metrics.angulo(np.full(2, np.nan), np.zeros(2), np.ones(2)))


def test_medidas_de_poses_conhecidas():
    m = metrics.medir(lateral(90, 30))
    assert m["flexao_joelho_d"] == pytest.approx(90)
    assert np.isnan(m["flexao_joelho_e"])
    assert m["inclinacao_tronco"] == pytest.approx(30)
    # Inclinar o tronco não conta como elevar os braços.
    m = metrics.medir(frontal(90, 45, tronco=20))
    assert (m["elevacao_braco_d"], m["elevacao_braco_e"]) == (pytest.approx(90), pytest.approx(45))
    assert all(np.isnan(v) for v in metrics.medir(None).values())


def test_lacuna_curta_e_interpolada_e_longa_nao():
    poses = [frontal() for _ in range(40)]
    poses[5:8] = [None] * 3
    poses[20:30] = [None] * 10
    df = metrics.tabela(poses, np.arange(40) / 10, confianca_minima=0.15, suavizacao_s=0.5, lacuna_max_s=0.5)
    assert df["inclinacao_tronco"][5:8].notna().all()
    assert df["inclinacao_tronco"][20:30].isna().all()


@pytest.mark.parametrize("c", CLIPES, ids=lambda c: c["arquivo"])
def test_clipes_do_protocolo_simulados(c):
    for semente in range(3):
        exercicio, _, desvios, reps = rodar(Path(c["arquivo"]).stem, semente=semente)
        assert exercicio == c["exercicio"]
        assert sorted({d.tipo for d in desvios}) == sorted(c["esperado"])
        if exercicio != "marcha":
            assert len(reps) == 5


def test_queda_detectada_so_pelo_yolo_quando_a_pose_falha():
    def sem_pose(poses, objetos):
        poses[100:] = [None] * len(poses[100:])

    _, _, desvios, _ = rodar("marcha_queda_simulada", editar=sem_pose)
    assert [d.tipo for d in desvios] == ["queda"]
    assert desvios[0].gravidade == "alta"
    assert desvios[0].inicio_s == pytest.approx(10, abs=0.5)


def test_sentado_inclinado_nao_e_queda():
    poses = [lateral(90, 70)] * 50
    df = metrics.tabela(poses, np.arange(50) / 10, confianca_minima=0.15, suavizacao_s=0.5, lacuna_max_s=0.5)
    desvios, _ = deviations.detectar(df, [[]] * 50, "sentar_levantar", CFG, (LARG, ALT))
    assert {d.tipo for d in desvios} == {"inclinacao_tronco"}


def test_objeto_fora_da_area_nao_e_obstaculo():
    def por_objeto(_, objetos):
        for o in objetos:
            o.append(Deteccao("chair", 0.8, (20, 300, 120, 500)))

    assert rodar("marcha_correta", editar=por_objeto)[2] == []


def test_referencia_torna_os_limites_relativos():
    exercicio, df, _, reps = rodar("sentar_levantar_correto")
    ref = {"exercicio": exercicio, "video": "sentar_levantar_correto.mp4",
           "resumo": deviations.resumir(df, exercicio, reps)}
    lim = deviations.limites(CFG, exercicio, ref)
    assert lim["inclinacao_tronco_max"] == pytest.approx(ref["resumo"]["inclinacao_maxima"] + 10)
    assert rodar("sentar_levantar_correto", referencia=ref)[2] == []
    assert {d.tipo for d in rodar("sentar_levantar_tronco", referencia=ref)[2]} == {"inclinacao_tronco"}
    with pytest.raises(ValueError, match="referência"):
        deviations.limites(CFG, "marcha", ref)


def test_sem_pessoa_nao_quebra():
    df = metrics.tabela([None] * 20, np.arange(20) / 10, confianca_minima=0.15, suavizacao_s=0.5, lacuna_max_s=0.5)
    for exercicio in CFG["exercicios"]:
        desvios, reps = deviations.detectar(df, [[]] * 20, exercicio, CFG, (LARG, ALT))
        assert desvios == [] and reps == []
        assert deviations.resumir(df, exercicio, reps)["quadros_com_pose"] == 0


def test_intervalos_une_interrupcoes_curtas():
    t = np.arange(30) / 10
    m = np.zeros(30, dtype=bool)
    m[5:10] = m[12:16] = m[25:26] = True
    assert deviations.intervalos(m, t, 0.5) == [(5, 15)]


def test_config_cobre_todos_os_desvios():
    esperados = {e for c in CLIPES for e in c["esperado"]}
    assert esperados == set(deviations.TIPOS) == set(CFG["gravidade"])
    assert deitado().shape == (18, 3)
