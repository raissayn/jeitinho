"""O que só um banco de verdade pode provar sobre o repositório de lojas."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date
from threading import Barrier

import psycopg
import pytest

from jeitinho.pedidos.aplicacao.repositorio_lojas import ConversaJaPreparada
from jeitinho.pedidos.dominio.loja import Loja
from jeitinho.pedidos.dominio.pedido import Pedido
from jeitinho.pedidos.infraestrutura.repositorio_lojas_postgres import criar_tabelas

MAIOR_QUE_A_COLUNA = 2**31  # O domínio aceita, mas não cabe em "integer".


def criar_loja(*valores: int, produto: str = "mochila") -> Loja:
    pedidos = [
        Pedido(str(numero), "carla", produto, valor, date(2026, 3, 27))
        for numero, valor in enumerate(valores)
    ]
    return Loja(hoje=date(2026, 3, 30), clientes={"carla"}, pedidos=pedidos)


def contar_linhas(endereco: str) -> dict[str, int]:
    with psycopg.connect(endereco) as conexao:
        return {
            tabela: conexao.execute(f"SELECT count(*) FROM pedidos.{tabela}").fetchone()[0]
            for tabela in ("lojas", "clientes", "pedidos")
        }


def test_pe_24_falha_no_meio_desfaz_tudo(lojas_no_postgres, banco_temporario):
    with pytest.raises(psycopg.errors.NumericValueOutOfRange):
        lojas_no_postgres.guardar_nova("conversa-1", criar_loja(1, MAIOR_QUE_A_COLUNA))

    assert contar_linhas(banco_temporario) == {"lojas": 0, "clientes": 0, "pedidos": 0}

    lojas_no_postgres.guardar_nova("conversa-1", criar_loja(1, 2))
    assert len(lojas_no_postgres.buscar("conversa-1").pedidos) == 2


def test_pe_18_so_uma_de_varias_preparacoes_simultaneas_e_aceita(lojas_no_postgres):
    quantas = 8
    largada = Barrier(quantas)

    def preparar(produto: str) -> str | None:
        largada.wait(timeout=10)
        try:
            lojas_no_postgres.guardar_nova("conversa-1", criar_loja(1, 2, produto=produto))
        except ConversaJaPreparada:
            return None
        return produto

    with ThreadPoolExecutor(quantas) as executor:
        aceitas = [p for p in executor.map(preparar, map(str, range(quantas))) if p]

    assert len(aceitas) == 1
    guardados = lojas_no_postgres.buscar("conversa-1").pedidos
    assert [pedido.produto for pedido in guardados] == aceitas * 2


def test_criar_tabelas_de_novo_nao_apaga_as_lojas(lojas_no_postgres, banco_temporario):
    lojas_no_postgres.guardar_nova("conversa-1", criar_loja(1))

    criar_tabelas(banco_temporario)

    assert lojas_no_postgres.buscar("conversa-1") == criar_loja(1)
