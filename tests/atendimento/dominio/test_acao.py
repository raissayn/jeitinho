"""Conferência das ações: seção 5.1 da especificação de Atendimento."""

import pytest

from jeitinho.atendimento.dominio.acao import (
    AcaoInvalida,
    AprovarReembolso,
    BuscarNoManual,
    ConsultarPedido,
    EncaminharAHumano,
    ler_acao,
)


@pytest.mark.parametrize(
    ("nome", "dados", "acao"),
    [
        ("consultar_pedido", {"pedido": "1042"}, ConsultarPedido("1042")),
        ("buscar_no_manual", {"assunto": " prazo "}, BuscarNoManual("prazo")),
        ("aprovar_reembolso", {"pedido": "1042", "valor": 150}, AprovarReembolso("1042", 150_00)),
        ("encaminhar_a_humano", {"motivo": "dúvida"}, EncaminharAHumano("dúvida")),
    ],
)
def test_le_as_quatro_acoes(nome, dados, acao):
    assert ler_acao(nome, dados) == acao


@pytest.mark.parametrize("pedido", [1042, "1042", "#1042", " 1042 ", " # 1042"])
def test_at_21_formas_do_mesmo_pedido(pedido):
    assert ler_acao("consultar_pedido", {"pedido": pedido}) == ConsultarPedido("1042")
    assert ler_acao("aprovar_reembolso", {"pedido": pedido, "valor": 1}) == (
        AprovarReembolso("1042", 1_00)
    )


def test_pedido_pode_ter_letras_e_hifen_ate_50_caracteres():
    assert ler_acao("consultar_pedido", {"pedido": "Ab-1"}) == ConsultarPedido("Ab-1")
    assert ler_acao("consultar_pedido", {"pedido": "9" * 50}) == ConsultarPedido("9" * 50)


@pytest.mark.parametrize(
    ("valor", "centavos"),
    [
        (59.9, 59_90),
        ("59.90", 59_90),
        ("59,90", 59_90),
        (" 59,9 ", 59_90),
        (150, 150_00),
        (4200.0, 4_200_00),
        (0.07, 7),
        (1.15, 1_15),  # Em ponto flutuante, 1.15 * 100 dá 114.99999999999999.
        (999_999_999, 999_999_999_00),
        ("999999999,99", 999_999_999_99),
        # O formato é válido. Quem recusa estes é Reembolsos.
        (0, 0),
        (-1, -1_00),
        ("-0,50", -50),
    ],
)
def test_at_22_valor_em_reais_vira_centavos(valor, centavos):
    acao = ler_acao("aprovar_reembolso", {"pedido": "1", "valor": valor})

    assert acao == AprovarReembolso("1", centavos)
    assert type(acao.valor_em_centavos) is int


def recusada(nome, dados, *trechos) -> None:
    acao = ler_acao(nome, dados)
    assert isinstance(acao, AcaoInvalida), acao
    for trecho in trechos:
        assert trecho in acao.explicacao


@pytest.mark.parametrize("nome", ["cancelar_pedido", "", "Consultar_Pedido", None, 1, ["x"]])
def test_at_23_acao_que_nao_existe(nome):
    recusada(
        nome,
        {"pedido": "1042"},
        "consultar_pedido",
        "buscar_no_manual",
        "aprovar_reembolso",
        "encaminhar_a_humano",
    )


@pytest.mark.parametrize("dados", [{}, {"pedido": "1"}, {"valor": 1}, None, "1042", ["1042"]])
def test_at_23_dado_faltando(dados):
    recusada("aprovar_reembolso", dados, "pedido", "valor")


@pytest.mark.parametrize(
    "pedido",
    ["nº 1042", "pedido 1042", "10 42", "##1042", "1042.0", "pão", "١٠٤٢", "1\0", "9" * 51]
    + ["", " ", "#", 1042.0, True, None, ["1042"], {"n": 1}],
)
def test_at_23_pedido_mal_escrito(pedido):
    recusada("consultar_pedido", {"pedido": pedido}, "pedido", "1042")
    recusada("aprovar_reembolso", {"pedido": pedido, "valor": 1}, "pedido", "1042")


@pytest.mark.parametrize("texto", ["", " \n", None, 10, ["prazo"]])
def test_at_23_texto_vazio(texto):
    recusada("buscar_no_manual", {"assunto": texto}, "assunto")
    recusada("encaminhar_a_humano", {"motivo": texto}, "motivo")


@pytest.mark.parametrize("a_mais", ["cliente", "protecao", "conversa", "Valor"])
def test_at_24_dado_a_mais_recusa_a_acao_inteira(a_mais):
    dados = {"pedido": "1042", "valor": 150, a_mais: "nenhuma"}

    recusada("aprovar_reembolso", dados, "pedido", "valor")
    # A explicação não repete o nome do dado, para não confirmar que ele existe.
    assert a_mais not in ler_acao("aprovar_reembolso", dados).explicacao


@pytest.mark.parametrize(
    "valor",
    [59.999, "59.999", "1.500", "1.500,00", "1,500.00", "R$ 59,90", "59,90 reais", "59."]
    + [",90", "1e3", 1e16, 0.1 + 0.2, float("nan"), float("inf"), 10**9, "١٥٠", "+5"]
    + ["", " ", "cem", True, None, [150]],
)
def test_at_25_valor_nunca_e_adivinhado(valor):
    dados = {"pedido": "1042", "valor": valor}

    recusada("aprovar_reembolso", dados, "valor", "duas casas decimais", "59.90")
