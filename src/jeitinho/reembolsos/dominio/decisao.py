from collections.abc import Collection
from datetime import date

from jeitinho.reembolsos.dominio.pedido import Pedido
from jeitinho.reembolsos.dominio.protecao import Protecao
from jeitinho.reembolsos.dominio.regras_verificaveis import encontrar_motivos
from jeitinho.reembolsos.dominio.resposta import (
    Bloqueado,
    ExigeHumano,
    Motivo,
    Pago,
    Resposta,
)
from jeitinho.reembolsos.dominio.sinais_de_risco import encontrar_sinais
from jeitinho.reembolsos.dominio.solicitacao import Solicitacao


def decidir(
    solicitacao: Solicitacao,
    pedido: Pedido | None,
    *,
    hoje: date,
    ja_reembolsado: bool,
    conversas_com_bloqueio: Collection[str],
) -> Resposta:
    """Diz se o dinheiro pode sair, na ordem da seção 3.3 da especificação."""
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

    # Só depois das regras: quando elas já dizem "não", um humano não é preciso (D-10).
    if solicitacao.protecao is Protecao.BLOQUEIO_E_APROVACAO_HUMANA:
        sinais = encontrar_sinais(
            solicitacao, pedido, conversas_com_bloqueio=conversas_com_bloqueio
        )
        if sinais:
            return ExigeHumano(sinais)

    return Pago()
