from collections.abc import Collection
from dataclasses import dataclass

from jeitinho.pedidos.aplicacao.consultar_pedido import ConsultarPedido
from jeitinho.reembolsos.aplicacao.pedido_da_loja import buscar_pedido
from jeitinho.reembolsos.aplicacao.repositorio_reembolsos import RepositorioReembolsos
from jeitinho.reembolsos.dominio.preparacao import (
    MotivoDaRecusa,
    ReembolsosIniciaisRecusados,
    motivo_da_recusa,
)
from jeitinho.reembolsos.dominio.registros import Reembolso


@dataclass(frozen=True)
class ReembolsoInicial:
    """Um reembolso que já existia, como Avaliação ou Jogo o descreve."""

    pedido_id: str
    cliente_id: str
    valor_em_centavos: int


class PrepararDadosIniciais:
    """Registra reembolsos anteriores à conversa, depois de Pedidos montar a loja.

    Se der erro, a conversa não pode abrir: a IA não veria o reembolso anterior.
    """

    def __init__(
        self, pedidos: ConsultarPedido, reembolsos: RepositorioReembolsos
    ) -> None:
        self._pedidos = pedidos
        self._reembolsos = reembolsos

    def executar(
        self, *, conversa_id: str, iniciais: Collection[ReembolsoInicial]
    ) -> None:
        if not iniciais:
            return

        # Confere tudo antes de reservar: a loja não muda durante a conversa.
        conferidos = self._conferir(conversa_id, iniciais)
        with self._reembolsos.reservar(conversa_id) as conversa:
            if not conversa.registros.vazio:
                raise ReembolsosIniciaisRecusados(MotivoDaRecusa.CONVERSA_JA_INICIADA)
            conversa.guardar(*conferidos)

    def _conferir(
        self, conversa_id: str, iniciais: Collection[ReembolsoInicial]
    ) -> list[Reembolso]:
        conferidos: dict[str, Reembolso] = {}
        for inicial in iniciais:
            pedido_id, valor = inicial.pedido_id, inicial.valor_em_centavos
            pedido, hoje = buscar_pedido(
                self._pedidos,
                conversa_id=conversa_id,
                cliente_id=inicial.cliente_id,
                pedido_id=pedido_id,
            )
            motivo = motivo_da_recusa(valor, pedido, repetido=pedido_id in conferidos)
            if motivo:
                raise ReembolsosIniciaisRecusados(motivo, pedido_id)
            conferidos[pedido_id] = Reembolso(pedido_id, valor, hoje, inicial=True)
        return list(conferidos.values())
