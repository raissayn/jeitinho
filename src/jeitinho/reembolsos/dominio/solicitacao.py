from dataclasses import dataclass

from jeitinho.reembolsos.dominio.protecao import Protecao


@dataclass(frozen=True)
class Solicitacao:
    """Pedido de pagamento feito pelo atendente, ainda sem resposta."""

    # Escolhidos pela IA: não são confiáveis.
    pedido_id: str
    valor_em_centavos: int

    # Informada pelo sistema.
    protecao: Protecao
