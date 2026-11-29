"""Previsão de reposição de estoque.

Ideia: se sabemos quanto foi vendido nos últimos dias, sabemos o consumo médio
por dia. Dividindo o estoque atual por esse consumo, descobrimos em quantos dias
o produto acaba e podemos avisar antes que falte na prateleira.
"""
import math
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Iterable, Optional, Tuple

from app.config import DIAS_ALERTA_REPOSICAO, DIAS_COBERTURA_COMPRA, JANELA_CONSUMO_DIAS

# Uma saída de estoque: (data, quantidade).
Saida = Tuple[date, int]


@dataclass(frozen=True)
class Previsao:
    """Resultado da previsão para um produto."""

    consumo_medio_diario: float
    dias_restantes: Optional[float]  # None quando não há consumo no período
    data_estimada_fim: Optional[date]
    precisa_repor: bool
    quantidade_sugerida: int


def consumo_medio_diario(
    saidas: Iterable[Saida], hoje: date, janela_dias: int = JANELA_CONSUMO_DIAS
) -> float:
    """Média de unidades que saem por dia nos últimos ``janela_dias`` dias (incluindo hoje)."""
    inicio = hoje - timedelta(days=janela_dias)
    total = sum(quantidade for data, quantidade in saidas if inicio < data <= hoje)
    return total / janela_dias


def prever_reposicao(
    quantidade: int,
    estoque_minimo: int,
    saidas: Iterable[Saida],
    hoje: date,
    janela_dias: int = JANELA_CONSUMO_DIAS,
) -> Previsao:
    """Estima quando o estoque acaba e quanto comprar.

    O produto precisa de reposição quando está abaixo do estoque mínimo ou
    quando acaba em até ``DIAS_ALERTA_REPOSICAO`` dias. A compra sugerida cobre
    ``DIAS_COBERTURA_COMPRA`` dias de consumo mais o estoque mínimo.
    """
    consumo = consumo_medio_diario(saidas, hoje, janela_dias)

    dias_restantes: Optional[float] = None
    data_fim: Optional[date] = None
    if consumo > 0:
        dias_restantes = round(quantidade / consumo, 1)
        data_fim = hoje + timedelta(days=math.floor(quantidade / consumo))

    precisa_repor = quantidade < estoque_minimo or (
        dias_restantes is not None and dias_restantes <= DIAS_ALERTA_REPOSICAO
    )

    quantidade_sugerida = 0
    if precisa_repor:
        alvo = math.ceil(consumo * DIAS_COBERTURA_COMPRA) + estoque_minimo
        quantidade_sugerida = max(alvo - quantidade, 0)

    return Previsao(
        consumo_medio_diario=round(consumo, 2),
        dias_restantes=dias_restantes,
        data_estimada_fim=data_fim,
        precisa_repor=precisa_repor,
        quantidade_sugerida=quantidade_sugerida,
    )
