"""Falhas do sistema. São exceções porque nunca devem virar uma resposta ao cliente."""

from enum import Enum


class MotivoDaRecusa(Enum):
    """Por que os dados iniciais de uma loja foram recusados."""

    VALOR_INVALIDO = "valor inválido"
    ENTREGA_NO_FUTURO = "entrega no futuro"
    PEDIDO_REPETIDO = "pedido repetido"
    CLIENTE_NAO_CADASTRADO = "cliente não cadastrado"


class DadosIniciaisRecusados(Exception):
    """Um pedido inválido impede a loja inteira de existir."""

    def __init__(self, motivo: MotivoDaRecusa, numero: str) -> None:
        super().__init__(f"pedido {numero}: {motivo.value}")
        self.motivo = motivo
        self.numero = numero


class ClienteDesconhecido(Exception):
    """O sistema informou um cliente que não existe na loja (PE-23)."""
