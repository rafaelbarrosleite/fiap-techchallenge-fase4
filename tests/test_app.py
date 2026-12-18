from datetime import datetime, timedelta
from pathlib import Path

import pytest
import yaml
from streamlit.testing.v1 import AppTest

from monitoramento.anomaly import detect
from monitoramento.app.live import Sessao, casos_criticos, relatorio_paciente, situacao
from monitoramento.fusion.events import Evento
from monitoramento.stream.monitor import rotulos

CFG = yaml.safe_load(Path("configs/fusao.yaml").read_text(encoding="utf-8"))
T0 = datetime(2026, 11, 3, 14)
m = lambda x: T0 + timedelta(minutes=x)  # noqa: E731
EVENTOS = [Evento("P1", "sinais_vitais", "fc_alta", "media", m(1), m(5), m(3), "110 bpm"),
           Evento("P1", "sinais_vitais", "spo2_baixa", "alta", m(20), m(60), m(22), "chegou a 80%", descricao_inicial="em 89%"),
           Evento("P1", "audio", "falta_de_ar", "media", m(25), m(26), m(26), "“falta de ar” | trecho"),
           Evento("P1", "movimentacao", "saida_leito_noturna", "alta", m(90), m(95), m(91), "fora do leito")]


def sessao(desde=15, **kw):
    return Sessao(EVENTOS, CFG, rotulos(), T0, m(120), m(desde), **kw)


def test_comeca_no_ponto_pedido_com_historico():
    s = sessao()
    assert s.momento == m(15) and s.alertas(pendentes=True) == []
    assert [a.titulo for a in s.monitor.alertas] == ["Frequência cardíaca alta"]  # anterior ao início: fora da fila
    assert sessao(0).momento == T0 and sessao(-30).momento == T0


def test_avanca_e_para_no_critico():
    s = sessao()
    novos = s.avancar(60, parar_no_critico=True)
    assert s.momento == m(26) and [a.prioridade for a in novos] == ["alta", "critica"]
    assert [a.prioridade for a in s.alertas(pendentes=True)] == ["critica", "alta"]
    s.avancar(500)
    assert s.terminou and s.momento == m(120) and s.avancar(5) == []


def test_atender_muda_a_fila_e_a_situacao():
    s = sessao()
    critico = s.avancar(60, parar_no_critico=True)[-1]
    assert situacao(critico) == "aguardando resposta"
    s.avancar(12)
    s.monitor.reconhecer(critico.id, s.momento, "Enf. Ana", "oxigênio")
    assert critico not in s.alertas(pendentes=True) and s.alertas(pendentes=False) == [critico]
    assert situacao(critico) == ("repassado a Médico de plantão às 14:36; "
                                 "atendido por Enf. Ana às 14:38, em 12 min (oxigênio)")


def test_relatorio_do_paciente_nao_mostra_o_futuro():
    s = sessao()
    s.avancar(60, parar_no_critico=True)
    texto = relatorio_paciente(s, "P1", rotulos())
    assert "**Crítico**" in texto and "em 89%" in texto and "Falta de ar com sinais vitais alterados" in texto
    assert "80%" not in texto and "fora do leito" not in texto
    assert "\\| trecho" in texto  # não quebra a tabela
    assert "Nenhum alerta até agora" in relatorio_paciente(s, "P2", rotulos())


def test_casos_para_demonstracao():
    casos = casos_criticos(EVENTOS, CFG, rotulos(), T0, m(120))
    assert casos and casos[0].momento == m(26) and all(a.prioridade == "critica" for a in casos)


@pytest.fixture
def painel(monkeypatch, tmp_path):
    if not detect.SINAIS.exists():
        pytest.skip("sinais vitais não preparados (uv run prepare-data)")
    monkeypatch.setenv("LOG_DIR", str(tmp_path))
    at = AppTest.from_file(Path("src/monitoramento/app/ui.py").resolve(), default_timeout=60).run()
    assert not at.exception
    return at


def test_painel_alerta_e_resposta(painel, tmp_path):
    at = painel
    for _ in range(6):
        if any(a.prioridade == "critica" for a in at.session_state.sessao.alertas(pendentes=True)):
            break
        at.button(key="passo").click().run()
    critico = at.session_state.sessao.alertas(pendentes=True)[0]
    assert critico.prioridade == "critica"
    at.text_input(key=f"nota_{critico.id}").input("avaliado").run()
    at.button(key=f"atender_{critico.id}").click().run()
    assert not at.exception and critico.estado == "reconhecido"
    assert critico.historico[-1]["nota"] == "avaliado" and critico.historico[-1]["responsavel"] == "Enfermagem"
    assert '"acao": "reconhecido"' in (tmp_path / "alertas_painel.jsonl").read_text(encoding="utf-8")


def test_todas_as_paginas_abrem(painel):
    for pagina in painel.radio(key="pagina").options:
        painel.radio(key="pagina").set_value(pagina).run()
        assert not painel.exception, pagina
