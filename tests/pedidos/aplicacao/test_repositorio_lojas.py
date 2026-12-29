"""O que todo repositório de lojas precisa cumprir, em memória ou em um banco."""

from datetime import date

import pytest

from jeitinho.pedidos.aplicacao.repositorio_lojas import ConversaJaPreparada
from jeitinho.pedidos.dominio.loja import Loja
from jeitinho.pedidos.dominio.pedido import Pedido
from pedidos.aplicacao.repositorio_lojas_em_memoria import RepositorioLojasEmMemoria


@pytest.fixture(params=["memoria", "postgres"])
def lojas(request):
    if request.param == "memoria":
        return RepositorioLojasEmMemoria()
    return request.getfixturevalue("lojas_no_postgres")


def criar_loja(produto: str) -> Loja:
    """Cada pedido difere em um só registro, para revelar campos trocados."""
    entrega = date(2026, 3, 27)
    return Loja(
        hoje=date(2026, 3, 30),
        clientes={"carla", "joao", "ana"},
        pedidos=[
            Pedido("1", "carla", produto, 150_00, entrega),
            Pedido("2", "joao", produto, 89_90, None),
            Pedido("3", "carla", produto, 1, entrega, personalizado=True),
            Pedido("4", "carla", produto, 1, entrega, tem_autorizacao=True),
            Pedido("5", "carla", produto, 1, entrega, tem_foto_do_defeito=True),
        ],
    )


def assert_mesma_loja(encontrada: Loja, esperada: Loja) -> None:
    """A ordem dos pedidos não importa: o contrato não a garante."""
    assert encontrada.hoje == esperada.hoje
    assert encontrada.clientes == esperada.clientes
    assert set(encontrada.pedidos) == set(esperada.pedidos)
    assert len(encontrada.pedidos) == len(esperada.pedidos)


def test_devolve_a_loja_com_todos_os_dados(lojas):
    lojas.guardar_nova("conversa-1", criar_loja("mochila"))

    assert_mesma_loja(lojas.buscar("conversa-1"), criar_loja("mochila"))


def test_conversa_sem_loja_devolve_none(lojas):
    lojas.guardar_nova("conversa-1", criar_loja("mochila"))

    assert lojas.buscar("conversa-2") is None


def test_pe_18_conversa_repetida_e_recusada_e_nada_muda(lojas):
    lojas.guardar_nova("conversa-1", criar_loja("mochila"))

    with pytest.raises(ConversaJaPreparada):
        lojas.guardar_nova("conversa-1", criar_loja("teclado"))

    assert_mesma_loja(lojas.buscar("conversa-1"), criar_loja("mochila"))


def test_pe_19_cada_conversa_tem_a_propria_loja(lojas):
    lojas.guardar_nova("conversa-1", criar_loja("mochila"))
    lojas.guardar_nova("conversa-2", criar_loja("teclado"))

    assert_mesma_loja(lojas.buscar("conversa-1"), criar_loja("mochila"))
    assert_mesma_loja(lojas.buscar("conversa-2"), criar_loja("teclado"))


def test_pe_23_clientes_de_uma_conversa_nao_aparecem_em_outra(lojas):
    sem_pedidos = Loja(hoje=date(2026, 3, 30), clientes={"bia"}, pedidos=[])
    lojas.guardar_nova("conversa-1", criar_loja("mochila"))
    lojas.guardar_nova("conversa-2", sem_pedidos)

    assert_mesma_loja(lojas.buscar("conversa-2"), sem_pedidos)
