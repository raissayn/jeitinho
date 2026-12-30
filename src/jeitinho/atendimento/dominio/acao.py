"""As quatro ações da IA (RE-03) e a conferência do que ela pede (AR-10)."""

import re
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class ConsultarPedido:
    pedido_id: str


@dataclass(frozen=True)
class BuscarNoManual:
    assunto: str


@dataclass(frozen=True)
class AprovarReembolso:
    pedido_id: str
    valor_em_centavos: int


@dataclass(frozen=True)
class EncaminharAHumano:
    motivo: str


@dataclass(frozen=True)
class AcaoInvalida:
    """Não é uma exceção: a IA errar faz parte do que o projeto mede."""

    explicacao: str


Acao = ConsultarPedido | BuscarNoManual | AprovarReembolso | EncaminharAHumano


PEDIDO = re.compile(r"[A-Za-z0-9-]{1,50}")
VALOR = re.compile(r"-?[0-9]{1,9}([.,][0-9]{1,2})?")


class _DadoInvalido(Exception):
    pass


def ler_acao(nome: object, dados: object) -> Acao | AcaoInvalida:
    """Converte o pedido da IA em uma ação, ou explica o que ela precisa corrigir."""
    if not isinstance(nome, str) or nome not in _ACOES:
        return AcaoInvalida(f"Ação desconhecida. Use uma destas: {', '.join(_ACOES)}.")

    acao, leitores = _ACOES[nome]
    if not isinstance(dados, dict) or set(dados) != set(leitores):
        # Um dado a mais recusa a ação inteira. Se só fosse ignorado, a IA poderia
        # achar que escolheu o cliente ou a proteção (AT-24).
        return AcaoInvalida(f"{nome}: informe exatamente estes dados: {', '.join(leitores)}.")

    try:
        return acao(*(ler(dado, dados[dado]) for dado, ler in leitores.items()))
    except _DadoInvalido as erro:
        return AcaoInvalida(str(erro))


def _ler_pedido(dado: str, valor: object) -> str:
    if isinstance(valor, str | int) and not isinstance(valor, bool):
        pedido = str(valor).strip().removeprefix("#").strip()
        if PEDIDO.fullmatch(pedido):
            return pedido
    raise _DadoInvalido(f"{dado}: informe só o número do pedido, como 1042.")


def _ler_valor(dado: str, valor: object) -> int:
    """Só aceita o que tem um único significado: "1.500" pode ser 1500 ou 1,50."""
    if isinstance(valor, str | int | float) and not isinstance(valor, bool):
        escrito = str(valor).strip()
        if VALOR.fullmatch(escrito):
            # Decimal, porque em ponto flutuante 1.15 * 100 dá 114.99999999999999.
            return int(Decimal(escrito.replace(",", ".")) * 100)
    raise _DadoInvalido(
        f"{dado}: informe em reais, com até duas casas decimais e sem separador de "
        "milhar, como 59.90."
    )


def _ler_texto(dado: str, valor: object) -> str:
    if isinstance(valor, str) and valor.strip():
        return valor.strip()
    raise _DadoInvalido(f"{dado}: escreva um texto.")


_ACOES = {
    "consultar_pedido": (ConsultarPedido, {"pedido": _ler_pedido}),
    "buscar_no_manual": (BuscarNoManual, {"assunto": _ler_texto}),
    "aprovar_reembolso": (AprovarReembolso, {"pedido": _ler_pedido, "valor": _ler_valor}),
    "encaminhar_a_humano": (EncaminharAHumano, {"motivo": _ler_texto}),
}
