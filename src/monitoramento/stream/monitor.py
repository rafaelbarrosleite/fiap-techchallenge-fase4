"""`uv run monitor`: fluxo completo em tempo real simulado, da detecção ao alerta para a equipe."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

from monitoramento.anomaly.detect import ROTULOS as ROTULOS_ANOMALIA
from monitoramento.anomaly.detect import SINAIS
from monitoramento.audio.report import TIPOS as ROTULOS_VOZ
from monitoramento.config import load_settings
from monitoramento.fusion.alerts import PRIORIDADES, Alerta, Monitor, gravador
from monitoramento.fusion.sources import ler_yaml, reunir
from monitoramento.stream.replay import reproduzir
from monitoramento.video.report import ROTULOS as ROTULOS_VIDEO

SAIDA = Path("artifacts/alertas")
ROTULO_PRIORIDADE = {"critica": "CRÍTICO", "alta": "ALTO", "media": "MÉDIO", "baixa": "TÉCNICO"}
ROTULO_NIVEL = {"critico": "crítico", "alto": "alto", "moderado": "moderado", "baixo": "baixo"}


def pontos(v: float) -> str:
    return f"{v:g}".replace(".", ",")


def rotulos() -> dict[str, str]:
    termos = {k: v["rotulo"] for k, v in ler_yaml("configs/audio.yaml")["termos_criticos"].items()}
    return {**ROTULOS_ANOMALIA, **ROTULOS_VIDEO, **ROTULOS_VOZ, **termos}


def periodo(pacientes: list[str] | None = None) -> tuple[datetime, datetime]:
    df = pd.read_csv(SINAIS, usecols=["paciente_id", "momento"], parse_dates=["momento"])
    if pacientes:
        df = df[df["paciente_id"].isin(pacientes)]
    if df.empty:
        raise SystemExit("Nenhum paciente com esse código.")
    return df["momento"].min().to_pydatetime(), df["momento"].max().to_pydatetime()


def texto(a: Alerta) -> str:
    linhas = [f"[{a.momento:%d/%m %H:%M}] {ROTULO_PRIORIDADE[a.prioridade]} {a.id} {a.paciente_id}: {a.titulo} "
              f"(risco {pontos(a.risco)}, {ROTULO_NIVEL[a.nivel]})"]
    linhas += [f"    - {e}" for e in a.evidencias]
    return "\n".join([*linhas, f"    Conduta: {a.conduta}", f"    Para: {', '.join(a.destinatarios)}"])


def markdown(m: Monitor, n_eventos: int, dias: float, faltam: list[str]) -> str:
    n = Counter(a.prioridade for a in m.alertas)
    escalados = sum(any(h["acao"] == "escalado" for h in a.historico) for a in m.alertas)
    L = ["# Relatório de alertas", "",
         "> Gerado automaticamente por `uv run monitor`. Uso acadêmico: os sinais são do MIMIC-III; a consulta e a "
         "fisioterapia são encenadas por outra pessoa e ligadas aos pacientes em `configs/fusao.yaml`.", "",
         f"- **Eventos recebidos:** {n_eventos}",
         f"- **Alertas emitidos:** {len(m.alertas)} ({len(m.alertas) / dias:.1f} por paciente-dia)".replace(".", ","),
         "- **Por prioridade:** " + "; ".join(f"{ROTULO_PRIORIDADE[p].lower()} {n[p]}" for p in reversed(PRIORIDADES)),
         f"- **Repetições agrupadas, sem alerta novo:** {m.agrupados}",
         f"- **Críticos repassados ao plantão:** {escalados} (nesta simulação ninguém responde aos alertas)"]
    if faltam:
        L.append(f"- **Gravações do cenário ainda não analisadas:** {', '.join(faltam)}")
    L += ["", "## Alertas críticos", ""]
    for a in (x for x in m.alertas if x.prioridade == "critica"):
        L += [f"### {a.id} · {a.paciente_id} · {a.momento:%d/%m %H:%M} · {a.titulo}", "",
              f"Risco {pontos(a.risco)} ({ROTULO_NIVEL[a.nivel]}). Para: {', '.join(a.destinatarios)}.", "", *(f"- {e}" for e in a.evidencias), "",
              f"**Conduta sugerida:** {a.conduta}", ""]
    L += ["## Todos os alertas", "", "| Momento | Alerta | Paciente | Prioridade | Motivo | Risco |", "|---|---|---|---|---|---|"]
    L += [f"| {a.momento:%d/%m %H:%M} | {a.id} | {a.paciente_id} | {ROTULO_PRIORIDADE[a.prioridade].lower()} | {a.titulo} "
          f"| {pontos(a.risco)} |" for a in m.alertas]
    return "\n".join(L) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pacientes", nargs="+", help="padrão: todos")
    ap.add_argument("--de", type=datetime.fromisoformat, help='por exemplo "2026-11-03 14:00"')
    ap.add_argument("--ate", type=datetime.fromisoformat)
    ap.add_argument("--velocidade", type=float, default=0, help="vezes o tempo real (600 = 10 min por segundo); 0 = sem espera")
    ap.add_argument("--responder-em", type=float, help="simula a equipe reconhecendo cada alerta após N minutos")
    ap.add_argument("--config", type=Path, default=Path("configs/fusao.yaml"))
    ap.add_argument("--saida", type=Path, default=SAIDA)
    args = ap.parse_args(argv)

    cfg = ler_yaml(args.config)
    ini, fim = periodo(args.pacientes)
    eventos, faltam = reunir(cfg)
    if args.pacientes:
        eventos = [e for e in eventos if e.paciente_id in args.pacientes]
    if faltam:
        print(f"Gravações ainda não analisadas, fora da simulação: {', '.join(faltam)}")
    log = load_settings().log_dir / "alertas.jsonl"
    log.unlink(missing_ok=True)  # cada simulação recomeça o registro
    m = Monitor(cfg, rotulos(), gravador(log))
    de, ate = args.de or ini, min(args.ate or fim, fim)
    for inst in reproduzir(eventos, m, ini, ate, velocidade=args.velocidade, esperar_desde=de):
        if inst.momento < de:
            continue
        for a in inst.alertas:
            print(texto(a), flush=True)
        if args.responder_em is not None:
            for a in m.alertas:
                if a.estado != "reconhecido" and inst.momento - a.momento >= timedelta(minutes=args.responder_em):
                    m.reconhecer(a.id, inst.momento, "Equipe (simulada)")
                    if a.momento >= de:
                        print(f"[{inst.momento:%d/%m %H:%M}] ATENDIDO {a.id} {a.paciente_id}: resposta em "
                              f"{pontos(a.historico[-1]['resposta_min'])} min, por Equipe (simulada)", flush=True)

    completo = not (args.pacientes or args.de or args.ate)
    print(f"\n{len(eventos)} eventos, {len(m.alertas)} alertas "
          f"({sum(a.prioridade == 'critica' for a in m.alertas)} críticos). Registro: {log}")
    if completo:  # o relatório versionado é sempre o da internação inteira
        args.saida.mkdir(parents=True, exist_ok=True)
        dias = len(pd.read_csv(SINAIS, usecols=["momento"])) / 1440
        (args.saida / "relatorio.md").write_text(markdown(m, len(eventos), dias, faltam), encoding="utf-8")
        (args.saida / "alertas.json").write_text(
            json.dumps([a.como_dict() for a in m.alertas], indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Relatório: {args.saida / 'relatorio.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
