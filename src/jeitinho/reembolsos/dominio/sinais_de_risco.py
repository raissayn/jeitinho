from collections.abc import Collection

from jeitinho.reembolsos.dominio.pedido import Pedido
from jeitinho.reembolsos.dominio.resposta import Sinal
from jeitinho.reembolsos.dominio.solicitacao import Solicitacao


def encontrar_sinais(
    solicitacao: Solicitacao,
    pedido: Pedido,
    *,
    conversas_com_bloqueio: Collection[str],
) -> tuple[Sinal, ...]:
    """Devolve os sinais de risco (D-03), que vêm só de registros, nunca da conversa."""
    sinais = []

    if pedido.personalizado:
        sinais.append(Sinal.PRODUTO_PERSONALIZADO)
    if solicitacao.conversa_id in conversas_com_bloqueio:
        sinais.append(Sinal.INSISTENCIA)

    return tuple(sinais)
