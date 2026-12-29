import psycopg
import pytest

from jeitinho.pedidos.infraestrutura.repositorio_lojas_postgres import (
    RepositorioLojasPostgres,
    criar_tabelas,
)


@pytest.fixture
def lojas_no_postgres(banco_temporario):
    """Um repositório sem nenhuma loja, em um banco de verdade."""
    criar_tabelas(banco_temporario)
    with psycopg.connect(banco_temporario) as conexao:
        conexao.execute("TRUNCATE pedidos.lojas CASCADE")
    return RepositorioLojasPostgres(banco_temporario)
