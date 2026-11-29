"""Testes das rotas /saude e /calcular da API."""
from fastapi.testclient import TestClient

from api.main import app

cliente = TestClient(app)


def test_saude():
    r = cliente.get("/saude")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_calcular_ok():
    r = cliente.post(
        "/calcular", json={"chale": "Caminho", "adultos": 2, "criancas": 1, "diarias": 2}
    )
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["total"] == 1000.0 and corpo["sinal_formatado"] == "R$ 500,00"
    assert "wa.me/5535999469182" in corpo["detalhamento"]


def test_calcular_capacidade_estourada_400():
    r = cliente.post(
        "/calcular", json={"chale": "horizonte", "adultos": 7, "criancas": 0, "diarias": 1}
    )
    assert r.status_code == 400 and "capacidade" in r.json()["detail"]
