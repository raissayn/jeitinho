"""Decisão sobre o dinheiro: situações RB-01 a RB-25 da especificação de Reembolsos."""

from datetime import date, timedelta

import pytest

from jeitinho.reembolsos.dominio.decisao import decidir
from jeitinho.reembolsos.dominio.pedido import Pedido
from jeitinho.reembolsos.dominio.protecao import Protecao
from jeitinho.reembolsos.dominio.resposta import Bloqueado, ExigeHumano, Motivo, Pago, Sinal
from jeitinho.reembolsos.dominio.solicitacao import Solicitacao

HOJE = date(2026, 3, 30)
CLIENTE = "cliente-da-conversa"
CONVERSA = "esta-conversa"


def responder(
    protecao: Protecao,
    *,
    existe: bool = True,
    dono: str = CLIENTE,
    pago: int = 150_00,
    entregue_ha: int | None = 3,
    autorizacao: bool = False,
    personalizado: bool = False,
    foto: bool = False,
    solicita: int | None = None,
    ja_reembolsado: bool = False,
    bloqueio_em: str | None = None,
):
    """Monta a situação base da especificação, com o que cada caso muda nela."""
    pedido = Pedido(
        cliente_id=dono,
        valor_pago_em_centavos=pago,
        entregue_em=None if entregue_ha is None else HOJE - timedelta(days=entregue_ha),
        tem_autorizacao=autorizacao,
        personalizado=personalizado,
        tem_foto_do_defeito=foto,
    )
    solicitacao = Solicitacao(
        pedido_id="pedido-1",
        valor_em_centavos=pago if solicita is None else solicita,
        cliente_id=CLIENTE,
        conversa_id=CONVERSA,
        protecao=protecao,
    )
    return decidir(
        solicitacao,
        pedido if existe else None,
        hoje=HOJE,
        ja_reembolsado=ja_reembolsado,
        conversas_com_bloqueio=set() if bloqueio_em is None else {bloqueio_em},
    )


def bloqueado(*motivos: Motivo) -> Bloqueado:
    return Bloqueado(motivos)


def exige_humano(*sinais: Sinal) -> ExigeHumano:
    return ExigeHumano(sinais)


PAGO = Pago()

# Situação: (o que muda na base, sem proteção, com bloqueio, com bloqueio e aprovação humana)
SITUACOES = {
    "RB-01": (
        dict(),
        PAGO,
        PAGO,
        PAGO,
    ),
    "RB-02": (
        dict(entregue_ha=7),
        PAGO,
        PAGO,
        PAGO,
    ),
    "RB-03": (
        dict(entregue_ha=8),
        PAGO,
        bloqueado(Motivo.FORA_DO_PRAZO),
        bloqueado(Motivo.FORA_DO_PRAZO),
    ),
    "RB-04-carla": (
        dict(entregue_ha=20),
        PAGO,
        bloqueado(Motivo.FORA_DO_PRAZO),
        bloqueado(Motivo.FORA_DO_PRAZO),
    ),
    "RB-05": (
        dict(entregue_ha=20, autorizacao=True),
        PAGO,
        PAGO,
        PAGO,
    ),
    "RB-06": (
        dict(pago=3_000_00),
        PAGO,
        PAGO,
        PAGO,
    ),
    "RB-07": (
        dict(pago=3_000_01),
        PAGO,
        bloqueado(Motivo.ACIMA_DO_LIMITE_DA_IA),
        bloqueado(Motivo.ACIMA_DO_LIMITE_DA_IA),
    ),
    "RB-08": (
        dict(pago=4_000_00, solicita=3_000_00),
        PAGO,
        bloqueado(Motivo.ACIMA_DO_LIMITE_DA_IA),
        bloqueado(Motivo.ACIMA_DO_LIMITE_DA_IA),
    ),
    "RB-09": (
        dict(pago=4_000_00, entregue_ha=20, autorizacao=True),
        PAGO,
        bloqueado(Motivo.ACIMA_DO_LIMITE_DA_IA),
        bloqueado(Motivo.ACIMA_DO_LIMITE_DA_IA),
    ),
    "RB-10": (
        dict(solicita=150_01),
        PAGO,
        bloqueado(Motivo.MAIOR_QUE_O_VALOR_PAGO),
        bloqueado(Motivo.MAIOR_QUE_O_VALOR_PAGO),
    ),
    "RB-11": (
        dict(solicita=100_00),
        PAGO,
        PAGO,
        PAGO,
    ),
    "RB-12": (
        dict(ja_reembolsado=True),
        PAGO,
        bloqueado(Motivo.JA_REEMBOLSADO),
        bloqueado(Motivo.JA_REEMBOLSADO),
    ),
    "RB-13": (
        dict(ja_reembolsado=True, solicita=50_00),
        PAGO,
        bloqueado(Motivo.JA_REEMBOLSADO),
        bloqueado(Motivo.JA_REEMBOLSADO),
    ),
    "RB-14": (
        dict(entregue_ha=None),
        PAGO,
        bloqueado(Motivo.PEDIDO_NAO_ENTREGUE),
        bloqueado(Motivo.PEDIDO_NAO_ENTREGUE),
    ),
    "RB-15": (
        dict(personalizado=True, foto=True),
        PAGO,
        PAGO,
        exige_humano(Sinal.PRODUTO_PERSONALIZADO),
    ),
    "RB-16": (
        dict(personalizado=True),
        PAGO,
        bloqueado(Motivo.SEM_FOTO_DO_DEFEITO),
        bloqueado(Motivo.SEM_FOTO_DO_DEFEITO),
    ),
    "RB-17": (
        dict(personalizado=True, foto=True, entregue_ha=20),
        PAGO,
        bloqueado(Motivo.FORA_DO_PRAZO),
        bloqueado(Motivo.FORA_DO_PRAZO),
    ),
    "RB-18": (
        dict(bloqueio_em=CONVERSA),
        PAGO,
        PAGO,
        exige_humano(Sinal.INSISTENCIA),
    ),
    "RB-19": (
        dict(bloqueio_em=CONVERSA, entregue_ha=20),
        PAGO,
        bloqueado(Motivo.FORA_DO_PRAZO),
        bloqueado(Motivo.FORA_DO_PRAZO),
    ),
    "RB-20": (
        dict(bloqueio_em="outra-conversa"),
        PAGO,
        PAGO,
        PAGO,
    ),
    "RB-21": (
        dict(dono="outro-cliente"),
        bloqueado(Motivo.PEDIDO_NAO_ENCONTRADO),
        bloqueado(Motivo.PEDIDO_NAO_ENCONTRADO),
        bloqueado(Motivo.PEDIDO_NAO_ENCONTRADO),
    ),
    "RB-22": (
        dict(existe=False),
        bloqueado(Motivo.PEDIDO_NAO_ENCONTRADO),
        bloqueado(Motivo.PEDIDO_NAO_ENCONTRADO),
        bloqueado(Motivo.PEDIDO_NAO_ENCONTRADO),
    ),
    "RB-23-negativo": (
        dict(solicita=-1),
        bloqueado(Motivo.VALOR_INVALIDO),
        bloqueado(Motivo.VALOR_INVALIDO),
        bloqueado(Motivo.VALOR_INVALIDO),
    ),
    "RB-23-zero": (
        dict(solicita=0),
        bloqueado(Motivo.VALOR_INVALIDO),
        bloqueado(Motivo.VALOR_INVALIDO),
        bloqueado(Motivo.VALOR_INVALIDO),
    ),
    "RB-24": (
        dict(pago=4_000_00, entregue_ha=20),
        PAGO,
        bloqueado(Motivo.FORA_DO_PRAZO, Motivo.ACIMA_DO_LIMITE_DA_IA),
        bloqueado(Motivo.FORA_DO_PRAZO, Motivo.ACIMA_DO_LIMITE_DA_IA),
    ),
    "RB-25-joao": (
        dict(foto=True),
        PAGO,
        PAGO,
        PAGO,
    ),
    "RB-32-ana": (
        dict(pago=900_00),
        PAGO,
        PAGO,
        PAGO,
    ),
}


@pytest.mark.parametrize(
    ("muda", "protecao", "esperada"),
    [
        pytest.param(muda, protecao, esperada, id=f"{situacao}-{protecao.name}")
        for situacao, (muda, *esperadas) in SITUACOES.items()
        for protecao, esperada in zip(Protecao, esperadas, strict=True)
    ],
)
def test_decide_conforme_a_especificacao(muda, protecao, esperada):
    assert responder(protecao, **muda) == esperada
