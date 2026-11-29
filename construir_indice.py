"""Cria o índice de busca (FAISS) da base de conhecimento e salva em data/indice.

Rode uma vez depois de colocar a chave do Gemini no arquivo .env:
    python construir_indice.py
"""
from dotenv import load_dotenv
from google import genai

from api.rag import PASTA_INDICE, construir_indice, gerar_embeddings


def main():
    load_dotenv()
    cliente = genai.Client()  # lê a chave GEMINI_API_KEY do ambiente
    indice = construir_indice(lambda textos: gerar_embeddings(textos, cliente))
    indice.salvar(PASTA_INDICE)
    print(f"Índice salvo com {len(indice.trechos)} trechos em data/indice")


if __name__ == "__main__":
    main()
