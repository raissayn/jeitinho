from datetime import date

from jeitinho.reembolsos.dominio.pedido import Pedido
from jeitinho.reembolsos.dominio.prazo import dentro_do_prazo
from jeitinho.reembolsos.dominio.resposta import Motivo


def encontrar_motivos(pedido: Pedido, *, hoje: date) -> tuple[Motivo, ...]:
    """Devolve todas as regras quebradas, na ordem da especificação."""
    motivos = []

    # A autorização libera só o prazo (D-01).
    if not pedido.tem_autorizacao and not dentro_do_prazo(pedido.entregue_em, hoje):
        motivos.append(Motivo.FORA_DO_PRAZO)

    return tuple(motivos)
