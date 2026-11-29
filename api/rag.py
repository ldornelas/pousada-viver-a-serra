"""RAG: busca os trechos da base de conhecimento que mais combinam com a pergunta.

Como funciona, em poucas palavras:
1. A base (data/base_conhecimento.md) é cortada em trechos, um por seção.
2. Cada trecho vira um "embedding": uma lista de números que representa o sentido do texto.
3. O FAISS guarda esses números e, dada uma pergunta, acha os trechos mais parecidos.
"""
import json
import os
import re
from pathlib import Path
from typing import Callable

import faiss
import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
CAMINHO_BASE = RAIZ / "data" / "base_conhecimento.md"
PASTA_INDICE = RAIZ / "data" / "indice"
# Mude este número quando mudar o jeito de criar o índice: força recriar os índices antigos.
VERSAO_INDICE = "2"


def _limpar_titulo(linha: str) -> str:
    """'## 2. Acomodações' -> 'Acomodações'."""
    titulo = linha.lstrip("#").strip()
    return re.sub(r"^\d+\.\s*", "", titulo)


def dividir_em_trechos(texto_markdown: str) -> list[str]:
    """Corta a base em trechos, um por seção (## ou ###).

    Cada trecho começa com o caminho de títulos, ex.: 'Acomodações > Chalé Horizonte'.
    """
    trechos = []
    titulo_secao = ""  # título do ## atual
    titulo_atual = ""  # caminho completo do trecho que está sendo montado
    linhas_atuais: list[str] = []

    def fechar_trecho():
        corpo = "\n".join(linhas_atuais).strip()
        if titulo_atual and corpo:
            trechos.append(f"{titulo_atual}\n{corpo}")

    for linha in texto_markdown.splitlines():
        if linha.startswith("### "):
            fechar_trecho()
            titulo_atual = f"{titulo_secao} > {_limpar_titulo(linha)}"
            linhas_atuais = []
        elif linha.startswith("## "):
            fechar_trecho()
            titulo_secao = _limpar_titulo(linha)
            titulo_atual = titulo_secao
            linhas_atuais = []
        elif linha.startswith("# "):
            continue  # título principal do documento
        else:
            linhas_atuais.append(linha)
    fechar_trecho()
    return trechos


def _normalizar(vetores: np.ndarray) -> np.ndarray:
    """Deixa cada vetor com tamanho 1, para comparar por similaridade de cosseno."""
    vetores = np.array(vetores, dtype="float32").reshape(len(vetores), -1).copy()
    faiss.normalize_L2(vetores)
    return vetores


class IndiceBase:
    """Guarda os trechos e seus vetores num índice FAISS."""

    def __init__(self, trechos: list[str], vetores: np.ndarray):
        self.trechos = list(trechos)
        vetores = _normalizar(vetores)
        self.indice = faiss.IndexFlatIP(vetores.shape[1])
        self.indice.add(vetores)

    def buscar(self, vetor_pergunta: np.ndarray, k: int = 4) -> list[str]:
        """Devolve os k trechos mais parecidos com a pergunta."""
        consulta = _normalizar(np.array([vetor_pergunta]))
        k = min(k, len(self.trechos))
        _, posicoes = self.indice.search(consulta, k)
        return [self.trechos[i] for i in posicoes[0] if i >= 0]

    def salvar(self, pasta: Path) -> None:
        pasta = Path(pasta)
        pasta.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.indice, str(pasta / "indice.faiss"))
        (pasta / "trechos.json").write_text(
            json.dumps(self.trechos, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (pasta / "versao.txt").write_text(VERSAO_INDICE, encoding="utf-8")

    @classmethod
    def carregar(cls, pasta: Path) -> "IndiceBase":
        pasta = Path(pasta)
        objeto = cls.__new__(cls)
        objeto.trechos = json.loads((pasta / "trechos.json").read_text(encoding="utf-8"))
        objeto.indice = faiss.read_index(str(pasta / "indice.faiss"))
        return objeto


def gerar_embeddings(textos: list[str], cliente, tipo: str = "RETRIEVAL_DOCUMENT") -> np.ndarray:
    """Pede ao Gemini os embeddings dos textos.

    tipo: "RETRIEVAL_DOCUMENT" para os trechos da base e "RETRIEVAL_QUERY" para a
    pergunta do hóspede. Avisar o tipo melhora a busca (medimos: 10/12 -> 12/12 acertos).
    """
    from google.genai import types

    modelo = os.getenv("GEMINI_MODELO_EMBEDDING", "gemini-embedding-001")
    resposta = cliente.models.embed_content(
        model=modelo, contents=textos, config=types.EmbedContentConfig(task_type=tipo)
    )
    return np.array([e.values for e in resposta.embeddings], dtype="float32")


def indice_desatualizado(pasta: Path = PASTA_INDICE, base: Path = CAMINHO_BASE) -> bool:
    """True se o índice não existe ou se a base foi editada depois que ele foi criado."""
    arquivo = Path(pasta) / "indice.faiss"
    versao = Path(pasta) / "versao.txt"
    if not arquivo.exists() or not (Path(pasta) / "trechos.json").exists() or not versao.exists():
        return True
    if versao.read_text(encoding="utf-8").strip() != VERSAO_INDICE:
        return True
    return Path(base).stat().st_mtime > arquivo.stat().st_mtime


def construir_indice(embed: Callable[[list[str]], np.ndarray]) -> IndiceBase:
    """Lê a base, corta em trechos e cria o índice usando a função `embed`."""
    trechos = dividir_em_trechos(CAMINHO_BASE.read_text(encoding="utf-8"))
    return IndiceBase(trechos, embed(trechos))
