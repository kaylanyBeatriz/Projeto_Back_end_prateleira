"""Testes das regras de validade e da promoção anti-desperdício."""
from datetime import date, timedelta

import pytest

from app.regras.validade import (
    StatusValidade,
    calcular_status,
    desconto_sugerido,
    dias_para_vencer,
    preco_promocional,
)

HOJE = date(2026, 3, 10)


def em(dias: int) -> date:
    return HOJE + timedelta(days=dias)


def test_dias_para_vencer():
    assert dias_para_vencer(em(5), HOJE) == 5
    assert dias_para_vencer(HOJE, HOJE) == 0
    assert dias_para_vencer(em(-2), HOJE) == -2


@pytest.mark.parametrize(
    "dias, esperado",
    [
        (-30, StatusValidade.VENCIDO),
        (-1, StatusValidade.VENCIDO),
        (0, StatusValidade.CRITICO),  # vence hoje ainda pode ser vendido
        (3, StatusValidade.CRITICO),  # limite do crítico
        (4, StatusValidade.ATENCAO),
        (7, StatusValidade.ATENCAO),  # limite da atenção
        (8, StatusValidade.OK),
        (365, StatusValidade.OK),
    ],
)
def test_status_por_dias_restantes(dias, esperado):
    assert calcular_status(em(dias), HOJE) == esperado


@pytest.mark.parametrize(
    "dias, desconto",
    [
        (-1, 0),  # vencido: retirar da venda, não dar desconto
        (0, 50),
        (1, 50),
        (2, 30),
        (3, 30),
        (4, 15),
        (7, 15),
        (8, 0),
        (90, 0),
    ],
)
def test_desconto_progressivo(dias, desconto):
    assert desconto_sugerido(em(dias), HOJE) == desconto


@pytest.mark.parametrize(
    "preco, desconto, esperado",
    [
        (10.0, 0, 10.0),
        (10.0, 30, 7.0),
        (5.49, 15, 4.67),  # 4,6665 arredonda para 4,67
        (3.29, 50, 1.65),  # 1,645 arredonda para 1,65
    ],
)
def test_preco_promocional_arredonda_em_centavos(preco, desconto, esperado):
    assert preco_promocional(preco, desconto) == pytest.approx(esperado)
