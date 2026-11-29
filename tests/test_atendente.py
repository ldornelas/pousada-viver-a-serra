"""Testes do atendente e da rota /perguntar (sem internet: cliente falso)."""
from fastapi.testclient import TestClient

from api.atendente import ferramenta_calcular_reserva
from api.main import app


def test_ferramenta_calcula():
    r = ferramenta_calcular_reserva("Caminho", 2, 1, 2)
    assert r["ok"] and r["total"] == 1000.0 and "R$ 500,00" in r["resumo"]


def test_ferramenta_devolve_erro_sem_excecao():
    r = ferramenta_calcular_reserva("horizonte", 9, 0, 1)
    assert r["ok"] is False and "capacidade" in r["erro"]


def test_perguntar_sem_chave_ou_indice_503_e_calcular_continua():
    with TestClient(app) as c:
        app.state.cliente = None
        r = c.post("/perguntar", json={"mensagem": "aceita cachorro?"})
        assert r.status_code == 503 and "wa.me/5535999469182" in r.json()["detail"]
        r2 = c.post("/calcular", json={"chale": "natureza", "adultos": 2, "diarias": 1})
        assert r2.status_code == 200


def test_perguntar_erro_do_gemini_vira_503():
    class ClienteQuebrado:
        class models:
            @staticmethod
            def embed_content(**kw):
                raise RuntimeError("sem cota")

            @staticmethod
            def generate_content(**kw):
                raise RuntimeError("sem cota")

    with TestClient(app) as c:
        app.state.cliente = ClienteQuebrado()
        app.state.indice = object()  # nunca é usado: o embedding falha antes
        r = c.post("/perguntar", json={"mensagem": "tem hidromassagem?"})
        assert r.status_code == 503


def test_testes_nao_ligam_o_gemini_mesmo_com_chave_no_env():
    with TestClient(app) as c:
        assert c.get("/saude").json()["chat_disponivel"] is False
