from pathlib import Path

import yaml

CFG = Path("configs")


def ler(nome: str) -> dict:
    return yaml.safe_load((CFG / nome).read_text(encoding="utf-8"))


def test_catalogo_consistente():
    cat = ler("medicamentos.yaml")
    meds, classes = cat["medicamentos"], cat["classes"]
    for nome, info in meds.items():
        assert info["classe"] in classes, nome
        assert info["dose"] * 24 / info["intervalo_h"] <= info["limite_diario"], nome
    grupos = [m for g in cat["esquema_base"]["fixos"] for m in g] + cat["esquema_base"]["opcionais"]
    assert set(grupos) <= set(meds)
    for a, b in cat["pares_duplicidade"]:
        assert meds[a]["classe"] == meds[b]["classe"]
        assert classes[meds[a]["classe"]]["duplicidade_risco"]


def test_fontes_de_dados():
    cfg = ler("data.yaml")
    sv = cfg["sinais_vitais"]
    assert len(sv["candidatos"]) >= sv["n_pacientes"]
    assert len({c["registro"] for c in sv["candidatos"]}) == len(sv["candidatos"])
    assert {"fc", "pas", "pad", "spo2"} <= set(sv["sinais"].values())
    for m in cfg["modelos"]:
        assert m["url"].startswith("https://")
        assert m["destino"].startswith("models/")
        assert not m["sha256"] or len(m["sha256"]) == 64


def test_gabarito_das_gravacoes():
    g = ler("gravacoes.yaml")
    arquivos = [c["arquivo"] for c in g["video"]["clipes"]] + [a["arquivo"] for a in g["audio"]["gravacoes"]]
    assert len(arquivos) == len(set(arquivos))
    for exercicio in {c["exercicio"] for c in g["video"]["clipes"]}:
        assert any(c["exercicio"] == exercicio and c["condicao"] == "correto" for c in g["video"]["clipes"])
    for a in g["audio"]["gravacoes"]:
        assert a["texto"] in g["textos"]
    assert "falta de ar" in g["textos"]["consulta_b"]
    assert "falta de ar" not in g["textos"]["consulta_a"]
