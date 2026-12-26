from datetime import date

PRAZO_EM_DIAS = 7


def dentro_do_prazo(entregue_em: date, hoje: date) -> bool:
    """O dia da entrega é o dia 0, e o 7º dia ainda está no prazo."""
    return (hoje - entregue_em).days <= PRAZO_EM_DIAS
