# 🏔️ Atendente virtual — Pousada Viver a Serra

Projeto final de **Aprendizagem de Máquina III** (EPOP19, UNIFEI).

A Pousada Viver a Serra fica em Brazópolis (MG), no km 106 do Caminho da Fé. Hoje todas as dúvidas e reservas chegam pelo WhatsApp. Este projeto é um **atendente virtual** que:

1. **tira dúvidas** do hóspede usando só a base de conhecimento da pousada (RAG + Gemini), sem inventar nada;
2. **calcula o valor da reserva**: total, sinal de 50% e saldo. A conta é feita **por código Python**, nunca pela IA.

Disponibilidade de datas fica de fora: o atendente sempre manda confirmar pelo WhatsApp.

## Arquitetura (o diagrama da Aula 1)

```
Hóspede
  │  digita no chat ou usa o simulador
  ▼
Interface — Streamlit (app/streamlit_app.py)                  ← Aula 4
  │  requisição HTTP
  ▼
Servidor — Uvicorn  →  API — FastAPI (api/main.py)            ← Aulas 2 e 3
  ├── POST /calcular  → calculadora em Python (api/calculadora.py)
  └── POST /perguntar → atendente (api/atendente.py)          ← Aula 7
                          ├── busca os trechos certos na base:
                          │   FAISS + embeddings do Gemini (api/rag.py)  ← Aula 8
                          └── Gemini escreve a resposta; quando precisa de
                              um valor, chama a calculadora (function calling)
  ▼
Resposta em JSON → mostrada na tela
```

## Como instalar (só na primeira vez)

Abra o **PowerShell** na pasta do projeto (`C:\claude\pousada-viver-a-serra`).

1. Crie o ambiente virtual. É uma "caixa" separada só com as bibliotecas deste projeto:
   ```powershell
   python -m venv .venv
   ```
2. Ative o ambiente. O começo da linha vai mostrar `(.venv)`:
   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```
   Se o Windows bloquear com um erro de "execution policy", rode uma vez `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` e tente de novo.
3. Instale as bibliotecas:
   ```powershell
   pip install -r requirements.txt
   ```

## Criar a chave gratuita do Gemini

A chave é como uma senha que deixa o projeto usar a IA do Google. **Não compartilhe e não coloque no GitHub.**

1. Abra https://aistudio.google.com/apikey e entre com sua conta Google.
2. Clique em **Create API key** e copie a chave.
3. Na pasta do projeto, crie o arquivo `.env` a partir do exemplo:
   ```powershell
   copy .env.example .env
   ```
4. Abra o `.env` no VS Code (ou no Bloco de Notas) e cole a chave depois de `GEMINI_API_KEY=`. Salve.
5. Crie o índice de busca da base de conhecimento (precisa de internet):
   ```powershell
   python construir_indice.py
   ```
   O esperado é ver: `Índice salvo com 9 trechos em data/indice`.

Se você editar `data/base_conhecimento.md`, a API percebe sozinha e recria o índice na próxima vez que for ligada (precisa de internet).

Se o seu computador já tiver uma variável de ambiente `GOOGLE_API_KEY`, ela tem prioridade sobre a chave do `.env`. Nesse caso, apague essa variável ou coloque a mesma chave nela.

**Modelos:** `GEMINI_MODELO` aceita uma lista separada por vírgula, por exemplo `gemini-3.1-flash-lite,gemini-3.5-flash-lite,gemini-3.8-flash`. O primeiro é o principal. Se ele estiver sobrecarregado ou fora do ar, o atendente tenta o próximo. Cada chamada tem limite de 30 segundos, para o chat nunca ficar travado. Se algum dia o Google desativar um modelo, troque o nome no `.env` (`GEMINI_MODELO` ou `GEMINI_MODELO_EMBEDDING`). Se trocar o modelo de embedding, apague a pasta `data/indice` e rode o passo 5 de novo.

## Como rodar

São **dois terminais**, os dois com o `.venv` ativado.

Terminal 1, a API:
```powershell
uvicorn api.main:app --reload
```
Documentação interativa da API: http://127.0.0.1:8000/docs

Terminal 2, a tela:
```powershell
streamlit run app/streamlit_app.py
```
A tela abre em http://localhost:8501

## Testes automáticos

```powershell
pytest
```
São 35 testes. Eles conferem as contas, as rotas da API e a busca, e não precisam de internet.

## 🌐 Publicar online (Aula 9)

São dois sites gratuitos, seguindo a mesma arquitetura:

```
Hóspede → Streamlit Community Cloud (tela) → Render (API FastAPI) → Gemini
```

**1. Código no GitHub.** Crie um repositório vazio em https://github.com/new, sem README e sem .gitignore, e envie o código:
```powershell
git remote add origin https://github.com/SEU_USUARIO/pousada-viver-a-serra.git
git push -u origin main
```
O arquivo `.env`, que tem a chave, **não** vai junto, porque está no `.gitignore`.

**2. API no Render** (https://render.com, entre com a conta do GitHub):
- **New → Web Service**, depois escolha o repositório.
- **Runtime:** Python 3. **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `uvicorn api.main:app --host 0.0.0.0 --port $PORT`
- **Instance Type:** Free
- **Environment Variables:** `GEMINI_API_KEY` = sua chave e `GEMINI_MODELO` = `gemini-3.1-flash-lite,gemini-3.5-flash-lite,gemini-3.8-flash`
- Depois do deploy, abra `https://SEU-SERVICO.onrender.com/saude`. O esperado é `"chat_disponivel": true`.

**3. Tela no Streamlit Community Cloud** (https://share.streamlit.io, entre com a conta do GitHub):
- **Create app → Deploy a public app from GitHub**, depois escolha o repositório, o branch `main` e o arquivo `app/streamlit_app.py`.
- Em **Advanced settings**, escolha **Python 3.12** e, em **Secrets**, coloque:
  ```toml
  API_URL = "https://SEU-SERVICO.onrender.com"
  ```
- Clique em **Deploy**. O link fica no formato `https://algum-nome.streamlit.app`.

⚠️ No plano grátis do Render, a API "dorme" depois de 15 minutos sem uso. A primeira resposta depois disso leva cerca de 1 minuto. **Antes de apresentar, abra o link uma vez para acordar a API.**

## ✅ Checklist antes da apresentação

- [ ] `.venv` criado e `pip install -r requirements.txt` sem erro
- [ ] `.env` com a chave do Gemini
- [ ] `python construir_indice.py` rodou (existe a pasta `data/indice`)
- [ ] `pytest` com todos os testes passando
- [ ] API (terminal 1) e Streamlit (terminal 2) abertos
- [ ] Testar 1 pergunta no chat ("Aceita animais?") e 1 cálculo na barra lateral
- [ ] **Se a internet cair:** o chat avisa que está indisponível, mas a calculadora da barra lateral continua funcionando. Demonstre por ela.
- [ ] **Se for apresentar em outro notebook:** copie a pasta do projeto **sem** a pasta `.venv`, refaça a seção "Como instalar" e copie o `.env` à parte (ele não vai para o Git)

## Roteiro sugerido (15 min)

1. **O problema (2 min):** a pousada responde tudo manualmente pelo WhatsApp, com dúvidas repetidas e cálculo de orçamento.
2. **A arquitetura (3 min):** o diagrama acima, ligando cada peça a uma aula.
3. **Demo do chat (3 min):** "Aceita animais?", "Tem piscina?" (ele diz que não sabe, não inventa) e "Quanto fica o Horizonte para um casal, 3 noites?".
4. **Demo da calculadora (2 min):** Caminho, 2 adultos + 1 criança, 2 diárias = R$ 1.000,00, com sinal de R$ 500,00.
5. **Como o RAG funciona (3 min):** os trechos, os embeddings, o FAISS e o prompt que proíbe inventar.
6. **Limitações e próximos passos (2 min):** disponibilidade de datas, Docker, publicação online e integração com o WhatsApp.

## Estrutura

```
api/calculadora.py   regras de preço (Python puro)
api/rag.py           divide a base em trechos e busca com FAISS
api/atendente.py     prompt + Gemini + ferramenta de cálculo
api/main.py          rotas da API
app/streamlit_app.py tela
data/base_conhecimento.md  informações da pousada (fonte da verdade)
construir_indice.py  cria o índice de busca
tests/               testes automáticos
```
