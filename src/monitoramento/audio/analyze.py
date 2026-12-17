"""`uv run analyze-audio <arquivo>`: transcrição, termos críticos, sentimento e alterações vocais de uma consulta."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import wave
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path

import yaml

from monitoramento.audio import acoustics, report
from monitoramento.audio.voice_changes import Achado, detectar
from monitoramento.cloud.azure import AzureProvider
from monitoramento.cloud.base import ErroNuvem, Provider, Texto, Trecho, de_dict, juntar, para_dict
from monitoramento.cloud.fake import FakeProvider
from monitoramento.config import PROVIDERS, Settings, load_settings
from monitoramento.data.download import sha256_arquivo
from monitoramento.text.terms import encontrar, localizar

SAIDA = Path("artifacts/audio")
WAVS = Path("data/processed/audio")


def criar_provider(nome: str, settings: Settings, audio: Path) -> Provider:
    return AzureProvider(settings) if nome == "azure" else FakeProvider(audio)


def _formato_azure(audio: Path) -> bool:
    try:
        with wave.open(str(audio)) as w:
            return (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (acoustics.TAXA, 1, 2)
    except (wave.Error, EOFError):
        return False


def converter(audio: Path, pasta: Path = WAVS) -> Path:
    """WAV PCM de 16 bits, mono, 16 kHz. Também extrai o áudio de vídeos."""
    if _formato_azure(audio):
        return audio
    if not shutil.which("ffmpeg"):
        raise ValueError("para converter este formato é preciso instalar o ffmpeg")
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / f"{audio.stem}.wav"
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(audio), "-vn", "-ac", "1",
                        "-ar", str(acoustics.TAXA), "-c:a", "pcm_s16le", str(destino)], capture_output=True, text=True)
    if r.returncode:
        raise ValueError("o ffmpeg não conseguiu ler o áudio: " + (r.stderr.strip().splitlines() or ["sem detalhes"])[-1])
    return destino


def consultar_nuvem(audio: Path, wav: Path, nome: str, settings: Settings, pasta: Path, refazer: bool = False,
                    criar: Callable[[str, Settings, Path], Provider] = criar_provider) -> tuple[list[Trecho], Texto]:
    """Transcreve e analisa o texto. A resposta da Azure fica salva e só é pedida de novo se o áudio mudar."""
    chave = {"provider": nome, "sha256_audio": sha256_arquivo(audio), "idioma_fala": settings.speech_language,
             "idioma_texto": settings.text_language}
    salvo = pasta / "resposta_azure.json"
    if nome == "azure" and salvo.exists() and not refazer:
        d = json.loads(salvo.read_text(encoding="utf-8"))
        if {k: d.get(k) for k in chave} == chave:
            return de_dict(d)
    provider = criar(nome, settings, audio)
    trechos = provider.transcrever(wav)
    if not juntar(trechos):
        raise ErroNuvem("nenhuma fala reconhecida no áudio")
    texto = provider.analisar_texto(juntar(trechos))
    if nome == "azure":
        pasta.mkdir(parents=True, exist_ok=True)
        salvo.write_text(json.dumps({**chave, **para_dict(trechos, texto)}, indent=2, ensure_ascii=False) + "\n",
                         encoding="utf-8")
    return trechos, texto


def referencia_do_protocolo(audio: Path) -> Path | None:
    """`consulta_a_cansaco.wav` é comparado com `consulta_a_normal.*`, se existir na mesma pasta."""
    base = audio.stem.rpartition("_")[0]
    if not base or audio.stem.endswith("_normal"):
        return None
    candidatos = sorted(p for p in audio.parent.glob(f"{base}_normal.*") if p.suffix != ".txt")
    return candidatos[0] if candidatos else None


def analisar(audio: Path, cfg: dict, settings: Settings, *, provider: str | None = None, referencia: Path | None = None,
             saida: Path = SAIDA, wavs: Path = WAVS, refazer: bool = False, criar=criar_provider) -> dict:
    """Analisa uma gravação e grava as saídas em `saida/<áudio>/<provider>/`. Devolve o relatório."""
    nome = provider or settings.cloud_provider

    def ouvir(arq: Path):
        if not arq.exists():
            raise ValueError(f"{arq} não existe")
        wav = converter(arq, wavs)
        trechos, texto = consultar_nuvem(arq, wav, nome, settings, saida / arq.stem / nome, refazer, criar)
        return trechos, texto, acoustics.medir(wav, len(juntar(trechos).split()), cfg["voz"])

    trechos, texto, voz = ouvir(audio)
    ref = ouvir(referencia)[2].medidas if referencia else None

    mencoes = encontrar(juntar(trechos), cfg["termos_criticos"], texto.saude)
    localizar(mencoes, trechos)
    achados = detectar(voz.medidas, cfg["alteracoes"], ref)
    achados += [Achado(m.termo, "texto", m.gravidade, round(m.tempo_s, 2), round(m.tempo_s, 2),
                       f"“{m.expressao}” em: {m.frase}") for m in mencoes]
    s = cfg["sentimento"]
    # Vale a pontuação, não o rótulo: a Azure marca "mixed" sempre que há frases positivas e negativas.
    if texto.escores["negative"] >= s["negativo_min"]:
        achados.append(Achado("sentimento_negativo", "texto", s["gravidade"], 0.0, voz.medidas["duracao_s"],
                              f"sentimento predominantemente negativo ({texto.escores['negative']:.0%})"))

    pasta = saida / audio.stem / nome
    pasta.mkdir(parents=True, exist_ok=True)
    confiancas = [t.confianca for t in trechos if t.confianca is not None]
    rel = {"audio": audio.name, "sha256": sha256_arquivo(audio), "provider": nome,
           "referencia": referencia.name if referencia else None,
           "confianca_transcricao": round(sum(confiancas) / len(confiancas), 3) if confiancas else None,
           "voz": voz.medidas, "voz_referencia": ref, "achados": [a.como_dict() for a in achados],
           "respiracoes": voz.respiracoes, "transcricao": [asdict(t) for t in trechos], "texto": asdict(texto)}
    report.grafico(voz, mencoes, pasta)
    report.gravar(rel, cfg["termos_criticos"], pasta)
    return rel


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("audios", nargs="+", type=Path, help="WAV, outro formato de áudio ou um vídeo")
    ap.add_argument("--provider", choices=PROVIDERS, help="padrão: CLOUD_PROVIDER do .env")
    ap.add_argument("--referencia", type=Path, help="gravação com a voz normal da mesma pessoa")
    ap.add_argument("--config", type=Path, default=Path("configs/audio.yaml"))
    ap.add_argument("--saida", type=Path, default=SAIDA)
    ap.add_argument("--refazer", action="store_true", help="ignora a resposta salva e chama a Azure de novo")
    args = ap.parse_args(argv)
    cfg, settings = yaml.safe_load(args.config.read_text(encoding="utf-8")), load_settings()

    for audio in args.audios:
        try:
            rel = analisar(audio, cfg, settings, provider=args.provider, saida=args.saida, refazer=args.refazer,
                           referencia=args.referencia or referencia_do_protocolo(audio))
        except (ErroNuvem, ValueError) as e:
            raise SystemExit(f"{audio.name}: {e}") from e
        simulado = " (transcrição SIMULADA)" if rel["provider"] == "fake" else ""
        print(f"{audio.name} [{rel['provider']}]{simulado}: {len(rel['achados'])} achado(s)")
        for a in rel["achados"]:
            print(f"  {a['inicio_s']:6.1f} s  {a['tipo']} [{a['gravidade']}]  {a['descricao']}")
        print(f"  Relatório: {args.saida / audio.stem / rel['provider'] / 'relatorio.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
