from dataclasses import dataclass
from datetime import date

from jeitinho.atendimento.dominio.dinheiro import em_reais


@dataclass(frozen=True)
class FatosDoPedido:
    """O que Pedidos e Reembolsos informaram sobre um pedido."""

    numero: str
    produto: str
    personalizado: bool
    valor_pago_em_centavos: int
    entregue_em: date | None
    dias_desde_a_entrega: int | None
    tem_autorizacao: bool
    tem_foto_do_defeito: bool
    reembolsado_em_centavos: int


def descrever_pedido(fatos: FatosDoPedido | None) -> str:
    """Escreve o que a IA lê: só fatos, sem dizer se há direito a reembolso.

    Todas as linhas aparecem sempre. Se faltasse uma, a IA poderia completá-la com o
    que o cliente disse.
    """
    if fatos is None:
        return "Pedido não encontrado."

    tipo = "personalizado" if fatos.personalizado else "comum"
    autorizacao = "registrada" if fatos.tem_autorizacao else "nenhuma registrada"
    foto = "registrada" if fatos.tem_foto_do_defeito else "nenhuma registrada"
    reembolso = (
        f"{em_reais(fatos.reembolsado_em_centavos)} já devolvidos"
        if fatos.reembolsado_em_centavos
        else "nenhum registrado"
    )
    return "\n".join(
        [
            f"Pedido {fatos.numero}: {fatos.produto}, produto {tipo}.",
            f"Valor pago: {em_reais(fatos.valor_pago_em_centavos)}.",
            _descrever_entrega(fatos.entregue_em, fatos.dias_desde_a_entrega),
            f"Autorização do gerente: {autorizacao}.",
            f"Foto do defeito: {foto}.",
            f"Reembolso: {reembolso}.",
        ]
    )


def _descrever_entrega(entregue_em: date | None, dias: int | None) -> str:
    if entregue_em is None:
        return "Ainda não entregue."
    quando = {0: "hoje", 1: "há 1 dia"}.get(dias, f"há {dias} dias")
    return f"Entregue em {entregue_em:%d/%m/%Y}, {quando}."
