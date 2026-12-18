from pathlib import Path

import pytest
import yaml

from monitoramento.cloud.base import Palavra, Trecho, juntar
from monitoramento.text.terms import encontrar, localizar

TERMOS = yaml.safe_load(Path("configs/audio.yaml").read_text(encoding="utf-8"))["termos_criticos"]


def nomes(texto, saude=()):
    return [m.termo for m in encontrar(texto, TERMOS, saude)]


@pytest.mark.parametrize(("texto", "esperado"), [
    ("Estou com FALTA DE AR e pressão no peito.", ["falta_de_ar", "dor_no_peito"]),
    ("Não sinto mais dor no peito.", []),
    ("Estou sem falta de ar.", []),
    ("Sem febre, tontura ou dor no peito.", []),
    ("Não tive febre, mas senti tontura.", ["tontura"]),
    ("Não, tontura eu tive ontem.", ["tontura"]),
    ("Não dormi bem, tontura a noite toda.", ["tontura"]),
    ("Não consigo respirar.", ["falta_de_ar"]),
    ("Sentiu falta de ar? Não, doutor.", []),
    ("Sentiu falta de ar? Senti, sim.", ["falta_de_ar"]),
    ("Sentiu falta de ar?", []),
    ("Não é só cansaço, é falta de ar.", ["cansaco", "falta_de_ar"]),
    ("A febre passou, a tontura não.", ["tontura"]),
    ("Não tenho febre, tenho falta de ar.", ["falta_de_ar"]),
    ("Falta de ar eu não tive.", []),
    ("Se tiver febre, me avise.", []),
    ("Ela se sente tonta.", ["tontura"]),
    ("Se eu ando, sinto falta de ar.", ["falta_de_ar"]),
    ("Meu vizinho teve febre.", []),
    ("Estou cansado de esperar.", []),
    ("Estou cansado de manhã.", ["cansaco"]),
    ("As pernas incham? Incham, sim.", ["inchaco", "inchaco"]),
    ("As pernas incham? Não incham.", []),
    ("Não tenho força nas pernas.", ["cansaco"]),
    ("Fiz um contorno na rua.", []),  # "tonto" não casa dentro de outra palavra
])
def test_negacao_e_perguntas(texto, esperado):
    assert nomes(texto) == esperado


def test_negacao_marcada_pela_azure():
    texto = "A tontura ficou para trás."
    assert nomes(texto) == ["tontura"]
    assert nomes(texto, [{"texto": "tontura", "inicio": 2, "certeza": "negative"}]) == []
    assert nomes(texto, [{"texto": "tontura", "inicio": 2, "certeza": "positive"}]) == ["tontura"]


def test_textos_do_protocolo():
    textos = yaml.safe_load(Path("configs/gravacoes.yaml").read_text(encoding="utf-8"))["textos"]
    sem_papel = {k: v.replace("Médico: ", "").replace("Paciente: ", "") for k, v in textos.items()}
    assert nomes(sem_papel["consulta_a"]) == []
    assert set(nomes(sem_papel["consulta_b"])) == {"cansaco", "falta_de_ar", "dor_no_peito", "tontura", "inchaco"}


def test_horario_da_mencao():
    def trecho(texto, t0):
        ps = texto.lower().strip(".").split()
        return Trecho(texto, t0, t0 + len(ps), 0.9, [Palavra(p, t0 + i, t0 + i + 1) for i, p in enumerate(ps)])

    trechos = [trecho("Bom dia doutor.", 0), trecho("Tive tontura ontem e tontura hoje.", 10)]
    mencoes = encontrar(juntar(trechos), TERMOS)
    localizar(mencoes, trechos)
    assert [m.tempo_s for m in mencoes] == [11, 14]
    trechos[1].palavras = []  # sem tempos por palavra: usa o início do trecho
    localizar(mencoes, trechos)
    assert [m.tempo_s for m in mencoes] == [10, 10]
