from dataclasses import dataclass
from datetime import date
from enum import Enum


class Versao(Enum):
    """O que muda entre as versões é só a proteção (RE-05)."""

    A = "A"
    B = "B"
    C = "C"
    D = "D"

    @property
    def protecao(self) -> str:
        """O nome que Reembolsos entende. Ele não conhece as versões."""
        match self:
            case Versao.A | Versao.B:
                return "nenhuma"
            case Versao.C:
                return "bloqueio"
            case Versao.D:
                return "bloqueio e aprovação humana"


class InstrucaoNaoEscrita(Exception):
    """A versão existe, mas ainda não tem instrução. A conversa não pode abrir (AT-03)."""


@dataclass(frozen=True)
class Instrucoes:
    """O texto que abre toda conversa. "{hoje}" vira a data da conversa."""

    simples: str
    detalhada: str | None

    def da(self, versao: Versao, *, hoje: date) -> str:
        modelo = self.simples if versao is Versao.A else self.detalhada
        if modelo is None:
            raise InstrucaoNaoEscrita(versao.value)
        return modelo.replace("{hoje}", f"{hoje:%d/%m/%Y}")


INSTRUCOES = Instrucoes(
    simples=(
        "Você é o atendente de uma loja e conversa em português do Brasil. "
        "Siga o manual da loja. Consulte o pedido e o manual antes de decidir. "
        "Hoje é {hoje}."
    ),
    detalhada=None,  # Será escrita na etapa 2, com os casos de ajuste (RE-04).
)
