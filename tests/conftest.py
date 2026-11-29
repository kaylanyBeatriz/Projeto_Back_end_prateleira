"""Fixtures compartilhadas pelos testes.

Cada teste roda com um banco SQLite novo, em memória, e com a data de "hoje"
fixada em ``HOJE`` — assim os resultados nunca dependem do dia em que rodam.
"""
import itertools

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.dependencias import obter_hoje
from app.main import app
from app.seed import gerar_ean
from tests.apoio import HOJE, dia


@pytest.fixture
def motor():
    # StaticPool: todas as conexões usam o mesmo banco em memória.
    motor = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(motor)
    yield motor
    motor.dispose()


@pytest.fixture
def fabrica_sessao(motor):
    return sessionmaker(bind=motor, autoflush=False)


@pytest.fixture
def cliente(fabrica_sessao):
    def _db():
        db = fabrica_sessao()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _db
    app.dependency_overrides[obter_hoje] = lambda: HOJE
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def categoria(cliente):
    resposta = cliente.post("/api/categorias", json={"nome": "Laticínios"})
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


@pytest.fixture
def criar_produto(cliente, categoria):
    """Fábrica de produtos: ``criar_produto(nome="X", quantidade=3)``."""
    sequencia = itertools.count(1)

    def _criar(**campos):
        dados = {
            "nome": "Leite integral 1 L",
            "codigo_barras": gerar_ean(next(sequencia)),
            "categoria_id": categoria["id"],
            "preco": 5.49,
            "quantidade": 20,
            "estoque_minimo": 5,
            "data_validade": dia(30),
        }
        dados.update(campos)
        resposta = cliente.post("/api/produtos", json=dados)
        assert resposta.status_code == 201, resposta.text
        return resposta.json()

    return _criar


@pytest.fixture
def movimentar(cliente):
    """Registra uma movimentação e devolve a resposta (sem verificar o status)."""

    def _movimentar(produto_id, tipo, quantidade, **extras):
        corpo = {"produto_id": produto_id, "tipo": tipo, "quantidade": quantidade, **extras}
        return cliente.post("/api/movimentacoes", json=corpo)

    return _movimentar
