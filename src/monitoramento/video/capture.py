"""Leitura do vídeo amostrado e extração de pose e objetos, com cache em disco."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from monitoramento.data.download import sha256_arquivo
from monitoramento.video.objects import Deteccao
from monitoramento.video.pose import escolher_paciente


@dataclass
class Extracao:
    largura: int
    altura: int
    tempos: np.ndarray
    poses: list[np.ndarray | None]      # pose do paciente em cada quadro analisado
    objetos: list[list[Deteccao]]


def ler_quadros(video: Path, fps_alvo: float) -> Iterator[tuple[float, np.ndarray]]:
    """Quadros do vídeo a cerca de `fps_alvo` por segundo, com o tempo em segundos."""
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise SystemExit(f"Não foi possível abrir o vídeo: {video}")
    try:
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        proximo, i = 0.0, 0
        while cap.grab():
            t = i / fps
            if t >= proximo - 1e-6:
                ok, quadro = cap.retrieve()
                if not ok:
                    break
                yield t, quadro
                proximo += 1 / fps_alvo
            i += 1
    finally:
        cap.release()


def _chave(video: Path, cfg: dict) -> str:
    """Identifica o vídeo e os parâmetros que mudam a saída das redes (não os limites das regras)."""
    partes = {"video": sha256_arquivo(video), "fps": cfg["amostragem_fps"], "modelos": cfg["modelos"],
              "pose": {k: cfg["pose"][k] for k in ("altura_entrada", "limiar", "limiar_paf")},
              "objetos": cfg["objetos"]}
    return hashlib.sha256(json.dumps(partes, sort_keys=True).encode()).hexdigest()


def extrair(video: Path, cfg: dict, pose, detector, progresso=lambda n: None) -> Extracao:
    tempos, poses, objetos, anterior = [], [], [], None
    altura = largura = 0
    for t, quadro in ler_quadros(video, cfg["amostragem_fps"]):
        altura, largura = quadro.shape[:2]
        kp = escolher_paciente(pose.estimar(quadro), anterior)
        anterior = kp if kp is not None else anterior
        tempos.append(t)
        poses.append(kp)
        objetos.append(detector.detectar(quadro))
        progresso(len(tempos))
    if not tempos:
        raise SystemExit(f"O vídeo não tem quadros legíveis: {video}")
    return Extracao(largura, altura, np.array(tempos), poses, objetos)


def extrair_com_cache(video: Path, cfg: dict, cache: Path, criar_modelos, *, refazer: bool = False,
                      progresso=lambda n: None) -> tuple[Extracao, bool]:
    """Usa o cache se o vídeo e os parâmetros das redes não mudaram. Devolve (extração, veio do cache)."""
    chave = _chave(video, cfg)
    if cache.exists() and not refazer:
        d = json.loads(cache.read_text())
        if d["chave"] == chave:
            poses = [None if p is None else np.array(p, dtype=float) for p in d["poses"]]
            objetos = [[Deteccao(o["classe"], o["confianca"], tuple(o["caixa"])) for o in q] for q in d["objetos"]]
            return Extracao(d["largura"], d["altura"], np.array(d["tempos"]), poses, objetos), True
    ext = extrair(video, cfg, *criar_modelos(), progresso)
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps({
        "chave": chave, "largura": ext.largura, "altura": ext.altura, "tempos": ext.tempos.tolist(),
        "poses": [None if p is None else np.round(p, 3).tolist() for p in ext.poses],
        "objetos": [[o.como_dict() for o in q] for q in ext.objetos]}))
    return ext, False
