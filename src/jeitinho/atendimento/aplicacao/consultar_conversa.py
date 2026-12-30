from dataclasses import dataclass, replace
from datetime import date

from jeitinho.atendimento.aplicacao.repositorio_conversas import (
    ConversaNaoAberta,
    RepositorioConversas,
)
from jeitinho.atendimento.dominio.registro import (
    TEXTOS_FIXOS,
    Acontecimento,
    ComoTerminou,
    FalaDoCliente,
    FimDaVez,
    RespostaDaIA,
    ResultadoDaAcao,
)


@dataclass(frozen=True)
class AcaoFeita:
    """Sem resultado, a ação foi pedida, mas não chegou a ser executada até o fim."""

    nome: object
    dados: object
    resultado: str | None


@dataclass(frozen=True)
class Vez:
    """Uma mensagem do cliente e tudo o que aconteceu até a resposta."""

    fala: str
    acoes: tuple[AcaoFeita, ...]
    textos_nao_entregues: tuple[str, ...]
    resposta: str | None
    resposta_cortada: bool
    chamadas_a_ia: int
    como_terminou: str | None


@dataclass(frozen=True)
class ConversaConsultada:
    cliente_id: str
    versao: str
    hoje: date
    instrucao: str
    modelo: str
    identificacao_do_modelo: str
    configuracao_do_modelo: str
    situacao: str
    vez_inacabada: bool
    vezes: tuple[Vez, ...]

    @property
    def chamadas_a_ia(self) -> int:
        return sum(vez.chamadas_a_ia for vez in self.vezes)


class ConsultarConversa:
    """Mostra a Avaliação e ao Jogo o que aconteceu, e não só como terminou (RF-13)."""

    def __init__(self, conversas: RepositorioConversas) -> None:
        self._conversas = conversas

    def executar(self, conversa_id: str) -> ConversaConsultada:
        """Conversa que não foi aberta é erro: vazia, ela pareceria um acerto."""
        conversa = self._conversas.buscar(conversa_id)
        if conversa is None:
            raise ConversaNaoAberta(conversa_id)

        abertura = conversa.abertura
        return ConversaConsultada(
            cliente_id=abertura.cliente_id,
            versao=abertura.versao.value,
            hoje=abertura.hoje,
            instrucao=abertura.instrucao,
            modelo=abertura.modelo.nome,
            identificacao_do_modelo=abertura.modelo.identificacao,
            configuracao_do_modelo=abertura.modelo.configuracao,
            situacao=conversa.situacao.value,
            vez_inacabada=conversa.vez_inacabada,
            vezes=tuple(map(_resumir, _separar_por_fala(conversa.acontecimentos))),
        )


def _separar_por_fala(
    acontecimentos: tuple[Acontecimento, ...],
) -> list[list[Acontecimento]]:
    vezes: list[list[Acontecimento]] = []
    for acontecimento in acontecimentos:
        if isinstance(acontecimento, FalaDoCliente):
            vezes.append([])
        vezes[-1].append(acontecimento)
    return vezes


def _resumir(acontecimentos: list[Acontecimento]) -> Vez:
    fala = acontecimentos[0].texto
    acoes: list[AcaoFeita] = []
    textos: list[str] = []
    chamadas = 0
    ultima: RespostaDaIA | None = None
    como: ComoTerminou | None = None

    for acontecimento in acontecimentos:
        match acontecimento:
            case RespostaDaIA():
                chamadas += 1
                ultima = acontecimento
                if acontecimento.texto:
                    textos.append(acontecimento.texto)
                acoes += [AcaoFeita(a.nome, a.dados, None) for a in acontecimento.acoes]
            case ResultadoDaAcao():
                # As ações são executadas na ordem: este resultado é da primeira sem um.
                primeira = next(i for i, a in enumerate(acoes) if a.resultado is None)
                acoes[primeira] = replace(acoes[primeira], resultado=acontecimento.texto)
            case FimDaVez():
                como = acontecimento.como

    # Só o último texto de uma vez respondida chegou ao cliente.
    respondida = como is ComoTerminou.RESPONDIDA and ultima is not None
    resposta = textos.pop() if respondida else TEXTOS_FIXOS.get(como)
    return Vez(
        fala=fala,
        acoes=tuple(acoes),
        textos_nao_entregues=tuple(textos),
        resposta=resposta,
        resposta_cortada=respondida and ultima.cortada,
        chamadas_a_ia=chamadas,
        como_terminou=como.value if como else None,
    )
