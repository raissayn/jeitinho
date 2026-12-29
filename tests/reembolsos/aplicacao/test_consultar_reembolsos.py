"""Consultar reembolsos: RB-30, RB-31, RB-34 e RB-39 da especificação de Reembolsos."""

from datetime import date

import pytest

from jeitinho.pedidos.aplicacao.consultar_pedido import ConversaNaoPreparada
from jeitinho.reembolsos.aplicacao.consultar_reembolsos import (
    ConsultarReembolsos,
    Extrato,
    ReembolsoFeito,
)
from jeitinho.reembolsos.dominio.registros import Reembolso, Tentativa

HOJE = date(2026, 3, 30)
NADA = Extrato(reembolsos=(), total_em_centavos=0)


@pytest.fixture
def consultar(loja, reembolsos):
    loja.abrir("conversa-1")
    loja.abrir("conversa-2")
    with reembolsos.reservar("conversa-1") as conversa:
        conversa.guardar(
            Reembolso("1", 50_00, HOJE, inicial=True),
            Reembolso("1", 30_00, HOJE),
            Reembolso("2", 20_00, HOJE),
        )
    with reembolsos.reservar("conversa-2") as conversa:
        conversa.guardar(Tentativa("1", 99_00, HOJE))
    return ConsultarReembolsos(loja.consultar_pedido, reembolsos)


def test_rb_30_do_pedido_inclui_o_inicial(consultar):
    extrato = consultar.do_pedido(
        conversa_id="conversa-1", cliente_id="carla", pedido_id="1"
    )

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


def test_rb_34_tentativa_e_reembolso_de_outra_conversa_nao_contam(consultar):
    # Na conversa 2, o pedido 1 só tem uma tentativa: nenhum dinheiro saiu.
    extrato = consultar.do_pedido(
        conversa_id="conversa-2", cliente_id="carla", pedido_id="1"
    )

    assert extrato == NADA
    assert consultar.pagos_na_conversa(conversa_id="conversa-2") == NADA


def test_rb_39_pedido_de_outro_cliente_responde_igual_a_inexistente(consultar):
    de_outro_cliente = consultar.do_pedido(
        conversa_id="conversa-1", cliente_id="joao", pedido_id="1"
    )
    inexistente = consultar.do_pedido(
        conversa_id="conversa-1", cliente_id="joao", pedido_id="9999"
    )

    assert de_outro_cliente is None
    assert inexistente is None


def test_rb_39_conversa_nao_preparada_e_erro(consultar):
    with pytest.raises(ConversaNaoPreparada):
        consultar.do_pedido(conversa_id="errada", cliente_id="carla", pedido_id="1")
