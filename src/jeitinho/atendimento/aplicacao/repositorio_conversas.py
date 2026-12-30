from contextlib import AbstractContextManager
from typing import Protocol

from jeitinho.atendimento.dominio.registro import Abertura, Acontecimento, Conversa


class ConversaJaAberta(Exception):
    """O cliente e a versão de uma conversa não mudam (AT-04)."""


class ConversaNaoAberta(Exception):
    pass


class ConversaOcupada(Exception):
    """A mensagem anterior ainda está sendo respondida (AT-11)."""


class VezTerminada(Exception):
    """Registrar fora da vez misturaria os acontecimentos de duas mensagens."""


class VezReservada(Protocol):
    """A vez de responder a uma mensagem. Só uma por conversa."""

    @property
    def conversa(self) -> Conversa:
        """A conversa com tudo o que já foi registrado, inclusive nesta vez."""

    def registrar(self, acontecimento: Acontecimento) -> None:
        """Grava na hora. Continua valendo mesmo se a vez terminar com erro (AT-35).

        Depois que a vez termina, lança VezTerminada.
        """


class RepositorioConversas(Protocol):
    """O que a aplicação precisa para guardar cada conversa (AR-08)."""

    def abrir(self, conversa_id: str, abertura: Abertura) -> None:
        """Se a conversa já foi aberta, lança ConversaJaAberta, e nada muda."""

    def buscar(self, conversa_id: str) -> Conversa | None:
        """Devolve a conversa, ou None se ela não foi aberta."""

    def reservar_vez(self, conversa_id: str) -> AbstractContextManager[VezReservada]:
        """Reserva a vez enquanto durar o bloco "with".

        Não espera: se outra mensagem está sendo respondida, lança ConversaOcupada. Se
        a conversa não foi aberta, lança ConversaNaoAberta. A vez é liberada no fim do
        bloco, com ou sem erro, e também se o programa cair.
        """
