"""Configuração lida do ambiente (.env). Nenhum segredo é impresso ou registrado."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROVIDERS = ("azure", "fake")


@dataclass(frozen=True)
class Settings:
    cloud_provider: str
    azure_speech_key: str
    azure_speech_region: str
    azure_language_key: str
    azure_language_endpoint: str
    speech_language: str
    text_language: str
    log_dir: Path

    @property
    def speech_configured(self) -> bool:
        return bool(self.azure_speech_key and self.azure_speech_region)

    @property
    def language_configured(self) -> bool:
        return bool(self.azure_language_key and self.azure_language_endpoint)

    def missing_for_azure(self) -> list[str]:
        """Nomes das variáveis que faltam para usar o provider Azure."""
        required = {
            "AZURE_SPEECH_KEY": self.azure_speech_key,
            "AZURE_SPEECH_REGION": self.azure_speech_region,
            "AZURE_LANGUAGE_KEY": self.azure_language_key,
            "AZURE_LANGUAGE_ENDPOINT": self.azure_language_endpoint,
        }
        return [name for name, value in required.items() if not value]


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    """Monta as configurações. Sem `env`, lê o `.env` e as variáveis do processo."""
    if env is None:
        load_dotenv()
        env = os.environ

    def get(name: str, default: str = "") -> str:
        return env.get(name, default).strip()

    provider = get("CLOUD_PROVIDER", "fake").lower()
    if provider not in PROVIDERS:
        raise ValueError(f"CLOUD_PROVIDER inválido: {provider!r}. Use um de {PROVIDERS}.")

    return Settings(
        cloud_provider=provider,
        azure_speech_key=get("AZURE_SPEECH_KEY"),
        azure_speech_region=get("AZURE_SPEECH_REGION"),
        azure_language_key=get("AZURE_LANGUAGE_KEY"),
        azure_language_endpoint=get("AZURE_LANGUAGE_ENDPOINT"),
        speech_language=get("SPEECH_LANGUAGE", "pt-BR"),
        text_language=get("TEXT_LANGUAGE", "pt"),
        log_dir=Path(get("LOG_DIR", "logs")),
    )
