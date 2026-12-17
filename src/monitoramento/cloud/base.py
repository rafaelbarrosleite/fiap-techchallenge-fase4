"""Formato comum das respostas de nuvem, igual para o provider Azure e para o simulado."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Protocol


class ErroNuvem(RuntimeError):
    """Falha de credencial, cota ou serviço. A mensagem nunca contém chaves."""


@dataclass
class Palavra:
    texto: str
    inicio_s: float
    fim_s: float


@dataclass
class Trecho:
    """Um trecho contínuo reconhecido pelo Speech to Text."""
    texto: str
    inicio_s: float
    fim_s: float
    confianca: float | None
    palavras: list[Palavra]


@dataclass
class Texto:
    """Resultado do Text Analytics sobre a transcrição inteira."""
    sentimento: str  # positive, neutral, negative ou mixed
    escores: dict[str, float]
    frases: list[dict] = field(default_factory=list)  # texto, sentimento, escores
    frases_chave: list[str] = field(default_factory=list)
    entidades: list[dict] = field(default_factory=list)  # texto, categoria, confianca
    saude: list[dict] = field(default_factory=list)  # texto, categoria, certeza, inicio, confianca
    avisos: list[str] = field(default_factory=list)


class Provider(Protocol):
    nome: str

    def transcrever(self, wav: Path) -> list[Trecho]: ...

    def analisar_texto(self, texto: str) -> Texto: ...


def juntar(trechos: list[Trecho]) -> str:
    return " ".join(t.texto.strip() for t in trechos if t.texto.strip())


def para_dict(trechos: list[Trecho], texto: Texto) -> dict:
    return {"transcricao": [asdict(t) for t in trechos], "texto": asdict(texto)}


def de_dict(d: dict) -> tuple[list[Trecho], Texto]:
    trechos = [Trecho(**{**t, "palavras": [Palavra(**p) for p in t["palavras"]]}) for t in d["transcricao"]]
    return trechos, Texto(**d["texto"])
