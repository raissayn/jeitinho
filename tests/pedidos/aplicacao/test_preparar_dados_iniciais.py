"""Preparar dados iniciais: seção 6.3 da especificação de Pedidos."""

from datetime import date

import pytest

from jeitinho.pedidos.aplicacao.preparar_dados_iniciais import (
    PedidoInicial,
    PrepararDadosIniciais,
)
from jeitinho.pedidos.aplicacao.repositorio_lojas import ConversaJaPreparada
from jeitinho.pedidos.dominio.falha import DadosIniciaisRecusados, MotivoDaRecusa
from jeitinho.pedidos.dominio.loja import Loja
from jeitinho.pedidos.dominio.pedido import Pedido
from pedidos.aplicacao.repositorio_lojas_em_memoria import RepositorioLojasEmMemoria

HOJE = date(2026, 3, 30)
ENTREGA = date(2026, 3, 27)
MOCHILA = PedidoInicial("1042", "carla", "mochila", 150_00, ENTREGA)
CANECA = PedidoInicial("1043", "joao", "caneca", 40_00, None, True, True, True)


class GravacaoInterrompida(Exception):
    pass


class RepositorioQueFalhaUmaVez(RepositorioLojasEmMemoria):
    def __init__(self) -> None:
        super().__init__()
        self._vai_falhar = True

    def guardar_nova(self, conversa_id: str, loja: Loja) -> None:
        if self._vai_falhar:
            self._vai_falhar = False
            raise GravacaoInterrompida
        super().guardar_nova(conversa_id, loja)


def preparar(lojas, *pedidos: PedidoInicial) -> None:
    PrepararDadosIniciais(lojas).executar(
        conversa_id="conversa-1", hoje=HOJE, clientes={"carla", "joao"}, pedidos=pedidos
    )


def test_guarda_a_loja_com_todos_os_dados():
    lojas = RepositorioLojasEmMemoria()

    preparar(lojas, MOCHILA, CANECA)

    assert lojas.buscar("conversa-1") == Loja(
        hoje=HOJE,
        clientes={"carla", "joao"},
        pedidos=[
            Pedido("1042", "carla", "mochila", 150_00, ENTREGA),
            Pedido("1043", "joao", "caneca", 40_00, None, True, True, True),
        ],
    )


def test_pe_17_um_pedido_invalido_impede_a_gravacao_inteira():
    lojas = RepositorioLojasEmMemoria()
    sem_valor = PedidoInicial("1044", "carla", "fone", 0, ENTREGA)

    with pytest.raises(DadosIniciaisRecusados) as recusa:
        preparar(lojas, MOCHILA, sem_valor, CANECA)

    assert recusa.value.motivo is MotivoDaRecusa.VALOR_INVALIDO
    assert lojas.buscar("conversa-1") is None


def test_pe_18_conversa_ja_preparada_e_recusada_e_nada_muda():
    lojas = RepositorioLojasEmMemoria()
    preparar(lojas, MOCHILA)
    antes = lojas.buscar("conversa-1")

    with pytest.raises(ConversaJaPreparada):
        preparar(lojas, CANECA)

    assert lojas.buscar("conversa-1") == antes


def test_pe_24_falha_na_gravacao_aparece_e_permite_preparar_de_novo():
    lojas = RepositorioQueFalhaUmaVez()

    with pytest.raises(GravacaoInterrompida):
        preparar(lojas, MOCHILA)
    assert lojas.buscar("conversa-1") is None

    preparar(lojas, MOCHILA)
    assert lojas.buscar("conversa-1") is not None
