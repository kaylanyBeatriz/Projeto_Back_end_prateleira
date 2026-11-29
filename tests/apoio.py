"""Constantes e utilitários usados pelos testes."""
from datetime import date, timedelta

# Data fixa de "hoje" em todos os testes.
HOJE = date(2026, 3, 10)


def dia(deslocamento: int) -> str:
    """Data relativa a HOJE no formato ISO usado pela API (ex.: dia(-1) = ontem)."""
    return (HOJE + timedelta(days=deslocamento)).isoformat()
