"""Desvios encontrados em cada vídeo contra o gabarito."""

from __future__ import annotations

import json
from pathlib import Path

from monitoramento.evaluation.text import placar


def avaliar_videos(gabarito: dict, pasta: Path) -> dict:
    linhas, faltam, pares = [], [], []
    for c in gabarito["video"]["clipes"]:
        nome = Path(c["arquivo"]).stem
        caminho = pasta / nome / "relatorio.json"
        if not caminho.exists():
            faltam.append(nome)
            continue
        rel = json.loads(caminho.read_text(encoding="utf-8"))
        esperado, obtido = set(c["esperado"]), {d["tipo"] for d in rel["desvios"]}
        pares.append((esperado, obtido))
        linhas.append({"video": nome, "esperado": sorted(esperado), "obtido": sorted(obtido), "certo": esperado == obtido,
                       "quadros_com_pose": rel["resumo"]["quadros_com_pose"]})
    return {"videos": linhas, "faltam": faltam, "certos": sum(x["certo"] for x in linhas), **placar(pares)}
