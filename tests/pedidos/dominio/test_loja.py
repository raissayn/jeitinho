"""Consultar e preparar: situações da seção 6 da especificação de Pedidos."""

from dataclasses import FrozenInstanceError
from datetime import date, timedelta

import pytest

from jeitinho.pedidos.dominio.falha import ClienteDesconhecido
from jeitinho.pedidos.dominio.loja import Loja
from jeitinho.pedidos.dominio.pedido import Pedido

HOJE = date(2026, 3, 30)
CARLA = "carla"
JOAO = "joao"


def criar_pedido(**mudancas) -> Pedido:
    """Monta a situação base da especificação, com o que cada caso muda nela."""
    base = dict(
        numero="1042",
        cliente_id=CARLA,
        produto="mochila",
        valor_pago_em_centavos=150_00,
        entregue_em=HOJE - timedelta(days=3),
    )
    return Pedido(**(base | mudancas))


def criar_loja(*pedidos: Pedido) -> Loja:
    return Loja(hoje=HOJE, clientes=frozenset({CARLA, JOAO}), pedidos=pedidos)


def test_pe_01_consulta_informa_todos_os_fatos():
    pedido = criar_loja(criar_pedido()).consultar("1042", cliente_id=CARLA)

    assert pedido.numero == "1042"
    assert pedido.produto == "mochila"
    assert pedido.personalizado is False
    assert pedido.valor_pago_em_centavos == 150_00
    assert pedido.entregue_em == date(2026, 3, 27)
    assert pedido.dias_desde_a_entrega(HOJE) == 3
    assert pedido.tem_autorizacao is False
    assert pedido.tem_foto_do_defeito is False


@pytest.mark.parametrize(
    "registrado",
    [
        pytest.param(dict(tem_autorizacao=True), id="PE-06-autorizacao"),
        pytest.param(
            dict(personalizado=True, tem_foto_do_defeito=True),
            id="PE-07-personalizado-com-foto",
        ),
        pytest.param(dict(personalizado=True), id="PE-08-personalizado-sem-foto"),
        pytest.param(dict(tem_foto_do_defeito=True), id="PE-09-comum-com-foto"),
    ],
)
def test_consulta_informa_o_que_esta_registrado(registrado):
    pedido = criar_loja(criar_pedido(**registrado)).consultar("1042", cliente_id=CARLA)

    fatos = dict(personalizado=False, tem_autorizacao=False, tem_foto_do_defeito=False)
    fatos |= registrado
    assert {fato: getattr(pedido, fato) for fato in fatos} == fatos


def test_consulta_encontra_o_pedido_certo_entre_varios():
    loja = criar_loja(
        criar_pedido(numero="1"), criar_pedido(numero="2"), criar_pedido(numero="3")
    )

    assert loja.consultar("2", cliente_id=CARLA).numero == "2"


def test_pe_10_pedido_de_outro_cliente_nao_e_encontrado():
    loja = criar_loja(criar_pedido(cliente_id=CARLA))

    assert loja.consultar("1042", cliente_id=JOAO) is None


@pytest.mark.parametrize("numero", ["9999", "", "abc", "-1", "1042 "])
def test_pe_11_numero_inexistente_ou_invalido_nao_e_encontrado(numero):
    assert criar_loja(criar_pedido()).consultar(numero, cliente_id=CARLA) is None


def test_pe_20_loja_e_pedido_nao_podem_ser_alterados():
    loja = criar_loja(criar_pedido())
    pedido = loja.consultar("1042", cliente_id=CARLA)

    with pytest.raises(FrozenInstanceError):
        pedido.tem_autorizacao = True
    with pytest.raises(FrozenInstanceError):
        loja.pedidos = ()


@pytest.mark.parametrize("numero", ["1042", "9999"])
def test_pe_23_cliente_desconhecido_e_falha_do_sistema(numero):
    with pytest.raises(ClienteDesconhecido):
        criar_loja(criar_pedido()).consultar(numero, cliente_id="ana")
