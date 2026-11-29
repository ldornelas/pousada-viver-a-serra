"""O atendente virtual: junta a busca na base (RAG) com o Gemini.

O Gemini escreve a resposta, mas NUNCA faz contas: quando precisa de um valor,
ele chama a ferramenta `ferramenta_calcular_reserva`, que usa a calculadora em Python.
"""
import os

from google.genai import types

from api.calculadora import ErroReserva, calcular_reserva, resumo_texto
from api.rag import gerar_embeddings

PROMPT_SISTEMA = """Você é o atendente virtual da Pousada Viver a Serra, em Brazópolis (MG), no km 106 do Caminho da Fé.
Responda em português, de forma cordial e curta.
Use APENAS as informações dos trechos da base de conhecimento fornecidos abaixo. Se a resposta não estiver neles, diga que não tem essa informação e indique o WhatsApp https://wa.me/5535999469182 ou o Instagram https://www.instagram.com/pousadaviveraserra/.
Se perguntarem sobre algo que não aparece nos trechos (por exemplo, um serviço), NÃO afirme que a pousada não tem: diga que não tem essa informação e indique o WhatsApp.
Nunca invente preços, serviços, horários, telefones ou links. Os únicos contatos que você pode passar são o WhatsApp e o Instagram acima.
Você não consulta disponibilidade de datas: sempre oriente a confirmar a data pelo WhatsApp.
Para qualquer valor de hospedagem, use a ferramenta ferramenta_calcular_reserva; nunca faça contas você mesmo. Antes de calcular, você precisa saber: o chalé, quantos adultos, quantas crianças de até 12 anos e quantas diárias. Se faltar algum desses dados, pergunte ao hóspede e NÃO chame a ferramenta ainda. Nunca suponha valores que o hóspede não disse (por exemplo, não suponha 1 diária). Se o hóspede não mencionar crianças, considere 0 crianças.
Se a ferramenta devolver um erro, explique o erro ao hóspede com gentileza."""


class AtendenteIndisponivel(Exception):
    """O Gemini não respondeu (sem internet, sem cota, chave errada...)."""


def ferramenta_calcular_reserva(chale: str, adultos: int, criancas: int, diarias: int) -> dict:
    """Calcula o valor de uma hospedagem na Pousada Viver a Serra.

    Args:
        chale: nome do chalé: Horizonte, Caminho ou Natureza.
        adultos: número de pessoas acima de 12 anos.
        criancas: número de crianças de até 12 anos (use 0 se não houver).
        diarias: número de diárias (noites).

    Returns:
        Um dicionário com ok=True, o resumo pronto, total e sinal; ou ok=False e o erro.
    """
    try:
        r = calcular_reserva(chale, int(adultos), int(criancas), int(diarias))
    except ErroReserva as erro:
        return {"ok": False, "erro": str(erro)}
    return {"ok": True, "resumo": resumo_texto(r), "total": r.total, "sinal": r.sinal}


def _montar_conversa(mensagem: str, historico: list[dict]) -> list:
    """Converte o histórico do chat no formato que o Gemini entende."""
    conteudos = []
    for item in historico[-10:]:
        papel = "user" if item.get("papel") == "usuario" else "model"
        conteudos.append(types.Content(role=papel, parts=[types.Part(text=item.get("texto", ""))]))
    conteudos.append(types.Content(role="user", parts=[types.Part(text=mensagem)]))
    return conteudos


MODELOS_PADRAO = "gemini-3.1-flash-lite,gemini-3.5-flash-lite,gemini-3.8-flash"


def _modelos() -> list[str]:
    """Lista de modelos do .env (separados por vírgula). O primeiro é o principal,
    os outros são reservas, usados se o principal estiver fora do ar ou sobrecarregado."""
    texto = os.getenv("GEMINI_MODELO") or MODELOS_PADRAO
    return [m.strip() for m in texto.split(",") if m.strip()]


def responder(mensagem: str, historico: list[dict], indice, cliente) -> tuple[str, list[str]]:
    """Responde ao hóspede. Devolve (resposta, trechos_usados)."""
    try:
        vetor = gerar_embeddings([mensagem], cliente, tipo="RETRIEVAL_QUERY")[0]
        trechos = indice.buscar(vetor, k=6)  # a base tem só ~9 trechos
    except Exception as erro:
        raise AtendenteIndisponivel(str(erro)) from erro

    instrucoes = PROMPT_SISTEMA + "\n\nTrechos da base de conhecimento:\n\n" + "\n\n---\n\n".join(trechos)
    erros = []  # guarda a falha de cada modelo, para o log
    for modelo in _modelos():  # tenta o principal; se falhar, tenta o próximo
        try:
            resposta = cliente.models.generate_content(
                model=modelo,
                contents=_montar_conversa(mensagem, historico),
                config=types.GenerateContentConfig(
                    system_instruction=instrucoes,
                    tools=[ferramenta_calcular_reserva],  # o SDK roda a função sozinho
                ),
            )
            texto = (resposta.text or "").strip()
        except Exception as erro:  # sem internet, sem cota, modelo sobrecarregado...
            erros.append(f"{modelo}: {erro}")
            continue
        if texto:
            return texto, trechos
        erros.append(f"{modelo}: resposta vazia")
    raise AtendenteIndisponivel(" | ".join(erros) or "nenhum modelo configurado")
