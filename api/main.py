"""API da Pousada Viver a Serra (FastAPI).

Rode com:  uvicorn api.main:app --reload
Documentação interativa em http://localhost:8000/docs
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from api.calculadora import ErroReserva, calcular_reserva, formatar_reais, resumo_texto

app = FastAPI(title="Atendente — Pousada Viver a Serra")


class PedidoCalculo(BaseModel):
    chale: str
    adultos: int
    criancas: int = 0
    diarias: int


class RespostaCalculo(BaseModel):
    chale: str
    total: float
    sinal: float
    saldo: float
    total_formatado: str
    sinal_formatado: str
    saldo_formatado: str
    detalhamento: str


@app.get("/saude")
def saude():
    """Diz se a API está no ar e se o chat (IA) está disponível."""
    return {"status": "ok", "chat_disponivel": False}


@app.post("/calcular", response_model=RespostaCalculo)
def calcular(pedido: PedidoCalculo):
    """Calcula o valor de uma reserva (só Python, sem IA)."""
    try:
        r = calcular_reserva(pedido.chale, pedido.adultos, pedido.criancas, pedido.diarias)
    except ErroReserva as erro:
        raise HTTPException(status_code=400, detail=str(erro))
    return RespostaCalculo(
        chale=r.chale,
        total=r.total,
        sinal=r.sinal,
        saldo=r.saldo,
        total_formatado=formatar_reais(r.total),
        sinal_formatado=formatar_reais(r.sinal),
        saldo_formatado=formatar_reais(r.saldo),
        detalhamento=resumo_texto(r),
    )
