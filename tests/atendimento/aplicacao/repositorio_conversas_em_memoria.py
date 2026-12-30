from collections.abc import Iterator
from contextlib import contextmanager
from threading import Lock

from jeitinho.atendimento.aplicacao.repositorio_conversas import (
    ConversaJaAberta,
    ConversaNaoAberta,
    ConversaOcupada,
    VezTerminada,
)
from jeitinho.atendimento.dominio.registro import Abertura, Acontecimento, Conversa


class VezEmMemoria:
    def __init__(self, conversas: dict[str, Conversa], conversa_id: str) -> None:
        self._conversas = conversas
        self._conversa_id = conversa_id
        self.terminada = False

    @property
    def conversa(self) -> Conversa:
        return self._conversas[self._conversa_id]

    def registrar(self, acontecimento: Acontecimento) -> None:
        if self.terminada:
            raise VezTerminada(self._conversa_id)
        self._conversas[self._conversa_id] = self.conversa.com(acontecimento)


class RepositorioConversasEmMemoria:
    """Cumpre o contrato sem banco. Só para testes."""

    def __init__(self) -> None:
        self._conversas: dict[str, Conversa] = {}
        self._travas: dict[str, Lock] = {}

    def abrir(self, conversa_id: str, abertura: Abertura) -> None:
        if conversa_id in self._conversas:
            raise ConversaJaAberta(conversa_id)
        self._conversas[conversa_id] = Conversa(abertura)
        self._travas[conversa_id] = Lock()

    def buscar(self, conversa_id: str) -> Conversa | None:
        return self._conversas.get(conversa_id)

    @contextmanager
    def reservar_vez(self, conversa_id: str) -> Iterator[VezEmMemoria]:
        if conversa_id not in self._conversas:
            raise ConversaNaoAberta(conversa_id)
        trava = self._travas[conversa_id]
        if not trava.acquire(blocking=False):
            raise ConversaOcupada(conversa_id)
        vez = VezEmMemoria(self._conversas, conversa_id)
        try:
            yield vez
        finally:
            vez.terminada = True
            trava.release()
