"""`uv run evaluate`: avaliação do sistema completo, com relatório e figuras."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from monitoramento.anomaly import detect
from monitoramento.evaluation.fusion import avaliar_fusao
from monitoramento.evaluation.text import avaliar_frases, avaliar_gravacoes
from monitoramento.evaluation.video import avaliar_videos
from monitoramento.fusion.sources import AUDIO, VIDEO, ler_yaml
from monitoramento.stream.monitor import rotulos

SAIDA = Path("artifacts/avaliacao")
AZUL, CINZA = "#257de0", "#8a8a8a"
PRIORIDADE = {"critica": "crítico", "alta": "alto", None: "nenhum"}
MEDIDAS = {"taxa_fala": "Ritmo da fala\n(palavras/min)", "palavras_por_grupo": "Palavras\nentre pausas",
           "proporcao_pausas": "Fração do tempo\nem pausa", "respiracoes_por_min": "Respirações audíveis\npor minuto"}


def _pct(v: float | None) -> str:
    return "—" if v is None else f"{100 * v:.1f}%".replace(".0%", "%").replace(".", ",")


def _lista(xs: list[str], nomes: dict) -> str:
    return ", ".join(nomes.get(x, x).lower() for x in xs) or "nada"


def figura_sinais(av: dict, destino: Path) -> None:
    """Quanto a combinação de métodos ganha sobre só usar limites clínicos."""
    r = av["recall"]
    fig, ax = plt.subplots(figsize=(9, 4))
    y = range(len(r))[::-1]
    so, todos = ([100 * x[m] for x in r.values()] for m in ("só limites", "todos"))
    ax.hlines(y, so, todos, color="#c2c2c2", linewidth=2, zorder=1)
    ax.scatter(so, y, s=70, color=CINZA, label="Só limites clínicos", zorder=2)
    ax.scatter(todos, y, s=70, color=AZUL, label="Todos os métodos", zorder=2)
    for a, b, k in zip(so, todos, y, strict=True):
        ax.annotate(f"{a:.0f}%", (a, k), xytext=(-9, 0), textcoords="offset points", ha="right", va="center", fontsize=9)
        ax.annotate(f"{b:.0f}%", (b, k), xytext=(9, 0), textcoords="offset points", ha="left", va="center", fontsize=9)
    ax.set_yticks(list(y), [detect.ROTULOS[c] for c in r])
    ax.set_xlim(0, 108)
    ax.set_ylim(-0.6, len(r) - 0.4)
    ax.set_xlabel("Alterações encontradas (%)")
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(left=False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.15), ncol=2, frameon=False)
    fig.tight_layout()
    fig.savefig(destino / "sinais.png", dpi=130)
    plt.close(fig)


def figura_voz(gravacoes: list[dict], destino: Path) -> None:
    """Mesmo texto com voz normal e alterada."""
    fig, eixos = plt.subplots(1, len(MEDIDAS), figsize=(11, 3.6))
    nomes = [g["gravacao"].removeprefix("consulta_").replace("_", " ").upper()[:1] + g["gravacao"][10:].replace("_", " ")
             for g in gravacoes]
    cores = [AZUL if g["voz_esperada"] else CINZA for g in gravacoes]
    for ax, (k, titulo) in zip(eixos, MEDIDAS.items(), strict=True):
        barras = ax.bar(nomes, [g["voz"][k] or 0 for g in gravacoes], color=cores, width=0.6)
        ax.bar_label(barras, [f"{g['voz'][k]:.2f}".replace(".", ",") if k == "proporcao_pausas" else f"{g['voz'][k]:.0f}"
                              for g in gravacoes], fontsize=9, padding=2)
        ax.margins(y=0.15)
        ax.set_title(titulo, fontsize=10)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.set_yticks([])
        ax.tick_params(axis="x", bottom=False, labelsize=8, rotation=35)
    fig.suptitle("Cinza: voz normal. Azul: voz alterada. A e B são os dois textos lidos.", fontsize=10)
    fig.tight_layout()
    fig.savefig(destino / "voz.png", dpi=130)
    plt.close(fig)


def secao_audio(a: dict, f: dict, nomes: dict) -> list[str]:
    L = ["## 1. Áudio e texto", ""]
    if a["gravacoes"]:
        L += [f"**Erro de transcrição da Azure:** {_pct(a['wer'])} das palavras, em {len(a['gravacoes'])} gravações. A conta "
              "ignora acentos e pontuação, e um número escrito em algarismo conta como erro.", "",
              "| Gravação | Palavras | Erros | Taxa | Voz: esperado | Voz: obtido | Termos certos | Sentimento negativo |",
              "|---|---|---|---|---|---|---|---|"]
        L += [f"| {g['gravacao']} | {g['palavras']} | {g['erros']} | {_pct(g['wer'])} | {_lista(g['voz_esperada'], nomes)} "
              f"| {_lista(g['voz_obtida'], nomes)} | {len(set(g['termos_esperada']) & set(g['termos_obtida']))} de "
              f"{len(g['termos_esperada'])} | {_pct(g['negativo'])} |" for g in a["gravacoes"]]
        L += ["", "![Voz](voz.png)", "",
              "**Como ler:** são quatro gravações de uma pessoa só, as mesmas usadas para ajustar os limites de voz. Mostra que "
              "o método separa esses casos, não o desempenho com outras pessoas.", ""]
    if a["faltam"]:
        L += [f"Sem análise real da Azure: {', '.join(a['faltam'])}.", ""]
    t = f["teste"]
    L += ["### Termos críticos em frases novas", "",
          "As frases foram escritas por nós, em dois conjuntos. Os erros no de ajuste serviram para melhorar o detector; o de teste "
          "foi escrito antes dessa melhoria e medido só depois. **A medida que vale é a de teste.** Aqui entra só a lista local "
          "de termos, sem a Azure.", "",
          "| Conjunto | Frases | Termos esperados | Encontrados | Indevidos | Precisão | Recall |", "|---|---|---|---|---|---|---|"]
    L += [f"| {n} | {x['itens']} | {x['esperados']} | {x['encontrados']} | {x['indevidos']} | {_pct(x['precisao'])} "
          f"| {_pct(x['recall'])} |" for n, x in (("ajuste", f["ajuste"]), ("**teste**", t))]
    L += ["", "| Tipo de frase (teste) | Frases | Certas |", "|---|---|---|"]
    L += [f"| {g} | {x['frases']} | {x['certas']} |" for g, x in t["grupos"].items()]
    L += ["", "**Como ler:** uma lista de palavras reconhece bem a queixa dita de forma direta e perde a maioria das que são ditas de "
          "outro jeito. Por isso ela complementa a escuta da equipe e não a substitui. Um modelo de linguagem treinado em português "
          "clínico seria o próximo passo.", ""]
    if t["erros"]:
        L += ["| Frase de teste com erro | Não encontrou | Encontrou sem dever |", "|---|---|---|"]
        L += [f"| {e['texto']} | {_lista(e['perdidos'], nomes).replace('nada', '')} "
              f"| {_lista(e['indevidos'], nomes).replace('nada', '')} |" for e in t["erros"]]
    return [*L, ""]


def secao_video(v: dict, nomes: dict) -> list[str]:
    L = ["## 2. Vídeo", ""]
    if v["videos"]:
        L += [f"**{v['certos']} de {len(v['videos'])}** vídeos analisados com o resultado esperado.", "",
              "| Vídeo | Esperado | Obtido | Certo | Quadros com postura |", "|---|---|---|---|---|"]
        L += [f"| {x['video']} | {_lista(x['esperado'], nomes)} | {_lista(x['obtido'], nomes)} | {'sim' if x['certo'] else 'não'} "
              f"| {_pct(x['quadros_com_pose'])} |" for x in v["videos"]]
        L.append("")
    if v["faltam"]:
        L += [f"**Avaliação incompleta:** faltam {len(v['faltam'])} vídeos ({', '.join(v['faltam'])}). Enquanto não houver vídeos "
              "com erro de execução, não há medida de acerto na detecção de desvios.", ""]
    return L


def secao_fusao(f: dict) -> list[str]:
    L = ["## 4. Alertas de ponta a ponta", "",
         "Cada caso foi repetido em momentos calmos dos pacientes: o sinal real é alterado, a análise da consulta entra 15 minutos "
         "depois, e tudo passa pelos detectores, pela fusão e pelo motor de alertas. Os controles não podem gerar alerta crítico.", "",
         "| Caso | Alerta esperado | Repetições | Certo | Geraram crítico | Minutos até o alerta |", "|---|---|---|---|---|---|"]
    for c in f["casos"]:
        if not c["repeticoes"]:
            L.append(f"| {c['caso']} | — | 0 | — | — | — |")
            continue
        m = c["minutos_ate_alerta"]
        L.append(f"| {c['caso']} | {PRIORIDADE[c['esperado']]} | {c['repeticoes']} | {_pct(c['taxa'])} | {c['criticos']} "
                 f"| {'—' if m is None else f'{m:.0f}'} |")
    return [*L, "", "Na saturação em queda com consulta sem queixas, o alerta \"alto\" "
            "exige passar do limite de 90%; nos demais casos dela a queda ficou acima disso e gerou um alerta médio ou nenhum.", "",
            "**Como ler:** os minutos contam desde o início da alteração no sinal. As combinações são regras nossas, então "
            "o teste mede se o fluxo inteiro funciona e quanto se perde na detecção dos sinais, não a validade clínica das regras.", ""]


def markdown(av: dict, nomes: dict) -> str:
    L = ["# Avaliação do sistema", "", "> Gerado por `uv run evaluate`. Uso acadêmico, sem valor clínico.", "",
         *secao_audio(av["audio"], av["frases"], nomes), *secao_video(av["video"], nomes)]
    L += ["## 3. Anomalias", ""]
    if av["anomalias"]:
        L += ["![Sinais vitais](sinais.png)", ""]
        L += [x for x in detect.secao_avaliacao(av["anomalias"]) if x != "## Avaliação"]
    else:
        L.append("Rode antes `uv run detect-anomalies`.")
    return "\n".join([*L, "", *secao_fusao(av["fusao"])])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--saida", type=Path, default=SAIDA)
    args = ap.parse_args(argv)
    audio, gabarito = ler_yaml("configs/audio.yaml"), ler_yaml("configs/gravacoes.yaml")
    catalogo = ler_yaml(ler_yaml("configs/data.yaml")["sinteticos"]["catalogo_medicamentos"])
    anomalias = detect.SAIDA / "avaliacao.json"
    av = {"audio": avaliar_gravacoes(gabarito, AUDIO, audio["termos_criticos"], audio["alteracoes"]),
          "frases": {k: avaliar_frases(v, audio["termos_criticos"])
                     for k, v in ler_yaml("configs/frases_avaliacao.yaml").items()},
          "video": avaliar_videos(gabarito, VIDEO),
          "anomalias": json.loads(anomalias.read_text(encoding="utf-8")) if anomalias.exists() else None,
          "fusao": avaliar_fusao(detect.carregar()[0], catalogo, ler_yaml("configs/anomalias.yaml"), ler_yaml("configs/fusao.yaml"))}
    args.saida.mkdir(parents=True, exist_ok=True)
    if av["anomalias"]:
        figura_sinais(av["anomalias"]["sinais_vitais"], args.saida)
    if av["audio"]["gravacoes"]:
        figura_voz(av["audio"]["gravacoes"], args.saida)
    (args.saida / "avaliacao.json").write_text(json.dumps(av, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (args.saida / "relatorio.md").write_text(markdown(av, rotulos()), encoding="utf-8")
    print(f"Transcrição: {_pct(av['audio']['wer'])} de erro. Frases de teste: precisão {_pct(av['frases']['teste']['precisao'])}, "
          f"recall {_pct(av['frases']['teste']['recall'])}. Vídeos: {av['video']['certos']} certos, {len(av['video']['faltam'])} faltando.")
    for c in av["fusao"]["casos"]:
        print(f"{c['caso']}: {c.get('certos', 0)} de {c['repeticoes']}, {c.get('criticos', 0)} críticos")
    print(f"Relatório: {args.saida / 'relatorio.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
