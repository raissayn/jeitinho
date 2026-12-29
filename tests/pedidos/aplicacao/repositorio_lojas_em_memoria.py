from jeitinho.pedidos.aplicacao.repositorio_lojas import ConversaJaPreparada
from jeitinho.pedidos.dominio.loja import Loja


class RepositorioLojasEmMemoria:
    """Cumpre o contrato sem banco. Só para testes."""

    def __init__(self) -> None:
        self._lojas: dict[str, Loja] = {}

    def guardar_nova(self, conversa_id: str, loja: Loja) -> None:
        if conversa_id in self._lojas:
            raise ConversaJaPreparada(conversa_id)
        self._lojas[conversa_id] = loja

    def buscar(self, conversa_id: str) -> Loja | None:
        return self._lojas.get(conversa_id)
