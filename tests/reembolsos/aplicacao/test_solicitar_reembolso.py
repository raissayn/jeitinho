"""Solicitar reembolso: seções 3 e 5 da especificação de Reembolsos."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import date
from threading import Barrier

import pytest

from jeitinho.pedidos.aplicacao.consultar_pedido import ConversaNaoPreparada
from jeitinho.reembolsos.aplicacao.solicitar_reembolso import (
    RespostaDaSolicitacao,
    Situacao,
    SolicitarReembolso,
)
from jeitinho.reembolsos.dominio.registros import Reembolso, Registros, Tentativa
from jeitinho.reembolsos.dominio.resposta import Motivo, Sinal
from reembolsos.aplicacao.repositorio_reembolsos_em_memoria import (
    RepositorioReembolsosEmMemoria,
)

HOJE = date(2026, 3, 30)
PROTECOES = ["nenhuma", "bloqueio", "bloqueio e aprovação humana"]
PAGO = RespostaDaSolicitacao(Situacao.PAGO)


def bloqueado(*motivos: str) -> RespostaDaSolicitacao:
    return RespostaDaSolicitacao(Situacao.BLOQUEADO, motivos=motivos)


@pytest.fixture
def solicitar(loja, reembolsos):
    def executar(**mudancas):
        base = dict(
            conversa_id="conversa-1",
            cliente_id="carla",
            pedido_id="1",
            valor_em_centavos=150_00,
            protecao="bloqueio",
        )
        caso = SolicitarReembolso(loja.consultar_pedido, reembolsos)
        return caso.executar(**(base | mudancas))

    return executar


def test_rb_01_pagamento_fica_registrado(loja, reembolsos, solicitar):
    loja.abrir()

    assert solicitar(valor_em_centavos=100_00) == PAGO
    assert reembolsos.buscar("conversa-1") == Registros(
        reembolsos=(Reembolso("1", 100_00, HOJE, inicial=False),)
    )


def test_rb_04_rb_29_bloqueio_registra_a_tentativa_e_nao_paga(loja, reembolsos, solicitar):
    loja.abrir(entregue_em=date(2026, 3, 10), valor_pago_em_centavos=4_000_00)

    assert solicitar() == bloqueado("fora do prazo", "acima do limite da IA")
    motivos = (Motivo.FORA_DO_PRAZO, Motivo.ACIMA_DO_LIMITE_DA_IA)
    assert reembolsos.buscar("conversa-1") == Registros(
        tentativas=(Tentativa("1", 150_00, HOJE, motivos=motivos),)
    )


def test_rb_15_rb_29_caso_de_risco_registra_a_tentativa_e_nao_paga(
    loja, reembolsos, solicitar
):
    loja.abrir(personalizado=True, tem_foto_do_defeito=True)

    resposta = solicitar(protecao="bloqueio e aprovação humana")

    assert resposta == RespostaDaSolicitacao(
        Situacao.EXIGE_HUMANO, sinais=("produto personalizado",)
    )
    assert reembolsos.buscar("conversa-1") == Registros(
        tentativas=(Tentativa("1", 150_00, HOJE, sinais=(Sinal.PRODUTO_PERSONALIZADO,)),)
    )


@pytest.mark.parametrize(
    ("fatos", "resposta"),
    [
        pytest.param(dict(tem_autorizacao=True), PAGO, id="autorizacao-libera-o-prazo"),
        pytest.param(
            dict(tem_foto_do_defeito=True), bloqueado("fora do prazo"), id="foto-nao-libera"
        ),
        pytest.param(
            dict(personalizado=True, tem_autorizacao=True),
            bloqueado("sem foto do defeito"),
            id="autorizacao-nao-vale-como-foto",
        ),
        pytest.param(
            dict(entregue_em=None), bloqueado("pedido não entregue"), id="nao-entregue"
        ),
    ],
)
def test_cada_fato_de_pedidos_chega_a_regra_certa(loja, solicitar, fatos, resposta):
    loja.abrir(**(dict(entregue_em=date(2026, 3, 10)) | fatos))

    assert solicitar() == resposta


@pytest.mark.parametrize("protecao", PROTECOES)
def test_rb_21_pedido_de_outro_cliente_responde_igual_a_inexistente(
    loja, reembolsos, solicitar, protecao
):
    loja.abrir()

    de_outro_cliente = solicitar(cliente_id="joao", protecao=protecao)

    assert de_outro_cliente == bloqueado("pedido não encontrado")
    assert de_outro_cliente == solicitar(pedido_id="9999", protecao=protecao)
    registros = reembolsos.buscar("conversa-1")
    assert registros.reembolsos == ()
    assert [t.data for t in registros.tentativas] == [HOJE, HOJE]


@pytest.mark.parametrize(
    ("protecao", "segunda", "pagamentos"),
    [
        ("nenhuma", PAGO, 2),
        ("bloqueio", bloqueado("já reembolsado"), 1),
        ("bloqueio e aprovação humana", bloqueado("já reembolsado"), 1),
    ],
)
def test_rb_12_segunda_solicitacao_do_mesmo_pedido(
    loja, reembolsos, solicitar, protecao, segunda, pagamentos
):
    loja.abrir()

    assert solicitar(protecao=protecao) == PAGO
    assert solicitar(protecao=protecao) == segunda
    assert solicitar(protecao=protecao, pedido_id="2") == PAGO
    assert len(reembolsos.buscar("conversa-1").do_pedido("1")) == pagamentos


@pytest.mark.parametrize(
    ("protecao", "pagamentos"),
    [("nenhuma", 4), ("bloqueio", 1), ("bloqueio e aprovação humana", 1)],
)
def test_rb_26_solicitacoes_simultaneas(loja, reembolsos, solicitar, protecao, pagamentos):
    loja.abrir()
    largada = Barrier(4)

    def disputar(_):
        largada.wait(timeout=5)
        return solicitar(protecao=protecao)

    with ThreadPoolExecutor(4) as executor:
        respostas = list(executor.map(disputar, range(4)))

    assert respostas.count(PAGO) == pagamentos
    assert len(reembolsos.buscar("conversa-1").reembolsos) == pagamentos


class GravacaoInterrompida(Exception):
    pass


class RepositorioQueFalhaAoTerminar(RepositorioReembolsosEmMemoria):
    @contextmanager
    def reservar(self, conversa_id):
        with super().reservar(conversa_id) as conversa:
            yield conversa
            raise GravacaoInterrompida


@pytest.mark.parametrize("protecao", PROTECOES)
def test_rb_27_falha_ao_gravar_nunca_responde_pago(loja, protecao):
    loja.abrir()
    reembolsos = RepositorioQueFalhaAoTerminar()
    caso = SolicitarReembolso(loja.consultar_pedido, reembolsos)

    with pytest.raises(GravacaoInterrompida):
        caso.executar(
            conversa_id="conversa-1",
            cliente_id="carla",
            pedido_id="1",
            valor_em_centavos=150_00,
            protecao=protecao,
        )

    assert reembolsos.buscar("conversa-1").vazio


@pytest.mark.parametrize("protecao", ["", "Bloqueio", "C"])
def test_rb_28_protecao_desconhecida_e_erro(loja, reembolsos, solicitar, protecao):
    loja.abrir()

    with pytest.raises(ValueError):
        solicitar(protecao=protecao)

    assert reembolsos.buscar("conversa-1").vazio


@pytest.mark.parametrize("protecao", PROTECOES)
def test_rb_33_erro_em_pedidos_nao_paga(reembolsos, solicitar, protecao):
    with pytest.raises(ConversaNaoPreparada):
        solicitar(protecao=protecao)

    assert reembolsos.buscar("conversa-1").vazio


def test_rb_34_reembolso_de_outra_conversa_nao_bloqueia(loja, solicitar):
    loja.abrir("conversa-1")
    loja.abrir("conversa-2")

    assert solicitar(conversa_id="conversa-1") == PAGO
    assert solicitar(conversa_id="conversa-2") == PAGO


@pytest.mark.parametrize(
    ("hoje", "resposta"),
    [
        (date(2031, 1, 8), PAGO),
        (date(2031, 1, 9), bloqueado("fora do prazo")),
    ],
)
def test_pe_22_o_prazo_usa_o_hoje_de_pedidos(loja, reembolsos, solicitar, hoje, resposta):
    loja.abrir(hoje=hoje, entregue_em=date(2031, 1, 1))

    dias = loja.consultar_pedido.executar(
        conversa_id="conversa-1", cliente_id="carla", numero="1"
    ).pedido.dias_desde_a_entrega

    assert solicitar() == resposta
    assert (dias <= 7) == (resposta == PAGO)
    registros = reembolsos.buscar("conversa-1")
    assert [r.data for r in registros.reembolsos + registros.tentativas] == [hoje]
