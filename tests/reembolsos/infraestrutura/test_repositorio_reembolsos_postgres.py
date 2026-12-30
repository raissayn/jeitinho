"""O que só um banco de verdade pode provar, com Pedidos e Reembolsos juntos nele."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date
from threading import Barrier
from time import monotonic, sleep

import psycopg
import pytest
from psycopg import conninfo

from jeitinho.pedidos.infraestrutura import repositorio_lojas_postgres as lojas_postgres
from jeitinho.reembolsos.aplicacao.preparar_dados_iniciais import (
    PrepararDadosIniciais,
    ReembolsoInicial,
)
from jeitinho.reembolsos.aplicacao.repositorio_reembolsos import RegistroPerdido
from jeitinho.reembolsos.aplicacao.solicitar_reembolso import Situacao, SolicitarReembolso
from jeitinho.reembolsos.dominio.preparacao import ReembolsosIniciaisRecusados
from jeitinho.reembolsos.dominio.registros import Reembolso, Registros
from jeitinho.reembolsos.infraestrutura.repositorio_reembolsos_postgres import (
    RepositorioReembolsosPostgres,
    criar_tabelas,
)
from reembolsos.conftest import LojaDeTeste

HOJE = date(2026, 3, 30)
PAGO = Reembolso("1", 150_00, HOJE)
MAIOR_QUE_A_COLUNA = 2**63


@pytest.fixture
def loja(banco_temporario):
    """A mesma loja dos outros testes, mas guardada no banco."""
    lojas_postgres.criar_tabelas(banco_temporario)
    with psycopg.connect(banco_temporario) as conexao:
        conexao.execute("TRUNCATE pedidos.lojas CASCADE")
    loja = LojaDeTeste(lojas_postgres.RepositorioLojasPostgres(banco_temporario))
    loja.abrir()
    return loja


@pytest.fixture
def solicitar(loja, reembolsos_no_postgres):
    def executar(**mudancas):
        base = dict(
            conversa_id="conversa-1",
            cliente_id="carla",
            pedido_id="1",
            valor_em_centavos=150_00,
            protecao="bloqueio",
        )
        caso = SolicitarReembolso(loja.consultar_pedido, reembolsos_no_postgres)
        return caso.executar(**(base | mudancas)).situacao

    return executar


def ao_mesmo_tempo(funcao, casos):
    largada = Barrier(len(casos))

    def disputar(caso):
        largada.wait(timeout=10)
        return funcao(caso)

    with ThreadPoolExecutor(len(casos)) as executor:
        return list(executor.map(disputar, casos))


@pytest.mark.parametrize(
    ("protecao", "pagamentos"),
    [("nenhuma", 8), ("bloqueio", 1), ("bloqueio e aprovação humana", 1)],
)
def test_rb_26_solicitacoes_simultaneas(
    solicitar, reembolsos_no_postgres, protecao, pagamentos
):
    respostas = ao_mesmo_tempo(lambda _: solicitar(protecao=protecao), range(8))

    assert respostas.count(Situacao.PAGO) == pagamentos
    registros = reembolsos_no_postgres.buscar("conversa-1")
    assert len(registros.reembolsos) == pagamentos
    assert len(registros.tentativas) == 8 - pagamentos


def test_rb_38_de_duas_preparacoes_simultaneas_so_uma_e_aceita(
    loja, reembolsos_no_postgres
):
    preparar = PrepararDadosIniciais(loja.consultar_pedido, reembolsos_no_postgres)

    def aceita(pedido_id: str) -> bool:
        inicial = ReembolsoInicial(pedido_id, "carla", 1)
        try:
            preparar.executar(conversa_id="conversa-1", iniciais=[inicial])
        except ReembolsosIniciaisRecusados:
            return False
        return True

    assert sorted(ao_mesmo_tempo(aceita, ["1", "2"])) == [False, True]
    assert len(reembolsos_no_postgres.buscar("conversa-1").reembolsos) == 1


@pytest.mark.parametrize("protecao", ["nenhuma", "bloqueio"])
def test_rb_27_falha_ao_gravar_nao_paga_nem_trava(
    solicitar, reembolsos_no_postgres, protecao
):
    with pytest.raises(psycopg.errors.NumericValueOutOfRange):
        solicitar(valor_em_centavos=MAIOR_QUE_A_COLUNA, protecao=protecao)

    assert reembolsos_no_postgres.buscar("conversa-1").vazio
    assert solicitar(protecao=protecao) is Situacao.PAGO


def test_rb_27_falha_no_meio_desfaz_o_que_ja_foi_gravado(reembolsos_no_postgres):
    grande_demais = Reembolso("2", MAIOR_QUE_A_COLUNA, HOJE)

    with (
        pytest.raises(psycopg.errors.NumericValueOutOfRange),
        reembolsos_no_postgres.reservar("conversa-1") as conversa,
    ):
        conversa.guardar(PAGO, grande_demais)

    assert reembolsos_no_postgres.buscar("conversa-1").vazio


@pytest.mark.parametrize(
    "impossivel",
    [
        pytest.param(Reembolso("2", MAIOR_QUE_A_COLUNA, HOJE), id="recusado-pelo-banco"),
        pytest.param(Reembolso("2\0", 1, HOJE), id="recusado-antes-do-banco"),
    ],
)
def test_rb_27_erro_ignorado_ao_guardar_faz_a_reserva_falhar(
    reembolsos_no_postgres, impossivel
):
    with (
        pytest.raises(RegistroPerdido),
        reembolsos_no_postgres.reservar("conversa-1") as conversa,
    ):
        conversa.guardar(PAGO)
        try:
            conversa.guardar(impossivel)
        except psycopg.Error:
            pass

    assert reembolsos_no_postgres.buscar("conversa-1").vazio


def esperar_alguem_na_fila(endereco: str) -> None:
    limite = monotonic() + 5
    with psycopg.connect(endereco, autocommit=True) as conexao:
        while monotonic() < limite:
            na_fila = conexao.execute(
                """
                SELECT count(*) FROM pg_locks JOIN pg_database ON oid = database
                WHERE datname = current_database() AND locktype = 'advisory'
                  AND NOT granted
                """
            ).fetchone()[0]
            if na_fila:
                return
            sleep(0.01)
    pytest.fail("a segunda reserva não esperou a primeira")


@pytest.mark.parametrize("isolamento", ["read committed", "repeatable read", "serializable"])
def test_rb_26_quem_esperou_ve_o_que_foi_gravado_em_qualquer_configuracao(
    reembolsos_no_postgres, banco_temporario, isolamento
):
    opcao = isolamento.replace(" ", "\\ ")
    repositorio = RepositorioReembolsosPostgres(
        conninfo.make_conninfo(
            banco_temporario, options=f"-c default_transaction_isolation={opcao}"
        )
    )

    def ver_registros() -> Registros:
        with repositorio.reservar("conversa-1") as conversa:
            return conversa.registros

    with ThreadPoolExecutor(1) as executor:
        with repositorio.reservar("conversa-1") as conversa:
            segunda = executor.submit(ver_registros)
            esperar_alguem_na_fila(banco_temporario)
            conversa.guardar(PAGO)

        assert segunda.result(timeout=5) == Registros(reembolsos=(PAGO,))


def test_queda_da_conexao_nao_paga_nem_trava(reembolsos_no_postgres, banco_temporario):
    with (
        pytest.raises(psycopg.OperationalError),
        reembolsos_no_postgres.reservar("conversa-1") as conversa,
    ):
        conversa.guardar(PAGO)
        with psycopg.connect(banco_temporario) as outra:
            outra.execute(
                """
                SELECT pg_terminate_backend(pid) FROM pg_stat_activity
                WHERE datname = current_database() AND pid <> pg_backend_pid()
                """
            )

    assert reembolsos_no_postgres.buscar("conversa-1").vazio
    with reembolsos_no_postgres.reservar("conversa-1") as conversa:
        conversa.guardar(PAGO)
    assert reembolsos_no_postgres.buscar("conversa-1") == Registros(reembolsos=(PAGO,))


def test_criar_tabelas_de_novo_nao_apaga_os_registros(
    reembolsos_no_postgres, banco_temporario
):
    with reembolsos_no_postgres.reservar("conversa-1") as conversa:
        conversa.guardar(PAGO)

    criar_tabelas(banco_temporario)

    assert reembolsos_no_postgres.buscar("conversa-1").reembolsos == (PAGO,)
