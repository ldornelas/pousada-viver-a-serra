"""Configuração dos testes: nunca usar a chave real do Gemini (sem internet e sem gastar cota)."""
import pytest


@pytest.fixture(autouse=True)
def sem_chave_gemini(monkeypatch):
    # load_dotenv() não sobrescreve variáveis que já existem, então o .env real é ignorado.
    monkeypatch.setenv("GEMINI_API_KEY", "coloque_sua_chave_aqui")
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
