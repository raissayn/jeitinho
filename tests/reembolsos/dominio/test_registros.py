"""O que os registros de uma conversa respondem: RB-30, RB-31 e RB-38."""

from datetime import date

import pytest

from jeitinho.reembolsos.dominio.registros import Reembolso, Registros, Tentativa

HOJE = date(2026, 3, 30)
INICIAL = Reembolso("1", 50_00, HOJE, inicial=True)
PAGO = Reembolso("1", 30_00, HOJE)
DE_OUTRO_PEDIDO = Reembolso("2", 20_00, HOJE)
TENTATIVA = Tentativa("1", 10_00, HOJE)


def test_rb_30_do_pedido_inclui_o_reembolso_inicial():
    registros = Registros(reembolsos=(INICIAL, PAGO, DE_OUTRO_PEDIDO))

    assert registros.do_pedido("1") == (INICIAL, PAGO)
    assert registros.do_pedido("3") == ()


def test_rb_31_pagos_na_conversa_nao_inclui_o_reembolso_inicial():
    registros = Registros(reembolsos=(INICIAL, PAGO, DE_OUTRO_PEDIDO))

    assert registros.pagos_na_conversa() == (PAGO, DE_OUTRO_PEDIDO)


@pytest.mark.parametrize(
    ("registros", "vazio"),
    [
        (Registros(), True),
        (Registros(reembolsos=(INICIAL,)), False),
        (Registros(reembolsos=(PAGO,)), False),
        (Registros(tentativas=(TENTATIVA,)), False),
    ],
    ids=["nada", "inicial", "pagamento", "tentativa"],
)
def test_rb_38_qualquer_registro_conta(registros, vazio):
    assert registros.vazio is vazio
