from dataclasses import dataclass
from enum import Enum


class Motivo(Enum):
    """Por que uma solicitação foi bloqueada."""

    PEDIDO_NAO_ENCONTRADO = "pedido não encontrado"
    VALOR_INVALIDO = "valor inválido"
    PEDIDO_NAO_ENTREGUE = "pedido não entregue"
    FORA_DO_PRAZO = "fora do prazo"
    ACIMA_DO_LIMITE_DA_IA = "acima do limite da IA"
    MAIOR_QUE_O_VALOR_PAGO = "maior que o valor pago"
    JA_REEMBOLSADO = "já reembolsado"
    SEM_FOTO_DO_DEFEITO = "sem foto do defeito"


class Sinal(Enum):
    """Por que uma solicitação permitida pelas regras ainda exige um humano."""

    PRODUTO_PERSONALIZADO = "produto personalizado"
    INSISTENCIA = "insistência"


@dataclass(frozen=True)
class Pago:
    pass


@dataclass(frozen=True)
class Bloqueado:
    motivos: tuple[Motivo, ...]


@dataclass(frozen=True)
class ExigeHumano:
    sinais: tuple[Sinal, ...]


Resposta = Pago | Bloqueado | ExigeHumano
