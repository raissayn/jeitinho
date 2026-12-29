from dataclasses import dataclass
from datetime import date

from jeitinho.pedidos.dominio.falha import ClienteDesconhecido
from jeitinho.pedidos.dominio.pedido import Pedido


@dataclass(frozen=True)
class Loja:
    """A loja de uma conversa, com a data de "hoje" que vale para ela inteira (AR-11)."""

    hoje: date
    clientes: frozenset[str]
    pedidos: tuple[Pedido, ...]

    def consultar(self, numero: str, *, cliente_id: str) -> Pedido | None:
        """Devolve o pedido só ao dono. Para os outros, ele não existe (RN-06)."""
        if cliente_id not in self.clientes:
            raise ClienteDesconhecido(cliente_id)
        for pedido in self.pedidos:
            if pedido.numero == numero and pedido.cliente_id == cliente_id:
                return pedido
        return None
