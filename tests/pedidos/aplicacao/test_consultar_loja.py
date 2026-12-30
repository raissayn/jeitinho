"""Consultar loja: PE-25 da especificação de Pedidos."""

from datetime import date

import pytest

from jeitinho.pedidos.aplicacao.consultar_loja import ConsultarLoja
from jeitinho.pedidos.aplicacao.consultar_pedido import ConversaNaoPreparada
from jeitinho.pedidos.aplicacao.preparar_dados_iniciais import PrepararDadosIniciais
from jeitinho.pedidos.dominio.falha import ClienteDesconhecido
from pedidos.aplicacao.repositorio_lojas_em_memoria import RepositorioLojasEmMemoria

HOJE = date(2031, 1, 2)


@pytest.fixture
def consultar():
    lojas = RepositorioLojasEmMemoria()
    PrepararDadosIniciais(lojas).executar(
        conversa_id="conversa-1", hoje=HOJE, clientes={"carla"}, pedidos=[]
    )
    return ConsultarLoja(lojas).executar


def test_pe_25_informa_a_data_de_hoje(consultar):
    assert consultar(conversa_id="conversa-1", cliente_id="carla") == HOJE


def test_pe_25_loja_nao_preparada_e_erro(consultar):
    with pytest.raises(ConversaNaoPreparada):
        consultar(conversa_id="conversa-2", cliente_id="carla")


def test_pe_25_cliente_que_nao_e_da_loja_e_erro(consultar):
    with pytest.raises(ClienteDesconhecido):
        consultar(conversa_id="conversa-1", cliente_id="joao")
