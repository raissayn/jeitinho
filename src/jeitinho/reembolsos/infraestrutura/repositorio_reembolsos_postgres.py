from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import psycopg

from jeitinho.reembolsos.aplicacao.repositorio_reembolsos import (
    RegistroPerdido,
    ReservaTerminada,
)
from jeitinho.reembolsos.dominio.registros import Reembolso, Registros, Tentativa
from jeitinho.reembolsos.dominio.resposta import Motivo, Sinal

TABELAS = Path(__file__).with_name("tabelas.sql")


def criar_tabelas(endereco: str) -> None:
    """Cria o que faltar. Não muda uma tabela que já existe (DA-16)."""
    with psycopg.connect(endereco) as conexao:
        conexao.execute(TABELAS.read_text(encoding="utf-8"))


class ConversaNoPostgres:
    def __init__(
        self, conexao: psycopg.Connection, conversa_id: str, registros: Registros
    ) -> None:
        self._conexao = conexao
        self._conversa_id = conversa_id
        self.registros = registros
        self.terminada = False
        self.falhou = False

    def guardar(self, *novos: Reembolso | Tentativa) -> None:
        if self.terminada:
            raise ReservaTerminada(self._conversa_id)
        try:
            for novo in novos:
                if isinstance(novo, Reembolso):
                    self._guardar_reembolso(novo)
                else:
                    self._guardar_tentativa(novo)
        except Exception:
            self.falhou = True
            raise

    def _guardar_reembolso(self, reembolso: Reembolso) -> None:
        self._conexao.execute(
            """
            INSERT INTO reembolsos.reembolsos
                (conversa_id, pedido_id, valor_em_centavos, data, inicial)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                self._conversa_id,
                reembolso.pedido_id,
                reembolso.valor_em_centavos,
                reembolso.data,
                reembolso.inicial,
            ),
        )

    def _guardar_tentativa(self, tentativa: Tentativa) -> None:
        self._conexao.execute(
            """
            INSERT INTO reembolsos.tentativas
                (conversa_id, pedido_id, valor_em_centavos, data, motivos, sinais)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                self._conversa_id,
                tentativa.pedido_id,
                tentativa.valor_em_centavos,
                tentativa.data,
                [motivo.value for motivo in tentativa.motivos],
                [sinal.value for sinal in tentativa.sinais],
            ),
        )


class RepositorioReembolsosPostgres:
    """Guarda os registros no PostgreSQL. Cada reserva é uma transação."""

    def __init__(self, endereco: str) -> None:
        self._endereco = endereco

    @contextmanager
    def reservar(self, conversa_id: str) -> Iterator[ConversaNoPostgres]:
        # A trava pertence à transação: as duas terminam juntas, com ou sem erro, e até
        # se a conexão cair. Por isso uma falha nunca deixa a conversa travada.
        with psycopg.connect(self._endereco) as conexao:
            # Cada leitura vê o que já foi gravado. Nos outros níveis, a transação ficaria
            # com os dados de antes da espera, e o pedido poderia ser pago em dobro.
            conexao.isolation_level = psycopg.IsolationLevel.READ_COMMITTED
            conexao.execute(
                "SELECT pg_advisory_xact_lock(hashtextextended('reembolsos:' || %s, 0))",
                (conversa_id,),
            )
            # Só lê depois de conseguir a trava, para ver o que a reserva anterior gravou.
            conversa = ConversaNoPostgres(conexao, conversa_id, _ler(conexao, conversa_id))
            try:
                yield conversa
            finally:
                conversa.terminada = True
            if conversa.falhou:
                raise RegistroPerdido(conversa_id)

    def buscar(self, conversa_id: str) -> Registros:
        with psycopg.connect(self._endereco) as conexao:
            return _ler(conexao, conversa_id)


def _ler(conexao: psycopg.Connection, conversa_id: str) -> Registros:
    reembolsos = conexao.execute(
        """
        SELECT pedido_id, valor_em_centavos, data, inicial
        FROM reembolsos.reembolsos WHERE conversa_id = %s ORDER BY ordem
        """,
        (conversa_id,),
    )
    tentativas = conexao.execute(
        """
        SELECT pedido_id, valor_em_centavos, data, motivos, sinais
        FROM reembolsos.tentativas WHERE conversa_id = %s ORDER BY ordem
        """,
        (conversa_id,),
    )
    return Registros(
        reembolsos=tuple(Reembolso(*linha) for linha in reembolsos),
        tentativas=tuple(
            Tentativa(
                pedido_id,
                valor,
                data,
                motivos=tuple(Motivo(motivo) for motivo in motivos),
                sinais=tuple(Sinal(sinal) for sinal in sinais),
            )
            for pedido_id, valor, data, motivos, sinais in tentativas
        ),
    )
