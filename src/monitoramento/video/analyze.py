"""`uv run analyze-video <arquivo>`: pose, objetos, desvios e relatório automático de um clipe."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

from monitoramento.data.download import sha256_arquivo
from monitoramento.video import deviations, metrics, report
from monitoramento.video.capture import extrair_com_cache
from monitoramento.video.objects import DetectorYolo
from monitoramento.video.pose import OpenPose

SAIDA = Path("artifacts/video")
CACHE = Path("data/processed/video")


def criar_modelos(cfg: dict, raiz: Path = Path(".")):
    m, p = cfg["modelos"], cfg["pose"]
    return (OpenPose(raiz / m["openpose_prototxt"], raiz / m["openpose_pesos"],
                     altura_entrada=p["altura_entrada"], limiar=p["limiar"], limiar_paf=p["limiar_paf"]),
            DetectorYolo(raiz / m["yolo_pesos"], confianca=cfg["objetos"]["confianca"],
                         classes=["person", *cfg["objetos"]["obstaculos"]]))


def exercicio_do_arquivo(video: Path, cfg: dict) -> str | None:
    """Os clipes do protocolo começam com o nome do exercício (`marcha_obstaculo.mp4`)."""
    return next((e for e in cfg["exercicios"] if video.stem.startswith(e)), None)


def analisar(video: Path, cfg: dict, exercicio: str, *, saida: Path = SAIDA, cache: Path = CACHE,
             referencia: Path | None = None, modelos=None, refazer: bool = False, progresso=lambda n: None) -> dict:
    """Analisa um clipe e grava as saídas em `saida/<nome do clipe>/`. Devolve o relatório."""
    if exercicio not in cfg["exercicios"]:
        raise ValueError(f"Exercício desconhecido: {exercicio!r}. Use um de {sorted(cfg['exercicios'])}.")
    if not video.exists():
        raise SystemExit(f"{video} não existe.")
    ref = json.loads(referencia.read_text(encoding="utf-8")) if referencia else None
    lim = deviations.limites(cfg, exercicio, ref)  # valida a referência antes do processamento lento

    ext, _ = extrair_com_cache(video, cfg, cache / f"{video.stem}.json", modelos or (lambda: criar_modelos(cfg)),
                               refazer=refazer, progresso=progresso)
    df = metrics.tabela(ext.poses, ext.tempos, confianca_minima=cfg["pose"]["confianca_minima"],
                        suavizacao_s=cfg["suavizacao_s"], lacuna_max_s=cfg["lacuna_max_s"])
    desvios, reps = deviations.detectar(df, ext.objetos, exercicio, cfg, (ext.largura, ext.altura), ref)

    pasta = saida / video.stem
    pasta.mkdir(parents=True, exist_ok=True)
    df.to_csv(pasta / "medidas.csv", index=False, float_format="%.2f")
    quadros = report.gravar_anotado(video, ext, desvios, cfg, exercicio, pasta)
    report.grafico(df, desvios, exercicio, lim, pasta)
    rel = {"video": video.name, "sha256": sha256_arquivo(video), "exercicio": exercicio,
           "modelos": {"postura": "OpenPose COCO (18 pontos)", "objetos": Path(cfg["modelos"]["yolo_pesos"]).stem},
           "referencia": ref["video"] if ref else None, "limites": lim,
           "resumo": deviations.resumir(df, exercicio, reps),
           "desvios": [{**d.como_dict(), "quadro": quadros.get(k)} for k, d in enumerate(desvios)]}
    report.gravar_relatorio(rel, pasta)
    return rel


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("videos", nargs="+", type=Path)
    ap.add_argument("--exercicio", help="padrão: pelo nome do arquivo")
    ap.add_argument("--referencia", type=Path, help="relatorio.json de uma execução correta da mesma pessoa")
    ap.add_argument("--config", type=Path, default=Path("configs/video.yaml"))
    ap.add_argument("--saida", type=Path, default=SAIDA)
    ap.add_argument("--refazer", action="store_true", help="ignora o cache e roda as redes de novo")
    args = ap.parse_args(argv)
    cfg = yaml.safe_load(args.config.read_text(encoding="utf-8"))

    for video in args.videos:
        exercicio = args.exercicio or exercicio_do_arquivo(video, cfg)
        if exercicio not in cfg["exercicios"]:
            raise SystemExit(f"{video.name}: informe --exercicio ({', '.join(cfg['exercicios'])}).")
        rel = analisar(video, cfg, exercicio, saida=args.saida, referencia=args.referencia, refazer=args.refazer,
                       progresso=lambda n: n % 20 or print(f"\r{video.name}: {n} quadros", end="", file=sys.stderr))
        print(f"\n{video.name} ({exercicio}): {len(rel['desvios'])} desvio(s)")
        for d in rel["desvios"]:
            print(f"  {d['inicio_s']:6.1f}-{d['fim_s']:.1f} s  {d['tipo']} [{d['gravidade']}]  {d['descricao']}")
        print(f"  Relatório: {args.saida / video.stem / 'relatorio.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
