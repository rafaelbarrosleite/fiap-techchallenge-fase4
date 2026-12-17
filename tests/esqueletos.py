"""Esqueletos simulados dos clipes do protocolo: poses e objetos com desvios conhecidos."""

import numpy as np

from monitoramento.video.objects import Deteccao
from monitoramento.video.pose import IDX, PONTOS

LARG, ALT, FPS = 1280, 720, 10
TRONCO, COXA, CANELA, BRACO = 170.0, 130.0, 130.0, 80.0


def direcao(graus: float) -> np.ndarray:
    """Vetor unitário; 0 = para cima, 90 = para a direita (y cresce para baixo)."""
    r = np.radians(graus)
    return np.array([np.sin(r), -np.cos(r)])


def montar(**pontos) -> np.ndarray:
    kp = np.full((len(PONTOS), 3), np.nan)
    kp[:, 2] = 0
    for nome, xy in pontos.items():
        kp[IDX[nome]] = (*xy, 0.8)
    return kp


def lateral(flexao: float, tronco: float, x: float = 600) -> np.ndarray:
    """Vista lateral, só o lado direito visível. O joelho dobra e o quadril vai para trás."""
    tornozelo = np.array([x, 640.0])
    joelho = tornozelo + CANELA * direcao(0)
    quadril = joelho + COXA * direcao(-flexao)
    pescoco = quadril + TRONCO * direcao(tronco)
    cotovelo = pescoco + BRACO * direcao(180)
    return montar(nariz=pescoco + 40 * direcao(tronco), pescoco=pescoco, ombro_d=pescoco, cotovelo_d=cotovelo,
                  punho_d=cotovelo + BRACO * direcao(120), quadril_d=quadril, joelho_d=joelho, tornozelo_d=tornozelo)


def frontal(braco_d: float = 10, braco_e: float = 10, tronco: float = 0, x: float = 640, y: float = 640) -> np.ndarray:
    quadril = np.array([x, y - COXA - CANELA])
    pescoco = quadril + TRONCO * direcao(tronco)
    pontos = {"nariz": pescoco + 40 * direcao(tronco), "pescoco": pescoco}
    for lado, s, elev in (("d", -1, braco_d), ("e", 1, braco_e)):
        ombro = pescoco + 45 * direcao(tronco + s * 90)
        cot = ombro + BRACO * direcao(tronco + 180 - s * elev)
        qd = quadril + [s * 25, 0]
        pontos |= {f"ombro_{lado}": ombro, f"cotovelo_{lado}": cot, f"punho_{lado}": cot + BRACO * direcao(tronco + 180 - s * elev),
                   f"quadril_{lado}": qd, f"joelho_{lado}": qd + [0, COXA], f"tornozelo_{lado}": qd + [0, COXA + CANELA]}
    return montar(**pontos)


def deitado(x: float = 640) -> np.ndarray:
    quadril, pescoco = np.array([x, 630.0]), np.array([x - TRONCO, 620.0])
    return montar(nariz=pescoco - [40, 0], pescoco=pescoco, ombro_d=pescoco, ombro_e=pescoco, quadril_d=quadril,
                  quadril_e=quadril, joelho_d=quadril + [COXA, 0], joelho_e=quadril + [COXA, 0],
                  tornozelo_d=quadril + [COXA + CANELA, 5], tornozelo_e=quadril + [COXA + CANELA, 5])


def caixa(kp: np.ndarray) -> Deteccao:
    xy = kp[~np.isnan(kp[:, 0]), :2]
    return Deteccao("person", 0.9, (*(xy.min(0) - 20), *(xy.max(0) + 15)))


def ciclo(t: np.ndarray, n: int, inicio: float = 2.0, periodo: float = 3.0) -> np.ndarray:
    """0 em repouso, 1 no topo de cada uma das n repetições."""
    fase = (t - inicio) / periodo
    return np.where((fase > 0) & (fase < n), (1 - np.cos(2 * np.pi * fase)) / 2, 0)


def clipe(nome: str, ruido: float = 2.0, semente: int = 0):
    """(exercicio, tempos, poses, objetos) de um clipe de configs/gravacoes.yaml."""
    t = np.arange(0, 20, 1 / FPS)
    extras: list[Deteccao] = []
    if nome.startswith("sentar_levantar"):
        exercicio = "sentar_levantar"
        c = 1 - ciclo(t, 5)  # começa e termina sentado
        pico = 70 if nome.endswith("tronco") else 35
        tronco = pico * np.sin(np.pi * c) ** 2
        flexao = 90 * c
        if nome.endswith("amplitude"):
            flexao = 50 * ciclo(t, 5)  # em pé, desce só até a metade
            tronco = 20 * ciclo(t, 5)
        poses = [lateral(f, a) for f, a in zip(flexao, tronco)]
        extras = [Deteccao("chair", 0.8, (430, 450, 600, 650))]
    elif nome.startswith("elevacao_bracos"):
        exercicio = "elevacao_bracos"
        c = ciclo(t, 5)
        e = 45 if nome.endswith("assimetria") else 80
        lado = 22 if nome.endswith("compensacao") else 2
        poses = [frontal(10 + 80 * a, 10 + e * a, lado * a) for a in c]
    else:
        exercicio = "marcha"
        x = 640 + 30 * np.sin(t)
        if nome.endswith("saida_area"):
            x = x + 560 * ciclo(t, 1, 8, 5)
        poses = [frontal(x=a) for a in x]
        if nome.endswith("queda_simulada"):
            poses[100:] = [deitado() for _ in poses[100:]]
        if nome.endswith("obstaculo"):
            extras = [Deteccao("backpack", 0.6, (600, 560, 680, 650))]
    rng = np.random.default_rng(semente)
    for p in poses:
        p[:, :2] += rng.normal(0, ruido, (len(p), 2))
    return exercicio, t, poses, [[caixa(p), *extras] for p in poses]
