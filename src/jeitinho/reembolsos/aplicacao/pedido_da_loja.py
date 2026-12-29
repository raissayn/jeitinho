from datetime import date

from jeitinho.pedidos.aplicacao.consultar_pedido import ConsultarPedido
from jeitinho.reembolsos.dominio.pedido import Pedido


def buscar_pedido(
    pedidos: ConsultarPedido, *, conversa_id: str, cliente_id: str, pedido_id: str
) -> tuple[Pedido | None, date]:
    """Traz de Pedidos o que Reembolsos precisa e a data de "hoje" da conversa (AR-11).

    Um erro de Pedidos sobe até quem chamou, e nada é pago (RB-33).
    """
    consulta = pedidos.executar(
        conversa_id=conversa_id, cliente_id=cliente_id, numero=pedido_id
    )
    fatos = consulta.pedido
    if fatos is None:
        return None, consulta.hoje

    pedido = Pedido(
        valor_pago_em_centavos=fatos.valor_pago_em_centavos,
        entregue_em=fatos.entregue_em,
        tem_autorizacao=fatos.tem_autorizacao,
        personalizado=fatos.personalizado,
        tem_foto_do_defeito=fatos.tem_foto_do_defeito,
    )
    return pedido, consulta.hoje
