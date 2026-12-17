"""Alterações vocais: combina indicadores acústicos, de preferência contra a voz normal da mesma pessoa."""

from __future__ import annotations

from dataclasses import asdict, dataclass

ROTULOS = {
    "taxa_fala": ("Ritmo da fala", "palavras/min"),
    "taxa_articulacao": ("Ritmo sem contar pausas", "palavras/min"),
    "palavras_por_grupo": ("Palavras entre pausas", ""),
    "pausas_por_min": ("Pausas por minuto", ""),
    "pausa_media_s": ("Duração média das pausas", "s"),
    "proporcao_pausas": ("Fração do tempo em pausa", ""),
    "respiracoes_por_min": ("Respirações audíveis por minuto", ""),
    "nivel_db": ("Nível da voz", "dB"),
    "tom_mediano_hz": ("Tom mediano", "Hz"),
    "variacao_tom_st": ("Variação do tom", "semitons"),
}


@dataclass(frozen=True)
class Achado:
    """Algo a avaliar pela equipe. Mesmo formato para voz, termos críticos e sentimento."""
    tipo: str
    origem: str  # voz ou texto
    gravidade: str
    inicio_s: float
    fim_s: float
    descricao: str

    def como_dict(self) -> dict:
        return asdict(self)


def _num(v: float) -> str:
    return (f"{v:.2f}" if abs(v) < 1 else f"{v:.1f}").replace(".", ",")


def _passou(valor: float, ref: float | None, regra: dict) -> bool:
    for op, limite in regra.items():
        if op.startswith("razao"):
            medida = valor / ref if ref else None
        elif op.startswith("dif"):
            medida = valor - ref
        else:
            medida = valor
        if medida is not None and (medida <= limite if op.endswith("max") else medida >= limite):
            return True
    return False


def detectar(medidas: dict, cfg_alteracoes: dict, referencia: dict | None = None) -> list[Achado]:
    achados = []
    for tipo, regra in cfg_alteracoes.items():
        indicadores = {}
        for nome, limite in regra["relativos" if referencia else "absolutos"].items():
            valor, ref = medidas.get(nome), referencia.get(nome) if referencia else None
            if valor is None or (referencia and ref is None) or not _passou(valor, ref, limite):
                continue
            rotulo, unidade = ROTULOS[nome]
            texto = f"{rotulo.lower()} {_num(valor)} {unidade}".strip()
            indicadores[nome] = texto + (f" (normal: {_num(ref)})" if referencia else "")
        if len(indicadores) >= regra["minimo"] and regra.get("obrigatorio", next(iter(indicadores))) in indicadores:
            achados.append(Achado(tipo, "voz", regra["gravidade"], 0.0, medidas["duracao_s"],
                                  "; ".join(indicadores.values())))
    return achados
