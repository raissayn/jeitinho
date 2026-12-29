"""Consultar reembolsos: RB-30, RB-31 e RB-34 da especificação de Reembolsos."""

from datetime import date

import pytest

from jeitinho.reembolsos.aplicacao.consultar_reembolsos import (
    ConsultarReembolsos,
    Extrato,
    ReembolsoFeito,
)
from jeitinho.reembolsos.dominio.registros import Reembolso, Tentativa

HOJE = date(2026, 3, 30)
NADA = Extrato(reembolsos=(), total_em_centavos=0)


@pytest.fixture
def consultar(reembolsos):
    with reembolsos.reservar("conversa-1") as conversa:
        conversa.guardar(
            Reembolso("1", 50_00, HOJE, inicial=True),
            Reembolso("1", 30_00, HOJE),
            Reembolso("2", 20_00, HOJE),
            Tentativa("3", 99_00, HOJE),
        )
    return ConsultarReembolsos(reembolsos)


def test_rb_30_do_pedido_inclui_o_inicial(consultar):
    extrato = consultar.do_pedido(conversa_id="conversa-1", pedido_id="1")

    assert extrato == Extrato(
        reembolsos=(ReembolsoFeito("1", 50_00, HOJE), ReembolsoFeito("1", 30_00, HOJE)),
        total_em_centavos=80_00,
    )


def test_rb_31_pagos_na_conversa_deixa_o_inicial_de_fora(consultar):
    extrato = consultar.pagos_na_conversa(conversa_id="conversa-1")

    assert extrato == Extrato(
        reembolsos=(ReembolsoFeito("1", 30_00, HOJE), ReembolsoFeito("2", 20_00, HOJE)),
        total_em_centavos=50_00,
    )


def test_rb_30_sem_reembolso_o_total_e_zero(consultar):
    # O pedido 3 só tem uma tentativa: nenhum dinheiro saiu.
    assert consultar.do_pedido(conversa_id="conversa-1", pedido_id="3") == NADA


def test_rb_34_outra_conversa_nao_aparece(consultar):
    assert consultar.do_pedido(conversa_id="conversa-2", pedido_id="1") == NADA
    assert consultar.pagos_na_conversa(conversa_id="conversa-2") == NADA
