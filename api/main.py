"""API da Pousada Viver a Serra (FastAPI).

Rode com:  uvicorn api.main:app --reload
Documentação interativa em http://localhost:8000/docs
"""
import logging
import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from api.atendente import AtendenteIndisponivel, responder
from api.calculadora import WHATSAPP, ErroReserva, calcular_reserva, formatar_reais, resumo_texto
from api.rag import (
    PASTA_INDICE,
    IndiceBase,
    construir_indice,
    gerar_embeddings,
    indice_desatualizado,
)

log = logging.getLogger("pousada")

MENSAGEM_INDISPONIVEL = (
    "O assistente está indisponível no momento. Use a calculadora ao lado "
    f"ou fale com a pousada pelo WhatsApp: {WHATSAPP}"
)


def criar_cliente_gemini(api_key: str | None = None):
    """Cria o cliente do Gemini com limite de 30 s por chamada e no máximo 2 tentativas,
    para o atendente nunca ficar preso esperando um modelo travado."""
    from google import genai
    from google.genai import types

    opcoes = types.HttpOptions(
        timeout=30000,  # milissegundos
        retry_options=types.HttpRetryOptions(attempts=2),
    )
    return genai.Client(api_key=api_key, http_options=opcoes)


def _preparar_chat(app: FastAPI) -> None:
    """Liga o chat se houver chave do Gemini. Se algo falhar, só o chat fica desligado."""
    app.state.cliente = None
    app.state.indice = None
    load_dotenv()
    if not os.getenv("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY") == "coloque_sua_chave_aqui":
        log.warning("Sem GEMINI_API_KEY no .env: o chat fica desligado; a calculadora funciona.")
        return
    try:
        cliente = criar_cliente_gemini()
        if not indice_desatualizado():
            indice = IndiceBase.carregar(PASTA_INDICE)
        else:  # primeira vez, ou a base foi editada: recria o índice (precisa de internet)
            indice = construir_indice(lambda textos: gerar_embeddings(textos, cliente))
            indice.salvar(PASTA_INDICE)
        app.state.cliente = cliente
        app.state.indice = indice
    except Exception as erro:
        log.warning("Não foi possível ligar o chat: %s", erro)


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    _preparar_chat(app)
    yield


app = FastAPI(title="Atendente — Pousada Viver a Serra", lifespan=ciclo_de_vida)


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


class PedidoPergunta(BaseModel):
    mensagem: str
    historico: list[dict] = []


class RespostaPergunta(BaseModel):
    resposta: str
    trechos_usados: list[str]


def _chat_ligado() -> bool:
    return getattr(app.state, "cliente", None) is not None and getattr(app.state, "indice", None) is not None


@app.get("/saude")
def saude():
    """Diz se a API está no ar e se o chat (IA) está disponível."""
    return {"status": "ok", "chat_disponivel": _chat_ligado()}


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


@app.post("/perguntar", response_model=RespostaPergunta)
def perguntar(pedido: PedidoPergunta):
    """Responde dúvidas do hóspede usando a base de conhecimento e o Gemini."""
    if not _chat_ligado():
        raise HTTPException(status_code=503, detail=MENSAGEM_INDISPONIVEL)
    try:
        resposta, trechos = responder(
            pedido.mensagem, pedido.historico, app.state.indice, app.state.cliente
        )
    except AtendenteIndisponivel as erro:
        log.warning("Gemini falhou: %s", erro)
        raise HTTPException(status_code=503, detail=MENSAGEM_INDISPONIVEL)
    return RespostaPergunta(resposta=resposta, trechos_usados=trechos)
