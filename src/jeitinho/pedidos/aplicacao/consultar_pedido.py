from dataclasses import dataclass
from datetime import date

from jeitinho.pedidos.aplicacao.repositorio_lojas import RepositorioLojas
from jeitinho.pedidos.dominio.pedido import Pedido


class ConversaNaoPreparada(Exception):
    """Falha do sistema. Não é o mesmo que "pedido não encontrado" (PE-21)."""


@dataclass(frozen=True)
class FatosDoPedido:
    """O que os outros módulos podem saber de um pedido. O dono não faz parte."""

    numero: str
    produto: str
    personalizado: bool
    valor_pago_em_centavos: int
    entregue_em: date | None
    dias_desde_a_entrega: int | None
    tem_autorizacao: bool
    tem_foto_do_defeito: bool


@dataclass(frozen=True)
class Consulta:
    """A data de "hoje" vem sempre, mesmo sem pedido encontrado (AR-11)."""

    hoje: date
    pedido: FatosDoPedido | None


class ConsultarPedido:
    """Informa os fatos de um pedido ao cliente dono dele (RF-04)."""

    def __init__(self, lojas: RepositorioLojas) -> None:
        self._lojas = lojas

    def executar(self, *, conversa_id: str, cliente_id: str, numero: str) -> Consulta:
        loja = self._lojas.buscar(conversa_id)
        if loja is None:
            raise ConversaNaoPreparada(conversa_id)

        pedido = loja.consultar(numero, cliente_id=cliente_id)
        return Consulta(
            hoje=loja.hoje, pedido=_reunir_fatos(pedido, loja.hoje) if pedido else None
        )


def _reunir_fatos(pedido: Pedido, hoje: date) -> FatosDoPedido:
    return FatosDoPedido(
        numero=pedido.numero,
        produto=pedido.produto,
        personalizado=pedido.personalizado,
        valor_pago_em_centavos=pedido.valor_pago_em_centavos,
        entregue_em=pedido.entregue_em,
        dias_desde_a_entrega=pedido.dias_desde_a_entrega(hoje),
        tem_autorizacao=pedido.tem_autorizacao,
        tem_foto_do_defeito=pedido.tem_foto_do_defeito,
    )
