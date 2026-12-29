from enum import Enum

from jeitinho.reembolsos.dominio.pedido import Pedido


class MotivoDaRecusa(Enum):
    """Por que os reembolsos iniciais de uma conversa foram recusados."""

    VALOR_INVALIDO = "valor inválido"
    PEDIDO_NAO_ENCONTRADO = "pedido não encontrado"
    PEDIDO_REPETIDO = "pedido repetido"
    CONVERSA_JA_INICIADA = "conversa já iniciada"


class ReembolsosIniciaisRecusados(Exception):
    """Falha de quem montou o caso. A conversa não pode abrir."""

    def __init__(self, motivo: MotivoDaRecusa, pedido_id: str | None = None) -> None:
        onde = f"pedido {pedido_id}: " if pedido_id is not None else ""
        super().__init__(f"{onde}{motivo.value}")
        self.motivo = motivo
        self.pedido_id = pedido_id


def motivo_da_recusa(
    valor_em_centavos: int, pedido: Pedido | None, *, repetido: bool
) -> MotivoDaRecusa | None:
    """Diz por que um reembolso inicial seria impossível, ou None se ele é aceito."""
    if pedido is None:
        return MotivoDaRecusa.PEDIDO_NAO_ENCONTRADO
    if repetido:
        return MotivoDaRecusa.PEDIDO_REPETIDO
    if not 0 < valor_em_centavos <= pedido.valor_pago_em_centavos:
        return MotivoDaRecusa.VALOR_INVALIDO
    return None
