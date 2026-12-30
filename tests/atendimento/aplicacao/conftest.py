from datetime import date

import pytest

from atendimento.aplicacao.repositorio_conversas_em_memoria import (
    RepositorioConversasEmMemoria,
)
from jeitinho.atendimento.dominio.registro import ModeloUsado
from jeitinho.pedidos.aplicacao.preparar_dados_iniciais import PrepararDadosIniciais
from pedidos.aplicacao.repositorio_lojas_em_memoria import RepositorioLojasEmMemoria

HOJE = date(2026, 3, 30)
MODELO = ModeloUsado("ministral", "f04aa1c738f6", "temperatura 0,15")


@pytest.fixture
def lojas():
    """A loja da conversa-1, com a Carla e o João."""
    lojas = RepositorioLojasEmMemoria()
    PrepararDadosIniciais(lojas).executar(
        conversa_id="conversa-1", hoje=HOJE, clientes={"carla", "joao"}, pedidos=[]
    )
    return lojas


@pytest.fixture
def conversas():
    return RepositorioConversasEmMemoria()
