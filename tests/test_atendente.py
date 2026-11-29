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


class _Resposta:
    def __init__(self, texto):
        self.text = texto


class _Embedding:
    values = [1.0, 0.0]


class _IndiceFalso:
    def buscar(self, vetor, k=4):
        return ["Estrutura e serviços oferecidos\n- Hidromassagem"]


def _cliente_com_modelos(modelos_que_falham):
    chamados = []

    class Modelos:
        def embed_content(self, **kw):
            class R:
                embeddings = [_Embedding()]
            return R()

        def generate_content(self, model, **kw):
            chamados.append(model)
            if model in modelos_que_falham:
                raise RuntimeError("503 alta demanda")
            return _Resposta(f"resposta do {model}")

    class Cliente:
        models = Modelos()

    return Cliente(), chamados


def test_usa_modelo_reserva_quando_o_principal_falha(monkeypatch):
    from api.atendente import responder

    monkeypatch.setenv("GEMINI_MODELO", "modelo-a, modelo-b")
    cliente, chamados = _cliente_com_modelos({"modelo-a"})
    texto, _ = responder("tem hidromassagem?", [], _IndiceFalso(), cliente)
    assert texto == "resposta do modelo-b"
    assert chamados == ["modelo-a", "modelo-b"]


def test_todos_os_modelos_falham_vira_indisponivel(monkeypatch):
    import pytest
    from api.atendente import AtendenteIndisponivel, responder

    monkeypatch.setenv("GEMINI_MODELO", "modelo-a,modelo-b")
    cliente, _ = _cliente_com_modelos({"modelo-a", "modelo-b"})
    with pytest.raises(AtendenteIndisponivel):
        responder("tem hidromassagem?", [], _IndiceFalso(), cliente)


def test_cliente_gemini_tem_limite_de_tempo():
    from api.main import criar_cliente_gemini

    cliente = criar_cliente_gemini(api_key="chave-falsa")
    assert 0 < cliente._api_client._http_options.timeout <= 30000


def test_erro_mostra_a_falha_de_cada_modelo(monkeypatch):
    import pytest
    from api.atendente import AtendenteIndisponivel, responder

    monkeypatch.setenv("GEMINI_MODELO", "modelo-a,modelo-b")
    cliente, _ = _cliente_com_modelos({"modelo-a", "modelo-b"})
    with pytest.raises(AtendenteIndisponivel) as erro:
        responder("tem hidromassagem?", [], _IndiceFalso(), cliente)
    assert "modelo-a" in str(erro.value) and "modelo-b" in str(erro.value)
