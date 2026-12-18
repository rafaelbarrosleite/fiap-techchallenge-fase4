"""O relatório não pode ficar com números ou caminhos antigos depois de uma nova avaliação."""

import json
import re
from pathlib import Path

import pytest

DOCS = Path("docs")
RELATORIO = (DOCS / "relatorio_tecnico.md").read_text(encoding="utf-8")


def ler(nome):
    return json.loads(Path("artifacts", nome).read_text(encoding="utf-8"))


def pct(v, casas=0):
    return f"{100 * v:.{casas}f}%".replace(".", ",")


@pytest.mark.parametrize("nome", ["relatorio_tecnico.md", "matriz_rastreabilidade.md"])
def test_links_locais_existem(nome):
    texto = (DOCS / nome).read_text(encoding="utf-8")
    for a, b in re.findall(r"\]\((?:<([^>]+)>|([^)\s]+))\)", texto):
        if not (alvo := a or b).startswith("http"):
            assert (DOCS / alvo).exists(), alvo


def test_codigo_e_testes_da_matriz_existem():
    texto = (DOCS / "matriz_rastreabilidade.md").read_text(encoding="utf-8")
    testes = "\n".join(p.read_text(encoding="utf-8") for p in Path("tests").glob("test_*.py"))
    for citado in set(re.findall(r"`([\w/]+\.py|test_\w+)`", texto)):
        if citado.startswith("test_"):
            assert Path("tests", citado).exists() or f"def {citado}(" in testes, citado
        else:
            assert Path("src/monitoramento", citado).exists(), citado


def test_numeros_da_avaliacao():
    av = ler("avaliacao/avaliacao.json")
    assert f"**{pct(av['audio']['wer'], 1)}** das palavras" in RELATORIO
    for g, linha in zip(av["audio"]["gravacoes"], ("A, voz normal", "A, voz cansada", "B, voz normal", "B, voz com falta"),
                        strict=True):
        achada = next(x for x in RELATORIO.splitlines() if x.startswith(f"| {linha}"))
        assert pct(g["wer"], 1) in achada and pct(g["negativo"]) in achada
    t = av["frases"]["teste"]
    assert f"| Versão final | {pct(t['precisao'])} | {pct(t['recall'])} |" in RELATORIO
    for grupo, trecho in (("queixa direta", "{certas} das {frases} queixas diretas"),
                          ("outro jeito de dizer", "{certas} das {frases} ditas de outro jeito")):
        assert trecho.format(**t["grupos"][grupo]) in RELATORIO
    tabela = RELATORIO.split("### 5.4")[1].split("## 6")[0]
    casos = [c for c in av["fusao"]["casos"] if c["esperado"] == "critica"]
    obtidas = re.findall(r"^\| [^|*]+ \| (\d+) \| (\d+%) \|$", tabela, re.M)
    assert obtidas == [(str(c["repeticoes"]), pct(c["taxa"])) for c in casos]
    controles = [c for c in av["fusao"]["casos"] if c["esperado"] != "critica"]
    assert f"| {sum(c['repeticoes'] for c in controles)} | **0%** |" in tabela and not any(c["criticos"] for c in controles)
    n = len(av["video"]["videos"])
    assert f"| Gravações analisadas | {n} de {n + len(av['video']['faltam'])} |" in RELATORIO


def test_numeros_das_anomalias_e_alertas():
    an, alertas = ler("anomalias/avaliacao.json"), ler("alertas/alertas.json")
    total = sum(an[k]["total"]["anomalias"] for k in ("prescricoes", "movimentacao"))
    assert f"{total} anomalias em internações simuladas" in RELATORIO
    criticos = [a for a in alertas if a["prioridade"] == "critica"]
    assert f"**{len(alertas)} alertas, {len(criticos)} deles críticos**" in RELATORIO
    exemplo = next(a for a in criticos if a["paciente_id"] == "P06" and a["momento"] == "2026-11-03 14:21:00")
    assert exemplo["risco"] == 13.5 and "89,8%" in exemplo["evidencias"][0]
