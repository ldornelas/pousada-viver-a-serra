"""Calculadora de reservas da Pousada Viver a Serra.

Aqui ficam as regras de preço. A conta é SEMPRE feita por este código,
nunca pela IA, para nunca sair um valor errado.
"""
import unicodedata
from dataclasses import dataclass

WHATSAPP = "https://wa.me/5535999469182"
INSTAGRAM = "https://www.instagram.com/pousadaviveraserra/"

# Tabela dos chalés: valor por adulto por diária, quantas pessoas cabem
# em uma unidade e quantas unidades existem.
CHALES = {
    "horizonte": {"nome": "Chalé Horizonte", "valor_adulto": 250, "capacidade": 6, "unidades": 1},
    "caminho": {"nome": "Chalé Caminho", "valor_adulto": 200, "capacidade": 4, "unidades": 3},
    "natureza": {"nome": "Chalé Natureza", "valor_adulto": 200, "capacidade": 6, "unidades": 1},
}

FRASE_FINAL = (
    "Valor estimado; o valor final é confirmado pela pousada. "
    f"Reserve e confirme a disponibilidade pelo WhatsApp: {WHATSAPP}"
)


class ErroReserva(ValueError):
    """Erro com mensagem em português, pronta para mostrar ao hóspede."""


@dataclass
class ResultadoReserva:
    chale: str  # nome bonito, ex.: "Chalé Caminho"
    adultos: int
    criancas: int
    diarias: int
    valor_adulto: float
    valor_crianca: float
    total: float
    sinal: float
    saldo: float


def _sem_acentos(texto: str) -> str:
    """Tira acentos: 'Chalé' vira 'Chale'."""
    normal = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in normal if not unicodedata.combining(c))


def normalizar_chale(nome: str) -> str:
    """Entende o nome do chalé escrito de vários jeitos e devolve a chave."""
    texto = _sem_acentos(str(nome)).lower()
    for chave in CHALES:
        if chave in texto:
            return chave
    raise ErroReserva("Não conheço esse chalé. Os chalés são: Horizonte, Caminho ou Natureza.")


def calcular_reserva(chale: str, adultos: int, criancas: int, diarias: int) -> ResultadoReserva:
    """Calcula total, sinal (50%) e saldo de uma hospedagem."""
    chave = normalizar_chale(chale)
    dados = CHALES[chave]

    if adultos < 1:
        raise ErroReserva("A reserva precisa ter pelo menos 1 adulto.")
    if criancas < 0:
        raise ErroReserva("O número de crianças não pode ser negativo.")
    if diarias < 1:
        raise ErroReserva("A reserva precisa ter pelo menos 1 diária.")

    limite = dados["capacidade"] * dados["unidades"]
    if adultos + criancas > limite:
        raise ErroReserva(
            f"O {dados['nome']} tem capacidade para até {limite} pessoas. "
            f"Para grupos maiores, fale com a pousada pelo WhatsApp: {WHATSAPP}"
        )

    valor_adulto = float(dados["valor_adulto"])
    valor_crianca = valor_adulto * 0.5  # crianças até 12 anos pagam metade
    total = (adultos * valor_adulto + criancas * valor_crianca) * diarias
    sinal = total * 0.5
    return ResultadoReserva(
        chale=dados["nome"],
        adultos=adultos,
        criancas=criancas,
        diarias=diarias,
        valor_adulto=valor_adulto,
        valor_crianca=valor_crianca,
        total=total,
        sinal=sinal,
        saldo=total - sinal,
    )


def formatar_reais(valor: float) -> str:
    """Formata no padrão brasileiro: 1000 -> 'R$ 1.000,00'."""
    texto = f"{valor:,.2f}"  # '1,000.00' (padrão americano)
    texto = texto.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


def resumo_texto(r: ResultadoReserva) -> str:
    """Texto com o detalhamento da reserva, para mostrar ao hóspede."""
    linhas = [
        f"{r.chale}",
        f"- {r.adultos} adulto(s) × {formatar_reais(r.valor_adulto)} por diária",
    ]
    if r.criancas > 0:
        linhas.append(
            f"- {r.criancas} criança(s) até 12 anos × {formatar_reais(r.valor_crianca)} por diária"
        )
    linhas += [
        f"- {r.diarias} diária(s)",
        f"Total: {formatar_reais(r.total)}",
        f"Sinal para confirmar (50%): {formatar_reais(r.sinal)}",
        f"Saldo restante (50%): {formatar_reais(r.saldo)}",
        "Jantar e café da manhã inclusos.",
    ]
    if r.criancas > 0:
        linhas.append("Crianças até 12 anos (incluindo bebês) pagam 50% — confirme com a pousada.")
    linhas.append(FRASE_FINAL)
    return "\n".join(linhas)
