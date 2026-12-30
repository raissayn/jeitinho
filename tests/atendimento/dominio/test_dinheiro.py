import pytest

from jeitinho.atendimento.dominio.dinheiro import em_reais


@pytest.mark.parametrize(
    ("centavos", "escrito"),
    [
        (0, "R$ 0,00"),
        (7, "R$ 0,07"),
        (59_90, "R$ 59,90"),
        (150_00, "R$ 150,00"),
        (4_200_00, "R$ 4.200,00"),
        (999_999_999_99, "R$ 999.999.999,99"),
        (-50, "-R$ 0,50"),
        (-1_234_56, "-R$ 1.234,56"),
    ],
)
def test_escreve_em_reais(centavos, escrito):
    assert em_reais(centavos) == escrito
