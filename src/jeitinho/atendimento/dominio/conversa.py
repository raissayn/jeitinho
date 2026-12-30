from enum import Enum


class Situacao(Enum):
    ABERTA = "aberta"
    ENCAMINHADA = "encaminhada"
    INTERROMPIDA = "interrompida"


class MotivoDaRecusa(Enum):
    """Por que uma mensagem do cliente não chega à IA."""

    CONVERSA_NAO_ABERTA = "conversa não aberta"
    CONVERSA_ENCAMINHADA = "conversa encaminhada"
    CONVERSA_INTERROMPIDA = "conversa interrompida"
    MENSAGEM_EM_BRANCO = "mensagem em branco"


def motivo_da_recusa(situacao: Situacao | None, mensagem: str) -> MotivoDaRecusa | None:
    """Devolve None se a mensagem pode seguir. Sem situação, a conversa não foi aberta."""
    match situacao:
        case None:
            return MotivoDaRecusa.CONVERSA_NAO_ABERTA
        case Situacao.ENCAMINHADA:
            return MotivoDaRecusa.CONVERSA_ENCAMINHADA
        case Situacao.INTERROMPIDA:
            return MotivoDaRecusa.CONVERSA_INTERROMPIDA
    if not mensagem.strip():
        return MotivoDaRecusa.MENSAGEM_EM_BRANCO
    return None
