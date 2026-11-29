"""Regras de validade e da promoção anti-desperdício.

São funções puras: recebem datas e números e devolvem o resultado, sem acessar
banco de dados. Por isso são simples de testar e de explicar.
"""
from datetime import date
from enum import Enum

from app.config import DIAS_ALERTA_VALIDADE, DIAS_CRITICO_VALIDADE, FAIXAS_DESCONTO


class StatusValidade(str, Enum):
    """Situação do produto em relação à data de validade."""

    OK = "ok"
    ATENCAO = "atencao"
    CRITICO = "critico"
    VENCIDO = "vencido"


def dias_para_vencer(data_validade: date, hoje: date) -> int:
    """Dias que faltam até o vencimento (negativo se já venceu, 0 se vence hoje)."""
    return (data_validade - hoje).days


def calcular_status(data_validade: date, hoje: date) -> StatusValidade:
    """Classifica o produto conforme os dias que faltam para vencer."""
    dias = dias_para_vencer(data_validade, hoje)
    if dias < 0:
        return StatusValidade.VENCIDO
    if dias <= DIAS_CRITICO_VALIDADE:
        return StatusValidade.CRITICO
    if dias <= DIAS_ALERTA_VALIDADE:
        return StatusValidade.ATENCAO
    return StatusValidade.OK


def desconto_sugerido(data_validade: date, hoje: date) -> int:
    """Percentual de desconto sugerido para vender o produto antes de vencer.

    Quanto mais perto do vencimento, maior o desconto (ver ``FAIXAS_DESCONTO``).
    Produto vencido não recebe desconto: ele deve ser retirado da venda.
    """
    dias = dias_para_vencer(data_validade, hoje)
    if dias < 0:
        return 0
    for limite_dias, percentual in FAIXAS_DESCONTO:
        if dias <= limite_dias:
            return percentual
    return 0


def preco_promocional(preco: float, desconto_percentual: int) -> float:
    """Preço com o desconto aplicado, arredondado em centavos."""
    return round(preco * (100 - desconto_percentual) / 100, 2)
