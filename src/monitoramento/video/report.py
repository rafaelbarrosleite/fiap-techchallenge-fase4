"""Saídas da análise: vídeo anotado, quadros dos desvios, gráfico e relatório (JSON e Markdown)."""

from __future__ import annotations

import json
from pathlib import Path

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from monitoramento.video.capture import Extracao, ler_quadros
from monitoramento.video.deviations import Desvio, zona_em_pixels
from monitoramento.video.pose import LIGACOES

ROTULOS = {"amplitude_reduzida": "Amplitude reduzida", "inclinacao_tronco": "Inclinação do tronco",
           "assimetria": "Assimetria entre os braços", "obstaculo_area_critica": "Obstáculo na área crítica",
           "queda": "Queda", "fora_da_area": "Fora da área de caminhada"}
EXERCICIOS = {"sentar_levantar": "Sentar e levantar", "elevacao_bracos": "Elevação lateral dos braços",
              "marcha": "Marcha"}
SINAIS = {"flexao_joelho": "Flexão do joelho (°)", "elevacao_braco": "Elevação do braço (°)",
          "inclinacao_tronco": "Inclinação do tronco (°)"}
LARGURA_MAX, ALTURA_MAX = 960, 1280
VERDE, VERMELHO, AMARELO, AZUL = (80, 200, 80), (60, 60, 230), (60, 200, 240), (220, 160, 60)  # BGR


def anotar(quadro: np.ndarray, kp, objetos, ativos: list[Desvio], zona, t: float) -> np.ndarray:
    img = quadro.copy()
    alt, larg = img.shape[:2]
    esp = max(2, min(larg // 360, max(alt, larg) // 400))  # a linha mais longa cabe no vídeo em pé
    cor = VERMELHO if ativos else VERDE
    if zona is not None:
        cv2.polylines(img, [zona.astype(int)], True, AMARELO, esp)
    for o in objetos:
        x1, y1, x2, y2 = map(int, o.caixa)
        cv2.rectangle(img, (x1, y1), (x2, y2), AZUL, esp)
        cv2.putText(img, f"{o.classe} {o.confianca:.2f}", (x1, max(y1 - 6, 14)), cv2.FONT_HERSHEY_SIMPLEX,
                    esp * 0.25, AZUL, max(1, esp // 2), cv2.LINE_AA)
    if kp is not None:
        pts = [None if np.isnan(p[0]) else (int(p[0]), int(p[1])) for p in kp]
        for a, b in LIGACOES:
            if pts[a] and pts[b]:
                cv2.line(img, pts[a], pts[b], cor, esp + 1, cv2.LINE_AA)
        for p in filter(None, pts):
            cv2.circle(img, p, esp + 2, (255, 255, 255), -1, cv2.LINE_AA)
    # cv2.putText não desenha acentos: usa o identificador do desvio.
    linhas = [f"t = {t:.1f} s"] + sorted({f"DESVIO: {d.tipo.replace('_', ' ')} ({d.gravidade})" for d in ativos})
    for k, texto in enumerate(linhas):
        pos, esc = (12, int((k + 1) * 14 * esp)), esp * 0.4
        cv2.putText(img, texto, pos, cv2.FONT_HERSHEY_SIMPLEX, esc, (0, 0, 0), esp + 3, cv2.LINE_AA)
        cv2.putText(img, texto, pos, cv2.FONT_HERSHEY_SIMPLEX, esc, (120, 120, 255) if k else (255, 255, 255),
                    max(1, esp - 1), cv2.LINE_AA)
    return img


def _abrir_saida(caminho: Path, fps: float, tam: tuple[int, int]) -> cv2.VideoWriter:
    """H.264 quando disponível (toca no navegador e no Streamlit); senão, MPEG-4."""
    for codec in ("avc1", "mp4v"):
        w = cv2.VideoWriter(str(caminho), cv2.VideoWriter_fourcc(*codec), fps, tam)
        if w.isOpened():
            return w
    raise RuntimeError(f"Nenhum codec disponível para gravar {caminho}")


def gravar_anotado(video: Path, ext: Extracao, desvios: list[Desvio], cfg: dict, exercicio: str, saida: Path) -> dict:
    """Grava `anotado.mp4` e um quadro por desvio. Devolve {índice do desvio: arquivo}."""
    zona = cfg["exercicios"][exercicio].get("zona")
    zona = zona_em_pixels(zona, ext.largura, ext.altura) if zona else None
    escala = min(1.0, LARGURA_MAX / ext.largura, ALTURA_MAX / ext.altura)
    tam = tuple(int(v * escala) // 2 * 2 for v in (ext.largura, ext.altura))
    pasta = saida / "quadros"
    pasta.mkdir(parents=True, exist_ok=True)
    for antigo in pasta.glob("*.jpg"):
        antigo.unlink()
    alvo = {}  # quadro analisado mais próximo do meio do desvio -> índices dos desvios
    for k, d in enumerate(desvios):
        alvo.setdefault(int(np.argmin(np.abs(ext.tempos - (d.inicio_s + d.fim_s) / 2))), []).append(k)
    figuras, w = {}, _abrir_saida(saida / "anotado.mp4", cfg["amostragem_fps"], tam)
    try:
        for i, (t, quadro) in enumerate(ler_quadros(video, cfg["amostragem_fps"])):
            ativos = [d for d in desvios if d.inicio_s - 1e-6 <= t <= d.fim_s + 0.01]
            img = cv2.resize(anotar(quadro, ext.poses[i], ext.objetos[i], ativos, zona, t), tam,
                             interpolation=cv2.INTER_AREA)
            w.write(img)
            if i in alvo:
                nome = f"quadros/{t:05.1f}s.jpg"
                cv2.imwrite(str(saida / nome), img)
                figuras.update(dict.fromkeys(alvo[i], nome))
    finally:
        w.release()
    return figuras


def grafico(df: pd.DataFrame, desvios: list[Desvio], exercicio: str, limites: dict, saida: Path) -> None:
    sinais = [s for s in (limites.get("sinal"), "inclinacao_tronco") if s]
    fig, eixos = plt.subplots(len(sinais), 1, figsize=(9, 2.6 * len(sinais)), sharex=True, squeeze=False)
    for ax, s in zip(eixos[:, 0], sinais, strict=True):
        if s == "elevacao_braco":
            ax.plot(df["tempo_s"], df["elevacao_braco_d"], color="#2a6fbb", label="direito")
            ax.plot(df["tempo_s"], df["elevacao_braco_e"], color="#e08a1e", label="esquerdo")
            ax.legend(loc="upper right", frameon=False, ncols=2)
        else:
            ax.plot(df["tempo_s"], df[s], color="#2a6fbb")
        limite = limites.get("inclinacao_tronco_max" if s == "inclinacao_tronco" else "amplitude_min")
        if limite is not None:
            ax.axhline(limite, color="#888888", linestyle="--", linewidth=1)
        for d in desvios:
            ax.axvspan(d.inicio_s, d.fim_s, color="#d64545", alpha=0.12, linewidth=0)
        ax.set_ylabel(SINAIS[s])
        ax.spines[["top", "right"]].set_visible(False)
    eixos[-1, 0].set_xlabel("Tempo (s)")
    fig.suptitle(f"{EXERCICIOS.get(exercicio, exercicio)}: medidas e desvios (faixas)")
    fig.tight_layout()
    fig.savefig(saida / "medidas.png", dpi=120)
    plt.close(fig)


def _fmt(v, sufixo: str = "") -> str:
    return "não medido" if v is None else f"{v:g}{sufixo}".replace(".", ",")


def markdown(rel: dict) -> str:
    r, desvios = rel["resumo"], rel["desvios"]
    L = [f"# Relatório de vídeo: {rel['video']}", "",
         "> Gerado automaticamente. Uso acadêmico: os limites são heurísticos e não têm valor clínico.", "",
         f"- **Exercício:** {EXERCICIOS.get(rel['exercicio'], rel['exercicio'])}",
         f"- **Duração analisada:** {_fmt(r['duracao_s'], ' s')} ({r['quadros_analisados']} quadros; "
         f"postura medida em {_fmt(round(100 * r['quadros_com_pose']), '%')})"]
    if "repeticoes" in r:
        L.append(f"- **Repetições:** {r['repeticoes']} (amplitude mediana {_fmt(r['amplitude_mediana'], '°')}; "
                 f"uma a cada {_fmt(r['ritmo_s'], ' s')})")
    L.append(f"- **Maior inclinação do tronco:** {_fmt(r['inclinacao_maxima'], '°')}")
    if "assimetria_mediana" in r:
        L.append(f"- **Diferença entre os braços (mediana):** {_fmt(r['assimetria_mediana'], '°')}")
    L.append(f"- **Limites:** {'relativos à referência ' + rel['referencia'] if rel['referencia'] else 'padrão do projeto'}")
    L += ["", "## Desvios", ""]
    if not desvios:
        L.append("Nenhum desvio detectado.")
    else:
        L += ["| Início | Fim | Desvio | Gravidade | Evidência |", "|---|---|---|---|---|"]
        L += [f"| {_fmt(d['inicio_s'], ' s')} | {_fmt(d['fim_s'], ' s')} | {ROTULOS[d['tipo']]} | {d['gravidade']} "
              f"| {d['descricao'].replace('.', ',')} |" for d in desvios]
    if r["quadros_com_pose"] < 0.7:
        L += ["", "**Atenção:** a postura foi medida em menos de 70% dos quadros. Confira o enquadramento e a luz; "
                  "a ausência de desvios não é conclusiva."]
    L += ["", "## Medidas ao longo do tempo", "", "![Medidas](medidas.png)"]
    vistos = dict.fromkeys(d["quadro"] for d in desvios if d.get("quadro"))
    if vistos:
        L += ["", "## Quadros dos desvios", ""]
        for q in vistos:
            nomes = ", ".join(dict.fromkeys(ROTULOS[d["tipo"]] for d in desvios if d.get("quadro") == q))
            L += [f"**{nomes}**", "", f"![{nomes}]({q})", ""]
    return "\n".join(L).rstrip() + "\n"


def gravar_relatorio(rel: dict, saida: Path) -> None:
    (saida / "relatorio.json").write_text(json.dumps(rel, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (saida / "relatorio.md").write_text(markdown(rel), encoding="utf-8")
