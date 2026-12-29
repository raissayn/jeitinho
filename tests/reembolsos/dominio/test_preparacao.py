"""Quais reembolsos iniciais são possíveis: seção 6.2 da especificação de Reembolsos."""

from datetime import date

import pytest

from jeitinho.reembolsos.dominio.pedido import Pedido
from jeitinho.reembolsos.dominio.preparacao import MotivoDaRecusa, motivo_da_recusa

PEDIDO = Pedido(valor_pago_em_centavos=150_00, entregue_em=date(2026, 3, 27))


@pytest.mark.parametrize(
    ("valor", "pedido", "repetido", "motivo"),
    [
        pytest.param(150_00, PEDIDO, False, None, id="valor-total"),
        pytest.param(1, PEDIDO, False, None, id="parcial"),
        pytest.param(0, PEDIDO, False, MotivoDaRecusa.VALOR_INVALIDO, id="RB-35-zero"),
        pytest.param(-1, PEDIDO, False, MotivoDaRecusa.VALOR_INVALIDO, id="RB-35-negativo"),
        pytest.param(
            150_01, PEDIDO, False, MotivoDaRecusa.VALOR_INVALIDO, id="RB-35-maior-que-o-pago"
        ),
        pytest.param(
            150_00, None, False, MotivoDaRecusa.PEDIDO_NAO_ENCONTRADO, id="RB-36"
        ),
        pytest.param(150_00, PEDIDO, True, MotivoDaRecusa.PEDIDO_REPETIDO, id="RB-37"),
    ],
)
def test_reembolso_inicial(valor, pedido, repetido, motivo):
    assert motivo_da_recusa(valor, pedido, repetido=repetido) is motivo
