"""Reúne os eventos de todas as fontes no formato único, inclusive os relatórios de vídeo e áudio."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

import yaml

from monitoramento.anomaly import detect
from monitoramento.fusion.events import Evento

VIDEO, AUDIO = Path("artifacts/video"), Path("artifacts/audio")


def ler_yaml(caminho: str | Path) -> dict:
    return yaml.safe_load(Path(caminho).read_text(encoding="utf-8"))


def _relatorio(item: dict, raiz: Path) -> tuple[Path, str, str] | None:
    if clipe := item.get("video"):
        caminho = raiz / VIDEO / clipe / "relatorio.json"
        return (caminho, "video", "desvios") if caminho.exists() else None
    for provider in ("azure", "fake"):  # a resposta real tem preferência
        caminho = raiz / AUDIO / item["audio"] / provider / "relatorio.json"
        if caminho.exists():
            return caminho, "audio", "achados"
    return None


def eventos_gravados(cenario: list[dict], raiz: Path = Path(".")) -> tuple[list[Evento], list[str]]:
    """Desvios dos vídeos e achados dos áudios, no horário do cenário. Devolve também as gravações que faltam."""
    eventos, faltam = [], []
    for item in cenario:
        nome = item.get("video") or item["audio"]
        achado = _relatorio(item, raiz)
        if not achado:
            faltam.append(nome)
            continue
        caminho, origem, chave = achado
        rel = json.loads(caminho.read_text(encoding="utf-8"))
        t0 = datetime.fromisoformat(item["momento"])
        duracao = rel["resumo"]["duracao_s"] if origem == "video" else rel["voz"]["duracao_s"]
        fim = t0 + timedelta(seconds=duracao)  # a análise roda sobre o arquivo completo
        for d in rel[chave]:
            eventos.append(Evento(item["paciente"], origem, d["tipo"], d["gravidade"],
                                  t0 + timedelta(seconds=d["inicio_s"]), t0 + timedelta(seconds=d["fim_s"]), fim,
                                  d["descricao"], nome))
    return eventos, faltam


def reunir(cfg_fusao: dict, raiz: Path = Path(".")) -> tuple[list[Evento], list[str]]:
    """Todos os eventos da internação, na ordem em que o sistema os conheceria."""
    catalogo = ler_yaml(raiz / "configs/medicamentos.yaml")
    tabelas = detect.carregar(raiz)
    eventos = detect.detectar_todos(*tabelas, catalogo, ler_yaml(raiz / "configs/anomalias.yaml"))
    gravados, faltam = eventos_gravados(cfg_fusao["cenario"], raiz)
    return sorted(eventos + gravados, key=lambda e: (e.detectado_em, e.paciente_id, e.tipo)), faltam
