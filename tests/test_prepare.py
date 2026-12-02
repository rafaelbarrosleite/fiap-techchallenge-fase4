"""`prepare-data` de ponta a ponta, sem rede: o "servidor" é uma pasta acessada por file://."""

import hashlib
import json
import shutil
from datetime import time
from pathlib import Path

import pandas as pd
import pytest
import yaml

from monitoramento.data import prepare


@pytest.fixture
def projeto(tmp_path: Path, registro_numerico) -> Path:
    remoto = tmp_path / "remoto"
    candidatos = []
    # Três registros: o segundo tem cobertura ruim e deve ser pulado.
    for i, (falhas, hora) in enumerate([(0.0, time(17, 47)), (0.6, time(8, 0)), (0.05, time(23, 10))]):
        nome = f"p00000{i}-2100-01-01-00-00n"
        registro_numerico(remoto / f"p00/p00000{i}", nome, 1500 + 100 * i, falhas=falhas, hora=hora, seed=i)
        candidatos.append({"dir": f"p00/p00000{i}", "registro": nome, "dat": f"{nome}.dat"})

    pesos = remoto / "pesos.bin"
    pesos.write_bytes(b"x" * 2048)

    raiz = tmp_path / "proj"
    (raiz / "configs").mkdir(parents=True)
    shutil.copy("configs/medicamentos.yaml", raiz / "configs/medicamentos.yaml")
    cfg = yaml.safe_load(Path("configs/data.yaml").read_text(encoding="utf-8"))
    cfg["sinais_vitais"].update(url_base=remoto.as_uri() + "/", candidatos=candidatos, n_pacientes=2)
    cfg["modelos"] = [{"nome": "pesos", "url": pesos.as_uri(), "destino": "models/x/pesos.bin",
                       "tamanho": 2048, "sha256": hashlib.sha256(b"x" * 2048).hexdigest(), "licenca": "MIT"}]
    (raiz / "configs/data.yaml").write_text(yaml.safe_dump(cfg, allow_unicode=True))
    return raiz


def test_prepare_completo(projeto: Path):
    assert prepare.main(["--raiz", str(projeto)]) == 0

    manifesto = json.loads((projeto / prepare.MANIFESTO).read_text())["arquivos"]
    assert manifesto["pesos"]["sha256_fixado"] is True
    assert sum(n.startswith("mimic3/") for n in manifesto) == 6

    info = json.loads((projeto / prepare.PACIENTES).read_text())
    assert [p["id"] for p in info["pacientes"]] == ["P01", "P02"]
    assert [p["registro"][:7] for p in info["pacientes"]] == ["p000000", "p000002"]
    assert info["pacientes"][1]["inicio"] == "2026-11-02T23:10:00"
    assert len(info["candidatos"]) == 3

    sinais = pd.read_csv(projeto / prepare.SINAIS_CSV, parse_dates=["momento"])
    assert set(sinais["paciente_id"]) == {"P01", "P02"}
    assert list(sinais.columns) == ["paciente_id", "momento", "fc", "pas", "pad", "pam", "spo2", "fr"]

    presc = pd.read_csv(projeto / "data/synthetic/prescricoes.csv", keep_default_na=False)
    mov = pd.read_csv(projeto / "data/synthetic/movimentacao.csv", keep_default_na=False)
    assert set(presc["paciente_id"]) == set(mov["paciente_id"]) == {"P01", "P02"}

    relatorio = json.loads((projeto / prepare.RELATORIO).read_text())
    assert relatorio["pacientes"] == 2
    assert relatorio["prescricoes"]["linhas"] == len(presc)


def test_prepare_e_reprodutivel(projeto: Path):
    prepare.main(["--raiz", str(projeto)])
    primeira = (projeto / "data/synthetic/prescricoes.csv").read_bytes()
    prepare.main(["--raiz", str(projeto), "--etapas", "sinteticos"])
    assert (projeto / "data/synthetic/prescricoes.csv").read_bytes() == primeira


def test_sinteticos_sem_sinais_avisa(projeto: Path):
    with pytest.raises(SystemExit, match="Rode antes"):
        prepare.main(["--raiz", str(projeto), "--etapas", "sinteticos"])


def test_poucos_registros_bons_falha(projeto: Path):
    cfg_path = projeto / "configs/data.yaml"
    cfg = yaml.safe_load(cfg_path.read_text())
    cfg["sinais_vitais"]["n_pacientes"] = 3
    cfg_path.write_text(yaml.safe_dump(cfg, allow_unicode=True))
    with pytest.raises(SystemExit, match="cobertura"):
        prepare.main(["--raiz", str(projeto), "--etapas", "sinais"])
