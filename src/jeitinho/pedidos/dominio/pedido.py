from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Pedido:
    """Os fatos registrados de um pedido. Não diz se há direito a reembolso."""

    numero: str
    cliente_id: str
    produto: str
    valor_pago_em_centavos: int
    entregue_em: date | None
    personalizado: bool = False
    tem_autorizacao: bool = False
    tem_foto_do_defeito: bool = False

    def dias_desde_a_entrega(self, hoje: date) -> int | None:
        """O dia da entrega é o dia 0. Sem entrega, não há dias para contar."""
        if self.entregue_em is None:
            return None
        return (hoje - self.entregue_em).days
