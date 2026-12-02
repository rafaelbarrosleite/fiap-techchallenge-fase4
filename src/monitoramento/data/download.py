"""Download com verificação de tamanho e SHA-256, e manifesto do que foi baixado."""

from __future__ import annotations

import hashlib
import json
import urllib.request
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from tqdm import tqdm

USER_AGENT = "fiap-techchallenge-fase4/0.1"
BLOCO = 1 << 20


class ErroIntegridade(RuntimeError):
    """O arquivo baixado não tem o tamanho ou o hash esperado."""


@dataclass(frozen=True)
class Arquivo:
    nome: str
    url: str
    destino: Path
    tamanho: int | None = None
    sha256: str | None = None
    licenca: str = ""


def sha256_arquivo(caminho: Path) -> str:
    h = hashlib.sha256()
    with caminho.open("rb") as f:
        for bloco in iter(lambda: f.read(BLOCO), b""):
            h.update(bloco)
    return h.hexdigest()


def _confere(caminho: Path, arq: Arquivo) -> str:
    """Valida tamanho e hash; devolve o hash calculado."""
    tamanho = caminho.stat().st_size
    if arq.tamanho is not None and tamanho != arq.tamanho:
        raise ErroIntegridade(f"{arq.nome}: tamanho {tamanho} B, esperado {arq.tamanho} B")
    calculado = sha256_arquivo(caminho)
    if arq.sha256 and calculado != arq.sha256:
        raise ErroIntegridade(f"{arq.nome}: sha256 {calculado}, esperado {arq.sha256}")
    return calculado


def baixar(arq: Arquivo, raiz: Path, *, progresso: bool = True) -> dict:
    """Baixa `arq` para `raiz/arq.destino`, a menos que já exista íntegro. Devolve a entrada do manifesto."""
    destino = raiz / arq.destino
    destino.parent.mkdir(parents=True, exist_ok=True)

    reaproveitado = False
    if destino.exists():
        try:
            calculado = _confere(destino, arq)
            reaproveitado = True
        except ErroIntegridade:
            destino.unlink()

    if not reaproveitado:
        parcial = destino.with_name(destino.name + ".part")
        pedido = urllib.request.Request(arq.url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(pedido, timeout=60) as resp, parcial.open("wb") as f:
                total = int(resp.headers.get("Content-Length") or 0) or arq.tamanho
                with tqdm(total=total, unit="B", unit_scale=True, desc=arq.nome,
                          disable=not progresso, leave=False) as barra:
                    for bloco in iter(lambda: resp.read(BLOCO), b""):
                        f.write(bloco)
                        barra.update(len(bloco))
            calculado = _confere(parcial, arq)
        except BaseException:
            parcial.unlink(missing_ok=True)
            raise
        parcial.replace(destino)

    return {
        "nome": arq.nome,
        "url": arq.url,
        "destino": arq.destino.as_posix(),
        "tamanho": destino.stat().st_size,
        "sha256": calculado,
        "sha256_fixado": bool(arq.sha256),
        "licenca": arq.licenca,
        "verificado_em": datetime.now(UTC).isoformat(timespec="seconds"),
    }


def atualizar_manifesto(caminho: Path, entradas: list[dict]) -> dict:
    """Mescla as entradas no manifesto (chave: nome) e grava ordenado."""
    atual = json.loads(caminho.read_text()) if caminho.exists() else {"arquivos": {}}
    for e in entradas:
        atual["arquivos"][e["nome"]] = e
    atual["arquivos"] = dict(sorted(atual["arquivos"].items()))
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(atual, indent=2, ensure_ascii=False) + "\n")
    return atual
