import pytest

from monitoramento.app.check_env import report
from monitoramento.config import load_settings

AZURE_ENV = {
    "CLOUD_PROVIDER": "azure",
    "AZURE_SPEECH_KEY": "chave-speech-de-teste",
    "AZURE_SPEECH_REGION": "brazilsouth",
    "AZURE_LANGUAGE_KEY": "chave-language-de-teste",
    "AZURE_LANGUAGE_ENDPOINT": "https://exemplo.cognitiveservices.azure.com/",
}


def test_padrao_e_provider_fake_e_pt_br():
    settings = load_settings({})
    assert settings.cloud_provider == "fake"
    assert settings.speech_language == "pt-BR"
    assert settings.text_language == "pt"
    assert not settings.speech_configured
    assert not settings.language_configured


def test_azure_completo_nao_tem_pendencias():
    settings = load_settings(AZURE_ENV)
    assert settings.speech_configured and settings.language_configured
    assert settings.missing_for_azure() == []
    _, ok = report(settings)
    assert ok


def test_azure_incompleto_lista_o_que_falta():
    env = {**AZURE_ENV, "AZURE_SPEECH_KEY": "  ", "AZURE_LANGUAGE_ENDPOINT": ""}
    settings = load_settings(env)
    assert settings.missing_for_azure() == ["AZURE_SPEECH_KEY", "AZURE_LANGUAGE_ENDPOINT"]
    lines, ok = report(settings)
    assert not ok
    assert any("AZURE_SPEECH_KEY" in line for line in lines)


def test_provider_invalido_gera_erro():
    with pytest.raises(ValueError):
        load_settings({"CLOUD_PROVIDER": "aws"})


def test_relatorio_nunca_mostra_chaves():
    lines, _ = report(load_settings(AZURE_ENV))
    texto = "\n".join(lines)
    assert "chave-speech-de-teste" not in texto
    assert "chave-language-de-teste" not in texto


def test_fake_esta_pronto_sem_credenciais():
    _, ok = report(load_settings({"CLOUD_PROVIDER": "fake"}))
    assert ok
