"""Termos críticos na transcrição, com negação, perguntas e horário da menção."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from monitoramento.cloud.base import Trecho

NEGACOES = {"nao", "nem", "sem", "nunca", "nega", "nego", "nenhum", "nenhuma"}
AFIRMACOES = {"sim", "senti", "sinto", "tenho", "tive"}
LIGACAO = {"e", "ou", "nem", "a", "o", "as", "os", "um", "uma", "de", "com"}
JANELA_NEGACAO = 4  # palavras antes do termo


@dataclass(frozen=True)
class Frase:
    texto: str
    inicio: int  # posição no texto completo

    @property
    def pergunta(self) -> bool:
        return self.texto.rstrip().endswith("?")


@dataclass
class Mencao:
    termo: str
    rotulo: str
    gravidade: str
    expressao: str
    frase: str
    inicio: int  # posição no texto completo
    tempo_s: float | None = None


def sem_acento(s: str) -> str:
    """Minúsculas sem acento, com o mesmo comprimento (as posições continuam válidas)."""
    return "".join(unicodedata.normalize("NFD", c)[0] for c in unicodedata.normalize("NFC", s)).lower()


def normalizar(s: str) -> str:
    return " ".join(re.findall(r"\w+", sem_acento(s)))


def separar_frases(texto: str) -> list[Frase]:
    return [Frase(m.group().strip(), m.start() + len(m.group()) - len(m.group().lstrip()))
            for m in re.finditer(r"[^.?!\n]+[.?!]*", texto) if m.group().strip()]


def _padrao(variante: str) -> re.Pattern:
    return re.compile(r"\b" + r"\s+".join(map(re.escape, normalizar(variante).split())) + r"\b")


def _vocabulario(termos: dict) -> set[str]:
    """Palavras que podem aparecer numa lista de sintomas ("febre, tontura ou dor no peito")."""
    return LIGACAO | {p for t in termos.values() for v in t["variantes"] for p in normalizar(v).split()} - NEGACOES


def _negada(frase: str, ini: int, vocabulario: set[str]) -> bool:
    """Há negação pouco antes do termo, na mesma oração ("não sinto dor no peito")?

    Numa lista ("sem febre, tontura ou dor no peito") a negação do primeiro sintoma vale para os seguintes.
    """
    *anteriores, atual = [re.findall(r"\w+", o) for o in re.split(r"[,;:]|\bmas\b|\bporem\b", frase[:ini])]
    if NEGACOES & set(atual[-JANELA_NEGACAO:]):
        return True
    while anteriores and set(atual) <= vocabulario:
        atual = anteriores.pop()
        if not atual or atual[-1] not in vocabulario:  # "Não, tontura"; "não dormi bem, tontura"
            return False
        if NEGACOES & set(atual):
            return True
    return False


def encontrar(texto: str, termos: dict, saude: list[dict] = ()) -> list[Mencao]:
    """Menções afirmadas aos termos críticos.

    Perguntas não contam, a menos que a resposta comece com uma afirmação ("Sentiu tontura?" "Sim").
    `saude` são as entidades do Text Analytics for Health: se a Azure marcou a menção como negada, ela é descartada.
    """
    texto = unicodedata.normalize("NFC", texto)
    frases = separar_frases(texto)
    negadas = [(e["inicio"], e["inicio"] + len(e["texto"])) for e in saude if e.get("certeza") == "negative"]
    vocab, achadas = _vocabulario(termos), []
    for k, f in enumerate(frases):
        evidencia = f.texto
        if f.pergunta:
            resposta = normalizar(frases[k + 1].texto).split() if k + 1 < len(frases) else []
            if not resposta or resposta[0] not in AFIRMACOES:
                continue
            evidencia += " " + frases[k + 1].texto
        plano = sem_acento(f.texto)
        for nome, t in termos.items():
            for v in t["variantes"]:
                for m in _padrao(v).finditer(plano):
                    a, b = f.inicio + m.start(), f.inicio + m.end()
                    if _negada(plano, m.start(), vocab) or any(x < b and a < y for x, y in negadas):
                        continue
                    if any(o.termo == nome and o.inicio < b and a < o.inicio + len(o.expressao) for o in achadas):
                        continue  # a mesma menção já entrou por outra variante
                    achadas.append(Mencao(nome, t["rotulo"], t["gravidade"], texto[a:b], evidencia, a))
    return sorted(achadas, key=lambda m: m.inicio)


def localizar(mencoes: list[Mencao], trechos: list[Trecho]) -> None:
    """Preenche o horário de cada menção com os tempos por palavra da transcrição."""
    pos, faixas = 0, []
    for t in trechos:  # mesma montagem de `cloud.base.juntar`
        if s := t.texto.strip():
            faixas.append((pos, pos + len(s), t, s))
            pos += len(s) + 1
    for m in mencoes:
        for ini, fim, t, s in faixas:
            if not ini <= m.inicio < fim:
                continue
            alvo = normalizar(m.expressao).split()
            ditas = [normalizar(p.texto) for p in t.palavras]
            onde = [i for i in range(len(ditas)) if ditas[i:i + len(alvo)] == alvo]
            # Se a expressão se repete no trecho, usa a ocorrência de mesma ordem.
            ordem = len(_padrao(m.expressao).findall(sem_acento(s[:m.inicio - ini])))
            m.tempo_s = t.palavras[onde[min(ordem, len(onde) - 1)]].inicio_s if onde else t.inicio_s
