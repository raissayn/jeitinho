from datetime import date

from jeitinho.pedidos.aplicacao.consultar_pedido import ConversaNaoPreparada
from jeitinho.pedidos.aplicacao.repositorio_lojas import RepositorioLojas


class ConsultarLoja:
    """Confirma que a loja da conversa existe e que o cliente é dela (PE-25)."""

    def __init__(self, lojas: RepositorioLojas) -> None:
        self._lojas = lojas

    def executar(self, *, conversa_id: str, cliente_id: str) -> date:
        """Devolve a data de "hoje" da conversa. Não informa nenhum pedido."""
        loja = self._lojas.buscar(conversa_id)
        if loja is None:
            raise ConversaNaoPreparada(conversa_id)
        loja.conferir_cliente(cliente_id)
        return loja.hoje
