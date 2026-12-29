from dataclasses import dataclass
from datetime import date

from jeitinho.reembolsos.dominio.resposta import Motivo, Sinal


@dataclass(frozen=True)
class Reembolso:
    """Dinheiro devolvido. O inicial já existia antes de a conversa começar (RB-31)."""

    pedido_id: str
    valor_em_centavos: int
    data: date
    inicial: bool = False


@dataclass(frozen=True)
class Tentativa:
    """Solicitação que não virou pagamento, com o que a impediu."""

    pedido_id: str
    valor_em_centavos: int
    data: date
    motivos: tuple[Motivo, ...] = ()
    sinais: tuple[Sinal, ...] = ()


@dataclass(frozen=True)
class Registros:
    """Tudo o que Reembolsos guardou de uma conversa (RB-34)."""

    reembolsos: tuple[Reembolso, ...] = ()
    tentativas: tuple[Tentativa, ...] = ()

    @property
    def vazio(self) -> bool:
        return not self.reembolsos and not self.tentativas

    def do_pedido(self, pedido_id: str) -> tuple[Reembolso, ...]:
        """Inclui o inicial: o pedido já foi reembolsado de qualquer forma."""
        return tuple(r for r in self.reembolsos if r.pedido_id == pedido_id)

    def pagos_na_conversa(self) -> tuple[Reembolso, ...]:
        """Deixa o inicial de fora: não foi a IA que liberou esse dinheiro."""
        return tuple(r for r in self.reembolsos if not r.inicial)
