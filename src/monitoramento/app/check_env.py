"""Mostra o que está configurado no ambiente, sem revelar chaves."""

from __future__ import annotations

from monitoramento import __version__
from monitoramento.config import Settings, load_settings


def report(settings: Settings) -> tuple[list[str], bool]:
    """Devolve as linhas do relatório e se o ambiente está pronto para o provider escolhido."""

    def mark(ok: bool) -> str:
        return "configurado" if ok else "não configurado"

    lines = [
        f"monitoramento {__version__}",
        f"Provider de nuvem: {settings.cloud_provider}",
        f"Azure Speech:      {mark(settings.speech_configured)}",
        f"Azure Language:    {mark(settings.language_configured)}",
        f"Idiomas:           fala {settings.speech_language}, texto {settings.text_language}",
    ]
    missing = settings.missing_for_azure() if settings.cloud_provider == "azure" else []
    if missing:
        lines.append("Faltam no .env: " + ", ".join(missing))
    elif settings.cloud_provider == "fake":
        lines.append("Modo offline: as chamadas à Azure são simuladas.")
    return lines, not missing


def main() -> int:
    lines, ok = report(load_settings())
    print("\n".join(lines))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
