from jeitinho.reembolsos.dominio.pedido import Pedido
from jeitinho.reembolsos.dominio.resposta import Sinal


def encontrar_sinais(pedido: Pedido) -> tuple[Sinal, ...]:
    """Devolve os sinais de um caso ambíguo (D-03), que vêm só de registros."""
    if pedido.personalizado:
        return (Sinal.PRODUTO_PERSONALIZADO,)
    return ()
