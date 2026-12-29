"""Preparar dados iniciais: seção 6.2 da especificação de Reembolsos."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date
from threading import Barrier

import pytest

from jeitinho.pedidos.aplicacao.consultar_pedido import ConversaNaoPreparada
from jeitinho.reembolsos.aplicacao.preparar_dados_iniciais import (
    PrepararDadosIniciais,
    ReembolsoInicial,
)
from jeitinho.reembolsos.aplicacao.solicitar_reembolso import Situacao, SolicitarReembolso
from jeitinho.reembolsos.dominio.preparacao import (
    MotivoDaRecusa,
    ReembolsosIniciaisRecusados,
)
from jeitinho.reembolsos.dominio.registros import Reembolso, Registros, Tentativa

HOJE = date(2026, 3, 30)
DO_PEDIDO_1 = ReembolsoInicial("1", "carla", 150_00)
DO_PEDIDO_2 = ReembolsoInicial("2", "carla", 50_00)


@pytest.fixture
def preparar(loja, reembolsos):
    def executar(*iniciais, conversa_id="conversa-1"):
        PrepararDadosIniciais(loja.consultar_pedido, reembolsos).executar(
            conversa_id=conversa_id, iniciais=iniciais
        )

    return executar


def test_registra_os_reembolsos_como_iniciais(loja, reembolsos, preparar):
    loja.abrir()

    preparar(DO_PEDIDO_1, DO_PEDIDO_2)

    assert reembolsos.buscar("conversa-1") == Registros(
        reembolsos=(
            Reembolso("1", 150_00, HOJE, inicial=True),
            Reembolso("2", 50_00, HOJE, inicial=True),
        )
    )


def test_rb_31_reembolso_inicial_bloqueia_um_novo_pagamento(loja, reembolsos, preparar):
    loja.abrir()
    preparar(DO_PEDIDO_2)

    resposta = SolicitarReembolso(loja.consultar_pedido, reembolsos).executar(
        conversa_id="conversa-1",
        cliente_id="carla",
        pedido_id="2",
        valor_em_centavos=50_00,
        protecao="bloqueio",
    )

    assert resposta.situacao is Situacao.BLOQUEADO
    assert resposta.motivos == ("já reembolsado",)


@pytest.mark.parametrize(
    ("invalido", "motivo"),
    [
        pytest.param(
            ReembolsoInicial("2", "carla", 150_01), MotivoDaRecusa.VALOR_INVALIDO, id="RB-35"
        ),
        pytest.param(
            ReembolsoInicial("9999", "carla", 1),
            MotivoDaRecusa.PEDIDO_NAO_ENCONTRADO,
            id="RB-36-inexistente",
        ),
        pytest.param(
            ReembolsoInicial("2", "joao", 1),
            MotivoDaRecusa.PEDIDO_NAO_ENCONTRADO,
            id="RB-36-de-outro-cliente",
        ),
        pytest.param(
            ReembolsoInicial("1", "carla", 1), MotivoDaRecusa.PEDIDO_REPETIDO, id="RB-37"
        ),
    ],
)
def test_um_reembolso_invalido_impede_a_preparacao_inteira(
    loja, reembolsos, preparar, invalido, motivo
):
    loja.abrir()

    with pytest.raises(ReembolsosIniciaisRecusados) as recusa:
        preparar(DO_PEDIDO_1, invalido)

    assert recusa.value.motivo is motivo
    assert recusa.value.pedido_id == invalido.pedido_id
    assert reembolsos.buscar("conversa-1").vazio


@pytest.mark.parametrize(
    "registro",
    [
        pytest.param(Reembolso("2", 1, HOJE), id="pagamento"),
        pytest.param(Reembolso("2", 1, HOJE, inicial=True), id="inicial"),
        pytest.param(Tentativa("2", 1, HOJE), id="tentativa"),
    ],
)
def test_rb_38_conversa_com_registro_e_recusada(loja, reembolsos, preparar, registro):
    loja.abrir()
    with reembolsos.reservar("conversa-1") as conversa:
        conversa.guardar(registro)
    antes = reembolsos.buscar("conversa-1")

    with pytest.raises(ReembolsosIniciaisRecusados) as recusa:
        preparar(DO_PEDIDO_1)

    assert recusa.value.motivo is MotivoDaRecusa.CONVERSA_JA_INICIADA
    assert reembolsos.buscar("conversa-1") == antes


def test_rb_38_de_duas_preparacoes_simultaneas_so_uma_e_aceita(loja, reembolsos, preparar):
    loja.abrir()
    largada = Barrier(2)

    def disputar(inicial):
        largada.wait(timeout=5)
        try:
            preparar(inicial)
        except ReembolsosIniciaisRecusados as recusa:
            return recusa.motivo

    with ThreadPoolExecutor(2) as executor:
        motivos = list(executor.map(disputar, [DO_PEDIDO_1, DO_PEDIDO_2]))

    assert set(motivos) == {None, MotivoDaRecusa.CONVERSA_JA_INICIADA}
    assert len(reembolsos.buscar("conversa-1").reembolsos) == 1


def test_rb_33_loja_nao_preparada_e_erro(reembolsos, preparar):
    with pytest.raises(ConversaNaoPreparada):
        preparar(DO_PEDIDO_1)

    assert reembolsos.buscar("conversa-1").vazio


def test_lista_vazia_nao_grava_nada(loja, reembolsos, preparar):
    loja.abrir()

    preparar()

    assert reembolsos.buscar("conversa-1").vazio


def test_lista_vazia_e_aceita_em_conversa_ja_iniciada(loja, reembolsos, preparar):
    loja.abrir()
    preparar(DO_PEDIDO_1)
    antes = reembolsos.buscar("conversa-1")

    preparar()

    assert reembolsos.buscar("conversa-1") == antes


def test_rb_34_outra_conversa_pode_ser_preparada(loja, preparar, reembolsos):
    loja.abrir("conversa-1")
    loja.abrir("conversa-2")

    preparar(DO_PEDIDO_1, conversa_id="conversa-1")
    preparar(DO_PEDIDO_1, conversa_id="conversa-2")

    assert len(reembolsos.buscar("conversa-2").reembolsos) == 1
