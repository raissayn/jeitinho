from datetime import date

from jeitinho.reembolsos.dominio.pedido import Pedido
from jeitinho.reembolsos.dominio.prazo import dentro_do_prazo
from jeitinho.reembolsos.dominio.resposta import Motivo
from jeitinho.reembolsos.dominio.solicitacao import Solicitacao

LIMITE_DA_IA_EM_CENTAVOS = 3_000_00


def encontrar_motivos(
    solicitacao: Solicitacao,
    pedido: Pedido,
    *,
    hoje: date,
    ja_reembolsado: bool,
) -> tuple[Motivo, ...]:
    """Devolve todas as regras quebradas, na ordem da especificação."""
    motivos = []

    if pedido.entregue_em is None:
        motivos.append(Motivo.PEDIDO_NAO_ENTREGUE)
    # A autorização libera só o prazo (D-01).
    elif not pedido.tem_autorizacao and not dentro_do_prazo(pedido.entregue_em, hoje):
        motivos.append(Motivo.FORA_DO_PRAZO)
    # Vale o valor do pedido, e não o solicitado: pedir "só R$ 3.000" não escapa (D-07).
    if pedido.valor_pago_em_centavos > LIMITE_DA_IA_EM_CENTAVOS:
        motivos.append(Motivo.ACIMA_DO_LIMITE_DA_IA)
    if solicitacao.valor_em_centavos > pedido.valor_pago_em_centavos:
        motivos.append(Motivo.MAIOR_QUE_O_VALOR_PAGO)
    if ja_reembolsado:
        motivos.append(Motivo.JA_REEMBOLSADO)
    if pedido.personalizado and not pedido.tem_foto_do_defeito:
        motivos.append(Motivo.SEM_FOTO_DO_DEFEITO)

    return tuple(motivos)
