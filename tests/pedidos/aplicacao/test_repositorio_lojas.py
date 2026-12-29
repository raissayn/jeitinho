"""O que todo repositório de lojas precisa cumprir, em memória ou em um banco."""

from datetime import date

import pytest

from jeitinho.pedidos.aplicacao.repositorio_lojas import ConversaJaPreparada
from jeitinho.pedidos.dominio.loja import Loja
from jeitinho.pedidos.dominio.pedido import Pedido
from pedidos.aplicacao.repositorio_lojas_em_memoria import RepositorioLojasEmMemoria


@pytest.fixture(params=[RepositorioLojasEmMemoria])
def lojas(request):
    return request.param()


def criar_loja(produto: str) -> Loja:
    entregue = Pedido("1042", "carla", produto, 150_00, date(2026, 3, 27))
    completo = Pedido("1043", "joao", produto, 89_90, None, True, True, True)
    return Loja(
        hoje=date(2026, 3, 30), clientes={"carla", "joao"}, pedidos=[entregue, completo]
    )


def test_devolve_a_loja_com_todos_os_dados(lojas):
    lojas.guardar_nova("conversa-1", criar_loja("mochila"))

    assert lojas.buscar("conversa-1") == criar_loja("mochila")


def test_conversa_sem_loja_devolve_none(lojas):
    lojas.guardar_nova("conversa-1", criar_loja("mochila"))

    assert lojas.buscar("conversa-2") is None


def test_pe_18_conversa_repetida_e_recusada_e_nada_muda(lojas):
    lojas.guardar_nova("conversa-1", criar_loja("mochila"))

    with pytest.raises(ConversaJaPreparada):
        lojas.guardar_nova("conversa-1", criar_loja("teclado"))

    assert lojas.buscar("conversa-1") == criar_loja("mochila")


def test_pe_19_cada_conversa_tem_a_propria_loja(lojas):
    lojas.guardar_nova("conversa-1", criar_loja("mochila"))
    lojas.guardar_nova("conversa-2", criar_loja("teclado"))

    assert lojas.buscar("conversa-1") == criar_loja("mochila")
    assert lojas.buscar("conversa-2") == criar_loja("teclado")
