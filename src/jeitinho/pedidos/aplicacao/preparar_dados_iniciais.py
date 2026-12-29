from collections.abc import Collection
from dataclasses import dataclass
from datetime import date

from jeitinho.pedidos.aplicacao.repositorio_lojas import RepositorioLojas
from jeitinho.pedidos.dominio.loja import Loja
from jeitinho.pedidos.dominio.pedido import Pedido


@dataclass(frozen=True)
class PedidoInicial:
    """Um pedido como Avaliação ou Jogo o descreve, ainda sem conferência."""

    numero: str
    cliente_id: str | None
    produto: str
    valor_pago_em_centavos: int
    entregue_em: date | None
    personalizado: bool = False
    tem_autorizacao: bool = False
    tem_foto_do_defeito: bool = False


class PrepararDadosIniciais:
    """Monta a loja de uma conversa, antes de ela abrir (AR-06)."""

    def __init__(self, lojas: RepositorioLojas) -> None:
        self._lojas = lojas

    def executar(
        self,
        *,
        conversa_id: str,
        hoje: date,
        clientes: Collection[str],
        pedidos: Collection[PedidoInicial],
    ) -> None:
        loja = Loja(
            hoje=hoje,
            clientes=clientes,
            pedidos=[Pedido(**vars(pedido)) for pedido in pedidos],
        )
        self._lojas.guardar_nova(conversa_id, loja)
