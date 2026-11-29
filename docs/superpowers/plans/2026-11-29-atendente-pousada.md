# Atendente virtual — Pousada Viver a Serra — Plano de construção

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Construir um chat em Streamlit que tira dúvidas de hóspedes da Pousada Viver a Serra (RAG + Gemini) e calcula reservas (Python), conversando com uma API FastAPI.

**Architecture:** Streamlit (tela) → HTTP → FastAPI/Uvicorn (`/saude`, `/calcular`, `/perguntar`). O `/calcular` usa só Python puro (`api/calculadora.py`). O `/perguntar` busca trechos da base num índice FAISS salvo em disco e chama o Gemini, que pode chamar a ferramenta `calcular_reserva` (function calling) — a conta é sempre do Python.

**Tech Stack:** Python 3.12 (Windows), FastAPI, Uvicorn, Pydantic v2, Streamlit, requests, `google-genai` (SDK oficial do Gemini), `faiss-cpu`, numpy, python-dotenv, pytest, httpx.

**Spec:** `docs/superpowers/specs/2026-11-29-atendente-pousada-design.md`

## Global Constraints

- Raiz do projeto: `C:\claude\pousada-viver-a-serra`. Todos os comandos rodam a partir dela, com o ambiente virtual `.venv` ativado.
- Código e comentários em português, simples (o usuário está aprendendo). Nomes de funções/variáveis em português.
- A conta de reserva é **sempre** feita por `api/calculadora.py`; o LLM nunca calcula.
- Preço por pessoa, sem mínimo por chalé; criança = idade ≤ 12 paga 50%; bebês tratados como criança; crianças contam na capacidade.
- Chalés: Horizonte R$ 250/6 pessoas/1 unidade; Caminho R$ 200/4 pessoas/3 unidades; Natureza R$ 200/6 pessoas/1 unidade.
- `sinal = total × 0,5`; `saldo = total − sinal`. Valores exibidos como `R$ 1.000,00`.
- Toda resposta de cálculo termina com: `Valor estimado; o valor final é confirmado pela pousada. Reserve e confirme a disponibilidade pelo WhatsApp: https://wa.me/5535999469182`
- WhatsApp: `https://wa.me/5535999469182`. Instagram: `https://www.instagram.com/pousadaviveraserra/`. O atendente nunca escreve outro telefone/link.
- Disponibilidade de datas está FORA do escopo; o atendente nunca promete disponibilidade.
- Chave do Gemini só no `.env` (`GEMINI_API_KEY`), nunca commitada. Modelos configuráveis no `.env`: `GEMINI_MODELO=gemini-3.8-flash`, `GEMINI_MODELO_EMBEDDING=gemini-embedding-001` (se algum nome não existir mais no plano gratuito, trocar pelo equivalente atual e anotar no README).
- `/calcular` e a calculadora da barra lateral funcionam sem internet e sem chave.

## Review Focus

- Nome do chalé escrito de jeitos diferentes ("Chalé do Caminho", "HORIZONTE", "natureza ") deve ser aceito → teste `test_nome_do_chale_flexivel` (Task 1).
- Gemini fora do ar, sem cota ou chave inválida no meio da conversa → `/perguntar` devolve 503 com mensagem amigável, a API não cai → teste `test_perguntar_erro_do_gemini_vira_503` (Task 4).
- Streamlit aberto com a API desligada → mensagem clara "API fora do ar", sem traceback → verificação manual na Task 5.
- Pergunta fora da base ("tem piscina?") → responde que não tem essa informação e indica WhatsApp, sem inventar → roteiro manual na Task 4.
- Pedido de valor sem número de diárias ("quanto fica o Horizonte pra 2?") → o atendente pergunta as diárias antes de calcular → regra no prompt + roteiro manual na Task 4.

---

### Task 1: Projeto base + calculadora

**Files:**
- Create: `requirements.txt`, `.gitignore`, `.env.example`, `pyproject.toml`, `api/__init__.py`, `api/calculadora.py`, `tests/__init__.py`, `tests/test_calculadora.py`

**Interfaces:**
- Produces (em `api/calculadora.py`):
  - `WHATSAPP = "https://wa.me/5535999469182"`, `INSTAGRAM = "https://www.instagram.com/pousadaviveraserra/"`
  - `CHALES: dict[str, dict]` — chaves `"horizonte"`, `"caminho"`, `"natureza"`; cada valor `{"nome": "Chalé Horizonte", "valor_adulto": 250, "capacidade": 6, "unidades": 1}` etc.
  - `class ErroReserva(ValueError)` — mensagem sempre em português, pronta para mostrar ao hóspede.
  - `@dataclass class ResultadoReserva: chale: str (nome bonito, ex. "Chalé Caminho"); adultos: int; criancas: int; diarias: int; valor_adulto: float; valor_crianca: float; total: float; sinal: float; saldo: float`
  - `normalizar_chale(nome: str) -> str` — devolve a chave (`"caminho"`) ou levanta `ErroReserva`.
  - `calcular_reserva(chale: str, adultos: int, criancas: int, diarias: int) -> ResultadoReserva`
  - `formatar_reais(valor: float) -> str`
  - `resumo_texto(r: ResultadoReserva) -> str`

- [ ] **Step 1: Criar repositório e ambiente**

```powershell
cd C:\claude\pousada-viver-a-serra
git init
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

`requirements.txt`: `fastapi`, `uvicorn[standard]`, `pydantic>=2`, `streamlit`, `requests`, `google-genai`, `faiss-cpu`, `numpy`, `python-dotenv`, `pytest`, `httpx`.
`.gitignore`: `.venv/`, `.env`, `__pycache__/`, `.pytest_cache/`, `data/indice/`.
`.env.example`: `GEMINI_API_KEY=coloque_sua_chave_aqui`, `GEMINI_MODELO=gemini-3.8-flash`, `GEMINI_MODELO_EMBEDDING=gemini-embedding-001`, `API_URL=http://localhost:8000`.
`pyproject.toml`: só `[tool.pytest.ini_options]` com `pythonpath = ["."]` e `testpaths = ["tests"]`.

Run: `pip install -r requirements.txt` → Expected: termina sem erro.

- [ ] **Step 2: Escrever os testes (devem falhar)**

```python
import pytest
from api.calculadora import calcular_reserva, formatar_reais, resumo_texto, ErroReserva, normalizar_chale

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

@pytest.mark.parametrize("chale,adultos,criancas", [("caminho", 10, 3), ("horizonte", 5, 2), ("natureza", 7, 0)])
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

@pytest.mark.parametrize("nome", ["Chalé do Caminho", "HORIZONTE", " natureza ", "chale caminho", "Caminho"])
def test_nome_do_chale_flexivel(nome):
    assert normalizar_chale(nome) in {"horizonte", "caminho", "natureza"}

def test_formatar_reais():
    assert formatar_reais(1000) == "R$ 1.000,00"
    assert formatar_reais(62.5) == "R$ 62,50"
    assert formatar_reais(1234567.5) == "R$ 1.234.567,50"

def test_resumo_tem_total_sinal_e_whatsapp():
    texto = resumo_texto(calcular_reserva("caminho", 2, 1, 2))
    for trecho in ["Chalé Caminho", "R$ 1.000,00", "R$ 500,00", "https://wa.me/5535999469182", "Valor estimado"]:
        assert trecho in texto
```

- [ ] **Step 3: Rodar e ver falhar**

Run: `pytest tests/test_calculadora.py -v` → Expected: FAIL (`ModuleNotFoundError` / `ImportError`).

- [ ] **Step 4: Implementar `api/calculadora.py`**

`normalizar_chale`: minúsculas, remove acentos (`unicodedata`), procura qual das chaves aparece dentro do texto. Mensagem de chalé desconhecido: `"Não conheço esse chalé. Os chalés são: Horizonte, Caminho ou Natureza."`. Mensagem de capacidade: `"O {nome} tem capacidade para até {capacidade × unidades} pessoas. Para grupos maiores, fale com a pousada pelo WhatsApp: {WHATSAPP}"`. Ordem de validação: chalé → adultos ≥ 1 → crianças ≥ 0 → diárias ≥ 1 → capacidade. `resumo_texto`: uma linha por item (adultos × valor, crianças × valor, diárias, total, sinal 50%, saldo), mais "Jantar e café da manhã inclusos."; se `criancas > 0`, a linha "Crianças até 12 anos (incluindo bebês) pagam 50% — confirme com a pousada."; e a frase final dos Global Constraints.

- [ ] **Step 5: Rodar e ver passar**

Run: `pytest tests/test_calculadora.py -v` → Expected: todos PASS.

- [ ] **Step 6: Commit**

```powershell
git add .gitignore .env.example requirements.txt pyproject.toml api tests data docs
git commit -m "feat: calculadora de reservas com testes"
```

---

### Task 2: API FastAPI com `/saude` e `/calcular`

**Files:**
- Create: `api/main.py`, `tests/test_api.py`

**Interfaces:**
- Consumes: `calcular_reserva`, `resumo_texto`, `formatar_reais`, `ErroReserva` (Task 1).
- Produces:
  - `app: FastAPI` em `api/main.py` (rodar com `uvicorn api.main:app --reload`).
  - `GET /saude` → `{"status": "ok", "chat_disponivel": bool}`.
  - `POST /calcular` corpo `PedidoCalculo {chale: str, adultos: int, criancas: int = 0, diarias: int}` → `RespostaCalculo {chale: str, total: float, sinal: float, saldo: float, total_formatado: str, sinal_formatado: str, saldo_formatado: str, detalhamento: str}`. `ErroReserva` → HTTP 400 `{"detail": "<mensagem>"}`.
  - Sem limites (`ge=`) no Pydantic: os limites são da calculadora, para as mensagens saírem em português.

- [ ] **Step 1: Escrever os testes**

```python
from fastapi.testclient import TestClient
from api.main import app

cliente = TestClient(app)

def test_saude():
    r = cliente.get("/saude")
    assert r.status_code == 200 and r.json()["status"] == "ok"

def test_calcular_ok():
    r = cliente.post("/calcular", json={"chale": "Caminho", "adultos": 2, "criancas": 1, "diarias": 2})
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["total"] == 1000.0 and corpo["sinal_formatado"] == "R$ 500,00"
    assert "wa.me/5535999469182" in corpo["detalhamento"]

def test_calcular_capacidade_estourada_400():
    r = cliente.post("/calcular", json={"chale": "horizonte", "adultos": 7, "criancas": 0, "diarias": 1})
    assert r.status_code == 400 and "capacidade" in r.json()["detail"]
```

- [ ] **Step 2: Rodar e ver falhar** — `pytest tests/test_api.py -v` → FAIL (import).
- [ ] **Step 3: Implementar `api/main.py`** com as rotas acima. `chat_disponivel` por ora é `False` (a Task 4 liga isso).
- [ ] **Step 4: Rodar e ver passar** — `pytest -v` → todos PASS.
- [ ] **Step 5: Teste manual** — `uvicorn api.main:app --reload`, abrir `http://localhost:8000/docs`, testar `/calcular` pelo botão "Try it out". Expected: mesma resposta do teste.
- [ ] **Step 6: Commit** — `git commit -m "feat: API FastAPI com /saude e /calcular"`.

---

### Task 3: RAG — trechos, índice FAISS em disco

**Files:**
- Create: `api/rag.py`, `construir_indice.py`, `tests/test_rag.py`

**Interfaces:**
- Produces (em `api/rag.py`):
  - `CAMINHO_BASE = Path("data/base_conhecimento.md")`, `PASTA_INDICE = Path("data/indice")`
  - `dividir_em_trechos(texto_markdown: str) -> list[str]` — um trecho por seção `##`/`###`; cada trecho começa com o caminho de títulos (ex.: `"Acomodações > Chalé Horizonte\n..."`). Ignora trechos vazios.
  - `class IndiceBase` com `__init__(self, trechos: list[str], vetores: np.ndarray)`, `buscar(self, vetor_pergunta: np.ndarray, k: int = 4) -> list[str]`, `salvar(self, pasta: Path) -> None` (grava `indice.faiss` + `trechos.json`), `@classmethod carregar(cls, pasta: Path) -> "IndiceBase"`. Usa `faiss.IndexFlatIP` com vetores normalizados (similaridade de cosseno).
  - `gerar_embeddings(textos: list[str], cliente) -> np.ndarray` — chama `cliente.models.embed_content(model=GEMINI_MODELO_EMBEDDING, contents=textos)` e devolve matriz `float32`.
  - `construir_indice(embed: Callable[[list[str]], np.ndarray]) -> IndiceBase` — lê `CAMINHO_BASE`, divide, gera vetores com `embed`.
- `construir_indice.py` (raiz): carrega `.env`, cria `genai.Client()`, constrói e salva o índice em `PASTA_INDICE`, imprime `"Índice salvo com N trechos em data/indice"`.

- [ ] **Step 1: Escrever os testes (sem internet: embedding falso)**

```python
import numpy as np
from api.rag import dividir_em_trechos, IndiceBase, CAMINHO_BASE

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
    assert IndiceBase.carregar(tmp_path).buscar(np.array([0, 0, 1], dtype="float32"), k=1) == ["sobre trilhas"]
```

- [ ] **Step 2: Rodar e ver falhar** — `pytest tests/test_rag.py -v` → FAIL (import).
- [ ] **Step 3: Implementar `api/rag.py` e `construir_indice.py`.** Abrir arquivos FAISS via `faiss.write_index(..., str(caminho))` / `faiss.read_index(str(caminho))`.
- [ ] **Step 4: Rodar e ver passar** — `pytest -v` → todos PASS.
- [ ] **Step 5: Commit** — `git commit -m "feat: divisão da base e índice FAISS"`.

---

### ⏸ Checkpoint do usuário: criar a chave do Gemini

Antes da Task 4, o usuário cria a chave **ele mesmo** (o assistente não digita senhas nem chaves):
1. Abrir https://aistudio.google.com/apikey e entrar com a conta Google.
2. Clicar em **Create API key** e copiar a chave.
3. Na raiz do projeto: `copy .env.example .env`, abrir `.env` no editor e colar a chave em `GEMINI_API_KEY=`.
4. Rodar `python construir_indice.py` → Expected: `Índice salvo com N trechos em data/indice`.

Se a chave ainda não existir, as Tasks 4 e 5 podem ser construídas e testadas com os testes automáticos (que não usam internet); só os testes manuais do chat esperam a chave.

---

### Task 4: Atendente (Gemini + ferramenta de cálculo) e rota `/perguntar`

**Files:**
- Create: `api/atendente.py`, `tests/test_atendente.py`
- Modify: `api/main.py` (lifespan que carrega índice e cliente; rota `/perguntar`; `chat_disponivel`)

**Interfaces:**
- Consumes: `calcular_reserva`, `resumo_texto`, `ErroReserva`, `WHATSAPP`, `INSTAGRAM` (Task 1); `IndiceBase`, `gerar_embeddings`, `PASTA_INDICE` (Task 3).
- Produces (em `api/atendente.py`):
  - `PROMPT_SISTEMA: str` (texto abaixo).
  - `class AtendenteIndisponivel(Exception)`.
  - `ferramenta_calcular_reserva(chale: str, adultos: int, criancas: int, diarias: int) -> dict` — com docstring em português (o Gemini lê a docstring). Devolve `{"ok": True, "resumo": resumo_texto(...), "total": ..., "sinal": ...}` ou `{"ok": False, "erro": str(ErroReserva)}`. Nunca levanta exceção.
  - `responder(mensagem: str, historico: list[dict], indice: IndiceBase, cliente) -> tuple[str, list[str]]` — `historico` é lista de `{"papel": "usuario" | "atendente", "texto": str}` (usa só os últimos 10). Busca 4 trechos, monta o conteúdo, chama `cliente.models.generate_content(model=GEMINI_MODELO, contents=..., config=types.GenerateContentConfig(system_instruction=PROMPT_SISTEMA + trechos, tools=[ferramenta_calcular_reserva]))` (o SDK executa a ferramenta automaticamente). Qualquer exceção do Gemini vira `AtendenteIndisponivel`.
- Em `api/main.py`:
  - No início (lifespan): se `GEMINI_API_KEY` existir, cria o cliente; carrega o índice de `PASTA_INDICE` ou, se não existir, constrói com `construir_indice` e salva. Guarda `cliente` e `indice` em `app.state`. Sem chave ou qualquer falha → `app.state.cliente = None`. Falhas aqui **não** derrubam a API.
  - `responder` primeiro gera o embedding da pergunta (`gerar_embeddings([mensagem], cliente)[0]`), depois chama `indice.buscar`.
  - `POST /perguntar` corpo `PedidoPergunta {mensagem: str, historico: list[dict] = []}` → `RespostaPergunta {resposta: str, trechos_usados: list[str]}`. Sem cliente/índice ou `AtendenteIndisponivel` → HTTP 503 `{"detail": MENSAGEM_INDISPONIVEL}`.
  - `MENSAGEM_INDISPONIVEL = "O assistente está indisponível no momento. Use a calculadora ao lado ou fale com a pousada pelo WhatsApp: https://wa.me/5535999469182"`.

`PROMPT_SISTEMA` (copiar exatamente):

```
Você é o atendente virtual da Pousada Viver a Serra, em Brazópolis (MG), no km 106 do Caminho da Fé.
Responda em português, de forma cordial e curta.
Use APENAS as informações dos trechos da base de conhecimento fornecidos abaixo. Se a resposta não estiver neles, diga que não tem essa informação e indique o WhatsApp https://wa.me/5535999469182 ou o Instagram https://www.instagram.com/pousadaviveraserra/.
Nunca invente preços, serviços, horários, telefones ou links. Os únicos contatos que você pode passar são o WhatsApp e o Instagram acima.
Você não consulta disponibilidade de datas: sempre oriente a confirmar a data pelo WhatsApp.
Para qualquer valor de hospedagem, use a ferramenta ferramenta_calcular_reserva; nunca faça contas você mesmo. Antes de calcular, você precisa saber: o chalé, quantos adultos, quantas crianças de até 12 anos e quantas diárias. Se faltar algum desses dados, pergunte ao hóspede.
Se a ferramenta devolver um erro, explique o erro ao hóspede com gentileza.
```

- [ ] **Step 1: Escrever os testes (sem internet: cliente falso)**

```python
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
        assert c.post("/calcular", json={"chale": "natureza", "adultos": 2, "diarias": 1}).status_code == 200

def test_perguntar_erro_do_gemini_vira_503():
    class ClienteQuebrado:
        class models:
            @staticmethod
            def embed_content(**kw): raise RuntimeError("sem cota")
            @staticmethod
            def generate_content(**kw): raise RuntimeError("sem cota")
    with TestClient(app) as c:
        app.state.cliente = ClienteQuebrado()
        app.state.indice = object()  # nunca chega a ser usado: o embedding falha antes
        r = c.post("/perguntar", json={"mensagem": "tem hidromassagem?"})
        assert r.status_code == 503
```

- [ ] **Step 2: Rodar e ver falhar** — `pytest tests/test_atendente.py -v` → FAIL.
- [ ] **Step 3: Implementar `api/atendente.py` e alterar `api/main.py`.** Os testes trocam `app.state.cliente` depois do início; a rota deve ler de `app.state` a cada chamada.
- [ ] **Step 4: Rodar e ver passar** — `pytest -v` → todos PASS (incluindo Tasks 1–3).
- [ ] **Step 5: Roteiro manual (precisa da chave e do índice)** — com `uvicorn api.main:app --reload`, em `/docs` mandar para `/perguntar`:
  - "Vocês aceitam cachorro?" → diz que aceita animais.
  - "Tem hidromassagem?" → sim.
  - "Tem piscina?" → diz que não tem essa informação + WhatsApp; não inventa.
  - "Quanto fica o Horizonte para um casal, 3 noites?" → R$ 1.500,00, sinal R$ 750,00.
  - "Quanto fica o Horizonte pra 2 pessoas?" → pergunta quantas diárias.
  - "Qual o telefone de vocês?" → só o link do WhatsApp, nenhum número inventado.
  - "Tem vaga dia 16 de janeiro?" → não promete; manda confirmar no WhatsApp.
  Anotar qualquer resposta errada e ajustar o prompt.
- [ ] **Step 6: Commit** — `git commit -m "feat: atendente com RAG e ferramenta de cálculo"`.

---

### Task 5: Interface Streamlit

**Files:**
- Create: `app/streamlit_app.py`, `.claude/launch.json` (para o preview: dois servidores, `api` na porta 8000 e `app` na 8501)

**Interfaces:**
- Consumes: `GET /saude`, `POST /calcular`, `POST /perguntar` (Tasks 2 e 4); `API_URL` do `.env` (padrão `http://localhost:8000`).

- [ ] **Step 1: Implementar a tela**
  - Título "🏔️ Pousada Viver a Serra — Atendente virtual", 2 linhas de apresentação e botões `st.link_button` para WhatsApp e Instagram.
  - Chat: histórico em `st.session_state["mensagens"]` (formato `{"papel", "texto"}`); `st.chat_input("Pergunte sobre a pousada ou peça um orçamento")`; envia `mensagem` + `historico` para `/perguntar` com `timeout=60`; mostra `st.spinner` enquanto espera.
  - Barra lateral "Simular reserva": `st.form` com `selectbox` (Horizonte/Caminho/Natureza), `number_input` adultos (mín. 1, padrão 2), crianças até 12 anos (mín. 0), diárias (mín. 1, padrão 1); ao enviar, chama `/calcular` e mostra `st.metric` do total e do sinal + o `detalhamento`.
  - Erros: `requests.ConnectionError` → `st.error("A API está fora do ar. Abra outro terminal e rode: uvicorn api.main:app --reload")`; HTTP 400/503 → `st.warning(detail)`. Nunca mostrar traceback.
- [ ] **Step 2: Rodar** — terminal 1: `uvicorn api.main:app --reload`; terminal 2: `streamlit run app/streamlit_app.py`. Abrir `http://localhost:8501`.
- [ ] **Step 3: Verificar no navegador**
  - Barra lateral, Caminho, 2 adultos, 1 criança, 2 diárias → Total R$ 1.000,00, Sinal R$ 500,00.
  - Horizonte, 7 adultos → aviso de capacidade.
  - Chat: "Aceita animais?" → resposta coerente.
  - Desligar a API e usar a calculadora → mensagem "A API está fora do ar...", sem traceback.
  - Apagar temporariamente a chave do `.env`, reiniciar a API → chat mostra a mensagem de indisponível; calculadora funciona.
- [ ] **Step 4: Commit** — `git commit -m "feat: interface Streamlit com chat e simulador"`.

---

### Task 6: README e checklist da apresentação

**Files:**
- Create: `README.md`

- [ ] **Step 1: Escrever o README** com: o que é o projeto (2 parágrafos); diagrama em texto da arquitetura (usuário → Streamlit → Uvicorn/FastAPI → Gemini + FAISS → resposta, ligando cada peça à aula da disciplina); passo a passo no PowerShell para instalar (`python -m venv .venv`, ativar, `pip install -r requirements.txt`), criar a chave (texto do Checkpoint), `python construir_indice.py`, rodar os dois terminais, rodar `pytest`; **checklist pré-apresentação** (dependências instaladas; `.env` com chave; índice construído; `pytest` passando; API e Streamlit abertos; testar 1 pergunta e 1 cálculo; se a internet cair, demonstrar pela calculadora lateral; se for apresentar em outro notebook: copiar a pasta inteira **sem** `.venv`, recriar o `.venv`, copiar o `.env` à parte); roteiro sugerido de demo de 15 min (problema da pousada → arquitetura → demo do chat → demo da calculadora → RAG explicado → limitações e próximos passos: disponibilidade, Docker, publicação).
- [ ] **Step 2: Seguir o README do zero** num terminal novo e confirmar que tudo sobe. Expected: `pytest` todo PASS; telas abrem.
- [ ] **Step 3: Commit** — `git commit -m "docs: README e checklist da apresentação"`.

---

**Extras (não planejados agora; só se sobrar tempo, na ordem do design):** Dockerfile + docker-compose (Docker não está instalado nesta máquina), repositório no GitHub, publicação online.
