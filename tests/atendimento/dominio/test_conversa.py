"""Quando uma mensagem é aceita: AT-09 e AT-10 da especificação de Atendimento."""

import pytest

from jeitinho.atendimento.dominio.conversa import MotivoDaRecusa, Situacao, motivo_da_recusa


def test_conversa_aberta_aceita_a_mensagem():
    assert motivo_da_recusa(Situacao.ABERTA, "Oi!") is None


@pytest.mark.parametrize("mensagem", ["", "   ", "\n\t"])
def test_at_09_mensagem_em_branco(mensagem):
    recusa = motivo_da_recusa(Situacao.ABERTA, mensagem)

    assert recusa is MotivoDaRecusa.MENSAGEM_EM_BRANCO


@pytest.mark.parametrize("mensagem", ["Oi!", ""])
@pytest.mark.parametrize(
    ("situacao", "motivo"),
    [
        (None, MotivoDaRecusa.CONVERSA_NAO_ABERTA),
        (Situacao.ENCAMINHADA, MotivoDaRecusa.CONVERSA_ENCAMINHADA),
        (Situacao.INTERROMPIDA, MotivoDaRecusa.CONVERSA_INTERROMPIDA),
    ],
)
def test_at_10_conversa_que_nao_aceita_mensagens(situacao, motivo, mensagem):
    assert motivo_da_recusa(situacao, mensagem) is motivo
