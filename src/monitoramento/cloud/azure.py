"""Azure Speech to Text (transcrição) e Azure AI Language / Text Analytics (análise do texto)."""

from __future__ import annotations

import json
import threading
from pathlib import Path

from monitoramento.cloud.base import ErroNuvem, Palavra, Texto, Trecho
from monitoramento.config import Settings

TICKS = 1e7  # a Azure mede o tempo em unidades de 100 ns
LIMITE_CARACTERES = 5000  # o serviço aceita até 5.120 por documento


def ler_resultado(bruto: str) -> Trecho | None:
    """Converte o JSON detalhado de um resultado do Speech to Text."""
    r = json.loads(bruto)
    melhor = (r.get("NBest") or [{}])[0]
    texto = melhor.get("Display") or r.get("DisplayText") or ""
    if not texto.strip():
        return None
    ini, dur = r.get("Offset", 0), r.get("Duration", 0)
    return Trecho(texto=texto, inicio_s=ini / TICKS, fim_s=(ini + dur) / TICKS, confianca=melhor.get("Confidence"),
                  palavras=[Palavra(p["Word"], p["Offset"] / TICKS, (p["Offset"] + p["Duration"]) / TICKS)
                            for p in melhor.get("Words", [])])


def dividir(texto: str, limite: int = LIMITE_CARACTERES) -> list[tuple[int, str]]:
    """Divide textos longos em documentos, de preferência no fim de uma frase. Devolve (posição, parte)."""
    partes, i = [], 0
    while i < len(texto):
        fim = min(i + limite, len(texto))
        if fim < len(texto):
            corte = max(texto.rfind(s, i, fim) for s in (". ", "? ", "! "))
            corte = corte if corte > i else texto.rfind(" ", i, fim)
            fim = corte + 1 if corte > i else fim
        partes.append((i, texto[i:fim]))
        i = fim
    return partes


class AzureProvider:
    nome = "azure"

    def __init__(self, cfg: Settings):
        if faltam := cfg.missing_for_azure():
            raise ErroNuvem("Faltam no .env: " + ", ".join(faltam))
        self.cfg = cfg

    # Speech to Text ---------------------------------------------------------

    def _reconhecedor(self, wav: Path):
        import azure.cognitiveservices.speech as sdk

        sc = sdk.SpeechConfig(subscription=self.cfg.azure_speech_key, region=self.cfg.azure_speech_region)
        sc.speech_recognition_language = self.cfg.speech_language
        sc.output_format = sdk.OutputFormat.Detailed
        sc.request_word_level_timestamps()
        return sdk.SpeechRecognizer(speech_config=sc, audio_config=sdk.audio.AudioConfig(filename=str(wav)))

    def transcrever(self, wav: Path, espera_s: float = 600) -> list[Trecho]:
        from azure.cognitiveservices.speech import CancellationReason, ResultReason

        rec, trechos, erros, fim = self._reconhecedor(wav), [], [], threading.Event()

        def reconhecido(evt):
            # Uma exceção dentro do callback se perderia no SDK: guarda para relatar.
            try:
                if evt.result.reason == ResultReason.RecognizedSpeech and (t := ler_resultado(evt.result.json)):
                    trechos.append(t)
            except (KeyError, ValueError, TypeError) as e:
                erros.append(f"resposta inesperada ({type(e).__name__}: {e})")

        def cancelado(evt):
            d = evt.cancellation_details
            if d.reason == CancellationReason.Error:
                erros.append(f"{d.code.name}: {d.error_details}")
            fim.set()

        rec.recognized.connect(reconhecido)
        rec.canceled.connect(cancelado)
        rec.session_stopped.connect(lambda _: fim.set())
        rec.start_continuous_recognition_async().get()
        terminou = fim.wait(espera_s)
        rec.stop_continuous_recognition_async().get()
        if erros:
            raise ErroNuvem(f"Azure Speech: {erros[0]}")
        if not terminou:
            raise ErroNuvem(f"Azure Speech: sem resposta completa em {espera_s:.0f} s")
        return sorted(trechos, key=lambda t: t.inicio_s)

    # Text Analytics ---------------------------------------------------------

    def _cliente_texto(self):
        from azure.ai.textanalytics import TextAnalyticsClient
        from azure.core.credentials import AzureKeyCredential

        return TextAnalyticsClient(self.cfg.azure_language_endpoint, AzureKeyCredential(self.cfg.azure_language_key))

    def analisar_texto(self, texto: str) -> Texto:
        from azure.core.exceptions import AzureError

        partes = dividir(texto)
        # disable_service_logs: o serviço não guarda o texto, que seria dado de saúde.
        op = {"language": self.cfg.text_language, "disable_service_logs": True}

        def chamar(metodo):
            docs = []
            for _, p in partes:  # um documento por chamada: cada função tem um limite de lote diferente
                doc = list(metodo([p], **op))[0]
                if doc.is_error:
                    raise ErroNuvem(f"Azure Language: {doc.error.code}: {doc.error.message}")
                docs.append(doc)
            return docs

        def saude(docs, **kw):
            return cliente.begin_analyze_healthcare_entities(docs, **kw).result()

        try:
            cliente = self._cliente_texto()
            sentimentos = chamar(cliente.analyze_sentiment)
            chaves = chamar(cliente.extract_key_phrases)
            entidades = chamar(cliente.recognize_entities)
        except (AzureError, ValueError) as e:
            raise ErroNuvem(f"Azure Language: {getattr(e, 'message', None) or e}") from e

        escores = {k: round(sum(s.confidence_scores[k] * len(p) for s, (_, p) in zip(sentimentos, partes, strict=True))
                            / len(texto), 3) for k in ("positive", "neutral", "negative")}
        rotulos = {s.sentiment for s in sentimentos}
        res = Texto(
            sentimento=rotulos.pop() if len(rotulos) == 1 else "mixed", escores=escores,
            frases=[{"texto": f.text, "sentimento": f.sentiment,
                     "escores": {k: f.confidence_scores[k] for k in ("positive", "neutral", "negative")}}
                    for s in sentimentos for f in s.sentences],
            frases_chave=list(dict.fromkeys(k for d in chaves for k in d.key_phrases)),
            entidades=[{"texto": e.text, "categoria": e.category, "confianca": e.confidence_score}
                       for d in entidades for e in d.entities])
        # Complementar: se falhar (região ou plano sem suporte), a análise principal continua válida.
        try:
            res.saude = [{"texto": e.text, "categoria": str(getattr(e.category, "value", e.category)),
                          "certeza": e.assertion.certainty if e.assertion else None,
                          "inicio": e.offset + ini, "confianca": e.confidence_score}
                         for d, (ini, _) in zip(chamar(saude), partes, strict=True) for e in d.entities]
        except (AzureError, ErroNuvem) as e:
            res.avisos.append(f"Text Analytics for Health indisponível: {getattr(e, 'message', None) or e}")
        return res
