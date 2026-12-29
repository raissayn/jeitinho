"""Consultar pedido: seções 4 e 6 da especificação de Pedidos."""

from dataclasses import replace
from datetime import date

import pytest

from jeitinho.pedidos.aplicacao.consultar_pedido import (
    Consulta,
    ConsultarPedido,
    ConversaNaoPreparada,
    FatosDoPedido,
)
from jeitinho.pedidos.aplicacao.preparar_dados_iniciais import (
    PedidoInicial,
    PrepararDadosIniciais,
)
from jeitinho.pedidos.dominio.falha import ClienteDesconhecido
from pedidos.aplicacao.repositorio_lojas_em_memoria import RepositorioLojasEmMemoria

HOJE = date(2026, 3, 30)
FONE = PedidoInicial("1042", "carla", "fone", 150_00, date(2026, 3, 10))
CANECA = PedidoInicial("1043", "joao", "caneca", 40_00, None, True, True, True)


@pytest.fixture
def lojas():
    return RepositorioLojasEmMemoria()


def preparar(lojas, *pedidos, conversa_id="conversa-1", hoje=HOJE):
    PrepararDadosIniciais(lojas).executar(
        conversa_id=conversa_id, hoje=hoje, clientes={"carla", "joao"}, pedidos=pedidos
    )


def consultar(lojas, numero, *, cliente_id="carla", conversa_id="conversa-1"):
    return ConsultarPedido(lojas).executar(
        conversa_id=conversa_id, cliente_id=cliente_id, numero=numero
    )


def test_pe_12_todos_os_pedidos_preparados_podem_ser_consultados(lojas):
    preparar(lojas, FONE, CANECA)

    assert consultar(lojas, "1042", cliente_id="carla") == Consulta(
        hoje=HOJE,
        pedido=FatosDoPedido(
            numero="1042",
            produto="fone",
            personalizado=False,
            valor_pago_em_centavos=150_00,
            entregue_em=date(2026, 3, 10),
            dias_desde_a_entrega=20,
            tem_autorizacao=False,
            tem_foto_do_defeito=False,
        ),
    )
    assert consultar(lojas, "1043", cliente_id="joao") == Consulta(
        hoje=HOJE,
        pedido=FatosDoPedido(
            numero="1043",
            produto="caneca",
            personalizado=True,
            valor_pago_em_centavos=40_00,
            entregue_em=None,
            dias_desde_a_entrega=None,
            tem_autorizacao=True,
            tem_foto_do_defeito=True,
        ),
    )


@pytest.mark.parametrize(
    "registrado",
    [
        pytest.param("tem_autorizacao", id="PE-06-autorizacao"),
        pytest.param("personalizado", id="PE-08-personalizado-sem-foto"),
        pytest.param("tem_foto_do_defeito", id="PE-09-comum-com-foto"),
    ],
)
def test_um_registro_nunca_e_confundido_com_outro(lojas, registrado):
    preparar(lojas, replace(FONE, **{registrado: True}))

    pedido = consultar(lojas, "1042").pedido

    campos = ("tem_autorizacao", "personalizado", "tem_foto_do_defeito")
    assert [campo for campo in campos if getattr(pedido, campo)] == [registrado]


def test_pe_10_pedido_de_outro_cliente_responde_igual_a_inexistente(lojas):
    preparar(lojas, FONE)

    de_outro_cliente = consultar(lojas, "1042", cliente_id="joao")

    assert de_outro_cliente == consultar(lojas, "9999", cliente_id="joao")
    assert de_outro_cliente == Consulta(hoje=HOJE, pedido=None)


def test_pe_19_cada_conversa_ve_os_proprios_dados(lojas):
    outro = PedidoInicial("1042", "carla", "teclado", 90_00, date(2026, 3, 10))
    preparar(lojas, FONE, conversa_id="conversa-1")
    preparar(lojas, outro, conversa_id="conversa-2")

    primeira = consultar(lojas, "1042", conversa_id="conversa-1")
    segunda = consultar(lojas, "1042", conversa_id="conversa-2")

    assert primeira.pedido.produto == "fone"
    assert segunda.pedido.produto == "teclado"


@pytest.mark.parametrize("numero", ["1042", "9999"])
def test_pe_21_conversa_nao_preparada_e_falha_do_sistema(lojas, numero):
    preparar(lojas, FONE, conversa_id="outra-conversa")

    with pytest.raises(ConversaNaoPreparada):
        consultar(lojas, numero, conversa_id="conversa-1")


@pytest.mark.parametrize("hoje", [date(2026, 3, 30), date(2031, 1, 2)])
@pytest.mark.parametrize("numero", ["1042", "9999"])
def test_pe_22_hoje_e_o_da_preparacao_e_nao_o_do_relogio(lojas, hoje, numero):
    preparar(lojas, FONE, hoje=hoje)

    assert consultar(lojas, numero).hoje == hoje


def test_pe_23_cliente_desconhecido_nao_vira_pedido_nao_encontrado(lojas):
    preparar(lojas, FONE)

    with pytest.raises(ClienteDesconhecido):
        consultar(lojas, "1042", cliente_id="ana")
