"""Risco consolidado por paciente: soma das fontes com evento válido e combinações entre fontes."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta

from monitoramento.fusion.events import GRAVIDADES, Evento


@dataclass
class Combinacao:
    nome: str
    rotulo: str
    prioridade: str
    eventos: list[Evento]


@dataclass
class Risco:
    pontos: float
    nivel: str  # baixo, moderado, alto ou critico
    fontes: dict[str, float] = field(default_factory=dict)
    combinacoes: list[Combinacao] = field(default_factory=list)


def validos(eventos: list[Evento], t: datetime, cfg: dict) -> list[Evento]:
    """Eventos já detectados em `t` e ainda dentro da validade, com o que se sabia em `t`."""
    return [e.visto_em(t) for e in eventos if e.detectado_em <= t
            and t <= e.fim + timedelta(minutes=cfg["risco"]["validade_min"][e.origem])]


def _combinar(nome: str, regra: dict, ativos: list[Evento]) -> Combinacao | None:
    """Um evento por grupo, de fontes diferentes; em cada grupo, o mais grave e mais recente."""
    escolhidos: list[Evento] = []
    for grupo in sorted(regra["grupos"], key=lambda g: sum(e.tipo in g for e in ativos)):
        livres = [e for e in ativos if e.tipo in grupo and e.origem not in {x.origem for x in escolhidos}]
        if not livres:
            return None
        escolhidos.append(max(livres, key=lambda e: (GRAVIDADES.index(e.gravidade), e.detectado_em)))
    return Combinacao(nome, regra["rotulo"], regra["prioridade"], sorted(escolhidos, key=lambda e: e.inicio))


def calcular(ativos: list[Evento], cfg: dict) -> Risco:
    r = cfg["risco"]
    ativos = [e for e in ativos if e.tipo not in r["ignorar"]]
    fontes: dict[str, float] = {}
    for e in ativos:
        fontes[e.origem] = max(fontes.get(e.origem, 0), r["pontos"][e.gravidade] * r["peso_fonte"].get(e.origem, 1))
    combinacoes = [c for nome, regra in cfg["combinacoes"].items() if (c := _combinar(nome, regra, ativos))]
    pontos = sum(fontes.values()) + sum(cfg["combinacoes"][c.nome]["bonus"] for c in combinacoes)
    nivel = next((n for n in ("critico", "alto", "moderado") if pontos >= r["niveis"][n]), "baixo")
    if any(c.prioridade == "critica" for c in combinacoes):
        nivel = "critico"
    return Risco(pontos, nivel, fontes, combinacoes)
