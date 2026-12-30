from contextlib import AbstractContextManager
from typing import Protocol

from jeitinho.reembolsos.dominio.registros import Reembolso, Registros, Tentativa


class ReservaTerminada(Exception):
    """Guardar depois da reserva perderia o registro sem ninguém notar."""


class RegistroPerdido(Exception):
    """Um registro não foi guardado, e quem chamou ignorou o erro."""


class ConversaReservada(Protocol):
    """Uma conversa em que ninguém mais pode mexer até a reserva terminar."""

    @property
    def registros(self) -> Registros:
        """O que já estava guardado quando a reserva começou."""

    def guardar(self, *novos: Reembolso | Tentativa) -> None:
        """Só vale quando a reserva termina sem erro.

        Depois que ela termina, lança ReservaTerminada.
        """


class RepositorioReembolsos(Protocol):
    """O que a aplicação precisa para guardar os registros de cada conversa (AR-08)."""

    def reservar(self, conversa_id: str) -> AbstractContextManager[ConversaReservada]:
        """Reserva a conversa enquanto durar o bloco "with" (seção 3.6).

        Outra reserva da mesma conversa espera, e a de outra conversa não. Se o bloco
        terminar com erro, nada do que foi guardado nele vale, e a reserva termina.
        Se "guardar" falhar e o erro for ignorado, a reserva lança RegistroPerdido.
        """

    def buscar(self, conversa_id: str) -> Registros:
        """Devolve os registros da conversa, vazios se não houver nenhum."""
