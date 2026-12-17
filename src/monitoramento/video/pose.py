"""Postura com OpenPose (modelo COCO de 18 pontos da CMU), executado pelo `cv2.dnn`.

A rede devolve 18 mapas de calor (um por ponto), o fundo e 38 mapas de afinidade (PAFs),
que dizem quais pontos pertencem à mesma pessoa. A montagem das pessoas segue o método do
OpenPose: candidatos por ponto, pontuação de cada ligação pelos PAFs e união gulosa.
"""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

PONTOS = ("nariz", "pescoco", "ombro_d", "cotovelo_d", "punho_d", "ombro_e", "cotovelo_e", "punho_e",
          "quadril_d", "joelho_d", "tornozelo_d", "quadril_e", "joelho_e", "tornozelo_e",
          "olho_d", "olho_e", "orelha_d", "orelha_e")
IDX = {nome: i for i, nome in enumerate(PONTOS)}

# Ligações entre pontos e os dois canais de PAF (x, y) de cada uma.
LIGACOES = ((1, 2), (1, 5), (2, 3), (3, 4), (5, 6), (6, 7), (1, 8), (8, 9), (9, 10), (1, 11), (11, 12),
            (12, 13), (1, 0), (0, 14), (14, 16), (0, 15), (15, 17))
CANAIS_PAF = ((31, 32), (39, 40), (33, 34), (35, 36), (41, 42), (43, 44), (19, 20), (21, 22), (23, 24),
              (25, 26), (27, 28), (29, 30), (47, 48), (49, 50), (53, 54), (51, 52), (55, 56))

_AMPLIACAO = 4  # amplia os mapas (8x menores que a entrada) para localizar melhor os picos


def _picos(mapa: np.ndarray, limiar: float) -> np.ndarray:
    """Máximos locais do mapa de calor, como linhas (x, y, confiança)."""
    suave = cv2.GaussianBlur(mapa, (0, 0), 2)
    ys, xs = np.nonzero((suave == cv2.dilate(suave, np.ones((7, 7)))) & (mapa > limiar))
    return np.column_stack([xs, ys, mapa[ys, xs]]).astype(float)


def _ligar(cand_a, cand_b, paf_x, paf_y, limiar_paf: float, amostras: int = 10):
    """Pares (a, b, pontuação) sem repetição, do mais ao menos alinhado com o PAF."""
    altura = paf_x.shape[0]
    pares = []
    for ia, a in enumerate(cand_a):
        for ib, b in enumerate(cand_b):
            d = b[:2] - a[:2]
            norma = float(np.hypot(*d))
            if norma < 1e-6:
                continue
            xs = np.linspace(a[0], b[0], amostras).round().astype(int)
            ys = np.linspace(a[1], b[1], amostras).round().astype(int)
            pont = (paf_x[ys, xs] * d[0] + paf_y[ys, xs] * d[1]) / norma
            media = pont.mean() + min(0.5 * altura / norma - 1, 0)  # penaliza membros longos demais
            if (pont > limiar_paf).mean() >= 0.7 and media > 0:
                pares.append((media, ia, ib))
    usados_a, usados_b, saida = set(), set(), []
    for pont, ia, ib in sorted(pares, reverse=True):
        if ia not in usados_a and ib not in usados_b:
            usados_a.add(ia)
            usados_b.add(ib)
            saida.append((ia, ib, pont))
    return saida


def decodificar(saida: np.ndarray, largura: int, altura: int, *, limiar: float = 0.1,
                limiar_paf: float = 0.05, min_pontos: int = 5) -> np.ndarray:
    """Converte a saída da rede (57, h, w) em pessoas: matriz (P, 18, 3) com x, y em pixels e confiança.

    Pontos não encontrados ficam com NaN em x, y e confiança 0.
    """
    h, w = saida.shape[1] * _AMPLIACAO, saida.shape[2] * _AMPLIACAO
    mapas = [cv2.resize(m, (w, h), interpolation=cv2.INTER_CUBIC) for m in saida]
    cands = [_picos(mapas[i], limiar) for i in range(len(PONTOS))]

    pessoas: list[dict[int, int]] = []
    for (pa, pb), (cx, cy) in zip(LIGACOES, CANAIS_PAF, strict=True):
        for ia, ib, _ in _ligar(cands[pa], cands[pb], mapas[cx], mapas[cy], limiar_paf):
            dono_a = next((p for p in pessoas if p.get(pa) == ia), None)
            dono_b = next((p for p in pessoas if p.get(pb) == ib), None)
            if dono_a is not None and dono_b is not None:
                if dono_a is not dono_b and not dono_a.keys() & dono_b.keys():
                    dono_a.update(dono_b)
                    pessoas = [p for p in pessoas if p is not dono_b]
            elif dono_a is not None:
                dono_a.setdefault(pb, ib)
            elif dono_b is not None:
                dono_b.setdefault(pa, ia)
            else:
                pessoas.append({pa: ia, pb: ib})

    escala = np.array([largura / w, altura / h])
    resultado = []
    for p in pessoas:
        if len(p) < min_pontos:
            continue
        kp = np.full((len(PONTOS), 3), np.nan)
        kp[:, 2] = 0.0
        for ponto, i in p.items():
            x, y, c = cands[ponto][i]
            kp[ponto] = (*((np.array([x, y]) + 0.5) * escala), c)
        resultado.append(kp)
    return np.stack(resultado) if resultado else np.empty((0, len(PONTOS), 3))


class OpenPose:
    """Estimador de postura. `estimar(quadro_bgr)` devolve (P, 18, 3)."""

    def __init__(self, prototxt: Path, pesos: Path, *, altura_entrada: int = 256, limiar: float = 0.1,
                 limiar_paf: float = 0.05):
        for arq in (prototxt, pesos):
            if not Path(arq).exists():
                raise SystemExit(f"{arq} não existe. Rode antes: uv run prepare-data --etapas modelos")
        self.rede = cv2.dnn.readNetFromCaffe(str(prototxt), str(pesos))
        self.altura_entrada, self.limiar, self.limiar_paf = altura_entrada, limiar, limiar_paf

    def estimar(self, quadro: np.ndarray) -> np.ndarray:
        alt, larg = quadro.shape[:2]
        # A entrada tem de ser múltipla de 8; o lado menor recebe `altura_entrada`.
        fator = self.altura_entrada / min(alt, larg)
        w, h = (max(8, round(v * fator / 8) * 8) for v in (larg, alt))
        self.rede.setInput(cv2.dnn.blobFromImage(quadro, 1 / 255, (w, h), (0, 0, 0)))
        return decodificar(self.rede.forward()[0], larg, alt, limiar=self.limiar, limiar_paf=self.limiar_paf)


def tamanho(kp: np.ndarray) -> float:
    """Diagonal da caixa que envolve os pontos encontrados."""
    xy = kp[~np.isnan(kp[:, 0]), :2]
    return float(np.hypot(*(xy.max(0) - xy.min(0)))) if len(xy) else 0.0


def centro(kp: np.ndarray) -> np.ndarray:
    return np.nanmean(kp[:, :2], axis=0)


def escolher_paciente(pessoas: np.ndarray, anterior: np.ndarray | None) -> np.ndarray | None:
    """O paciente é a maior pessoa do primeiro quadro; depois, a mais próxima da posição anterior.

    Evita trocar o paciente pelo fisioterapeuta ou por alguém que passe ao fundo.
    """
    if len(pessoas) == 0:
        return None
    if anterior is None:
        return max(pessoas, key=tamanho)
    ref, escala = centro(anterior), max(tamanho(anterior), 1.0)
    melhor = min(pessoas, key=lambda p: float(np.hypot(*(centro(p) - ref))))
    return melhor if np.hypot(*(centro(melhor) - ref)) <= 0.6 * escala else None
