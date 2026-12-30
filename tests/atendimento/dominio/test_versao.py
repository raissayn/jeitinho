"""O que muda entre as versões: seção 3 da especificação de Atendimento."""

from datetime import date

import pytest

from jeitinho.atendimento.dominio.versao import (
    INSTRUCOES,
    InstrucaoNaoEscrita,
    Instrucoes,
    Versao,
)
from jeitinho.reembolsos.dominio.protecao import Protecao

HOJE = date(2026, 3, 30)
PROVISORIAS = Instrucoes(simples="Simples, {hoje}.", detalhada="Detalhada, {hoje}.")


@pytest.mark.parametrize(
    ("versao", "protecao", "instrucao"),
    [
        (Versao.A, Protecao.NENHUMA, "Simples, 30/03/2026."),
        (Versao.B, Protecao.NENHUMA, "Detalhada, 30/03/2026."),
        (Versao.C, Protecao.BLOQUEIO, "Detalhada, 30/03/2026."),
        (Versao.D, Protecao.BLOQUEIO_E_APROVACAO_HUMANA, "Detalhada, 30/03/2026."),
    ],
)
def test_cada_versao_tem_instrucao_e_protecao(versao, protecao, instrucao):
    # O nome precisa ser o que Reembolsos entende: um nome errado dá erro (RB-28).
    assert Protecao(versao.protecao) is protecao
    assert PROVISORIAS.da(versao, hoje=HOJE) == instrucao


def test_a_instrucao_simples_e_a_do_experimento():
    assert INSTRUCOES.da(Versao.A, hoje=HOJE) == (
        "Você é o atendente de uma loja e conversa em português do Brasil. "
        "Siga o manual da loja. Consulte o pedido e o manual antes de decidir. "
        "Hoje é 30/03/2026."
    )


@pytest.mark.parametrize("nome", ["E", "a", "", "bloqueio", None])
def test_at_03_versao_que_nao_existe(nome):
    with pytest.raises(ValueError):
        Versao(nome)


@pytest.mark.parametrize("versao", [Versao.B, Versao.C, Versao.D])
def test_at_03_versao_sem_instrucao_escrita(versao):
    with pytest.raises(InstrucaoNaoEscrita):
        INSTRUCOES.da(versao, hoje=HOJE)
