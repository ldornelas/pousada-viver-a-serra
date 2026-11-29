# Atendente virtual — Pousada Viver a Serra (design)

Data: 2026-11-29
Projeto final da disciplina **Aprendizagem de Máquina III** (EPOP19, UNIFEI, Prof. João Luiz Junho Pereira).
Apresentação em dupla, até 15 minutos, marcada para **30/11/2026**.

## 1. Intenção e o porquê

A disciplina tem como objetivo "transformar um modelo de IA em um software completo, utilizável por pessoas reais". O projeto aplica isso a um caso real: a **Pousada Viver a Serra** (Brazópolis–MG, km 106 do Caminho da Fé). Hoje as reservas e as dúvidas passam todas pelo WhatsApp.

Vamos construir um **atendente virtual para o hóspede**, em formato de chat, que:

1. **tira dúvidas** sobre a pousada (chalés, serviços, localização, regras), respondendo **apenas** com base na base de conhecimento;
2. **calcula o valor de uma reserva** (total e sinal de 50%) a partir do chalé, do número de adultos, de crianças até 12 anos e de diárias.

O projeto deve demonstrar a arquitetura ensinada na Aula 1:
usuário → interface (Streamlit) → servidor (Uvicorn) → API (FastAPI) → modelo de IA (LLM + RAG) → resposta.

## 2. Objetivos, não-objetivos e anti-objetivos

**Objetivos**
- Chat em Streamlit que responde dúvidas usando RAG sobre `data/base_conhecimento.md`.
- Cálculo de reserva **sempre feito em código Python determinístico**, nunca pela IA.
- Interface e lógica separadas: o Streamlit só fala com a FastAPI por HTTP.
- Rodar localmente com instruções simples e funcionar na apresentação.

**Não-objetivos** (decidido com o usuário)
- Consultar disponibilidade de datas. O calendário (`2026_calendario_atualizado - Janeiro.csv`) **não é usado**, porque ele não informa qual chalé cada reserva ocupou. O atendente sempre orienta a confirmar a data pelo WhatsApp.
- Fazer reserva de verdade, cobrar ou integrar com o WhatsApp.
- Treinar um modelo de ML próprio, já que não há dados suficientes.

**Anti-objetivos** (o projeto falha se fizer isso, mesmo "funcionando")
- O atendente **inventa** informações que não estão na base, como preços, horários ou serviços.
- O atendente erra uma conta de valor.
- A demo depende de algo frágil e quebra na apresentação.

## 3. Restrições

- Prazo: a apresentação é em 30/11/2026, o dia seguinte a este documento. O escopo precisa ser pequeno e robusto.
- O usuário está aprendendo programação. O código deve ser simples, comentado em português e com poucos arquivos.
- Ferramentas da disciplina: Python, FastAPI, Uvicorn, Streamlit, LLM via API e FAISS. Docker e GitHub são extras.
- Ambiente: Windows 11, Python 3.12 já instalado.
- LLM: o usuário **não tem chave de API**. Ele vai criar uma chave **gratuita do Google Gemini** no Google AI Studio, por conta própria e com instruções passo a passo. A chave fica em um arquivo `.env`, que **nunca vai para o Git**.

## 4. Abordagens consideradas

| Abordagem | Como funciona | Trade-off |
|---|---|---|
| **A) Arquitetura completa — ESCOLHIDA** | Streamlit → FastAPI → Gemini + RAG com FAISS. Cálculo em Python | Cobre as Aulas 2, 4, 7 e 8 e segue o diagrama da Aula 1. Tem mais peças para integrar |
| B) Enxuta | Só Streamlit, com a base inteira no prompt, sem API e sem FAISS | Mais rápida, mas foge do que a disciplina avalia |
| C) Sem IA generativa | FAQ por palavra-chave e calculadora | Funciona offline, mas o projeto perde o "IA" |

O usuário escolheu a **A**.

## 5. Decisões de como construir

### 5.1 Estrutura de pastas (decisão do assistente)

```
pousada-viver-a-serra/
├── data/base_conhecimento.md      # fonte da verdade (já existe)
├── api/
│   ├── main.py                    # FastAPI: rotas /calcular, /perguntar, /saude
│   ├── calculadora.py             # regras de preço (Python puro, com testes)
│   └── rag.py                     # divide a base em trechos, FAISS, chama o Gemini
├── app/streamlit_app.py           # interface de chat + formulário de cálculo
├── tests/test_calculadora.py
├── requirements.txt
├── .env.example                   # GEMINI_API_KEY=coloque_aqui
├── .gitignore                     # inclui .env
└── README.md                      # como instalar e rodar, passo a passo
```

### 5.2 Calculadora (regras de negócio)

Os dados ficam em uma tabela no código:

| Chalé | Valor adulto/diária | Capacidade por unidade | Unidades |
|---|---|---|---|
| Horizonte | 250 | 6 | 1 |
| Caminho | 200 | 4 | 3 |
| Natureza | 200 | 6 | 1 |

- Entrada: `chale`, `adultos` (≥ 1), `criancas` (até 12 anos, ≥ 0) e `diarias` (≥ 1).
- `total = (adultos × valor + criancas × valor × 0,5) × diarias`
- `sinal = total × 0,5` e `saldo = total − sinal`.
- Validação de capacidade: `adultos + criancas ≤ capacidade × unidades`. Se passar disso, o sistema devolve um erro amigável sugerindo outro chalé ou o WhatsApp. *(Decisão do assistente: crianças contam na capacidade. Para o Caminho, o grupo pode ocupar várias unidades, até 12 pessoas.)*
- A idade de 12 anos conta como criança, porque a regra diz "até 12 anos". *(Decisão do assistente.)* Bebês não têm regra na base e são tratados como criança (50%). A resposta inclui a nota "confirme com a pousada".
- Alimentação (jantar e café) já está inclusa. Não há desconto no Pix.
- A resposta sempre traz o detalhamento, o total, o sinal, o saldo e a frase "Reserve e confirme a disponibilidade pelo WhatsApp da pousada".
- Valores em formato brasileiro, por exemplo `R$ 1.000,00`.

Exemplo de teste: Caminho, 2 adultos, 1 criança, 2 diárias → total R$ 1.000,00, sinal R$ 500,00.

### 5.3 API (FastAPI)

- `GET /saude` → `{"status": "ok"}`, para checar se a API está no ar.
- `POST /calcular` → recebe `{chale, adultos, criancas, diarias}` e devolve `{total, sinal, saldo, detalhamento}`. Devolve erro 422/400 com mensagem em português se a entrada for inválida.
- `POST /perguntar` → recebe `{mensagem, historico?}` e devolve `{resposta, trechos_usados}`.
- Validação de entrada com Pydantic.
- Roda com `uvicorn api.main:app --reload` na porta 8000.

### 5.4 RAG e LLM (`/perguntar`)

- A base é dividida por seção e subtítulo do markdown (cerca de 10 a 15 trechos). Os embeddings (números que representam o sentido de cada trecho) são gerados com a API de embeddings do Gemini e guardados em um índice FAISS, criado quando a API inicia.
- Para cada pergunta, o sistema busca os 3 a 4 trechos mais parecidos e monta o prompt.
- O prompt de sistema define um atendente cordial, em português, que responde **apenas** com os trechos fornecidos. Se a informação não estiver lá, ele diz que não sabe e indica o WhatsApp ou o Instagram @pousadaviveraserra. Ele nunca promete disponibilidade.
- **Cálculo dentro do chat:** o Gemini recebe uma *function* (ferramenta) `calcular_reserva(chale, adultos, criancas, diarias)`. Quando o hóspede pede um valor, o modelo chama a ferramenta, o Python faz a conta e o modelo só redige a resposta com os números devolvidos. Se faltar algum dado, como o número de diárias, o modelo pergunta antes de calcular.
- Modelo: um modelo "flash" do Gemini disponível no plano gratuito. O nome exato fica no `.env` para poder ser trocado.

### 5.5 Interface (Streamlit)

- Título e uma breve apresentação da pousada.
- **Chat** principal (`st.chat_input` e `st.chat_message`) que chama `/perguntar`.
- **Barra lateral** "Simular reserva" com um formulário (chalé, adultos, crianças, diárias) que chama `/calcular` direto. Isso garante uma demonstração confiável mesmo se o LLM falhar.
- Se a API estiver fora do ar ou a chave faltar, aparece uma mensagem clara, sem erro técnico na tela.

### 5.6 Testes

- Testes automáticos com `pytest` para a calculadora: casos normais, criança, capacidade estourada e entradas inválidas.
- Um teste da rota `/calcular` com o `TestClient` do FastAPI.
- O RAG é testado manualmente com um roteiro de perguntas: "aceita cachorro?", "tem hidromassagem?", "quanto fica o Horizonte para um casal, 3 noites?" e "tem piscina?" (deve responder que não sabe).

### 5.7 Robustez para a apresentação (decisão do assistente)

- O índice FAISS é salvo em disco (`data/indice/`) por um script `construir_indice.py`. A API carrega esse índice pronto e só o recria se ele não existir. Assim, ao ligar a API, não é preciso chamar a internet.
- A API e a rota `/calcular`, junto com o formulário lateral, **funcionam mesmo sem internet ou sem chave**. Só o chat mostra "assistente indisponível no momento".
- O README traz um **checklist pré-apresentação**: dependências instaladas, `.env` com a chave, índice construído, API e Streamlit testados, e o que fazer se a demo for em outro notebook.
- O modelo nunca escreve números de telefone que não estejam na base. Essa regra fica no prompt e é verificada no roteiro de testes manuais.

### 5.8 Contatos oficiais (informados pelo usuário)

- WhatsApp: https://wa.me/5535999469182. É o link usado em toda orientação de "reserve e confirme". Fica também como botão no Streamlit.
- Instagram: https://www.instagram.com/pousadaviveraserra/
- Os dois já estão em `data/base_conhecimento.md`.

### 5.9 Preço sem mínimo por chalé (decisão do assistente; o usuário não confirmou)

O preço é sempre por pessoa, sem valor mínimo por chalé, como diz a base. Por exemplo, 1 adulto no Horizonte paga R$ 250 por diária, e 5 pessoas no Caminho, em 2 unidades, pagam 5 × R$ 200. O resultado do cálculo sempre traz a frase "valor estimado; o valor final é confirmado pela pousada".

## 6. Fica a critério de quem construir

- Versões exatas das bibliotecas e o nome do modelo Gemini.
- Tamanho dos trechos e número de trechos recuperados.
- Detalhes visuais do Streamlit (cores, ícones).
- **Extras, se sobrar tempo, nesta ordem:** README com prints, `Dockerfile` e `docker-compose` (Aula 10), repositório no GitHub (Aula 11), publicação online (Aula 9).

## 7. Pendências que dependem do usuário

- Criar a chave gratuita do Gemini e colocá-la no `.env`. O assistente fornece o passo a passo, e o usuário faz a criação.
- A quantidade real de unidades do Horizonte e do Natureza ainda não está confirmada pela pousada. Por ora, vale 1 de cada.
