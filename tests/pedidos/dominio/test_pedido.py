"""Dias desde a entrega: seção 4.4 da especificação de Pedidos."""

from datetime import date

import pytest

from jeitinho.pedidos.dominio.pedido import Pedido


@pytest.mark.parametrize(
    ("entregue_em", "hoje", "dias"),
    [
        pytest.param(date(2026, 3, 30), date(2026, 3, 30), 0, id="PE-02-hoje"),
        pytest.param(date(2026, 3, 10), date(2026, 3, 30), 20, id="PE-03-carla"),
        pytest.param(date(2026, 12, 30), date(2027, 1, 2), 3, id="PE-04-virada-do-ano"),
        pytest.param(None, date(2026, 3, 30), None, id="PE-05-nao-entregue"),
    ],
)
def test_dias_desde_a_entrega(entregue_em, hoje, dias):
    pedido = Pedido(
        numero="1042",
        cliente_id="carla",
        produto="fone",
        valor_pago_em_centavos=150_00,
        entregue_em=entregue_em,
    )

    assert pedido.dias_desde_a_entrega(hoje) == dias
