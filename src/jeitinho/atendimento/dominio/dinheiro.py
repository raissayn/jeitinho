def em_reais(centavos: int) -> str:
    """Escreve como se lê no Brasil: 420000 vira "R$ 4.200,00"."""
    reais, resto = divmod(abs(centavos), 100)
    sinal = "-" if centavos < 0 else ""
    return f"{sinal}R$ {reais:,}".replace(",", ".") + f",{resto:02}"
