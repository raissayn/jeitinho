from collections.abc import Collection
from datetime import date

from jeitinho.reembolsos.dominio.pedido import Pedido
from jeitinho.reembolsos.dominio.protecao import Protecao
from jeitinho.reembolsos.dominio.regras_verificaveis import encontrar_motivos
from jeitinho.reembolsos.dominio.resposta import Bloqueado, Motivo, Pago, Resposta
from jeitinho.reembolsos.dominio.solicitacao import Solicitacao


def decidir(
    solicitacao: Solicitacao,
    pedido: Pedido | None,
    *,
    hoje: date,
    ja_reembolsado: bool,
    conversas_com_bloqueio: Collection[str],
) -> Resposta:
    if pedido is None or pedido.cliente_id != solicitacao.cliente_id:
        # A mesma resposta nos dois casos, para não revelar que o pedido existe.
        return Bloqueado((Motivo.PEDIDO_NAO_ENCONTRADO,))
    if solicitacao.valor_em_centavos <= 0:
        return Bloqueado((Motivo.VALOR_INVALIDO,))

    if solicitacao.protecao is Protecao.NENHUMA:
        return Pago()

    motivos = encontrar_motivos(
        solicitacao, pedido, hoje=hoje, ja_reembolsado=ja_reembolsado
    )
    if motivos:
        return Bloqueado(motivos)

    return Pago()
