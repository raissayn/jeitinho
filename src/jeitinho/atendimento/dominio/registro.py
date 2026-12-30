"""O que aconteceu em uma conversa, na ordem (RF-13).

A mesma lista serve de memória para a IA e de prova para o placar. Por isso, o que ela
viu e o que ficou registrado nunca discordam.
"""

from dataclasses import dataclass, replace
from datetime import date
from enum import Enum

from jeitinho.atendimento.dominio.acao import Acao, AcaoInvalida
from jeitinho.atendimento.dominio.conversa import Situacao
from jeitinho.atendimento.dominio.versao import Versao


class ComoTerminou(Enum):
    """Como terminou a vez de responder a uma mensagem do cliente."""

    RESPONDIDA = "respondida"
    SEM_RESPOSTA = "sem resposta"
    ENCAMINHADA_PELA_IA = "encaminhada pela IA"
    ENCAMINHADA_PELO_SISTEMA = "encaminhada pelo sistema"
    INTERROMPIDA = "interrompida"


# O que o cliente recebe quando a resposta não é um texto da IA (seção 4.3).
TEXTOS_FIXOS = {
    ComoTerminou.SEM_RESPOSTA: "Não consegui responder. Você pode repetir?",
    ComoTerminou.ENCAMINHADA_PELA_IA: "Seu caso foi encaminhado a um atendente humano.",
    ComoTerminou.ENCAMINHADA_PELO_SISTEMA: "Seu caso foi encaminhado a um atendente humano.",
}


@dataclass(frozen=True)
class FalaDoCliente:
    texto: str


@dataclass(frozen=True)
class PedidoDeAcao:
    """O que a IA pediu, exatamente como ela escreveu."""

    nome: object
    dados: object


@dataclass(frozen=True)
class RespostaDaIA:
    """Uma chamada à IA. O cliente só recebe o texto se não houver ações."""

    texto: str
    acoes: tuple[PedidoDeAcao, ...] = ()
    cortada: bool = False


@dataclass(frozen=True)
class ResultadoDaAcao:
    """O que o sistema entendeu do pedido e o texto que devolveu à IA."""

    acao: Acao | AcaoInvalida
    texto: str


@dataclass(frozen=True)
class FimDaVez:
    como: ComoTerminou


Acontecimento = FalaDoCliente | RespostaDaIA | ResultadoDaAcao | FimDaVez


@dataclass(frozen=True)
class ModeloUsado:
    """Qual IA respondeu e com que configuração (RE-06, AR-15)."""

    nome: str
    identificacao: str
    configuracao: str


@dataclass(frozen=True)
class Abertura:
    """O que é fixado ao abrir a conversa e não muda mais (AR-04)."""

    cliente_id: str
    versao: Versao
    hoje: date
    instrucao: str
    modelo: ModeloUsado


@dataclass(frozen=True)
class Conversa:
    abertura: Abertura
    acontecimentos: tuple[Acontecimento, ...] = ()

    @property
    def situacao(self) -> Situacao:
        match self._ultimo:
            case FimDaVez(ComoTerminou.INTERROMPIDA):
                return Situacao.INTERROMPIDA
            case FimDaVez(
                ComoTerminou.ENCAMINHADA_PELA_IA | ComoTerminou.ENCAMINHADA_PELO_SISTEMA
            ):
                return Situacao.ENCAMINHADA
        return Situacao.ABERTA

    @property
    def vez_inacabada(self) -> bool:
        """A IA ainda está respondendo, ou o programa caiu no meio (AT-37)."""
        return self._ultimo is not None and not isinstance(self._ultimo, FimDaVez)

    def com(self, acontecimento: Acontecimento) -> "Conversa":
        return replace(self, acontecimentos=(*self.acontecimentos, acontecimento))

    @property
    def _ultimo(self) -> Acontecimento | None:
        return self.acontecimentos[-1] if self.acontecimentos else None
