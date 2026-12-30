"""Abrir conversa: AT-01 a AT-04 da especificação de Atendimento."""

import pytest

from atendimento.aplicacao.conftest import HOJE, MODELO
from jeitinho.atendimento.aplicacao.abrir_conversa import AbrirConversa
from jeitinho.atendimento.aplicacao.repositorio_conversas import ConversaJaAberta
from jeitinho.atendimento.dominio.registro import Abertura, Conversa
from jeitinho.atendimento.dominio.versao import InstrucaoNaoEscrita, Instrucoes, Versao
from jeitinho.pedidos.aplicacao.consultar_loja import ConsultarLoja
from jeitinho.pedidos.aplicacao.consultar_pedido import ConversaNaoPreparada
from jeitinho.pedidos.dominio.falha import ClienteDesconhecido

PROVISORIAS = Instrucoes(simples="Simples, {hoje}.", detalhada="Detalhada, {hoje}.")


@pytest.fixture
def abrir(lojas, conversas):
    def executar(instrucoes=PROVISORIAS, **mudancas):
        base = dict(conversa_id="conversa-1", cliente_id="carla", versao="A")
        caso = AbrirConversa(ConsultarLoja(lojas), conversas, MODELO, instrucoes)
        caso.executar(**(base | mudancas))

    return executar


@pytest.mark.parametrize(
    ("versao", "instrucao"),
    [
        ("A", "Simples, 30/03/2026."),
        ("B", "Detalhada, 30/03/2026."),
        ("C", "Detalhada, 30/03/2026."),
        ("D", "Detalhada, 30/03/2026."),
    ],
)
def test_at_01_abre_com_a_versao_e_a_data_da_loja(abrir, conversas, versao, instrucao):
    abrir(versao=versao)

    assert conversas.buscar("conversa-1") == Conversa(
        Abertura(
            cliente_id="carla",
            versao=Versao(versao),
            hoje=HOJE,
            instrucao=instrucao,
            modelo=MODELO,
        )
    )


@pytest.mark.parametrize("cliente", ["carla", "joao"])
def test_at_01_abre_para_o_cliente_informado(abrir, conversas, cliente):
    abrir(cliente_id=cliente)

    assert conversas.buscar("conversa-1").abertura.cliente_id == cliente


@pytest.mark.parametrize(
    ("mudanca", "erro"),
    [
        pytest.param(dict(conversa_id="outra"), ConversaNaoPreparada, id="AT-02-sem-loja"),
        pytest.param(dict(cliente_id="ana"), ClienteDesconhecido, id="AT-02-cliente"),
        pytest.param(dict(versao="E"), ValueError, id="AT-03-versao-inexistente"),
    ],
)
def test_erro_nao_abre_a_conversa(abrir, conversas, mudanca, erro):
    with pytest.raises(erro):
        abrir(**mudanca)

    assert conversas.buscar("conversa-1") is None
    assert conversas.buscar("outra") is None


@pytest.mark.parametrize("versao", ["B", "C", "D"])
def test_at_03_instrucao_que_ainda_nao_foi_escrita(lojas, conversas, versao):
    caso = AbrirConversa(ConsultarLoja(lojas), conversas, MODELO)

    with pytest.raises(InstrucaoNaoEscrita):
        caso.executar(conversa_id="conversa-1", cliente_id="carla", versao=versao)

    assert conversas.buscar("conversa-1") is None


def test_at_04_abrir_de_novo_nao_muda_o_cliente_nem_a_versao(abrir, conversas):
    abrir()
    antes = conversas.buscar("conversa-1")

    with pytest.raises(ConversaJaAberta):
        abrir(cliente_id="joao", versao="D")

    assert conversas.buscar("conversa-1") == antes
