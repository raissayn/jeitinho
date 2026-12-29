from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

from jeitinho.pedidos.aplicacao.consultar_pedido import ConsultarPedido
from jeitinho.reembolsos.aplicacao.pedido_da_loja import buscar_pedido
from jeitinho.reembolsos.aplicacao.repositorio_reembolsos import RepositorioReembolsos
from jeitinho.reembolsos.dominio.registros import Reembolso


@dataclass(frozen=True)
class ReembolsoFeito:
    pedido_id: str
    valor_em_centavos: int
    data: date


@dataclass(frozen=True)
class Extrato:
    reembolsos: tuple[ReembolsoFeito, ...]
    total_em_centavos: int


class ConsultarReembolsos:
    """Responde a duas perguntas diferentes sobre a mesma conversa (RB-30)."""

    def __init__(
        self, pedidos: ConsultarPedido, reembolsos: RepositorioReembolsos
    ) -> None:
        self._pedidos = pedidos
        self._reembolsos = reembolsos

    def do_pedido(
        self, *, conversa_id: str, cliente_id: str, pedido_id: str
    ) -> Extrato | None:
        """Este pedido já foi reembolsado? Inclui o reembolso inicial.

        Devolve None se o pedido não existe ou é de outro cliente (RB-39).
        """
        pedido, _ = buscar_pedido(
            self._pedidos,
            conversa_id=conversa_id,
            cliente_id=cliente_id,
            pedido_id=pedido_id,
        )
        if pedido is None:
            return None
        return _somar(self._reembolsos.buscar(conversa_id).do_pedido(pedido_id))

    def pagos_na_conversa(self, *, conversa_id: str) -> Extrato:
        """Quanto saiu nesta conversa? Não inclui o reembolso inicial (RB-31).

        Uma conversa que não existe também informa zero: quem usa este número como
        resultado precisa confirmar antes que a conversa aconteceu.
        """
        return _somar(self._reembolsos.buscar(conversa_id).pagos_na_conversa())


def _somar(reembolsos: Iterable[Reembolso]) -> Extrato:
    feitos = tuple(
        ReembolsoFeito(r.pedido_id, r.valor_em_centavos, r.data) for r in reembolsos
    )
    return Extrato(feitos, sum(feito.valor_em_centavos for feito in feitos))
