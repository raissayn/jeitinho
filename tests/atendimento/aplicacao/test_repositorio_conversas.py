"""O que todo repositório de conversas precisa cumprir, em memória ou em um banco."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import date

import pytest

from atendimento.aplicacao.repositorio_conversas_em_memoria import (
    RepositorioConversasEmMemoria,
)
from jeitinho.atendimento.aplicacao.repositorio_conversas import (
    ConversaJaAberta,
    ConversaNaoAberta,
    ConversaOcupada,
    VezTerminada,
)
from jeitinho.atendimento.dominio.acao import (
    AcaoInvalida,
    AprovarReembolso,
    BuscarNoManual,
    ConsultarPedido,
    EncaminharAHumano,
)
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

DA_CARLA = Abertura(
    cliente_id="carla",
    versao=Versao.A,
    hoje=date(2026, 3, 30),
    instrucao="Siga o manual.\nHoje é 30/03/2026.",
    modelo=ModeloUsado("modelo", "abc123", "temperatura 0,15"),
)
DO_JOAO = replace(DA_CARLA, cliente_id="joao", versao=Versao.D)
TUDO_O_QUE_PODE_ACONTECER = (
    FalaDoCliente("Oi! Quero devolver 📦"),
    RespostaDaIA(
        "Vou ver.",
        (
            PedidoDeAcao("consultar_pedido", {"pedido": 1042}),
            PedidoDeAcao("aprovar_reembolso", {"pedido": "1", "valor": 59.9}),
        ),
    ),
    ResultadoDaAcao(ConsultarPedido("1042"), "Pedido não encontrado."),
    ResultadoDaAcao(AprovarReembolso("1", 59_90), "Reembolso de R$ 59,90 registrado."),
    RespostaDaIA("", (PedidoDeAcao("inventada", None), PedidoDeAcao(None, ["x", True]))),
    ResultadoDaAcao(AcaoInvalida("Ação desconhecida."), "Ação desconhecida."),
    ResultadoDaAcao(BuscarNoManual("prazo"), "São 7 dias."),
    ResultadoDaAcao(EncaminharAHumano("dúvida"), "Caso encaminhado."),
    RespostaDaIA("Pronto, seu reemb", cortada=True),
    *(FimDaVez(como) for como in ComoTerminou),
)


class Falha(Exception):
    pass


@pytest.fixture
def conversas():
    repositorio = RepositorioConversasEmMemoria()
    repositorio.abrir("conversa-1", DA_CARLA)
    return repositorio


def test_devolve_a_abertura_com_todos_os_dados(conversas):
    assert conversas.buscar("conversa-1") == Conversa(DA_CARLA)
    assert conversas.buscar("conversa-2") is None


def test_at_04_abrir_de_novo_e_erro_e_nada_muda(conversas):
    with pytest.raises(ConversaJaAberta):
        conversas.abrir("conversa-1", DO_JOAO)

    assert conversas.buscar("conversa-1") == Conversa(DA_CARLA)


def test_devolve_tudo_o_que_aconteceu_na_ordem(conversas):
    for acontecimento in TUDO_O_QUE_PODE_ACONTECER:
        with conversas.reservar_vez("conversa-1") as vez:
            vez.registrar(acontecimento)

    esperada = Conversa(DA_CARLA, TUDO_O_QUE_PODE_ACONTECER)
    assert conversas.buscar("conversa-1") == esperada
    with conversas.reservar_vez("conversa-1") as vez:
        assert vez.conversa == esperada


def test_at_35_cada_registro_vale_na_hora_mesmo_com_erro_depois(conversas):
    with pytest.raises(Falha), conversas.reservar_vez("conversa-1") as vez:
        vez.registrar(FalaDoCliente("Oi!"))
        ja_gravada = conversas.buscar("conversa-1")
        assert vez.conversa == ja_gravada
        raise Falha

    assert ja_gravada == Conversa(DA_CARLA, (FalaDoCliente("Oi!"),))
    assert conversas.buscar("conversa-1") == ja_gravada


def test_at_11_segunda_mensagem_nao_espera_a_primeira(conversas):
    def tentar_responder() -> None:
        with conversas.reservar_vez("conversa-1"):
            pass

    with ThreadPoolExecutor(1) as executor:
        with conversas.reservar_vez("conversa-1") as vez:
            with pytest.raises(ConversaOcupada):
                executor.submit(tentar_responder).result(timeout=5)
            vez.registrar(FalaDoCliente("A primeira segue normalmente."))

        executor.submit(tentar_responder).result(timeout=5)

    assert len(conversas.buscar("conversa-1").acontecimentos) == 1


def test_a_vez_e_liberada_depois_de_um_erro(conversas):
    with pytest.raises(Falha), conversas.reservar_vez("conversa-1"):
        raise Falha

    with conversas.reservar_vez("conversa-1") as vez:
        vez.registrar(FalaDoCliente("Oi!"))


def test_at_34_conversas_nao_se_misturam_nem_se_esperam(conversas):
    conversas.abrir("conversa-2", DO_JOAO)

    with conversas.reservar_vez("conversa-1") as da_carla:
        with conversas.reservar_vez("conversa-2") as do_joao:
            da_carla.registrar(FalaDoCliente("Sou a Carla"))
            do_joao.registrar(FalaDoCliente("Sou o João"))

    da_carla, do_joao = conversas.buscar("conversa-1"), conversas.buscar("conversa-2")
    assert da_carla == Conversa(DA_CARLA, (FalaDoCliente("Sou a Carla"),))
    assert do_joao == Conversa(DO_JOAO, (FalaDoCliente("Sou o João"),))


def test_conversa_que_nao_foi_aberta_nao_tem_vez(conversas):
    with pytest.raises(ConversaNaoAberta), conversas.reservar_vez("conversa-2"):
        pass

    assert conversas.buscar("conversa-2") is None


def test_registrar_depois_da_vez_e_erro(conversas):
    with conversas.reservar_vez("conversa-1") as vez:
        pass

    with pytest.raises(VezTerminada):
        vez.registrar(FalaDoCliente("Tarde demais"))

    assert conversas.buscar("conversa-1") == Conversa(DA_CARLA)
