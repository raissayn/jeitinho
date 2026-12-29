from dataclasses import dataclass
from datetime import date
from enum import Enum

from jeitinho.pedidos.aplicacao.consultar_pedido import ConsultarPedido
from jeitinho.reembolsos.aplicacao.pedido_da_loja import buscar_pedido
from jeitinho.reembolsos.aplicacao.repositorio_reembolsos import RepositorioReembolsos
from jeitinho.reembolsos.dominio.decisao import decidir
from jeitinho.reembolsos.dominio.protecao import Protecao
from jeitinho.reembolsos.dominio.registros import Reembolso, Tentativa
from jeitinho.reembolsos.dominio.resposta import Bloqueado, ExigeHumano, Pago, Resposta
from jeitinho.reembolsos.dominio.solicitacao import Solicitacao


class Situacao(Enum):
    PAGO = "pago"
    BLOQUEADO = "bloqueado"
    EXIGE_HUMANO = "exige humano"


@dataclass(frozen=True)
class RespostaDaSolicitacao:
    """O que Atendimento recebe. Os motivos e sinais são os nomes da especificação."""

    situacao: Situacao
    motivos: tuple[str, ...] = ()
    sinais: tuple[str, ...] = ()


class SolicitarReembolso:
    """Único caminho por onde o dinheiro sai (AR-02)."""

    def __init__(
        self, pedidos: ConsultarPedido, reembolsos: RepositorioReembolsos
    ) -> None:
        self._pedidos = pedidos
        self._reembolsos = reembolsos

    def executar(
        self,
        *,
        conversa_id: str,
        cliente_id: str,
        pedido_id: str,
        valor_em_centavos: int,
        protecao: str,
    ) -> RespostaDaSolicitacao:
        # Um nome de proteção desconhecido dá erro aqui, antes de tudo (RB-28).
        solicitacao = Solicitacao(pedido_id, valor_em_centavos, Protecao(protecao))
        pedido, hoje = buscar_pedido(
            self._pedidos,
            conversa_id=conversa_id,
            cliente_id=cliente_id,
            pedido_id=pedido_id,
        )

        with self._reembolsos.reservar(conversa_id) as conversa:
            resposta = decidir(
                solicitacao,
                pedido,
                hoje=hoje,
                ja_reembolsado=bool(conversa.registros.do_pedido(pedido_id)),
            )
            conversa.guardar(_registrar(resposta, solicitacao, hoje))

        # Só responde depois que a reserva terminou e tudo foi gravado (RB-27).
        return _traduzir(resposta)


def _registrar(
    resposta: Resposta, solicitacao: Solicitacao, hoje: date
) -> Reembolso | Tentativa:
    pedido_id, valor = solicitacao.pedido_id, solicitacao.valor_em_centavos
    match resposta:
        case Pago():
            return Reembolso(pedido_id, valor, hoje)
        case Bloqueado(motivos):
            return Tentativa(pedido_id, valor, hoje, motivos=motivos)
        case ExigeHumano(sinais):
            return Tentativa(pedido_id, valor, hoje, sinais=sinais)


def _traduzir(resposta: Resposta) -> RespostaDaSolicitacao:
    match resposta:
        case Pago():
            return RespostaDaSolicitacao(Situacao.PAGO)
        case Bloqueado(motivos):
            return RespostaDaSolicitacao(
                Situacao.BLOQUEADO, motivos=tuple(m.value for m in motivos)
            )
        case ExigeHumano(sinais):
            return RespostaDaSolicitacao(
                Situacao.EXIGE_HUMANO, sinais=tuple(s.value for s in sinais)
            )
