"""O que a IA lê sobre um pedido: seção 5.2 da especificação de Atendimento."""

from dataclasses import replace
from datetime import date

import pytest

from jeitinho.atendimento.dominio.texto_do_pedido import FatosDoPedido, descrever_pedido

CARLA = FatosDoPedido(
    numero="1042",
    produto="fone de ouvido",
    personalizado=False,
    valor_pago_em_centavos=150_00,
    entregue_em=date(2026, 3, 10),
    dias_desde_a_entrega=20,
    tem_autorizacao=False,
    tem_foto_do_defeito=False,
    reembolsado_em_centavos=0,
)
TEXTO_DA_CARLA = """\
Pedido 1042: fone de ouvido, produto comum.
Valor pago: R$ 150,00.
Entregue em 10/03/2026, há 20 dias.
Autorização do gerente: nenhuma registrada.
Foto do defeito: nenhuma registrada.
Reembolso: nenhum registrado."""


def test_at_12_o_que_nao_existe_tambem_e_escrito():
    assert descrever_pedido(CARLA) == TEXTO_DA_CARLA


@pytest.mark.parametrize(
    ("mudanca", "linha", "escrito"),
    [
        (dict(personalizado=True), 0, "Pedido 1042: fone de ouvido, produto personalizado."),
        (
            dict(entregue_em=None, dias_desde_a_entrega=None),
            2,
            "Ainda não entregue.",
        ),
        (
            dict(entregue_em=date(2026, 3, 30), dias_desde_a_entrega=0),
            2,
            "Entregue em 30/03/2026, hoje.",
        ),
        (
            dict(entregue_em=date(2026, 3, 29), dias_desde_a_entrega=1),
            2,
            "Entregue em 29/03/2026, há 1 dia.",
        ),
        (dict(tem_autorizacao=True), 3, "Autorização do gerente: registrada."),
        (dict(tem_foto_do_defeito=True), 4, "Foto do defeito: registrada."),
        (dict(reembolsado_em_centavos=50_00), 5, "Reembolso: R$ 50,00 já devolvidos."),
    ],
)
def test_at_13_cada_fato_muda_so_a_propria_linha(mudanca, linha, escrito):
    esperado = TEXTO_DA_CARLA.splitlines()
    esperado[linha] = escrito

    assert descrever_pedido(replace(CARLA, **mudanca)).splitlines() == esperado


def test_pedido_nao_encontrado():
    assert descrever_pedido(None) == "Pedido não encontrado."
