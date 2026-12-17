"""Saídas da análise de áudio: gráfico e relatório (JSON e Markdown)."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from monitoramento.audio.acoustics import Voz
from monitoramento.audio.voice_changes import ROTULOS
from monitoramento.text.terms import Mencao

TIPOS = {"fadiga_vocal": "Voz com sinais de cansaço", "dificuldade_respiratoria": "Fala com sinais de falta de ar",
         "sentimento_negativo": "Sentimento negativo"}
SENTIMENTOS = {"positive": "positivo", "neutral": "neutro", "negative": "negativo", "mixed": "misto"}


def grafico(voz: Voz, mencoes: list[Mencao], saida: Path) -> None:
    fig, (a, b) = plt.subplots(2, 1, figsize=(10, 5), sharex=True, height_ratios=[3, 2])
    a.plot(voz.tempos, voz.db, color="#2a6fbb", linewidth=0.8)
    for lista, cor, rotulo in ((voz.pausas, "#b9b9b9", "pausa"), (voz.respiracoes, "#d64545", "respiração audível")):
        for k, (x, y) in enumerate(lista):
            a.axvspan(x, y, color=cor, alpha=0.4, linewidth=0, label=None if k else rotulo)
    topo = a.get_ylim()[1]
    for k, m in enumerate(mencoes):
        a.axvline(m.tempo_s, color="#8a4fbf", linestyle="--", linewidth=1)
        a.annotate(m.rotulo, (m.tempo_s, topo), xytext=(2, 4 + 10 * (k % 3)), textcoords="offset points", fontsize=8,
                   color="#8a4fbf")
    a.set_ylabel("Nível (dB)")
    if voz.pausas or voz.respiracoes:
        a.legend(loc="lower right", fontsize=8)
    b.plot(voz.tempos, voz.f0, ".", color="#e08a1e", markersize=2)
    b.set_ylabel("Tom (Hz)")
    b.set_xlabel("Tempo (s)")
    for ax in (a, b):
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle("Voz: nível, pausas, respirações e termos críticos")
    fig.tight_layout()
    fig.savefig(saida / "voz.png", dpi=120)
    plt.close(fig)


def _n(v, casas: int = 1) -> str:
    return "não medido" if v is None else f"{v:.{casas}f}".replace(".", ",")


def _cel(s: str) -> str:
    return s.replace("|", "\\|").replace("\n", " ")


def markdown(rel: dict, termos: dict) -> str:
    v, ref, tx = rel["voz"], rel["voz_referencia"], rel["texto"]
    azure = rel["provider"] == "azure"
    L = [f"# Relatório de áudio: {rel['audio']}", "",
         "> Gerado automaticamente. Uso acadêmico: os indicadores de voz são heurísticos e não diagnosticam.", ""]
    if not azure:
        L += ["> **Modo simulado:** a transcrição é o texto já conhecido da gravação e o sentimento vem de uma lista "
              "de palavras. Nada foi enviado à Azure. As medidas de voz são reais.", ""]
    L += [f"- **Duração:** {_n(v['duracao_s'])} s",
          f"- **Transcrição e texto:** {'Azure Speech to Text e Azure AI Language (Text Analytics)' if azure else 'simulados'}"]
    if rel["confianca_transcricao"] is not None:
        L.append(f"- **Confiança média da transcrição:** {_n(100 * rel['confianca_transcricao'], 0)}%")
    esc = tx["escores"]
    L += [f"- **Sentimento:** {SENTIMENTOS.get(tx['sentimento'], tx['sentimento'])} (positivo {_n(esc['positive'], 2)}; "
          f"neutro {_n(esc['neutral'], 2)}; negativo {_n(esc['negative'], 2)})",
          f"- **Voz comparada com:** {rel['referencia'] or 'limites gerais (sem gravação normal da mesma pessoa, menos confiável)'}",
          "", "## Achados", ""]
    if rel["achados"]:
        L += ["| Momento | Achado | Origem | Gravidade | Evidência |", "|---|---|---|---|---|"]
        for a in rel["achados"]:
            nome = TIPOS.get(a["tipo"]) or termos[a["tipo"]]["rotulo"]
            quando = "gravação inteira" if a["fim_s"] > a["inicio_s"] else f"{_n(a['inicio_s'])} s"
            L.append(f"| {quando} | {nome} | {a['origem']} | {a['gravidade']} | {_cel(a['descricao'])} |")
    else:
        L.append("Nenhum achado.")
    L += ["", "## Medidas da voz", "",
          "| Medida | Esta gravação |" + (" Voz normal |" if ref else ""), "|---|---|" + ("---|" if ref else "")]
    for k, (rotulo, unidade) in ROTULOS.items():
        casas = 2 if k in ("proporcao_pausas", "pausa_media_s") else 1
        L.append(f"| {rotulo}{f' ({unidade})' if unidade else ''} | {_n(v[k], casas)} |"
                 + (f" {_n(ref[k], casas)} |" if ref else ""))
    L += ["", "![Voz](voz.png)", "", "## Texto", ""]
    if tx["frases_chave"]:
        L += ["**Frases-chave:** " + "; ".join(tx["frases_chave"]), ""]
    if tx["entidades"]:
        L += ["**Entidades:** " + "; ".join(f"{e['texto']} ({e['categoria']})" for e in tx["entidades"]), ""]
    if tx["saude"]:
        L += ["**Entidades de saúde (Text Analytics for Health):** " + "; ".join(
            f"{e['texto']} ({e['categoria']}{', negada' if e['certeza'] == 'negative' else ''})" for e in tx["saude"]), ""]
    if azure:
        L += [f"**Aviso:** {a}\n" for a in tx["avisos"]]
    L += ["### Transcrição", "", "| Início | Fala |", "|---|---|"]
    L += [f"| {_n(t['inicio_s'])} s | {_cel(t['texto'])} |" for t in rel["transcricao"]]
    return "\n".join(L).rstrip() + "\n"


def gravar(rel: dict, termos: dict, saida: Path) -> None:
    (saida / "relatorio.json").write_text(json.dumps(rel, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (saida / "relatorio.md").write_text(markdown(rel, termos), encoding="utf-8")
