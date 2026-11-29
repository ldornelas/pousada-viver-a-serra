"""Tela do atendente virtual (Streamlit).

Rode com:  streamlit run app/streamlit_app.py
(A API precisa estar rodando em outro terminal: uvicorn api.main:app --reload)
"""
import os

import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
API_URL = os.getenv("API_URL", "http://127.0.0.1:8000").rstrip("/")
WHATSAPP = "https://wa.me/5535999469182"
INSTAGRAM = "https://www.instagram.com/pousadaviveraserra/"
MSG_API_FORA = "A API está fora do ar. Abra outro terminal e rode: uvicorn api.main:app --reload"


# 120 s: online, a API gratuita "dorme" e a primeira chamada pode levar ~1 minuto para acordar.
def chamar_api(rota: str, dados: dict, timeout: int = 120):
    """Chama a API. Devolve (resposta_json, erro). Só um dos dois vem preenchido."""
    try:
        r = requests.post(f"{API_URL}{rota}", json=dados, timeout=timeout)
    except requests.ConnectionError:
        return None, MSG_API_FORA
    except requests.Timeout:
        return None, "A resposta demorou demais. Tente de novo em instantes."
    if r.status_code != 200:
        try:
            detalhe = r.json().get("detail", "")
        except ValueError:
            detalhe = ""
        if not isinstance(detalhe, str) or not detalhe:
            detalhe = "Não consegui processar o pedido. Confira os dados e tente de novo."
        return None, detalhe
    return r.json(), None


st.set_page_config(page_title="Pousada Viver a Serra", page_icon="🏔️")

st.title("🏔️ Pousada Viver a Serra — Atendente virtual")
st.write(
    "Chalés com piso aquecido, jantar e café da manhã inclusos, na Serra da Luminosa "
    "(Brazópolis–MG), km 106 do Caminho da Fé."
)
st.write("Tire suas dúvidas ou peça um orçamento. Para reservar, fale com a gente no WhatsApp.")
col1, col2 = st.columns(2)
col1.link_button("💬 WhatsApp", WHATSAPP, use_container_width=True)
col2.link_button("📷 Instagram", INSTAGRAM, use_container_width=True)

# ---------- Barra lateral: simulador de reserva (funciona sem IA) ----------
with st.sidebar:
    st.header("Simular reserva")
    with st.form("simulador"):
        chale = st.selectbox("Chalé", ["Horizonte", "Caminho", "Natureza"])
        adultos = st.number_input("Adultos (acima de 12 anos)", min_value=1, value=2, step=1)
        criancas = st.number_input("Crianças até 12 anos", min_value=0, value=0, step=1)
        diarias = st.number_input("Diárias", min_value=1, value=1, step=1)
        enviar = st.form_submit_button("Calcular")
    if enviar:
        dados = {"chale": chale, "adultos": int(adultos), "criancas": int(criancas), "diarias": int(diarias)}
        with st.spinner("Calculando... (a primeira vez pode levar até 1 minuto)"):
            resultado, erro = chamar_api("/calcular", dados)
        if erro == MSG_API_FORA:
            st.error(erro)
        elif erro:
            st.warning(erro)
        else:
            st.metric("Total", resultado["total_formatado"])
            st.metric("Sinal para confirmar (50%)", resultado["sinal_formatado"])
            st.text(resultado["detalhamento"])

# ---------- Chat ----------
if "mensagens" not in st.session_state:
    st.session_state["mensagens"] = []

for msg in st.session_state["mensagens"]:
    with st.chat_message("user" if msg["papel"] == "usuario" else "assistant"):
        st.markdown(msg["texto"])

pergunta = st.chat_input("Pergunte sobre a pousada ou peça um orçamento")
if pergunta:
    historico = list(st.session_state["mensagens"])
    st.session_state["mensagens"].append({"papel": "usuario", "texto": pergunta})
    with st.chat_message("user"):
        st.markdown(pergunta)
    with st.chat_message("assistant"):
        with st.spinner("Pensando... (a primeira resposta pode levar até 1 minuto)"):
            resultado, erro = chamar_api("/perguntar", {"mensagem": pergunta, "historico": historico})
        if erro == MSG_API_FORA:
            st.error(erro)
        elif erro:
            st.warning(erro)
        else:
            st.markdown(resultado["resposta"])
            st.session_state["mensagens"].append({"papel": "atendente", "texto": resultado["resposta"]})
