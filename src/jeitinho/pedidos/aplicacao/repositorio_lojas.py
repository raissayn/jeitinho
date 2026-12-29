from typing import Protocol

from jeitinho.pedidos.dominio.loja import Loja


class ConversaJaPreparada(Exception):
    """Preparar de novo apagaria a prova do que aconteceu na conversa (PE-18)."""


class RepositorioLojas(Protocol):
    """O que a aplicação precisa para guardar a loja de cada conversa (AR-03, AR-08)."""

    def guardar_nova(self, conversa_id: str, loja: Loja) -> None:
        """Guarda tudo ou nada. Se a conversa já tem loja, lança ConversaJaPreparada."""

    def buscar(self, conversa_id: str) -> Loja | None:
        """Devolve a loja da conversa, ou None se ela não foi preparada.

        A ordem dos pedidos pode mudar.
        """
