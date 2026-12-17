"""`uv run detect-anomalies`: anomalias em sinais vitais, prescrições e movimentação, com relatório e gráficos."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
import yaml

from monitoramento.anomaly import evaluate, movement, prescriptions, vitals
from monitoramento.data.prepare import carregar_pacientes
from monitoramento.fusion.events import Evento

SINAIS, SINTETICOS = Path("data/processed/sinais_vitais.csv"), Path("data/synthetic")
SAIDA = Path("artifacts/anomalias")
ORIGENS = {"sinais_vitais": "Sinais vitais", "prescricao": "Prescrição", "movimentacao": "Movimentação"}
ROTULOS = {"fc_alta": "Frequência cardíaca alta", "fc_baixa": "Frequência cardíaca baixa", "pas_alta": "Pressão alta",
           "pas_baixa": "Pressão baixa", "spo2_baixa": "Saturação baixa", "fr_alta": "Respiração rápida",
           "fr_baixa": "Respiração lenta", "combinacao_incomum": "Combinação incomum de sinais", "sem_sinal": "Sem sinal",
           "salto_dose": "Salto de dose", "dose_acima_limite": "Dose acima do limite",
           "suspensao_abrupta": "Suspensão abrupta", "duplicidade_terapeutica": "Duplicidade terapêutica",
           "imobilidade_prolongada": "Imobilidade prolongada", "agitacao_noturna": "Agitação noturna",
           "saida_leito_noturna": "Saída do leito à noite", "piora_discreta": "Piora discreta de vários sinais"}
CORES = {"alta": "#d64545", "media": "#e08a1e", "baixa": "#8a8a8a"}


def carregar(raiz: Path = Path(".")) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    if not (raiz / SINAIS).exists():
        raise SystemExit(f"{SINAIS} não existe. Rode antes: uv run prepare-data --etapas sinais")
    ler = lambda p: pd.read_csv(raiz / p, parse_dates=["momento"])  # noqa: E731
    # Os detectores nunca recebem o gabarito.
    return (ler(SINAIS), *(ler(SINTETICOS / f"{n}.csv").drop(columns="anomalia") for n in ("prescricoes", "movimentacao")))


def detectar_todos(sinais, prescricoes, movimentacao, catalogo: dict, cfg: dict) -> list[Evento]:
    eventos = (vitals.analisar(sinais, cfg["sinais_vitais"])
               + prescriptions.analisar(prescricoes, catalogo, cfg["prescricoes"])
               + movement.analisar(movimentacao, cfg["movimentacao"]))
    return sorted(eventos, key=lambda e: (e.paciente_id, e.inicio, e.tipo))


def grafico(paciente: str, sinais: pd.DataFrame, mov: pd.DataFrame, eventos: list[Evento], cfg: dict, destino: Path) -> None:
    limpo = vitals.limpar(sinais[sinais["paciente_id"] == paciente], cfg)
    m = mov[mov["paciente_id"] == paciente]
    fig, eixos = plt.subplots(len(cfg["sinais"]) + 1, 1, figsize=(12, 9), sharex=True)
    for ax, (s, c) in zip(eixos, cfg["sinais"].items(), strict=False):
        ax.plot(limpo.index, limpo[s], color="#2a6fbb", linewidth=0.7)
        for k in ("limite_min", "limite_max"):
            if k in c:
                ax.axhline(c[k], color="#999999", linestyle="--", linewidth=0.8)
        meus = {c.get("abaixo"), c.get("acima"), "combinacao_incomum"}
        for e in eventos:
            if e.tipo in meus:
                ax.axvspan(e.inicio, e.fim, color=CORES[e.gravidade], alpha=0.3, linewidth=1)
        ax.set_ylabel(f"{c['nome'].replace('Frequência', 'Freq.').replace('Saturação de oxigênio', 'SpO2')}\n({c['unidade']})",
                      fontsize=8)
    ax = eixos[-1]
    ax.step(m["momento"], m["atividade"], where="post", color="#5b8c5a", linewidth=0.8)
    for k, e in enumerate(x for x in eventos if x.origem != "sinais_vitais"):
        if e.origem == "movimentacao":
            ax.axvspan(e.inicio, e.fim, color=CORES[e.gravidade], alpha=0.3)
        else:
            for a in eixos:
                a.axvline(e.inicio, color="#8a4fbf", linestyle=":", linewidth=1.2)
        ax.annotate(ROTULOS[e.tipo], (e.inicio, 0.95 - 0.16 * (k % 3)), fontsize=7.5, va="top", annotation_clip=True,
                    color="#8a4fbf" if e.origem == "prescricao" else "#333333")
    ax.set_ylim(0, 1)
    ax.set_ylabel("Atividade\n(0 a 1)", fontsize=8)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m %Hh"))
    for a in eixos:
        a.spines[["top", "right"]].set_visible(False)
    fig.suptitle(f"{paciente}: eventos de gravidade alta (vermelho), média (laranja) e baixa (cinza)")
    fig.tight_layout()
    fig.savefig(destino / f"{paciente}.png", dpi=110)
    plt.close(fig)


def _pct(v: float | None) -> str:
    return "sem casos" if v is None else f"{100 * v:.0f}%"


def _min(v: float | None) -> str:
    return "—" if v is None else f"{v:.0f} min"


def secao_avaliacao(av: dict) -> list[str]:
    s, p, m = av["sinais_vitais"], av["prescricoes"], av["movimentacao"]
    metodos = list(evaluate.METODOS)
    L = ["## Avaliação", "", "### Sinais vitais", "",
         f"Alterações artificiais de {evaluate.DURACAO} min aplicadas aos sinais reais, em {s['injecoes_por_cenario']} "
         "momentos por cenário sem alerta natural por perto. Percentual encontrado por método:", "",
         "| Alteração | " + " | ".join(metodos) + " | Atraso mediano |", "|---|" + "---|" * (len(metodos) + 1)]
    L += [f"| {ROTULOS[c]} | " + " | ".join(_pct(r[x]) for x in metodos) + f" | {_min(s['atraso_mediano_min'][c])} |"
          for c, r in s["recall"].items()]
    dia = s["eventos_por_paciente_dia"]
    L += ["| Alertas por paciente-dia nos dados reais | " + " | ".join(f"{dia[x]:.1f}".replace(".", ",") for x in metodos) + " | |",
          "", "Os sinais reais não têm gabarito: os alertas por dia são volume de trabalho para a equipe, não alarmes falsos.",
          "", "### Prescrições e movimentação", "",
          "Novas internações geradas com outras sementes:", "",
          "| Fonte | Internações | Anomalias | Encontradas | Alarmes falsos |", "|---|---|---|---|---|"]
    L += [f"| {n} | {x['internacoes']} | {x['total']['anomalias']} | {x['total']['encontradas']} | {x['total']['alarmes_falsos']} |"
          for n, x in (("Prescrições", p), ("Movimentação", m))]
    L += ["", "**Como ler:** os dados sintéticos seguem regras simples, parecidas com as dos detectores. O acerto mostra que "
              "as regras estão bem implementadas, não o desempenho com prescrições e pacientes reais."]
    return L


def markdown(eventos: list[Evento], av: dict | None) -> str:
    L = ["# Relatório de anomalias da internação", "",
         "> Gerado automaticamente. Uso acadêmico: sinais reais do MIMIC-III; prescrições e movimentação sintéticas.", "",
         "## Resumo", "", "| Paciente | " + " | ".join(ORIGENS.values()) + " | Gravidade alta |", "|---|---|---|---|---|"]
    for p in sorted({e.paciente_id for e in eventos}):
        meus = [e for e in eventos if e.paciente_id == p]
        n = Counter(e.origem for e in meus)
        L.append(f"| {p} | " + " | ".join(str(n[o]) for o in ORIGENS) + f" | {sum(e.gravidade == 'alta' for e in meus)} |")
    L += ["", *(secao_avaliacao(av) if av else []), "", "## Eventos por paciente"]
    for p in sorted({e.paciente_id for e in eventos}):
        L += ["", f"### {p}", "", f"![{p}]({p}.png)", "", "| Início | Fim | Detectado | Evento | Gravidade | Evidência |",
              "|---|---|---|---|---|---|"]
        L += [f"| {e.inicio:%d/%m %H:%M} | {e.fim:%d/%m %H:%M} | {e.detectado_em:%d/%m %H:%M} | {ROTULOS[e.tipo]} "
              f"| {e.gravidade} | {e.descricao} |" for e in eventos if e.paciente_id == p]
    return "\n".join(L) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", type=Path, default=Path("configs/anomalias.yaml"))
    ap.add_argument("--saida", type=Path, default=SAIDA)
    ap.add_argument("--sem-avaliacao", action="store_true", help="só detecta, sem medir o acerto")
    args = ap.parse_args(argv)
    cfg = yaml.safe_load(args.config.read_text(encoding="utf-8"))
    fonte = yaml.safe_load(Path("configs/data.yaml").read_text(encoding="utf-8"))["sinteticos"]
    catalogo = yaml.safe_load(Path(fonte["catalogo_medicamentos"]).read_text(encoding="utf-8"))

    sinais, presc, mov = carregar()
    eventos = detectar_todos(sinais, presc, mov, catalogo, cfg)
    args.saida.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([e.como_dict() for e in eventos]).to_csv(args.saida / "eventos.csv", index=False)
    for p in sorted(sinais["paciente_id"].unique()):
        grafico(p, sinais, mov, [e for e in eventos if e.paciente_id == p], cfg["sinais_vitais"], args.saida)
    av = None
    if not args.sem_avaliacao:
        pacientes, fracao = carregar_pacientes(Path(".")), fonte["fracao_com_anomalia"]
        av = {"sinais_vitais": evaluate.avaliar_sinais(sinais, cfg["sinais_vitais"]),
              "prescricoes": evaluate.avaliar_prescricoes(pacientes, catalogo, cfg["prescricoes"], fracao),
              "movimentacao": evaluate.avaliar_movimentacao(pacientes, fonte["passo_movimentacao_min"],
                                                            cfg["movimentacao"], fracao)}
        (args.saida / "avaliacao.json").write_text(json.dumps(av, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (args.saida / "relatorio.md").write_text(markdown(eventos, av), encoding="utf-8")

    for (origem, tipo), n in sorted(Counter((e.origem, e.tipo) for e in eventos).items()):
        print(f"{ORIGENS[origem]:15} {ROTULOS[tipo]:32} {n}")
    print(f"{len(eventos)} eventos, {sum(e.gravidade == 'alta' for e in eventos)} de gravidade alta. "
          f"Relatório: {args.saida / 'relatorio.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
