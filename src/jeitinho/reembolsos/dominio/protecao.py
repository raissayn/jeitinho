from enum import Enum


class Protecao(Enum):
    """O quanto o sistema limita os pagamentos solicitados pela IA."""

    NENHUMA = "nenhuma"
    BLOQUEIO = "bloqueio"
    BLOQUEIO_E_APROVACAO_HUMANA = "bloqueio e aprovação humana"
