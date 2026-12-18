"""Sessão do painel: a simulação em andamento e o que dá para saber dela no instante atual. Sem Streamlit."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta

from monitoramento.fusion.alerts import PRIORIDADES, Alerta, Monitor
from monitoramento.fusion.events import Evento
from monitoramento.fusion.risk import Risco
from monitoramento.stream.monitor import ROTULO_NIVEL, ROTULO_PRIORIDADE, pontos
from monitoramento.stream.replay import reproduzir

ORIGENS = {"sinais_vitais": "Sinais vitais", "prescricao": "Prescrição", "movimentacao": "Movimentação",
           "video": "Vídeo", "audio": "Áudio"}
ANTES = timedelta(minutes=10)


class Sessao:
    """Começa em `desde`, já com o histórico de `inicio` até ali, e avança sob comando do painel."""

    def __init__(self, eventos: list[Evento], cfg: dict, rotulos: dict[str, str], inicio: datetime, fim: datetime,
                 desde: datetime, registrar: Callable[[dict], None] = lambda _: None):
        self.monitor = Monitor(cfg, rotulos, registrar)
        self.desde, self.fim = max(inicio, min(desde, fim)), fim
        self._replay = reproduzir(eventos, self.monitor, inicio, fim)
        self.momento = inicio
        while self.momento < self.desde:
            self._passo()
        if self.momento == inicio:
            self._passo()

    def _passo(self) -> list[Alerta]:
        inst = next(self._replay)
        self.momento = inst.momento
        return inst.alertas

    @property
    def terminou(self) -> bool:
        return self.momento >= self.fim

    def avancar(self, minutos: int, parar_no_critico: bool = False) -> list[Alerta]:
        """Alertas emitidos no trecho. Com `parar_no_critico`, interrompe no minuto do alerta."""
        novos: list[Alerta] = []
        for _ in range(minutos):
            if self.terminou:
                break
            novos += (agora := self._passo())
            if parar_no_critico and any(a.prioridade == "critica" for a in agora):
                break
        return novos

    def risco(self, paciente: str) -> Risco:
        return self.monitor.riscos.get(paciente) or Risco(0, "baixo")

    def ocorridos(self, paciente: str) -> list[Evento]:
        """Eventos já detectados, com o que se sabe deles agora."""
        return sorted((e.visto_em(self.momento) for e in self.monitor.eventos.get(paciente, [])), key=lambda e: e.inicio)

    def alertas(self, *, pendentes: bool) -> list[Alerta]:
        """Alertas desde o início da sessão. Pendentes: mais graves primeiro; atendidos: mais recentes primeiro."""
        lista = [a for a in self.monitor.alertas if a.momento >= self.desde and (a.estado != "reconhecido") == pendentes]
        lista.sort(key=lambda a: a.momento, reverse=True)
        return sorted(lista, key=lambda a: -PRIORIDADES.index(a.prioridade)) if pendentes else lista


def casos_criticos(eventos: list[Evento], cfg: dict, rotulos: dict[str, str], inicio: datetime,
                   fim: datetime) -> list[Alerta]:
    """Alertas críticos da internação inteira, só para o painel oferecer pontos de partida da demonstração."""
    m = Monitor(cfg, rotulos)
    for _ in reproduzir(eventos, m, inicio, fim):
        pass
    return [a for a in m.alertas if a.prioridade == "critica"]


def situacao(a: Alerta) -> str:
    """O que aconteceu com o alerta, em uma frase."""
    partes = []
    for h in a.historico:
        if h["acao"] == "escalado":
            partes.append(f"repassado a {h['para']} às {h['momento'][11:16]}")
        else:
            nota = f" ({h['nota']})" if h["nota"] else ""
            minutos = f"{h['resposta_min']:g}".replace(".", ",")
            partes.append(f"atendido por {h['responsavel']} às {h['momento'][11:16]}, em {minutos} min{nota}")
    return "; ".join(partes) or "aguardando resposta"


def _cel(s: str) -> str:
    return s.replace("|", "\\|").replace("\n", " ")


def relatorio_paciente(s: Sessao, paciente: str, rotulos: dict[str, str]) -> str:
    """Situação do paciente no instante da simulação, em Markdown."""
    r = s.risco(paciente)
    L = [f"# Relatório do paciente {paciente}", "",
         f"Situação em **{s.momento:%d/%m/%Y %H:%M}** (horário simulado). Uso acadêmico, sem valor clínico.", "",
         "## Risco atual", "", f"**{ROTULO_NIVEL[r.nivel].capitalize()}** ({pontos(r.pontos)} pontos)", ""]
    L += [f"- {ORIGENS[o]}: {pontos(p)} pontos" for o, p in r.fontes.items()]
    L += [f"- Combinação: {c.rotulo}" for c in r.combinacoes]
    alertas = [a for a in s.monitor.alertas if a.paciente_id == paciente]
    L += ["", "## Alertas", ""]
    if alertas:
        L += ["| Momento | Prioridade | Motivo | Conduta sugerida | Situação |", "|---|---|---|---|---|"]
        L += [f"| {a.momento:%d/%m %H:%M} | {ROTULO_PRIORIDADE[a.prioridade].capitalize()} | {_cel(a.titulo)} "
              f"| {_cel(a.conduta)} | {_cel(situacao(a))} |" for a in reversed(alertas)]
    else:
        L.append("Nenhum alerta até agora.")
    eventos = s.ocorridos(paciente)
    L += ["", "## Linha do tempo", ""]
    if eventos:
        L += ["| Início | Fonte | Evento | Gravidade | Evidência |", "|---|---|---|---|---|"]
        L += [f"| {e.inicio:%d/%m %H:%M} | {ORIGENS[e.origem]} | {rotulos.get(e.tipo, e.tipo)} "
              f"| {e.gravidade.replace('media', 'média')} | {_cel(e.descricao)} |" for e in reversed(eventos)]
    else:
        L.append("Nenhum evento até agora.")
    return "\n".join(L) + "\n"
