"""O provider Azure sem rede: SDK substituído por objetos com o mesmo formato."""

import json
from types import SimpleNamespace as NS

import pytest
from azure.cognitiveservices.speech import CancellationErrorCode, CancellationReason, ResultReason
from azure.core.exceptions import HttpResponseError

from monitoramento.cloud.azure import AzureProvider, dividir, ler_resultado
from monitoramento.cloud.base import ErroNuvem
from monitoramento.config import load_settings

SEGREDO = "chave-secreta"
CFG = load_settings({"CLOUD_PROVIDER": "azure", "AZURE_SPEECH_KEY": SEGREDO, "AZURE_SPEECH_REGION": "brazilsouth",
                     "AZURE_LANGUAGE_KEY": SEGREDO, "AZURE_LANGUAGE_ENDPOINT": "https://x.cognitiveservices.azure.com"})


def resultado(texto, inicio):
    ps = texto.lower().strip(".").split()
    return json.dumps({"RecognitionStatus": "Success", "Offset": inicio * 10**7, "Duration": len(ps) * 10**7,
                       "DisplayText": texto, "NBest": [{"Confidence": 0.9, "Lexical": " ".join(ps), "Display": texto,
                       "Words": [{"Word": p, "Offset": (inicio + i) * 10**7, "Duration": 10**7}
                                 for i, p in enumerate(ps)]}]})


class Reconhecedor:
    def __init__(self, resultados=(), erro=None):
        self.resultados, self.erro, self.ouvintes = resultados, erro, {}
        for nome in ("recognized", "canceled", "session_stopped"):
            setattr(self, nome, NS(connect=lambda f, n=nome: self.ouvintes.__setitem__(n, f)))

    def start_continuous_recognition_async(self):
        for r in self.resultados:
            self.ouvintes["recognized"](NS(result=NS(reason=ResultReason.RecognizedSpeech, json=r)))
        motivo = CancellationReason.Error if self.erro else CancellationReason.EndOfStream
        self.ouvintes["canceled"](NS(cancellation_details=NS(
            reason=motivo, code=CancellationErrorCode.AuthenticationFailure, error_details=self.erro or "")))
        return NS(get=lambda: None)

    def stop_continuous_recognition_async(self):
        return NS(get=lambda: None)


def test_le_resultado_detalhado():
    t = ler_resultado(resultado("Bom dia.", 2))
    assert (t.texto, t.inicio_s, t.fim_s, t.confianca) == ("Bom dia.", 2, 4, 0.9)
    assert [(p.texto, p.inicio_s) for p in t.palavras] == [("bom", 2), ("dia", 3)]
    assert ler_resultado('{"DisplayText": "", "Offset": 0, "Duration": 0}') is None


def test_transcreve_em_ordem(monkeypatch, tmp_path):
    p = AzureProvider(CFG)
    monkeypatch.setattr(p, "_reconhecedor", lambda _: Reconhecedor([resultado("Dois.", 5), resultado("Um.", 0)]))
    assert [t.texto for t in p.transcrever(tmp_path)] == ["Um.", "Dois."]


def test_erros_da_transcricao(monkeypatch, tmp_path):
    p = AzureProvider(CFG)
    monkeypatch.setattr(p, "_reconhecedor", lambda _: Reconhecedor(erro="401"))
    with pytest.raises(ErroNuvem, match="AuthenticationFailure: 401"):
        p.transcrever(tmp_path)
    monkeypatch.setattr(p, "_reconhecedor", lambda _: Reconhecedor(["{}x"]))
    with pytest.raises(ErroNuvem, match="resposta inesperada"):
        p.transcrever(tmp_path)


def test_credenciais_ausentes():
    with pytest.raises(ErroNuvem, match="AZURE_SPEECH_KEY"):
        AzureProvider(load_settings({"CLOUD_PROVIDER": "azure"}))


class ClienteTexto:
    def __init__(self, saude_ok=True, principal_ok=True):
        self.saude_ok, self.principal_ok, self.opcoes = saude_ok, principal_ok, []

    def analyze_sentiment(self, docs, **kw):
        self.opcoes.append(kw)
        if not self.principal_ok:
            return [NS(is_error=True, error=NS(code="InvalidDocument", message="vazio"))]
        esc = {"positive": 0.1, "neutral": 0.1, "negative": 0.8}
        return [NS(is_error=False, sentiment="negative", confidence_scores=esc,
                   sentences=[NS(text=docs[0], sentiment="negative", confidence_scores=esc)])]

    def extract_key_phrases(self, docs, **kw):
        return [NS(is_error=False, key_phrases=["falta de ar"])]

    def recognize_entities(self, docs, **kw):
        return [NS(is_error=False, entities=[NS(text="hoje", category="DateTime", confidence_score=0.8)])]

    def begin_analyze_healthcare_entities(self, docs, **kw):
        if not self.saude_ok:
            raise HttpResponseError("não disponível na região")
        e = NS(text="falta de ar", category="SymptomOrSign", offset=4, confidence_score=0.9,
               assertion=NS(certainty="negative"))
        return NS(result=lambda: iter([NS(is_error=False, entities=[e])]))


def test_analisa_texto(monkeypatch):
    p, c = AzureProvider(CFG), ClienteTexto()
    monkeypatch.setattr(p, "_cliente_texto", lambda: c)
    r = p.analisar_texto("Sem falta de ar.")
    assert r.sentimento == "negative" and r.escores["negative"] == 0.8
    assert r.frases_chave == ["falta de ar"] and r.entidades[0]["categoria"] == "DateTime"
    assert r.saude == [{"texto": "falta de ar", "categoria": "SymptomOrSign", "certeza": "negative", "inicio": 4,
                        "confianca": 0.9}]
    assert c.opcoes[0] == {"language": "pt", "disable_service_logs": True}


def test_saude_e_opcional_mas_o_resto_nao(monkeypatch):
    p = AzureProvider(CFG)
    monkeypatch.setattr(p, "_cliente_texto", lambda: ClienteTexto(saude_ok=False))
    r = p.analisar_texto("Oi.")
    assert r.saude == [] and "não disponível na região" in r.avisos[0]
    monkeypatch.setattr(p, "_cliente_texto", lambda: ClienteTexto(principal_ok=False))
    with pytest.raises(ErroNuvem, match="InvalidDocument"):
        p.analisar_texto("Oi.")


def test_divide_texto_longo_sem_perder_nada():
    texto = "Uma frase qualquer. " * 600
    partes = dividir(texto)
    assert "".join(p for _, p in partes) == texto
    assert all(len(p) <= 5000 and texto[i:i + len(p)] == p for i, p in partes)
    assert partes[0][1].endswith(".")
    assert "".join(p for _, p in dividir("x" * 12000)) == "x" * 12000
