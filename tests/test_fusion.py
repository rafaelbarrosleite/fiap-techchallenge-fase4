import json
from datetime import datetime, timedelta
from pathlib import Path

import pytest
import yaml

from monitoramento.fusion.alerts import Monitor, gravador
from monitoramento.fusion.events import Evento
from monitoramento.fusion.risk import calcular, validos
from monitoramento.fusion.sources import eventos_gravados
from monitoramento.stream.monitor import rotulos
from monitoramento.stream.replay import reproduzir

CFG = yaml.safe_load(Path("configs/fusao.yaml").read_text(encoding="utf-8"))
T0 = datetime(2026, 11, 3, 14)


def ev(tipo, origem="sinais_vitais", gravidade="alta", inicio=0, fim=10, detectado=None, paciente="P1", **kw):
    m = lambda x: T0 + timedelta(minutes=x)  # noqa: E731
    return Evento(paciente, origem, tipo, gravidade, m(inicio), m(fim), m(inicio + 2 if detectado is None else detectado),
                  f"descrição de {tipo}", **kw)


def rodar(eventos, minutos=60, registrar=lambda _: None):
    m = Monitor(CFG, rotulos(), registrar)
    instantes = list(reproduzir(eventos, m, T0, T0 + timedelta(minutes=minutos)))
    return m, instantes


def test_risco_soma_fontes_e_nao_repeticoes():
    uma = calcular([ev("spo2_baixa"), ev("fc_alta")], CFG)
    duas = calcular([ev("spo2_baixa"), ev("saida_leito_noturna", "movimentacao")], CFG)
    assert (uma.pontos, uma.nivel) == (3, "alto") and (duas.pontos, duas.nivel) == (6, "critico")
    assert calcular([], CFG).nivel == "baixo" and calcular([ev("sem_sinal", gravidade="baixa")], CFG).pontos == 0


def test_combinacao_exige_fontes_diferentes():
    juntos = calcular([ev("falta_de_ar", "audio", "media"), ev("spo2_baixa", gravidade="media")], CFG)
    assert [c.nome for c in juntos.combinacoes] == ["insuficiencia_respiratoria"] and juntos.nivel == "critico"
    # Dois sintomas da mesma consulta não confirmam um ao outro.
    assert calcular([ev("queda", "audio"), ev("tontura", "audio")], CFG).combinacoes == []


def test_validade_dos_eventos():
    e = ev("spo2_baixa")
    assert validos([e], T0 + timedelta(minutes=1), CFG) == []  # ainda não detectado
    assert validos([e], T0 + timedelta(minutes=70), CFG) and not validos([e], T0 + timedelta(minutes=71), CFG)


def test_alerta_unico_com_evidencias_das_duas_fontes():
    m, _ = rodar([ev("falta_de_ar", "audio", detectado=5), ev("spo2_baixa", inicio=3)])
    a, = m.alertas
    assert a.prioridade == "critica" and a.titulo == "Falta de ar com sinais vitais alterados"
    assert len(a.evidencias) == 2 and "Médico responsável" in a.destinatarios and "oxigenação" in a.conduta


def test_repeticao_agrupada_e_reaviso():
    m, _ = rodar([ev("fc_alta", inicio=i, fim=i + 5) for i in (0, 30, 60)], 90)
    assert len(m.alertas) == 1 and m.agrupados == 2
    m, _ = rodar([ev("fc_alta", inicio=i, fim=i + 5) for i in (0, 130)], 150)
    assert len(m.alertas) == 2


def test_agravamento_gera_novo_alerta_na_hora_certa():
    e = ev("spo2_baixa", fim=30, descricao_inicial="em 93%", agravado_em=T0 + timedelta(minutes=20))
    m, _ = rodar([e])
    assert [(a.prioridade, a.momento.minute) for a in m.alertas] == [("media", 2), ("alta", 20)]
    assert "em 93%" in m.alertas[0].evidencias[0]  # o valor final não aparece antes da hora


def test_gravidade_baixa_so_alerta_falha_de_sensor():
    m, _ = rodar([ev("combinacao_incomum", gravidade="baixa"), ev("sem_sinal", gravidade="baixa", paciente="P2")])
    assert [(a.paciente_id, a.prioridade) for a in m.alertas] == [("P2", "baixa")]


def test_pacientes_nao_se_misturam():
    m, _ = rodar([ev("falta_de_ar", "audio"), ev("spo2_baixa", paciente="P2")])
    assert {a.paciente_id for a in m.alertas} == {"P1", "P2"} and all(a.prioridade != "critica" for a in m.alertas)


def test_sem_informacao_do_futuro():
    """Os alertas emitidos até um instante não mudam com o que vem depois dele."""
    eventos = [ev("spo2_baixa", fim=40, descricao_inicial="x"), ev("falta_de_ar", "audio", inicio=10),
               ev("dose_acima_limite", "prescricao", inicio=25), ev("pas_baixa", inicio=35, fim=50)]
    inteiro, _ = rodar(eventos, 60)
    corte = T0 + timedelta(minutes=20)
    parcial, _ = rodar([e for e in eventos if e.detectado_em <= corte], 20)
    ver = lambda m: [(a.id, a.titulo, a.evidencias, a.risco) for a in m.alertas if a.momento <= corte]  # noqa: E731
    assert ver(inteiro) == ver(parcial) != []


def test_escalonamento_reconhecimento_e_registro(tmp_path):
    log = tmp_path / "logs/alertas.jsonl"
    criticos = [ev("falta_de_ar", "audio"), ev("spo2_baixa")]
    m, _ = rodar(criticos, 30, gravador(log))
    a, = m.alertas
    assert a.estado == "escalado" and a.historico[0]["para"] == "Médico de plantão"
    m.reconhecer(a.id, T0 + timedelta(minutes=32), "Enf. Ana", "oxigênio ofertado")
    assert a.estado == "reconhecido" and a.historico[-1]["resposta_min"] == 30
    assert [json.loads(x)["acao"] for x in log.read_text(encoding="utf-8").splitlines()] == ["alerta", "escalado", "reconhecido"]
    with pytest.raises(ValueError):
        m.reconhecer(a.id, T0, "x")
    with pytest.raises(KeyError):
        m.reconhecer("A9999", T0, "x")
    rapido = Monitor(CFG, rotulos())
    for inst in reproduzir(criticos, rapido, T0, T0 + timedelta(minutes=30)):
        for x in inst.alertas:
            rapido.reconhecer(x.id, inst.momento, "Enf. Ana")
    assert rapido.alertas[0].estado == "reconhecido" and len(rapido.alertas[0].historico) == 1


def test_replay_controla_a_velocidade():
    esperas = []
    list(reproduzir([], Monitor(CFG, {}), T0, T0 + timedelta(minutes=4), velocidade=600,
                    esperar_desde=T0 + timedelta(minutes=2), dormir=esperas.append))
    assert esperas == [0.1, 0.1, 0.1]


def test_gravacoes_viram_eventos_no_horario_do_cenario(tmp_path):
    def gravar(caminho, dados):
        (tmp_path / caminho).mkdir(parents=True)
        (tmp_path / caminho / "relatorio.json").write_text(json.dumps(dados), encoding="utf-8")
    item = {"tipo": "queda", "gravidade": "alta", "inicio_s": 5, "fim_s": 8, "descricao": "no chão"}
    gravar("artifacts/video/v", {"resumo": {"duracao_s": 20}, "desvios": [item]})
    gravar("artifacts/audio/a/fake", {"voz": {"duracao_s": 60}, "achados": [{**item, "tipo": "tontura"}]})
    gravar("artifacts/audio/a/azure", {"voz": {"duracao_s": 60}, "achados": [{**item, "tipo": "dor_no_peito"}]})
    cenario = [{"paciente": "P1", "momento": "2026-11-03 14:00", **x} for x in ({"video": "v"}, {"audio": "a"}, {"video": "z"})]
    (v, a), faltam = eventos_gravados(cenario, tmp_path)
    assert (v.origem, v.inicio, v.detectado_em) == ("video", T0 + timedelta(seconds=5), T0 + timedelta(seconds=20))
    assert a.tipo == "dor_no_peito" and faltam == ["z"]  # a resposta real da Azure tem preferência


def test_configuracao_so_usa_tipos_conhecidos():
    conhecidos = set(rotulos())
    for c in CFG["combinacoes"].values():
        assert {t for g in c["grupos"] for t in g} <= conhecidos
    assert set(CFG["condutas"]) <= conhecidos | set(CFG["combinacoes"]) | {"padrao", "risco_multimodal"}
    assert len({i.get("video") or i["audio"] for i in CFG["cenario"]}) == len(CFG["cenario"])
