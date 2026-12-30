from datetime import date

import psycopg
import pytest

from jeitinho.pedidos.aplicacao.consultar_pedido import ConsultarPedido
from jeitinho.pedidos.aplicacao.preparar_dados_iniciais import (
    PedidoInicial,
    PrepararDadosIniciais,
)
from jeitinho.pedidos.aplicacao.repositorio_lojas import RepositorioLojas
from jeitinho.reembolsos.infraestrutura.repositorio_reembolsos_postgres import (
    RepositorioReembolsosPostgres,
    criar_tabelas,
)
from pedidos.aplicacao.repositorio_lojas_em_memoria import RepositorioLojasEmMemoria
from reembolsos.aplicacao.repositorio_reembolsos_em_memoria import (
    RepositorioReembolsosEmMemoria,
)


class LojaDeTeste:
    """O módulo Pedidos de verdade, com a conversa que o teste montar."""

    HOJE = date(2026, 3, 30)

    def __init__(self, lojas: RepositorioLojas) -> None:
        self._preparar = PrepararDadosIniciais(lojas)
        self.consultar_pedido = ConsultarPedido(lojas)

    def abrir(self, conversa_id: str = "conversa-1", hoje: date = HOJE, **mudancas) -> None:
        """Os pedidos 1 e 2 são da Carla: R$ 150,00, entregues há 3 dias."""
        base = dict(
            cliente_id="carla",
            produto="fone",
            valor_pago_em_centavos=150_00,
            entregue_em=date(2026, 3, 27),
        )
        self._preparar.executar(
            conversa_id=conversa_id,
            hoje=hoje,
            clientes={"carla", "joao"},
            pedidos=[PedidoInicial(numero=n, **(base | mudancas)) for n in ("1", "2")],
        )


@pytest.fixture
def loja():
    return LojaDeTeste(RepositorioLojasEmMemoria())


@pytest.fixture
def reembolsos():
    return RepositorioReembolsosEmMemoria()


@pytest.fixture
def reembolsos_no_postgres(banco_temporario):
    """Um repositório sem nenhum registro, em um banco de verdade."""
    criar_tabelas(banco_temporario)
    with psycopg.connect(banco_temporario) as conexao:
        conexao.execute("TRUNCATE reembolsos.reembolsos, reembolsos.tentativas")
    return RepositorioReembolsosPostgres(banco_temporario)
