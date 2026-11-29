"""Testes da calculadora de reservas (regras de preço da pousada)."""
import pytest

from api.calculadora import (
    ErroReserva,
    calcular_reserva,
    formatar_reais,
    normalizar_chale,
    resumo_texto,
)


def test_caminho_2_adultos_1_crianca_2_diarias():
    r = calcular_reserva("caminho", 2, 1, 2)
    assert (r.total, r.sinal, r.saldo) == (1000.0, 500.0, 500.0)
    assert r.valor_crianca == 100.0


def test_horizonte_casal_3_diarias():
    r = calcular_reserva("horizonte", 2, 0, 3)
    assert (r.total, r.sinal) == (1500.0, 750.0)


def test_um_adulto_sozinho_paga_por_pessoa():
    assert calcular_reserva("horizonte", 1, 0, 1).total == 250.0


def test_crianca_horizonte_meia():
    assert calcular_reserva("horizonte", 1, 1, 1).total == 375.0


def test_caminho_aceita_12_pessoas_em_3_unidades():
    assert calcular_reserva("caminho", 12, 0, 1).total == 2400.0


@pytest.mark.parametrize(
    "chale,adultos,criancas",
    [("caminho", 10, 3), ("horizonte", 5, 2), ("natureza", 7, 0)],
)
def test_capacidade_estourada(chale, adultos, criancas):
    with pytest.raises(ErroReserva, match="capacidade"):
        calcular_reserva(chale, adultos, criancas, 1)


@pytest.mark.parametrize("adultos,criancas,diarias", [(0, 2, 1), (2, -1, 1), (2, 0, 0)])
def test_entradas_invalidas(adultos, criancas, diarias):
    with pytest.raises(ErroReserva):
        calcular_reserva("natureza", adultos, criancas, diarias)


def test_chale_desconhecido():
    with pytest.raises(ErroReserva, match="Horizonte, Caminho ou Natureza"):
        calcular_reserva("Presidencial", 2, 0, 1)


@pytest.mark.parametrize(
    "nome", ["Chalé do Caminho", "HORIZONTE", " natureza ", "chale caminho", "Caminho"]
)
def test_nome_do_chale_flexivel(nome):
    assert normalizar_chale(nome) in {"horizonte", "caminho", "natureza"}


def test_formatar_reais():
    assert formatar_reais(1000) == "R$ 1.000,00"
    assert formatar_reais(62.5) == "R$ 62,50"
    assert formatar_reais(1234567.5) == "R$ 1.234.567,50"


def test_resumo_tem_total_sinal_e_whatsapp():
    texto = resumo_texto(calcular_reserva("caminho", 2, 1, 2))
    for trecho in [
        "Chalé Caminho",
        "R$ 1.000,00",
        "R$ 500,00",
        "https://wa.me/5535999469182",
        "Valor estimado",
    ]:
        assert trecho in texto
