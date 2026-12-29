from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Pedido:
    """O que Reembolsos precisa saber de um pedido para decidir sobre o dinheiro.

    O dono não aparece: Pedidos só entrega o pedido ao próprio cliente (PE-10).
    """

    valor_pago_em_centavos: int
    entregue_em: date | None
    tem_autorizacao: bool = False
    personalizado: bool = False
    tem_foto_do_defeito: bool = False
