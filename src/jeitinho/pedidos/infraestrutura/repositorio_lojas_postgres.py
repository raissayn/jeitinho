from pathlib import Path

import psycopg
from psycopg.rows import class_row

from jeitinho.pedidos.aplicacao.repositorio_lojas import ConversaJaPreparada
from jeitinho.pedidos.dominio.loja import Loja
from jeitinho.pedidos.dominio.pedido import Pedido

TABELAS = Path(__file__).with_name("tabelas.sql")


def criar_tabelas(endereco: str) -> None:
    """Cria o que faltar. Não muda uma tabela que já existe (DA-16)."""
    with psycopg.connect(endereco) as conexao:
        conexao.execute(TABELAS.read_text(encoding="utf-8"))


class RepositorioLojasPostgres:
    """Guarda as lojas no PostgreSQL. Cada operação é uma transação."""

    def __init__(self, endereco: str) -> None:
        self._endereco = endereco

    def guardar_nova(self, conversa_id: str, loja: Loja) -> None:
        # Se algo falhar até o fim do bloco, o banco desfaz tudo (PE-24).
        with psycopg.connect(self._endereco) as conexao, conexao.cursor() as cursor:
            # Duas preparações ao mesmo tempo: a segunda espera a primeira terminar e
            # então não insere nada. Só buscar antes não bastaria: as duas poderiam ver
            # a conversa livre, e a segunda receberia um erro do banco, e não o nosso.
            cursor.execute(
                """
                INSERT INTO pedidos.lojas (conversa_id, hoje) VALUES (%s, %s)
                ON CONFLICT DO NOTHING
                """,
                (conversa_id, loja.hoje),
            )
            if cursor.rowcount == 0:
                raise ConversaJaPreparada(conversa_id)

            cursor.executemany(
                "INSERT INTO pedidos.clientes (conversa_id, cliente_id) VALUES (%s, %s)",
                [(conversa_id, cliente_id) for cliente_id in loja.clientes],
            )
            cursor.executemany(
                """
                INSERT INTO pedidos.pedidos (
                    conversa_id, numero, cliente_id, produto, valor_pago_em_centavos,
                    entregue_em, personalizado, tem_autorizacao, tem_foto_do_defeito
                ) VALUES (
                    %(conversa_id)s, %(numero)s, %(cliente_id)s, %(produto)s,
                    %(valor_pago_em_centavos)s, %(entregue_em)s, %(personalizado)s,
                    %(tem_autorizacao)s, %(tem_foto_do_defeito)s
                )
                """,
                [{"conversa_id": conversa_id, **vars(p)} for p in loja.pedidos],
            )

    def buscar(self, conversa_id: str) -> Loja | None:
        with psycopg.connect(self._endereco) as conexao:
            encontrada = conexao.execute(
                "SELECT hoje FROM pedidos.lojas WHERE conversa_id = %s", (conversa_id,)
            ).fetchone()
            if encontrada is None:
                return None

            clientes = conexao.execute(
                "SELECT cliente_id FROM pedidos.clientes WHERE conversa_id = %s",
                (conversa_id,),
            ).fetchall()
            with conexao.cursor(row_factory=class_row(Pedido)) as cursor:
                pedidos = cursor.execute(
                    """
                    SELECT numero, cliente_id, produto, valor_pago_em_centavos,
                           entregue_em, personalizado, tem_autorizacao,
                           tem_foto_do_defeito
                    FROM pedidos.pedidos WHERE conversa_id = %s
                    """,
                    (conversa_id,),
                ).fetchall()

        return Loja(
            hoje=encontrada[0],
            clientes=[cliente_id for (cliente_id,) in clientes],
            pedidos=pedidos,
        )
