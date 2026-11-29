"""Testes da divisão da base em trechos e do índice FAISS (sem internet)."""
import numpy as np

from api.rag import CAMINHO_BASE, IndiceBase, dividir_em_trechos


def test_divide_base_real_em_trechos():
    trechos = dividir_em_trechos(CAMINHO_BASE.read_text(encoding="utf-8"))
    assert 8 <= len(trechos) <= 20
    assert any(t.startswith("Acomodações > Chalé Horizonte") for t in trechos)
    assert any("Aceita animais" in t for t in trechos)


def test_busca_devolve_trecho_mais_parecido(tmp_path):
    trechos = ["sobre animais", "sobre preços", "sobre trilhas"]
    vetores = np.eye(3, dtype="float32")
    indice = IndiceBase(trechos, vetores)
    assert indice.buscar(np.array([0, 1, 0], dtype="float32"), k=1) == ["sobre preços"]
    indice.salvar(tmp_path)
    carregado = IndiceBase.carregar(tmp_path)
    assert carregado.buscar(np.array([0, 0, 1], dtype="float32"), k=1) == ["sobre trilhas"]


def test_indice_desatualizado(tmp_path):
    import os
    from api.rag import indice_desatualizado

    base = tmp_path / "base.md"
    base.write_text("x", encoding="utf-8")
    pasta = tmp_path / "indice"
    assert indice_desatualizado(pasta, base)  # índice ainda não existe

    IndiceBase(["a"], np.eye(1, dtype="float32")).salvar(pasta)
    os.utime(base, (1, 1))  # base mais antiga que o índice
    assert not indice_desatualizado(pasta, base)

    os.utime(base, None)  # base editada agora
    os.utime(pasta / "indice.faiss", (1, 1))
    assert indice_desatualizado(pasta, base)
