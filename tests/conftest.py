"""Banco de dados temporário, para testes que precisam do PostgreSQL de verdade."""

import os
from uuid import uuid4

import psycopg
import pytest
from psycopg import conninfo, sql

ENDERECO = os.environ.get(
    "JEITINHO_BANCO", "postgresql://jeitinho:jeitinho@127.0.0.1:5433/jeitinho"
)
BANCO_OBRIGATORIO = os.environ.get("JEITINHO_BANCO_OBRIGATORIO") == "sim"


@pytest.fixture(scope="session")
def banco_temporario():
    """Cria um banco vazio só para esta execução e o apaga no fim."""
    try:
        servidor = psycopg.connect(ENDERECO, autocommit=True, connect_timeout=3)
    except psycopg.OperationalError as erro:
        if BANCO_OBRIGATORIO:
            raise
        pytest.skip(f"banco desligado: use docker compose up -d --wait ({erro})")

    nome = f"teste_{uuid4().hex}"
    with servidor:
        servidor.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(nome)))
        try:
            yield conninfo.make_conninfo(ENDERECO, dbname=nome)
        finally:
            servidor.execute(
                sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(nome))
            )
