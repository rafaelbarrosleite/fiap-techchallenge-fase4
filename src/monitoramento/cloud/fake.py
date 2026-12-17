"""Provider simulado: roda sem internet e sem credenciais, sempre com a mesma resposta.

Não reconhece fala. A "transcrição" é o texto já conhecido da gravação (gabarito do protocolo ou um arquivo
`.txt` com o mesmo nome do áudio), e os tempos por palavra são estimados.
"""

from __future__ import annotations

import re
import wave
from pathlib import Path

import yaml

from monitoramento.cloud.base import ErroNuvem, Palavra, Texto, Trecho
from monitoramento.text.terms import normalizar, separar_frases

NEGATIVAS = {"cansaco", "exausto", "falta", "dor", "tontura", "pressao", "preocupado", "inchadas", "pior", "mal", "parar"}
POSITIVAS = {"bem", "bom", "otimo", "melhorou", "tranquila", "animado", "combinado", "melhor", "obrigado"}
VAZIAS = {"a", "o", "as", "os", "um", "uma", "de", "do", "da", "dos", "das", "e", "em", "no", "na", "nos", "nas",
          "que", "com", "por", "para", "se", "me", "ao", "esta", "estou", "foi", "fiquei", "senti", "sim", "nao",
          "mais", "muito", "bem", "como", "sem", "so", "mas", "doutor", "senhor", "ja", "la", "eu", "ele", "ela"}


def ler_texto(audio: Path, gravacoes: Path) -> str:
    """Texto conhecido da gravação: `<áudio>.txt` ou o gabarito do protocolo."""
    lado = audio.with_suffix(".txt")
    if lado.exists():
        return lado.read_text(encoding="utf-8")
    if gravacoes.exists():
        g = yaml.safe_load(gravacoes.read_text(encoding="utf-8"))
        for a in g["audio"]["gravacoes"]:
            if Path(a["arquivo"]).stem == audio.stem:
                return g["textos"][a["texto"]]
    raise ErroNuvem(f"O provider simulado não reconhece fala: crie {lado} com o texto falado ou use --provider azure.")


class FakeProvider:
    nome = "fake"

    def __init__(self, origem: Path | None = None, gravacoes: Path = Path("configs/gravacoes.yaml")):
        self.origem, self.gravacoes = origem, gravacoes

    def transcrever(self, wav: Path) -> list[Trecho]:
        texto = ler_texto(self.origem or wav, self.gravacoes)
        falas = [re.sub(r"^\s*(Médico|Médica|Paciente)\s*:\s*", "", ln).strip() for ln in texto.splitlines()]
        falas = [f for f in falas if f]
        with wave.open(str(wav)) as w:
            duracao = w.getnframes() / w.getframerate()
        total = sum(len(p) + 1 for f in falas for p in f.split()) or 1
        t, trechos = 0.0, []
        for f in falas:
            palavras = []
            for p in f.split():
                passo = duracao * (len(p) + 1) / total
                palavras.append(Palavra(normalizar(p), round(t, 3), round(t + passo, 3)))
                t += passo
            trechos.append(Trecho(f, palavras[0].inicio_s, palavras[-1].fim_s, None, palavras))
        return trechos

    def analisar_texto(self, texto: str) -> Texto:
        def pontuar(tokens: list[str]) -> tuple[str, dict]:
            n, p = sum(t in NEGATIVAS for t in tokens), sum(t in POSITIVAS for t in tokens)
            if "nao" in tokens[:1] and "muito" in tokens[:2]:  # "Não muito bem"
                n, p = n + p, 0
            esc = {"positive": round(p / (n + p + 1), 2), "negative": round(n / (n + p + 1), 2)}
            esc["neutral"] = round(1 - sum(esc.values()), 2)
            return "negative" if n > p else "positive" if p > n else "neutral", esc

        frases = [f.texto for f in separar_frases(texto)]
        analisadas = [(f, *pontuar(normalizar(f).split())) for f in frases]
        neg, pos = (sum(s == r for _, s, _ in analisadas) for r in ("negative", "positive"))
        total = max(neg + pos, 1)
        chaves: list[str] = []
        for f in frases:
            atual: list[str] = []
            for palavra in [*re.findall(r"\w+|[^\w\s]", f), "."]:
                if normalizar(palavra) in VAZIAS or not palavra.isalpha():
                    if len(atual) >= 2:
                        chaves.append(" ".join(atual[:3]))
                    atual = []
                else:
                    atual.append(palavra)
        return Texto(
            sentimento="negative" if neg > pos else "positive" if pos > neg else "neutral",
            escores={"positive": round(0.9 * pos / total, 2), "neutral": 0.1, "negative": round(0.9 * neg / total, 2)},
            frases=[{"texto": f, "sentimento": s, "escores": e} for f, s, e in analisadas],
            frases_chave=list(dict.fromkeys(chaves))[:10],
            avisos=["Resposta simulada: transcrição e sentimento não vieram da Azure."])
