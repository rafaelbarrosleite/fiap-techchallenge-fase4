import hashlib
import json
from pathlib import Path

import pytest

from monitoramento.data.download import Arquivo, ErroIntegridade, atualizar_manifesto, baixar


@pytest.fixture
def remoto(tmp_path: Path) -> tuple[Path, bytes]:
    conteudo = b"pesos de teste " * 1000
    origem = tmp_path / "remoto" / "pesos.bin"
    origem.parent.mkdir()
    origem.write_bytes(conteudo)
    return origem, conteudo


def test_baixa_e_confere_hash(tmp_path, remoto):
    origem, conteudo = remoto
    sha = hashlib.sha256(conteudo).hexdigest()
    arq = Arquivo("pesos", origem.as_uri(), Path("models/pesos.bin"), len(conteudo), sha, "MIT")
    entrada = baixar(arq, tmp_path / "proj", progresso=False)
    assert (tmp_path / "proj/models/pesos.bin").read_bytes() == conteudo
    assert entrada["sha256"] == sha and entrada["sha256_fixado"]
    assert not list((tmp_path / "proj/models").glob("*.part"))


def test_hash_errado_apaga_e_falha(tmp_path, remoto):
    origem, conteudo = remoto
    arq = Arquivo("pesos", origem.as_uri(), Path("models/pesos.bin"), len(conteudo), "0" * 64)
    with pytest.raises(ErroIntegridade):
        baixar(arq, tmp_path / "proj", progresso=False)
    assert not (tmp_path / "proj/models/pesos.bin").exists()
    assert not list((tmp_path / "proj/models").glob("*"))


def test_tamanho_errado_falha(tmp_path, remoto):
    origem, conteudo = remoto
    arq = Arquivo("pesos", origem.as_uri(), Path("models/pesos.bin"), len(conteudo) + 1)
    with pytest.raises(ErroIntegridade):
        baixar(arq, tmp_path / "proj", progresso=False)


def test_reaproveita_arquivo_integro_sem_baixar(tmp_path, remoto):
    origem, conteudo = remoto
    sha = hashlib.sha256(conteudo).hexdigest()
    arq = Arquivo("pesos", origem.as_uri(), Path("models/pesos.bin"), len(conteudo), sha)
    baixar(arq, tmp_path / "proj", progresso=False)
    origem.unlink()  # se tentasse baixar de novo, falharia
    assert baixar(arq, tmp_path / "proj", progresso=False)["sha256"] == sha


def test_sem_hash_fixado_registra_o_calculado(tmp_path, remoto):
    origem, conteudo = remoto
    arq = Arquivo("pesos", origem.as_uri(), Path("models/pesos.bin"))
    entrada = baixar(arq, tmp_path / "proj", progresso=False)
    assert entrada["sha256"] == hashlib.sha256(conteudo).hexdigest()
    assert entrada["sha256_fixado"] is False


def test_manifesto_mescla_por_nome(tmp_path):
    caminho = tmp_path / "manifest.json"
    atualizar_manifesto(caminho, [{"nome": "b", "sha256": "1"}, {"nome": "a", "sha256": "2"}])
    atualizar_manifesto(caminho, [{"nome": "b", "sha256": "3"}])
    arquivos = json.loads(caminho.read_text())["arquivos"]
    assert list(arquivos) == ["a", "b"]
    assert arquivos["b"]["sha256"] == "3"
