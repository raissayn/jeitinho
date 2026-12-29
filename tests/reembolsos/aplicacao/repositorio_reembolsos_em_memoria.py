from collections import defaultdict
from collections.abc import Iterator
from contextlib import contextmanager
from threading import Lock

from jeitinho.reembolsos.dominio.registros import Reembolso, Registros, Tentativa


class ConversaEmMemoria:
    def __init__(self, registros: Registros) -> None:
        self.registros = registros
        self.novos: list[Reembolso | Tentativa] = []

    def guardar(self, *novos: Reembolso | Tentativa) -> None:
        self.novos += novos


class RepositorioReembolsosEmMemoria:
    """Cumpre o contrato sem banco. Só para testes."""

    def __init__(self) -> None:
        self._guardados: dict[str, Registros] = {}
        self._travas: defaultdict[str, Lock] = defaultdict(Lock)

    @contextmanager
    def reservar(self, conversa_id: str) -> Iterator[ConversaEmMemoria]:
        with self._travas[conversa_id]:
            antes = self.buscar(conversa_id)
            conversa = ConversaEmMemoria(antes)
            yield conversa
            # Só chega aqui se o bloco terminou sem erro.
            novos = conversa.novos
            self._guardados[conversa_id] = Registros(
                antes.reembolsos + tuple(n for n in novos if isinstance(n, Reembolso)),
                antes.tentativas + tuple(n for n in novos if isinstance(n, Tentativa)),
            )

    def buscar(self, conversa_id: str) -> Registros:
        return self._guardados.get(conversa_id, Registros())
