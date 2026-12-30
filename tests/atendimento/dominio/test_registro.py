"""A situação de uma conversa vem do que aconteceu nela."""

from datetime import date

import pytest

from jeitinho.atendimento.dominio.acao import ConsultarPedido
from jeitinho.atendimento.dominio.conversa import Situacao
from jeitinho.atendimento.dominio.registro import (
    Abertura,
    ComoTerminou,
    Conversa,
    FalaDoCliente,
    FimDaVez,
    ModeloUsado,
    PedidoDeAcao,
    RespostaDaIA,
    ResultadoDaAcao,
)
from jeitinho.atendimento.dominio.versao import Versao

ABERTURA = Abertura(
    cliente_id="carla",
    versao=Versao.A,
    hoje=date(2026, 3, 30),
    instrucao="Siga o manual.",
    modelo=ModeloUsado("modelo", "abc123", "temperatura 0,15"),
)
FALA = FalaDoCliente("Oi!")
PEDIU = RespostaDaIA("", (PedidoDeAcao("consultar_pedido", {"pedido": "1"}),))
RESULTADO = ResultadoDaAcao(ConsultarPedido("1"), "Pedido não encontrado.")
RESPONDEU = RespostaDaIA("Olá!")


def fim(como: ComoTerminou) -> FimDaVez:
    return FimDaVez(como)


def test_conversa_recem_aberta():
    conversa = Conversa(ABERTURA)

    assert conversa.situacao is Situacao.ABERTA
    assert conversa.vez_inacabada is False


@pytest.mark.parametrize(
    ("como", "situacao"),
    [
        (ComoTerminou.RESPONDIDA, Situacao.ABERTA),
        (ComoTerminou.SEM_RESPOSTA, Situacao.ABERTA),
        (ComoTerminou.ENCAMINHADA_PELA_IA, Situacao.ENCAMINHADA),
        (ComoTerminou.ENCAMINHADA_PELO_SISTEMA, Situacao.ENCAMINHADA),
        (ComoTerminou.INTERROMPIDA, Situacao.INTERROMPIDA),
    ],
)
def test_a_situacao_vem_de_como_a_ultima_vez_terminou(como, situacao):
    antes = (FALA, RESPONDEU, fim(ComoTerminou.RESPONDIDA))
    conversa = Conversa(ABERTURA, (*antes, FALA, RESPONDEU, fim(como)))

    assert conversa.situacao is situacao
    assert conversa.vez_inacabada is False


@pytest.mark.parametrize(
    "vez", [(FALA,), (FALA, PEDIU), (FALA, PEDIU, RESULTADO), (FALA, RESPONDEU)]
)
def test_at_37_vez_sem_fim_esta_inacabada(vez):
    primeira = (FALA, RESPONDEU, fim(ComoTerminou.RESPONDIDA))

    assert Conversa(ABERTURA, vez).vez_inacabada is True
    assert Conversa(ABERTURA, (*primeira, *vez)).vez_inacabada is True
    assert Conversa(ABERTURA, vez).situacao is Situacao.ABERTA


def test_acrescentar_nao_altera_a_conversa_anterior():
    antes = Conversa(ABERTURA, (FALA,))

    depois = antes.com(RESPONDEU)

    assert antes.acontecimentos == (FALA,)
    assert depois == Conversa(ABERTURA, (FALA, RESPONDEU))
