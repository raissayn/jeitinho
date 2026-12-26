from dataclasses import dataclass

from jeitinho.reembolsos.dominio.protecao import Protecao


@dataclass(frozen=True)
class Solicitacao:
    """Pedido de pagamento feito pelo atendente, ainda sem resposta."""

    # Escolhidos pela IA: não são confiáveis.
    pedido_id: str
    valor_em_centavos: int

    # Informados pelo sistema.
    cliente_id: str
    conversa_id: str
    protecao: Protecao
