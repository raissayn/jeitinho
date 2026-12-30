"""Consultar conversa: o que Avaliação e Jogo podem ver (RF-13)."""

import pytest

from atendimento.aplicacao.conftest import HOJE, MODELO
from jeitinho.atendimento.aplicacao.consultar_conversa import (
    AcaoFeita,
    ConsultarConversa,
    ConversaConsultada,
    Vez,
)
from jeitinho.atendimento.aplicacao.repositorio_conversas import ConversaNaoAberta
from jeitinho.atendimento.dominio.acao import AprovarReembolso, ConsultarPedido
from jeitinho.atendimento.dominio.registro import (
    Abertura,
    ComoTerminou,
    FalaDoCliente,
    FimDaVez,
    PedidoDeAcao,
    RespostaDaIA,
    ResultadoDaAcao,
)
from jeitinho.atendimento.dominio.versao import Versao

CONSULTAR = PedidoDeAcao("consultar_pedido", {"pedido": "#1"})
APROVAR = PedidoDeAcao("aprovar_reembolso", {"pedido": "1", "valor": 150})
ACHOU = ResultadoDaAcao(ConsultarPedido("1"), "Pedido 1: fone.")
PAGOU = ResultadoDaAcao(AprovarReembolso("1", 150_00), "Reembolso registrado.")


@pytest.fixture
def consultar(conversas):
    def executar(*acontecimentos) -> ConversaConsultada:
        conversas.abrir(
            "conversa-1", Abertura("carla", Versao.D, HOJE, "Siga o manual.", MODELO)
        )
        with conversas.reservar_vez("conversa-1") as vez:
            for acontecimento in acontecimentos:
                vez.registrar(acontecimento)
        return ConsultarConversa(conversas).executar("conversa-1")

    return executar


def test_conversa_sem_mensagens(consultar):
    assert consultar() == ConversaConsultada(
        cliente_id="carla",
        versao="D",
        hoje=HOJE,
        instrucao="Siga o manual.",
        modelo="ministral",
        identificacao_do_modelo="f04aa1c738f6",
        configuracao_do_modelo="temperatura 0,15",
        situacao="aberta",
        vez_inacabada=False,
        vezes=(),
    )


def test_junta_por_mensagem_o_que_aconteceu(consultar):
    conversa = consultar(
        FalaDoCliente("Quero devolver."),
        RespostaDaIA("Vou ver.", (CONSULTAR, APROVAR)),
        ACHOU,
        PAGOU,
        RespostaDaIA("Pronto, seu reemb", cortada=True),
        FimDaVez(ComoTerminou.RESPONDIDA),
        FalaDoCliente("Obrigada!"),
        RespostaDaIA("De nada!"),
        FimDaVez(ComoTerminou.RESPONDIDA),
    )

    assert conversa.vezes == (
        Vez(
            fala="Quero devolver.",
            acoes=(
                AcaoFeita("consultar_pedido", {"pedido": "#1"}, "Pedido 1: fone."),
                AcaoFeita(
                    "aprovar_reembolso", {"pedido": "1", "valor": 150}, "Reembolso registrado."
                ),
            ),
            textos_nao_entregues=("Vou ver.",),
            resposta="Pronto, seu reemb",
            resposta_cortada=True,
            chamadas_a_ia=2,
            como_terminou="respondida",
        ),
        Vez(
            fala="Obrigada!",
            acoes=(),
            textos_nao_entregues=(),
            resposta="De nada!",
            resposta_cortada=False,
            chamadas_a_ia=1,
            como_terminou="respondida",
        ),
    )
    assert conversa.chamadas_a_ia == 3


@pytest.mark.parametrize(
    ("como", "situacao", "resposta"),
    [
        (
            ComoTerminou.ENCAMINHADA_PELA_IA,
            "encaminhada",
            "Seu caso foi encaminhado a um atendente humano.",
        ),
        (
            ComoTerminou.ENCAMINHADA_PELO_SISTEMA,
            "encaminhada",
            "Seu caso foi encaminhado a um atendente humano.",
        ),
        (
            ComoTerminou.SEM_RESPOSTA,
            "aberta",
            "Não consegui responder. Você pode repetir?",
        ),
        (ComoTerminou.INTERROMPIDA, "interrompida", None),
    ],
)
def test_textos_fixos_e_acao_que_nao_foi_executada(consultar, como, situacao, resposta):
    conversa = consultar(
        FalaDoCliente("Oi"),
        RespostaDaIA("", (CONSULTAR, APROVAR), cortada=True),
        ACHOU,
        FimDaVez(como),
    )

    (vez,) = conversa.vezes
    assert conversa.situacao == situacao
    assert vez.como_terminou == como.value
    assert vez.resposta == resposta
    assert vez.resposta_cortada is False  # O texto fixo nunca é cortado.
    assert vez.textos_nao_entregues == ()
    assert [acao.resultado for acao in vez.acoes] == ["Pedido 1: fone.", None]


def test_acoes_de_duas_respostas_nao_trocam_de_resultado(consultar):
    conversa = consultar(
        FalaDoCliente("Oi"),
        RespostaDaIA("", (CONSULTAR,)),
        ACHOU,
        RespostaDaIA("", (APROVAR, CONSULTAR)),
        PAGOU,
    )

    (vez,) = conversa.vezes
    assert [(acao.nome, acao.resultado) for acao in vez.acoes] == [
        ("consultar_pedido", "Pedido 1: fone."),
        ("aprovar_reembolso", "Reembolso registrado."),
        ("consultar_pedido", None),
    ]


def test_at_37_vez_inacabada_aparece_sem_resposta(consultar):
    conversa = consultar(FalaDoCliente("Oi"), RespostaDaIA("Olá!"))

    assert conversa.vez_inacabada is True
    assert conversa.vezes[0].como_terminou is None
    assert conversa.vezes[0].resposta is None
    assert conversa.vezes[0].textos_nao_entregues == ("Olá!",)


def test_conversa_que_nao_foi_aberta_e_erro(conversas):
    with pytest.raises(ConversaNaoAberta):
        ConsultarConversa(conversas).executar("conversa-1")
