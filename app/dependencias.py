"""Dependências compartilhadas pelas rotas."""
from datetime import date


def obter_hoje() -> date:
    """Data de referência para as regras de validade e reposição.

    É uma dependência (e não ``date.today()`` espalhado pelo código) para que os
    testes possam fixar a data e obter sempre o mesmo resultado.
    """
    return date.today()
