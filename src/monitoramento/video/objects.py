"""Detecção de objetos e pessoas com YOLOv8 (pesos COCO)."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path

import cv2
import numpy as np


@dataclass(frozen=True)
class Deteccao:
    classe: str
    confianca: float
    caixa: tuple[float, float, float, float]  # x1, y1, x2, y2 em pixels

    @property
    def base(self) -> tuple[float, float]:
        """Ponto em que o objeto toca o chão: meio da borda inferior."""
        x1, _, x2, y2 = self.caixa
        return (x1 + x2) / 2, y2

    @property
    def proporcao(self) -> float:
        """Largura dividida pela altura: passa de 1 quando a pessoa está deitada."""
        x1, y1, x2, y2 = self.caixa
        return (x2 - x1) / max(y2 - y1, 1e-6)

    def como_dict(self) -> dict:
        return asdict(self)


class DetectorYolo:
    """`detectar(quadro_bgr)` devolve as detecções com confiança suficiente."""

    def __init__(self, pesos: Path, *, confianca: float = 0.35, classes: list[str] | None = None):
        if not Path(pesos).exists():
            raise SystemExit(f"{pesos} não existe. Rode antes: uv run prepare-data --etapas modelos")
        # Importação lenta (torch): só quando o modelo é usado. A Ultralytics desliga as threads do
        # OpenCV ao ser importada, o que deixaria o OpenPose (cv2.dnn) várias vezes mais lento.
        threads = cv2.getNumThreads()
        from ultralytics import YOLO

        cv2.setNumThreads(threads)

        self.modelo, self.confianca = YOLO(str(pesos)), confianca
        nomes = self.modelo.names
        desconhecidas = set(classes or []) - set(nomes.values())
        if desconhecidas:
            raise ValueError(f"Classes fora do COCO: {sorted(desconhecidas)}")
        self.ids = [i for i, n in nomes.items() if n in classes] if classes else None

    def detectar(self, quadro: np.ndarray) -> list[Deteccao]:
        r = self.modelo.predict(quadro, conf=self.confianca, classes=self.ids, verbose=False)[0]
        return [Deteccao(self.modelo.names[int(c)], round(float(p), 3), tuple(round(float(v), 1) for v in xyxy))
                for xyxy, p, c in zip(r.boxes.xyxy, r.boxes.conf, r.boxes.cls, strict=True)]
