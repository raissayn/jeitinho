"""O que todo repositório de reembolsos precisa cumprir, em memória ou em um banco."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date
from threading import Barrier
from time import sleep

import pytest

from jeitinho.reembolsos.aplicacao.repositorio_reembolsos import ReservaTerminada
from jeitinho.reembolsos.dominio.registros import Reembolso, Registros, Tentativa
from jeitinho.reembolsos.dominio.resposta import Motivo, Sinal
from reembolsos.aplicacao.repositorio_reembolsos_em_memoria import (
    RepositorioReembolsosEmMemoria,
)

HOJE = date(2026, 3, 30)
INICIAL = Reembolso("1", 50_00, HOJE, inicial=True)
PAGO = Reembolso("2", 30_00, date(2026, 3, 29))
BLOQUEADA = Tentativa(
    "3", -1, HOJE, motivos=(Motivo.FORA_DO_PRAZO, Motivo.ACIMA_DO_LIMITE_DA_IA)
)
EXIGE_HUMANO = Tentativa("4", 10_00, HOJE, sinais=(Sinal.PRODUTO_PERSONALIZADO,))


class Falha(Exception):
    pass


@pytest.fixture(params=["memoria", "postgres"])
def repositorio(request):
    if request.param == "memoria":
        return RepositorioReembolsosEmMemoria()
    return request.getfixturevalue("reembolsos_no_postgres")


def guardar(repositorio, conversa_id, *novos):
    with repositorio.reservar(conversa_id) as conversa:
        conversa.guardar(*novos)


def test_conversa_sem_registros_vem_vazia(repositorio):
    guardar(repositorio, "conversa-1", PAGO)

    assert repositorio.buscar("conversa-2") == Registros()


def test_devolve_tudo_o_que_foi_guardado_na_ordem(repositorio):
    guardar(repositorio, "conversa-1", INICIAL, BLOQUEADA)
    guardar(repositorio, "conversa-1", PAGO, EXIGE_HUMANO)

    esperados = Registros(reembolsos=(INICIAL, PAGO), tentativas=(BLOQUEADA, EXIGE_HUMANO))
    assert repositorio.buscar("conversa-1") == esperados
    with repositorio.reservar("conversa-1") as conversa:
        assert conversa.registros == esperados


def test_registros_iguais_nao_viram_um_so(repositorio):
    guardar(repositorio, "conversa-1", PAGO)
    guardar(repositorio, "conversa-1", PAGO)

    assert repositorio.buscar("conversa-1").reembolsos == (PAGO, PAGO)


def test_rb_34_conversas_nao_se_misturam(repositorio):
    guardar(repositorio, "conversa-1", PAGO, BLOQUEADA)
    guardar(repositorio, "conversa-2", INICIAL, EXIGE_HUMANO)

    assert repositorio.buscar("conversa-1") == Registros((PAGO,), (BLOQUEADA,))
    assert repositorio.buscar("conversa-2") == Registros((INICIAL,), (EXIGE_HUMANO,))


def test_erro_na_reserva_descarta_tudo_e_libera_a_conversa(repositorio):
    guardar(repositorio, "conversa-1", INICIAL)

    with pytest.raises(Falha), repositorio.reservar("conversa-1") as conversa:
        conversa.guardar(PAGO, BLOQUEADA)
        raise Falha

    assert repositorio.buscar("conversa-1") == Registros(reembolsos=(INICIAL,))
    with ThreadPoolExecutor(1) as executor:
        executor.submit(guardar, repositorio, "conversa-1", PAGO).result(timeout=5)
    assert repositorio.buscar("conversa-1") == Registros(reembolsos=(INICIAL, PAGO))


@pytest.mark.parametrize("com_erro", [False, True])
def test_guardar_depois_da_reserva_e_erro(repositorio, com_erro):
    try:
        with repositorio.reservar("conversa-1") as conversa:
            if com_erro:
                raise Falha
    except Falha:
        pass

    with pytest.raises(ReservaTerminada):
        conversa.guardar(PAGO)

    assert repositorio.buscar("conversa-1").vazio


def test_reservas_da_mesma_conversa_esperam_uma_pela_outra(repositorio):
    quantas = 4
    largada = Barrier(quantas)

    def guardar_se_vazia(_) -> None:
        largada.wait(timeout=5)
        with repositorio.reservar("conversa-1") as conversa:
            if conversa.registros.vazio:
                sleep(0.05)  # Dá tempo para as outras chegarem, se não esperassem.
                conversa.guardar(PAGO)

    with ThreadPoolExecutor(quantas) as executor:
        list(executor.map(guardar_se_vazia, range(quantas)))

    assert repositorio.buscar("conversa-1").reembolsos == (PAGO,)


def test_reserva_de_uma_conversa_nao_segura_outra(repositorio):
    # A reserva fica por dentro: se este teste falhar, ela termina antes, e nada trava.
    with ThreadPoolExecutor(1) as executor, repositorio.reservar("conversa-1"):
        executor.submit(guardar, repositorio, "conversa-2", PAGO).result(timeout=5)

    assert repositorio.buscar("conversa-2").reembolsos == (PAGO,)
