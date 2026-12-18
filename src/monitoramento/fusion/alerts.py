"""Motor de alertas: decide quando avisar a equipe, com evidência, conduta, resposta e repasse."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

from monitoramento.fusion.events import Evento
from monitoramento.fusion.risk import Risco, calcular, validos

PRIORIDADES = ("baixa", "media", "alta", "critica")


@dataclass
class Alerta:
    id: str
    paciente_id: str
    momento: datetime
    prioridade: str
    titulo: str
    motivos: list[str]  # tipos de evento ou combinações
    evidencias: list[str]
    conduta: str
    destinatarios: list[str]
    risco: float
    nivel: str
    estado: str = "aberto"  # aberto, escalado ou reconhecido
    historico: list[dict] = field(default_factory=list)

    def como_dict(self) -> dict:
        return {**asdict(self), "momento": self.momento.isoformat(sep=" ")}


def gravador(caminho: Path) -> Callable[[dict], None]:
    """Registro de auditoria: uma linha JSON por ação, só com acréscimos."""
    def gravar(registro: dict) -> None:
        caminho.parent.mkdir(parents=True, exist_ok=True)
        with caminho.open("a", encoding="utf-8") as f:
            f.write(json.dumps(registro, ensure_ascii=False) + "\n")
    return gravar


class Monitor:
    """Estado de todos os pacientes. `avancar` recebe o relógio; nada depois de `t` influencia a decisão."""

    def __init__(self, cfg: dict, rotulos: dict[str, str], registrar: Callable[[dict], None] = lambda _: None):
        self.cfg, self.rotulos, self.registrar = cfg, rotulos, registrar
        self.eventos: dict[str, list[Evento]] = {}
        self.riscos: dict[str, Risco] = {}
        self.alertas: list[Alerta] = []
        self.agrupados = 0  # eventos que não viraram alerta novo por repetirem um motivo recente
        self._avisados: dict[tuple[str, str], tuple[datetime, str]] = {}
        self._vistos: dict[tuple[str, int], str] = {}

    def receber(self, e: Evento) -> None:
        self.eventos.setdefault(e.paciente_id, []).append(e)

    def _novo(self, paciente: str, motivo: str, prioridade: str, t: datetime) -> bool:
        """O motivo merece um alerta agora? Só se for inédito, antigo ou mais grave que o último."""
        ultimo = self._avisados.get((paciente, motivo))
        repetir = timedelta(minutes=self.cfg["alertas"]["repetir_apos_min"][prioridade])
        if ultimo and t - ultimo[0] < repetir and PRIORIDADES.index(prioridade) <= PRIORIDADES.index(ultimo[1]):
            return False
        self._avisados[(paciente, motivo)] = (t, prioridade)
        return True

    def avancar(self, t: datetime) -> list[Alerta]:
        """Atualiza o risco de cada paciente em `t` e devolve os alertas emitidos agora."""
        emitidos = [a for p in sorted(self.eventos) if (a := self._avaliar(p, t))]
        self._escalar(t)
        return emitidos

    def _avaliar(self, paciente: str, t: datetime) -> Alerta | None:
        lista = self.eventos[paciente]
        ativos = validos(lista, t, self.cfg)
        risco = calcular(ativos, self.cfg)
        anterior = self.riscos.get(paciente)
        self.riscos[paciente] = risco

        motivos: list[tuple[str, str, list[Evento]]] = []  # (prioridade, motivo, evidências)
        for k, e in enumerate(lista):
            if e.detectado_em > t:
                continue
            visto = e.visto_em(t)
            if self._vistos.get((paciente, k)) in (visto.gravidade, "alta"):
                continue  # já tratado, e não se agravou
            self._vistos[(paciente, k)] = visto.gravidade
            # Gravidade baixa fica só no painel, exceto falha de sensor, que deixa o paciente sem vigilância.
            if visto.gravidade == "baixa" and e.tipo != "sem_sinal":
                continue
            if self._novo(paciente, e.tipo, visto.gravidade, t):
                motivos.append((visto.gravidade, e.tipo, [visto]))
            else:
                self.agrupados += 1
        for c in risco.combinacoes:
            if c.nome not in {x.nome for x in (anterior.combinacoes if anterior else [])} and \
                    self._novo(paciente, c.nome, c.prioridade, t):
                motivos.append((c.prioridade, c.nome, c.eventos))
        critico = risco.nivel == "critico" and (anterior is None or anterior.nivel != "critico")
        if critico and not any(c.prioridade == "critica" for c in risco.combinacoes) and self._novo(paciente, "risco_multimodal", "critica", t):
            piores = {o: max((e for e in ativos if e.origem == o and e.tipo not in self.cfg["risco"]["ignorar"]),
                             key=lambda e: self.cfg["risco"]["pontos"][e.gravidade]) for o in risco.fontes}
            motivos.append(("critica", "risco_multimodal", list(piores.values())))
        return self._emitir(paciente, t, risco, motivos) if motivos else None

    def _emitir(self, paciente: str, t: datetime, risco: Risco, motivos: list) -> Alerta:
        """Um único alerta por paciente e instante, com todos os motivos; o mais grave dá o título."""
        motivos.sort(key=lambda m: -PRIORIDADES.index(m[0]))
        prioridade, principal, _ = motivos[0]
        ca, condutas = self.cfg["alertas"], self.cfg["condutas"]
        titulo = (self.cfg["combinacoes"][principal]["rotulo"] if principal in self.cfg["combinacoes"] else
                  "Risco crítico em mais de uma fonte" if principal == "risco_multimodal" else
                  self.rotulos.get(principal, principal))
        evidencias = dict.fromkeys(f"{e.inicio:%d/%m %H:%M} [{e.origem}] {self.rotulos.get(e.tipo, e.tipo)}: {e.descricao}"
                                   for _, _, es in motivos for e in es)
        a = Alerta(f"A{len(self.alertas) + 1:04d}", paciente, t, prioridade, titulo, [m[1] for m in motivos],
                   list(evidencias), condutas.get(principal, condutas["padrao"]), ca["destinatarios"][prioridade],
                   risco.pontos, risco.nivel)
        self.alertas.append(a)
        self.registrar({"acao": "alerta", **a.como_dict()})
        return a

    def _mudar(self, a: Alerta, acao: str, estado: str, t: datetime, **extra) -> None:
        a.estado = estado
        registro = {"acao": acao, "id": a.id, "paciente_id": a.paciente_id, "momento": t.isoformat(sep=" "), **extra}
        a.historico.append(registro)
        self.registrar(registro)

    def _escalar(self, t: datetime) -> None:
        espera = timedelta(minutes=self.cfg["alertas"]["escalar_apos_min"])
        for a in self.alertas:
            if a.estado == "aberto" and a.prioridade == "critica" and t - a.momento >= espera:
                self._mudar(a, "escalado", "escalado", t, para=self.cfg["alertas"]["escalar_para"])

    def reconhecer(self, id_alerta: str, t: datetime, responsavel: str, nota: str = "") -> Alerta:
        """A equipe assume o alerta: registra quem, quando e em quanto tempo."""
        a = next((x for x in self.alertas if x.id == id_alerta), None)
        if a is None:
            raise KeyError(f"Alerta {id_alerta} não existe")
        if a.estado == "reconhecido":
            raise ValueError(f"Alerta {id_alerta} já foi reconhecido")
        self._mudar(a, "reconhecido", "reconhecido", t, responsavel=responsavel, nota=nota,
                    resposta_min=round((t - a.momento).total_seconds() / 60, 1))
        return a
