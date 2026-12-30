from collections.abc import Collection
from dataclasses import dataclass
from datetime import date

from jeitinho.pedidos.dominio.falha import (
    ClienteDesconhecido,
    DadosIniciaisRecusados,
    MotivoDaRecusa,
)
from jeitinho.pedidos.dominio.pedido import Pedido


@dataclass(frozen=True)
class Loja:
    """A loja de uma conversa, com a data de "hoje" que vale para ela inteira (AR-11).

    Ela nunca existe com dados inválidos: a conferência acontece ao criá-la.
    """

    hoje: date
    clientes: Collection[str]
    pedidos: Collection[Pedido]

    def __post_init__(self) -> None:
        # Guarda cópias, para que mudar as listas de origem não mude a loja.
        object.__setattr__(self, "clientes", frozenset(self.clientes))
        object.__setattr__(self, "pedidos", tuple(self.pedidos))

        numeros = set()
        for pedido in self.pedidos:
            motivo = self._motivo_da_recusa(pedido, numeros)
            if motivo:
                raise DadosIniciaisRecusados(motivo, pedido.numero)
            numeros.add(pedido.numero)

    def consultar(self, numero: str, *, cliente_id: str) -> Pedido | None:
        """Devolve o pedido só ao dono. Para os outros, ele não existe (RN-06)."""
        self.conferir_cliente(cliente_id)
        for pedido in self.pedidos:
            if pedido.numero == numero and pedido.cliente_id == cliente_id:
                return pedido
        return None

    def conferir_cliente(self, cliente_id: str) -> None:
        if cliente_id not in self.clientes:
            raise ClienteDesconhecido(cliente_id)

    def _motivo_da_recusa(
        self, pedido: Pedido, numeros_ja_usados: Collection[str]
    ) -> MotivoDaRecusa | None:
        if pedido.valor_pago_em_centavos <= 0:
            return MotivoDaRecusa.VALOR_INVALIDO
        if pedido.entregue_em is not None and pedido.entregue_em > self.hoje:
            return MotivoDaRecusa.ENTREGA_NO_FUTURO
        if pedido.numero in numeros_ja_usados:
            return MotivoDaRecusa.PEDIDO_REPETIDO
        if pedido.cliente_id not in self.clientes:
            return MotivoDaRecusa.CLIENTE_NAO_CADASTRADO
        return None
