"""`uv run prepare-data`: baixa pesos e sinais vitais (com verificação) e gera os dados sintéticos."""

from __future__ import annotations

import argparse
import json
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from monitoramento.data import synthetic, vitals
from monitoramento.data.download import Arquivo, atualizar_manifesto, baixar

ETAPAS = ("modelos", "sinais", "sinteticos")
MANIFESTO = Path("artifacts/data/manifest.json")
PACIENTES = Path("artifacts/data/pacientes.json")
RELATORIO = Path("artifacts/data/data_report.json")
SINAIS_CSV = Path("data/processed/sinais_vitais.csv")


def carregar_yaml(caminho: Path) -> dict:
    return yaml.safe_load(caminho.read_text(encoding="utf-8"))


def etapa_modelos(cfg: dict, raiz: Path) -> list[dict]:
    entradas = []
    for m in cfg["modelos"]:
        arq = Arquivo(nome=m["nome"], url=m["url"], destino=Path(m["destino"]),
                      tamanho=m.get("tamanho"), sha256=m.get("sha256") or None, licenca=m["licenca"])
        print(f"- {arq.nome}: {arq.url} ({(arq.tamanho or 0) / 1e6:.1f} MB)")
        entradas.append(baixar(arq, raiz))
    atualizar_manifesto(raiz / MANIFESTO, entradas)
    return entradas


def etapa_sinais(cfg: dict, raiz: Path) -> dict:
    sv = cfg["sinais_vitais"]
    destino = Path(sv["destino"])
    data_ref = date.fromisoformat(str(cfg["data_referencia"]))
    entradas, avaliados, tabelas, selecionados = [], [], [], []

    for c in (vitals.Candidato(**x) for x in sv["candidatos"]):
        for arq in c.arquivos(sv["url_base"], destino, sv["licenca"]):
            entradas.append(baixar(arq, raiz, progresso=False))
        df, hora = vitals.ler_registro(raiz / destino / c.dir / c.registro, sv["sinais"])
        cob = vitals.cobertura(df)
        item = {"registro": c.registro, "dir": c.dir, "minutos": len(df), "cobertura": round(cob, 3),
                "hora_inicio": hora.isoformat() if hora else None}
        avaliados.append(item)
        if cob >= sv["cobertura_minima"] and len(selecionados) < sv["n_pacientes"]:
            pid = f"P{len(selecionados) + 1:02d}"
            inicio = vitals.inicio_internacao(data_ref, hora)
            selecionados.append({"id": pid, **item, "inicio": inicio.isoformat()})
            tabelas.append(vitals.com_momento(df, pid, inicio))
        print(f"- {c.registro}: {len(df)} min, cobertura {cob:.0%}"
              + (f" -> {selecionados[-1]['id']}" if selecionados and selecionados[-1]["registro"] == c.registro else ""))

    atualizar_manifesto(raiz / MANIFESTO, entradas)
    if len(selecionados) < sv["n_pacientes"]:
        raise SystemExit(f"Só {len(selecionados)} registros têm cobertura >= {sv['cobertura_minima']}.")

    (raiz / SINAIS_CSV).parent.mkdir(parents=True, exist_ok=True)
    pd.concat(tabelas).to_csv(raiz / SINAIS_CSV, index=False, float_format="%.2f")
    info = {"fonte": sv["fonte"], "licenca": sv["licenca"], "citacao": sv["citacao"],
            "data_referencia": str(data_ref), "pacientes": selecionados, "candidatos": avaliados}
    (raiz / PACIENTES).parent.mkdir(parents=True, exist_ok=True)
    (raiz / PACIENTES).write_text(json.dumps(info, indent=2, ensure_ascii=False) + "\n")
    return info


def carregar_pacientes(raiz: Path) -> list[synthetic.Paciente]:
    caminho = raiz / PACIENTES
    if not caminho.exists():
        raise SystemExit(f"{PACIENTES} não existe. Rode antes: uv run prepare-data --etapas sinais")
    info = json.loads(caminho.read_text())
    return [synthetic.Paciente(id=p["id"], inicio=datetime.fromisoformat(p["inicio"]), minutos=p["minutos"])
            for p in info["pacientes"]]


def etapa_sinteticos(cfg: dict, raiz: Path) -> dict:
    sc = cfg["sinteticos"]
    pacientes = carregar_pacientes(raiz)
    catalogo = carregar_yaml(raiz / sc["catalogo_medicamentos"])
    # Fluxos independentes de aleatoriedade: mudar um gerador não altera o outro.
    rng_presc, rng_mov = (np.random.default_rng([cfg["semente"], i]) for i in (1, 2))

    alvo_presc = synthetic.escolher_com_anomalia(pacientes, sc["fracao_com_anomalia"], rng_presc)
    presc = synthetic.gerar_prescricoes(pacientes, catalogo, rng_presc, alvo_presc)
    alvo_mov = synthetic.escolher_com_anomalia(pacientes, sc["fracao_com_anomalia"], rng_mov)
    mov = synthetic.gerar_movimentacao(pacientes, sc["passo_movimentacao_min"], rng_mov, alvo_mov)

    destino = raiz / sc["destino"]
    destino.mkdir(parents=True, exist_ok=True)
    presc.to_csv(destino / "prescricoes.csv", index=False, float_format="%g")
    mov.to_csv(destino / "movimentacao.csv", index=False)

    def contagem(df: pd.DataFrame) -> dict:
        rot = df[df["anomalia"] != ""]
        return {"linhas": len(df), "linhas_anomalas": len(rot),
                "por_tipo": rot["anomalia"].value_counts().sort_index().to_dict(),
                "pacientes_com_anomalia": sorted(rot["paciente_id"].unique().tolist())}

    relatorio = {"semente": cfg["semente"], "pacientes": len(pacientes),
                 "prescricoes": contagem(presc), "movimentacao": contagem(mov)}
    (raiz / RELATORIO).write_text(json.dumps(relatorio, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(relatorio, indent=2, ensure_ascii=False))
    return relatorio


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--etapas", nargs="+", choices=ETAPAS, default=list(ETAPAS))
    ap.add_argument("--config", type=Path, default=Path("configs/data.yaml"))
    ap.add_argument("--raiz", type=Path, default=Path("."))
    args = ap.parse_args(argv)

    cfg = carregar_yaml(args.raiz / args.config)
    if "modelos" in args.etapas:
        print("Modelos de vídeo:")
        etapa_modelos(cfg, args.raiz)
    if "sinais" in args.etapas:
        print("Sinais vitais (PhysioNet):")
        etapa_sinais(cfg, args.raiz)
    if "sinteticos" in args.etapas:
        print("Dados sintéticos:")
        etapa_sinteticos(cfg, args.raiz)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
