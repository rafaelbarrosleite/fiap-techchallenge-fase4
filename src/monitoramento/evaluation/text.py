"""Acerto da transcrição, da voz e dos termos críticos contra o gabarito."""

from __future__ import annotations

import json
import re
from pathlib import Path

from monitoramento.text.terms import encontrar, normalizar


def alinhar(referencia: list[str], hipotese: list[str]) -> list[tuple[str, str]]:
    """Trocas mínimas entre as duas listas de palavras: (esperada, obtida), com "" para falta ou sobra."""
    n, m = len(referencia), len(hipotese)
    d = [[i + j if not i or not j else 0 for j in range(m + 1)] for i in range(n + 1)]
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (referencia[i - 1] != hipotese[j - 1]))
    erros, i, j = [], n, m
    while i or j:
        if i and j and d[i][j] == d[i - 1][j - 1] + (referencia[i - 1] != hipotese[j - 1]):
            i, j = i - 1, j - 1
            if referencia[i] != hipotese[j]:
                erros.append((referencia[i], hipotese[j]))
        elif i and d[i][j] == d[i - 1][j] + 1:
            i -= 1
            erros.append((referencia[i], ""))
        else:
            j -= 1
            erros.append(("", hipotese[j]))
    return erros[::-1]


def falas(texto: str) -> list[str]:
    """Palavras ditas, sem os rótulos "Médico:" e "Paciente:"."""
    return normalizar(re.sub(r"(?m)^(Médico|Paciente):", "", texto)).split()


def placar(pares: list[tuple[set, set]]) -> dict:
    """(esperado, obtido) por item, somados numa contagem única."""
    vp = sum(len(e & o) for e, o in pares)
    fp, fn = sum(len(o - e) for e, o in pares), sum(len(e - o) for e, o in pares)
    return {"itens": len(pares), "esperados": vp + fn, "encontrados": vp, "indevidos": fp,
            "precisao": round(vp / (vp + fp), 3) if vp + fp else None, "recall": round(vp / (vp + fn), 3) if vp + fn else None}


def avaliar_gravacoes(gabarito: dict, pasta: Path, termos: dict, alteracoes: dict) -> dict:
    """Só usa respostas reais da Azure: a simulada devolve o próprio texto de referência."""
    linhas, faltam, total_erros, total_palavras = [], [], 0, 0
    pares = {"voz": [], "termos": []}
    for g in gabarito["audio"]["gravacoes"]:
        nome = Path(g["arquivo"]).stem
        caminho = pasta / nome / "azure" / "relatorio.json"
        if not caminho.exists():
            faltam.append(nome)
            continue
        rel = json.loads(caminho.read_text(encoding="utf-8"))
        ref = falas(gabarito["textos"][g["texto"]])
        erros = alinhar(ref, normalizar(" ".join(t["texto"] for t in rel["transcricao"])).split())
        total_erros, total_palavras = total_erros + len(erros), total_palavras + len(ref)
        obtidos = {a["tipo"] for a in rel["achados"]}
        esperado = {"voz": set(g["esperado"]["voz"]), "termos": set(gabarito["termos_esperados"][g["texto"]])}
        achado = {"voz": obtidos & set(alteracoes), "termos": obtidos & set(termos)}
        for k in pares:
            pares[k].append((esperado[k], achado[k]))
        linhas.append({"gravacao": nome, "palavras": len(ref), "erros": len(erros), "wer": round(len(erros) / len(ref), 3),
                       "trocas": erros, "voz": rel["voz"], "negativo": rel["texto"]["escores"]["negative"],
                       **{f"{k}_{n}": sorted(x[k]) for k in pares for n, x in (("esperada", esperado), ("obtida", achado))}})
    return {"gravacoes": linhas, "faltam": faltam, "wer": round(total_erros / total_palavras, 3) if total_palavras else None,
            **{k: placar(v) for k, v in pares.items()}}


def avaliar_frases(frases: list[dict], termos: dict) -> dict:
    """Frases novas, só com a lista local: a Azure não participa desta medida."""
    pares, erros, grupos = [], [], {}
    for f in frases:
        esperado, obtido = set(f["termos"]), {m.termo for m in encontrar(f["texto"], termos)}
        pares.append((esperado, obtido))
        grupos.setdefault(f["grupo"], []).append(esperado == obtido)
        if esperado != obtido:
            erros.append({"texto": f["texto"], "perdidos": sorted(esperado - obtido), "indevidos": sorted(obtido - esperado)})
    return {**placar(pares), "grupos": {g: {"frases": len(v), "certas": sum(v)} for g, v in grupos.items()}, "erros": erros}
